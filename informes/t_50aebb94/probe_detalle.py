#!/usr/bin/env python3
"""Detalle por familia de las 12.869 no identificadas (3.0.0, solo lectura).

- Ids fijos de informes/t_377ee5d4/no-identificadas-3.0.0.txt (la foto del censo).
- Por familia: recuento, bytes, tamaños, (u32@0,u32@4), pruebas de estructura,
  textpool.es_tabla, y ejemplos (primeros 64 B en hex).
"""
import json, os, struct, sys, time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import textpool

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")

TOPS = ["GT1G0600", "GT1G4600", "hex:01000000", "hex:06000000", "hex:e8030000",
        "hex:80800100", "hex:00000000", "hex:87010000", "3SPK1000", "hex:5a000000",
        "hex:21000000", "hex:91010000", "hex:33000000", "hex:00040000", "hex:17000000",
        "hex:c9000000", "hex:b1040000", "hex:f5010000", "hex:1f000000", "hex:0d000000"]


def classify(blob):
    h8 = blob[:8]
    if len(h8) >= 8 and all(32 <= c < 127 for c in h8):
        return h8.decode("ascii"), h8.decode("ascii")
    p4 = h8[:4]
    s = "ascii4:%s+%s" % (p4.decode("ascii"), h8[4:].hex()) if all(32 <= c < 127 for c in p4) else "hex:" + h8.hex()
    fam = p4.decode("ascii") if all(32 <= c < 127 for c in p4) else "hex:" + p4.hex()
    return s, fam


def main():
    t0 = time.time()
    unk_ids = []
    with open(UNK_LIST, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("#") or not line.strip():
                continue
            unk_ids.append(int(line.split("\t")[0]))
    unk_set = set(unk_ids)
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    print("ids de la foto:", len(unk_ids))

    fam_enum = Counter()
    fam_bytes = Counter()
    fam_members = defaultdict(list)
    nonempty = 0
    empty = 0
    for i in sorted(unk_set):
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        if not blob:
            empty += 1
            continue
        nonempty += 1
        sig8, fam = classify(blob)
        fam_enum[fam] += 1
        fam_bytes[fam] += len(blob)
        fam_members[fam].append(i)
    print("no vacias", nonempty, "vacias", empty, "familias", len(fam_enum),
          "bytes", sum(fam_bytes.values()))
    print("== familias (bytes desc, top 30) ==")
    total = sum(fam_bytes.values())
    for fam, b in fam_bytes.most_common(30):
        print("%-16s n=%-5d bytes=%-11d %6.2f%% ids=%d..%d" % (
            fam, fam_enum[fam], b, 100.0 * b / total, min(fam_members[fam]), max(fam_members[fam])))

    detalle = {}
    for fam in TOPS:
        ids = fam_members.get(fam, [])
        if not ids:
            continue
        sizes, pairs, ex = Counter(), Counter(), []
        eq_8_8c1 = 0
        tp_ok = 0
        strided = Counter()
        for i in ids:
            blob = ktgl.unpack_entry(bin_data, entries[i], i)
            n = len(blob)
            sizes[n] += 1
            if n >= 8:
                c0, c1 = struct.unpack_from("<II", blob, 0)
                pairs[(c0, c1)] += 1
                if 8 + 8 * c1 == n:
                    eq_8_8c1 += 1
                for stride in (4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 56, 64, 68, 72, 80, 84, 100, 128):
                    for head in (0, 4, 8, 16, 64, 68):
                        if head + c1 * stride == n:
                            strided["c1:%d+%d*%d" % (head, c1, stride)] += 1
                        if head + c0 * stride == n and c0 > 2:
                            strided["c0:%d+%d*%d" % (head, c0, stride)] += 1
            if n <= 4_000_000:
                try:
                    tb = textpool.es_tabla(blob, i)
                except Exception:
                    tb = None
                if tb is not None:
                    tp_ok += 1
            if len(ex) < 3:
                ex.append({"id": i, "size": n, "hex64": blob[:64].hex()})
        detalle[fam] = {
            "n": len(ids), "bytes": fam_bytes[fam],
            "sizes_top": sizes.most_common(6),
            "pairs_top": [((a, b), c) for (a, b), c in pairs.most_common(8)],
            "eq_8_8c1": eq_8_8c1, "textpool_ok": tp_ok,
            "strided_top": strided.most_common(5),
            "ejemplos": ex,
        }
        print("\n==", fam, "==")
        print(json.dumps(detalle[fam], ensure_ascii=False, indent=1))
    with open(os.path.join(OUT, "detalle-familias.json"), "w", encoding="utf-8") as fh:
        json.dump({"familias_total": len(fam_enum),
                   "fam_top": [(f, fam_enum[f], fam_bytes[f]) for f, _ in fam_bytes.most_common(40)],
                   "detalle": detalle}, fh, ensure_ascii=False, indent=1)
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
