#!/usr/bin/env python3
"""Clasificacion por ESQUEMA de las 10.479 entradas no identificadas no vacias (3.0.0, solo lectura).

Buckets: g1t | textpool (textpool.es_tabla) | pares_01000000 (u32 1 + u32 N + N*(u32,u32))
         | records64 (cabecera 64, count@+0, version@+4, filas de stride) | otro
"""
import json, os, struct, sys, time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import g1t
from pokopia.tables import textpool

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")
STRIDES = list(range(1, 257))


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
    buckets = defaultdict(lambda: [0, 0])  # [n, bytes]
    bucket_fams = defaultdict(Counter)
    bucket_fam_bytes = defaultdict(Counter)
    otro = []
    rec_detail = Counter()
    tp_counts = []
    for i in unk:
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        if not blob:
            continue
        sch, det = classify_schema(i, blob)
        buckets[sch][0] += 1
        buckets[sch][1] += len(blob)
        f = fam_of(blob)
        bucket_fams[sch][f] += 1
        bucket_fam_bytes[sch][f] += len(blob)
        if sch == "records64":
            rec_detail[det.split(" ")[0] + " " + det.split(" ")[1] + ("" if "+4" not in det else " +4")] += 1
        elif sch == "textpool":
            tp_counts.append(int(det.split("=")[1]))
        elif sch == "otro":
            otro.append((i, len(blob), f, blob[:16].hex()))
    total_n = sum(v[0] for v in buckets.values())
    total_b = sum(v[1] for v in buckets.values())
    print("entradas no vacias", total_n, "bytes", total_b)
    print("== esquemas ==")
    for sch, (nn, bb) in sorted(buckets.items(), key=lambda kv: -kv[1][1]):
        print("%-16s n=%-6d bytes=%-11d %6.2f%%  familias=%d  top=%s" % (
            sch, nn, bb, 100.0 * bb / total_b, len(bucket_fams[sch]),
            bucket_fams[sch].most_common(5)))
    print("== records64 detalle ==")
    for k, v in sorted(rec_detail.items()):
        print("  ", k, v)
    print("textpool: min count", min(tp_counts), "max", max(tp_counts), "sum", sum(tp_counts))
    print("== bucket 'otro': familias por bytes ==")
    for f, bb in bucket_fam_bytes["otro"].most_common(30):
        print("%-22s n=%-6d bytes=%-10d" % (f, bucket_fams["otro"][f], bb))
    print("== bucket 'otro': ejemplos (id, bytes, familia, hex16) ==")
    for x in sorted(otro, key=lambda t: -t[1])[:25]:
        print(x)
    with open(os.path.join(OUT, "esquemas.json"), "w", encoding="utf-8") as fh:
        json.dump({"esquemas": {k: {"n": v[0], "bytes": v[1]} for k, v in buckets.items()},
                   "records64": dict(rec_detail),
                   "otro_familias": [(f, bucket_fams["otro"][f], bucket_fam_bytes["otro"][f])
                                     for f, _ in bucket_fam_bytes["otro"].most_common(60)],
                   "otro_ejemplos": sorted(otro, key=lambda t: -t[1])[:60]},
                  fh, ensure_ascii=False, indent=1)
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
