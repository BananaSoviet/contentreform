#!/usr/bin/env python3
"""t_f243f319 — Bucket 'otro' del contenedor KTGL 3.0.0 (solo lectura del dump).

Reconstruye la clasificacion por esquema de probe_esquemas.py (t_50aebb94), se queda
con el bucket 'otro', agrupa por familia (firma 8 B ASCII o prefijo 4 B hex) y
escribe out/otro-entradas.csv + out/otro-familias.json.
"""
import csv, json, os, struct, sys, time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import textpool

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")
STRIDES = list(range(1, 257))
os.makedirs(OUT, exist_ok=True)


def classify_schema(i, blob):
    n = len(blob)
    if blob[:4] == b"GT1G":
        return "g1t", ""
    if n <= 4_000_000:
        try:
            tp = textpool.es_tabla(blob, i)
        except Exception:
            tp = None
        if tp is not None:
            return "textpool", "count=%d" % tp.count
    if n >= 8:
        c0, c1 = struct.unpack_from("<II", blob, 0)
        if c0 == 1 and 8 + 8 * c1 == n:
            return "pares_01000000", "n=%d" % c1
        if n >= 64 and 1 <= c0 <= 20000 and c1 in (0, 1, 2, 3):
            if not any(blob[8:64]):
                for s in STRIDES:
                    if 64 + c0 * s == n:
                        return "records64", "v=%d stride=%d count=%d" % (c1, s, c0)
                    if 64 + c0 * s + 4 == n:
                        return "records64", "v=%d stride=%d count=%d +4" % (c1, s, c0)
    return "otro", ""


def fam_of(blob):
    h8 = blob[:8]
    if len(h8) >= 8 and all(32 <= c < 127 for c in h8):
        return h8.decode("ascii")
    p4 = h8[:4]
    if len(p4) >= 4 and all(32 <= c < 127 for c in p4):
        return "ascii4:%s" % p4.decode("ascii")
    return "hex:" + p4.hex()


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
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
           if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    otro = []
    buckets = defaultdict(lambda: [0, 0])
    for i in unk:
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        if not blob:
            continue
        sch, det = classify_schema(i, blob)
        buckets[sch][0] += 1
        buckets[sch][1] += len(blob)
        if sch != "otro":
            continue
        otro.append((i, e, blob))
    print("esquemas:", {k: tuple(v) for k, v in buckets.items()}, "elapsed", round(time.time() - t0, 1))

    rows = []
    for i, e, blob in otro:
        f = fam_of(blob)
        n = len(blob)
        nz = n - sum(1 for x in blob if x == 0)
        rows.append({
            "id": i, "fam": f, "raw": e.raw_size, "packed": e.packed_size, "flag": e.flag,
            "n": n, "no_ceros_pct": round(100.0 * nz / n, 1) if n else 0.0,
            "w0": struct.unpack_from("<I", blob, 0)[0] if n >= 4 else "",
            "w1": struct.unpack_from("<I", blob, 4)[0] if n >= 8 else "",
            "hex64": blob[:64].hex(),
        })
    with open(os.path.join(OUT, "otro-entradas.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fams = defaultdict(list)
    for r in rows:
        fams[r["fam"]].append(r)
    fsum = []
    for f, rs in sorted(fams.items(), key=lambda kv: -sum(x["raw"] for x in kv[1])):
        ids = [r["id"] for r in rs]
        fsum.append({
            "fam": f, "n": len(rs), "bytes": sum(r["raw"] for r in rs),
            "packed": sum(r["packed"] for r in rs),
            "flags": dict(Counter(r["flag"] for r in rs)),
            "id_min": min(ids), "id_max": max(ids), "runs": len(runs(ids)),
            "sizes_top": Counter(r["n"] for r in rs).most_common(4),
            "no_ceros_pct_avg": round(sum(r["no_ceros_pct"] for r in rs) / len(rs), 1),
            "ids": ids,
        })
    tot_bytes = sum(r["raw"] for r in rows)
    json.dump({"n": len(rows), "bytes": tot_bytes, "familias": fsum},
              open(os.path.join(OUT, "otro-familias.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("bucket otro: %d entradas / %d B / %d familias" % (len(rows), tot_bytes, len(fsum)))
    print("top 60 familias:")
    for f in fsum[:60]:
        print("%-20s n=%-4d bytes=%-9d flags=%s sizes=%s ids=%d..%d runs=%d" % (
            f["fam"], f["n"], f["bytes"], f["flags"], f["sizes_top"][:2], f["id_min"], f["id_max"], f["runs"]))
    # cola: cuantas familias con 1 sola entrada y su peso
    one = [f for f in fsum if f["n"] == 1]
    print("familias con 1 entrada: %d / %d B" % (len(one), sum(f["bytes"] for f in one)))
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
