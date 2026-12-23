#!/usr/bin/env python3
"""t_540631d4 — barrido de la clase 0x0001xxxx: busca el corte regs10 -> array u32 -> resto."""
import csv, os, struct, sys
from collections import Counter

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


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def asc_run(b, p):
    """longitud del tramo creciente estricto de u32 desde p"""
    n = len(b)
    if p + 4 > n:
        return 0
    k = 1
    prev = u32(b, p)
    while p + 4 * (k + 1) <= n:
        v = u32(b, p + 4 * k)
        if v <= prev:
            break
        prev = v
        k += 1
    return k


res = Counter()
detalle = []
for i in ids:
    b = blobs[i]
    n = len(b)
    best = (0, None, 0)
    for k in range(0, (n - 4) // 10 + 1):
        p = 4 + 10 * k
        if p + 8 > n:
            break
        r = asc_run(b, p)
        if r > best[0]:
            best = (r, p, k)
    r, p, k = best
    rest = n - (p + 4 * r) if p is not None else -1
    res["archivos"] += 1
    detalle.append((i, n, k, p, r, rest))
    if r >= 3:
        res["con_serie>=3"] += 1
        res["resto_mod6_%d" % (rest % 6)] += 1
        if rest >= 2:
            res["prefijo_%s" % b[p + 4 * r:p + 4 * r + 2].hex()] += 1
print(res.most_common(40))
print("\nmuestra (id, n, regs10, p, n_u32, resto):")
for row in detalle[:40]:
    print("  %5d n=%-7d k=%-5d p=%-7d u32=%-5d resto=%-7d resto%%6=%d" % (
        row[0], row[1], row[2], row[3], row[4], row[5], row[5] % 6))
print("\narchivos sin serie>=3:")
for row in detalle:
    if row[4] < 3:
        print("  %5d n=%-7d k=%-5d p=%-7d u32=%-5d resto=%-7d" % row[:6])
