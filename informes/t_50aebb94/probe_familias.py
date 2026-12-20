#!/usr/bin/env python3
"""Censo de las 12.869 entradas sin spec del contenedor KTGL 3.0.0 (solo lectura).

Clasifica por magic de 8 bytes / prefijo de 4 bytes, mide bytes y ids por familia,
y prueba hipotesis de geometria (records count@+0) por familia.
Salidas: out/familias-3.0.0.csv, out/familias-summary.json
"""
import csv, json, os, struct, sys, time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import bases, tables
from pokopia.tables import registry

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")
os.makedirs(OUT, exist_ok=True)


def printable(b):
    return all(32 <= c < 127 for c in b)


def classify(blob: bytes):
    """Devuelve (sig8, prefix4, prefijo_tipo)."""
    h8 = blob[:8]
    h4 = blob[:4]
    if len(h8) >= 8 and printable(h8):
        sig8 = h8.decode("ascii")
    elif len(h8) >= 4 and printable(h8[:4]):
        sig8 = "ascii4:%s+%s" % (h8[:4].decode("ascii"), h8[4:8].hex())
    else:
        sig8 = "hex:" + h8.hex()
    if len(h4) >= 4 and printable(h4):
        p4 = h4.decode("ascii")
    else:
        p4 = "hex:" + h4.hex()
    return sig8, p4


STRIDES = [1, 2, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 56, 60, 64, 68, 72, 76, 80,
           84, 88, 92, 96, 100, 104, 108, 112, 120, 128, 132, 144, 160, 192, 256]
HEADS = [0, 4, 8, 12, 16, 20, 64, 68, 72]


def fits_records(blob: bytes):
    """Busca (head, count, stride) con count=u32@+0 (o n=u32@+4 con u32@+0 pequeno) y size exacto."""
    res = []
    n = len(blob)
    if n < 8:
        return res
    c0, c1 = struct.unpack_from("<II", blob, 0)
    for label, count in (("u32@0", c0), ("u32@4", c1)):
        if count == 0 or count > 20_000_000:
            continue
        for h in HEADS:
            for s in STRIDES:
                if h + count * s == n:
                    res.append({"campo": label, "head": h, "count": count, "stride": s,
                                "c0": c0, "c1": c1})
    # dedupe
    seen, out = set(), []
    for r in res:
        k = (r["campo"], r["head"], r["count"], r["stride"])
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def runs(ids):
    ids = sorted(ids)
    rs = []
    if not ids:
        return rs
    s = p = ids[0]
    for i in ids[1:]:
        if i == p + 1:
            p = i
        else:
            rs.append((s, p))
            s = p = i
    rs.append((s, p))
    return rs


def main():
    t0 = time.time()
    idx_path = os.path.join(ROMFS, "LI_C0_R.IDX")
    bin_path = os.path.join(ROMFS, "LD_C0_R.BIN")
    entries = ktgl.read_index(idx_path)
    bin_data = ktgl.read_file(bin_path)
    base = bases.identify(idx_path, bin_path, check_md5=True)
    tables.activate(base.name)
    specs = {s.index for s in registry.known(base.name)}
    unk_set = set(int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
                  if l.strip() and not l.startswith("#"))
    print("base", base.name, "entries", len(entries), "specs", len(specs),
          "| ids de la foto sin spec:", len(unk_set),
          "| en la foto y ahora en registry:", sorted(unk_set & specs))

    rows = []
    errors = []
    for i, e in enumerate(entries):
        if i not in unk_set:
            continue
        try:
            blob = ktgl.unpack_entry(bin_data, e, i)
        except Exception as exc:
            errors.append((i, repr(exc)))
            continue
        if not blob:
            rows.append({"id": i, "raw": e.raw_size, "packed": e.packed_size, "flag": e.flag,
                         "sig8": "", "prefix4": "", "fam": "vacia", "first64": "", "fits": ""})
            continue
        sig8, p4 = classify(blob)
        fam = sig8 if not sig8.startswith("hex:") else p4
        if sig8.startswith("ascii4:"):
            fam = p4
        fits = fits_records(blob)
        rows.append({"id": i, "raw": e.raw_size, "packed": e.packed_size, "flag": e.flag,
                     "sig8": sig8, "prefix4": p4, "fam": fam,
                     "first64": blob[:64].hex(),
                     "fits": ";".join("%s h=%d n=%d s=%d" % (f["campo"], f["head"], f["count"], f["stride"]) for f in fits)})
    print("unpack errors", len(errors), "elapsed", round(time.time() - t0, 1))

    csv_path = os.path.join(OUT, "familias-3.0.0.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    nonempty = [r for r in rows if r["fam"] != "vacia"]
    fams = defaultdict(list)
    for r in nonempty:
        fams[r["fam"]].append(r)
    sigs = defaultdict(list)
    for r in nonempty:
        sigs[r["sig8"]].append(r)

    fam_summary = []
    for fam, rs in sorted(fams.items(), key=lambda kv: -sum(x["raw"] for x in kv[1])):
        ids = [r["id"] for r in rs]
        rr = runs(ids)
        fam_summary.append({
            "fam": fam, "entries": len(rs),
            "raw": sum(r["raw"] for r in rs),
            "packed": sum(r["packed"] for r in rs),
            "flags": dict(Counter(r["flag"] for r in rs)),
            "id_min": min(ids), "id_max": max(ids),
            "n_runs": len(rr), "runs_top": sorted(rr, key=lambda t: -(t[1] - t[0]))[:6],
            "sig8_top": Counter(r["sig8"] for r in rs).most_common(8),
            "fits_entries": sum(1 for r in rs if r["fits"]),
            "fits_top": Counter(r["fits"] for r in rs).most_common(4),
        })

    total_nonempty_bytes = sum(r["raw"] for r in nonempty)
    summary = {
        "entries_unknown": len(rows),
        "nonempty": len(nonempty),
        "empty": len(rows) - len(nonempty),
        "nonempty_raw": total_nonempty_bytes,
        "nonempty_packed": sum(r["packed"] for r in nonempty),
        "errors": errors,
        "familias": fam_summary,
        "sig8_count": len(sigs),
    }
    with open(os.path.join(OUT, "familias-summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)

    print("== resumen ==")
    print("no vacias", len(nonempty), "vacias", len(rows) - len(nonempty),
          "raw", total_nonempty_bytes, "packed", summary["nonempty_packed"],
          "firmas8 distintas", len(sigs), "familias", len(fams))
    print("== familias (por bytes) ==")
    for f in fam_summary[:40]:
        print("%-34s n=%-5d raw=%-11d packed=%-10d pct=%5.2f flags=%s ids=%d..%d runs=%d fits=%d/%d sigs=%s" % (
            f["fam"], f["entries"], f["raw"], f["packed"], 100.0 * f["raw"] / total_nonempty_bytes,
            f["flags"], f["id_min"], f["id_max"], f["n_runs"], f["fits_entries"], f["entries"],
            f["sig8_top"][:3]))
    print("== restantes ==")
    for f in fam_summary[40:80]:
        print("%-34s n=%-5d raw=%-9d pct=%5.2f" % (f["fam"], f["entries"], f["raw"], 100.0 * f["raw"] / total_nonempty_bytes))
    print("== top sig8 ==")
    for s, rs in sorted(sigs.items(), key=lambda kv: -len(kv[1]))[:25]:
        print("%-36s n=%-5d raw=%d" % (s, len(rs), sum(x["raw"] for x in rs)))
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
