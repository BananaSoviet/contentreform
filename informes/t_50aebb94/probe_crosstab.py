#!/usr/bin/env python3
"""Cruce familia (prefijo 4 B / magic) x esquema para las 10.479 no identificadas no vacias."""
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
STRIDES = list(range(1, 257))


def classify(i, blob):
    n = len(blob)
    if blob[:4] == b"GT1G":
        return "g1t"
    if n <= 4_000_000:
        try:
            tp = textpool.es_tabla(blob, i)
        except Exception:
            tp = None
        if tp is not None:
            return "textpool"
    if n >= 8:
        c0, c1 = struct.unpack_from("<II", blob, 0)
        if c0 == 1 and 8 + 8 * c1 == n:
            return "pares_01000000"
        if n >= 64 and 1 <= c0 <= 20000 and c1 in (0, 1, 2, 3) and not any(blob[8:64]):
            for s in STRIDES:
                if 64 + c0 * s == n or 64 + c0 * s + 4 == n:
                    return "records64"
    return "otro"


def fam_of(blob):
    h8 = blob[:8]
    if all(32 <= c < 127 for c in h8):
        return h8.decode("ascii")
    p4 = h8[:4]
    if all(32 <= c < 127 for c in p4):
        return "ascii4:%s" % p4.decode("ascii")
    return "hex:" + p4.hex()


def main():
    t0 = time.time()
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8") if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    cross = defaultdict(Counter)       # fam -> Counter(schema)
    cross_bytes = defaultdict(Counter)
    fams = Counter()
    fam_bytes = Counter()
    for i in unk:
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        if not blob:
            continue
        f = fam_of(blob)
        s = classify(i, blob)
        fams[f] += 1
        fam_bytes[f] += len(blob)
        cross[f][s] += 1
        cross_bytes[f][s] += len(blob)
    print("== cruce familia x esquema (top 18 familias por bytes) ==")
    for f, b in fam_bytes.most_common(18):
        parts = ", ".join("%s %d (%.1f KB)" % (k, v, cross_bytes[f][k] / 1024.0)
                          for k, v in cross[f].most_common())
        print("%-16s n=%-5d bytes=%-10d -> %s" % (f, fams[f], b, parts))
    json.dump({"familias": {f: {"n": fams[f], "bytes": fam_bytes[f],
                                "esquemas": dict(cross[f]),
                                "esquemas_bytes": dict(cross_bytes[f])}
                            for f in fam_bytes}},
              open(os.path.join(OUT, "crosstab.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
