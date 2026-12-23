#!/usr/bin/env python3
"""t_540631d4 — clase 0x0001xxxx: cola de registros de 6 B tras el array u32; donde rompe."""
import csv, os, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
ids = [int(r["id"]) for r in filas if r["cat"] == "clase 0x0001xxxx"]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}


def asc_run(b, p):
    n = len(b)
    k = 1
    prev = struct.unpack_from("<I", b, p)[0]
    while p + 4 * (k + 1) <= n:
        v = struct.unpack_from("<I", b, p + 4 * k)[0]
        if v <= prev:
            break
        prev = v
        k += 1
    return k


def corte(b):
    n = len(b)
    best = (0, 4, 0)
    for k in range(0, (n - 4) // 10 + 1):
        p = 4 + 10 * k
        if p + 8 > n:
            break
        r = asc_run(b, p)
        if r > best[0]:
            best = (r, p, k)
    return best


def recs6(b, q):
    n = len(b)
    recs = []
    o = q
    while o + 6 <= n:
        a, bb, c = struct.unpack_from("<HHH", b, o)
        recs.append((a, bb, c))
        o += 6
    return recs, o, n - o


i = int(sys.argv[1]) if len(sys.argv) > 1 else 10562
b = blobs[i]
r, p, k = corte(b)
q = p + 4 * r
recs, o, sobra = recs6(b, q)
print("#%d n=%d regs10=%d p=%d u32=%d q=%d resto=%d -> recs6=%d sobran=%d" % (
    i, len(b), k, p, r, q, len(b) - q, len(recs), sobra))
print("  distribucion a:", Counter(x[0] for x in recs).most_common(12))
print("  distribucion b:", Counter(x[1] for x in recs).most_common(12))
print("  distribucion c:", Counter(x[2] for x in recs).most_common(12))
print("  primeros 30:", recs[:30])
print("  ultimos 20:", recs[-20:])
print("  sobran %d B: %s" % (sobra, b[o:].hex(" ")))
# ponytail: posicion de la ultima rec con c != 0
if any(x[2] for x in recs):
    print("  recs con c!=0:", [x for x in recs if x[2]][:20])
