# -*- coding: utf-8 -*-
"""Sonda 07: correspondencia 2.0.1a <-> 3.0.0 (mismo nameIndex) de los 10 B y de la gemela."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

print("rows2 disponible:", rows2 is not None)
if rows2 is None:
    sys.exit(0)
from comun66 import rows2 as R2
import struct
def f2(r, off):
    return struct.unpack_from("<H", R2[r], off)[0]

# mapa nameIndex -> fila viva en cada base
def byni(rows, N_, viva_fn):
    d = defaultdict(list)
    for r in range(N_):
        row = rows[r]
        if viva_fn(row) and struct.unpack_from("<H", row, 34)[0]:
            d[struct.unpack_from("<H", row, 34)[0]].append(r)
    return d

def v3(r):
    return rows3[r][42] != 0
def v2(r):
    return R2[r][42] != 0

d3 = defaultdict(list); d2 = defaultdict(list)
for r in range(N):
    if v3(r) and f3(rows3[r], 34):
        d3[f3(rows3[r], 34)].append(r)
N2 = len(R2)
for r in range(N2):
    if v2(r) and struct.unpack_from("<H", R2[r], 34)[0]:
        d2[struct.unpack_from("<H", R2[r], 34)[0]].append(r)

print("2.0.1a: filas %d, vivas %d, nameIndex vivos %d" % (N2, sum(1 for r in range(N2) if v2(r)), len(d2)))
print("3.0.0 : filas %d, vivas %d, nameIndex vivos %d" % (N, sum(1 for r in range(N) if v3(r)), len(d3)))
print("nameIndex comunes:", len(set(d2) & set(d3)))

gem2 = [r for r in range(N2) if v2(r) and R2[r][38] == 18]
print("2.0.1a filas +38=18 vivas: %d" % len(gem2))
# emparejamiento 3.0.0 gemela por nameIndex
gem3 = [r for r in range(N) if v3(r) and rows3[r][38] == 18]

# campos: offset 3.0.0 -> offset 2.0.1a
map3to2 = lambda o: o if o < 44 else o + 12
print("\n=== 3.0.0 vs 2.0.1a (mismo nameIndex, filas emparejadas por +12/+16?) ===")
com = set(d2) & set(d3)
for off, tipo in ((8, 2), (12, 2), (16, 2), (24, 2), (28, 2), (40, 1), (45, 1), (48, 1), (52, 2), (54, 1)):
    o2 = map3to2(off)
    ig = tot = 0
    for ni in com:
        if len(d2[ni]) == 1 and len(d3[ni]) == 1:
            r2, r3 = d2[ni][0], d3[ni][0]
            if not v2(r2) or not v3(r3):
                continue
            tot += 1
            if tipo == 2:
                a = struct.unpack_from("<H", R2[r2], o2)[0]; b = f3(rows3[r3], off)
            else:
                a = R2[r2][o2]; b = rows3[r3][off]
            ig += (a == b)
    print("3.0.0 +%-2d (=2.0.1a +%-2d): iguales %4d/%d (%.1f%%)" % (off, o2, ig, tot, 100.0 * ig / max(tot, 1)))

print("\n=== gemela en 2.0.1a: relacion con 3.0.0 ===")
# nameIndex de gemelas 2.0.1a compartidos con 3.0.0
g2ni = set(struct.unpack_from("<H", R2[r], 34)[0] for r in gem2)
g3ni = set(f3(rows3[r], 34) for r in gem3)
print("nameIndex de gemelas: 2.0.1a %d, 3.0.0 %d, comunes %d" % (len(g2ni), len(g3ni), len(g2ni & g3ni)))
# en 2.0.1a la gemela convive con la primaria?
pares2 = 0
for ni in g2ni:
    rs = [r for r in range(N2) if v2(r) and struct.unpack_from("<H", R2[r], 34)[0] == ni]
    if len(rs) == 2 and any(R2[r][38] == 18 for r in rs):
        pares2 += 1
print("2.0.1a nameIndex con 2 vivas (una gemela): %d" % pares2)
print("2.0.1a gemelas +32:", Counter(struct.unpack_from("<H", R2[r], 32)[0] for r in gem2).most_common(5))
print("2.0.1a gemelas +16:", Counter(struct.unpack_from("<H", R2[r], 16)[0] for r in gem2).most_common(6))
print("2.0.1a gemelas +46:", Counter(R2[r][46] for r in gem2).most_common(4))
print("2.0.1a gemelas +52/+53 (=3.0.0 +52):", Counter(struct.unpack_from("<H", R2[r], 64)[0] for r in gem2).most_common(4))
# 2.0.1a gemela +12
print("2.0.1a gemelas +12: min %d max %d distintos %d" % (
    min(f2(r, 12) for r in gem2), max(f2(r, 12) for r in gem2), len(set(f2(r, 12) for r in gem2))))

print("\n=== 3.0.0 gemela +52 bits vs 2.0.1a ===")
for off in (45, 48, 54, 52):
    o2 = map3to2(off)
    c3 = Counter(rows3[r][off] if off != 52 else f3(rows3[r], off) for r in [x for x in range(N) if v3(x)])
    c2 = Counter(R2[r][o2] if off != 52 else struct.unpack_from("<H", R2[r], o2)[0] for r in range(N2) if v2(r))
    print("+%d 3.0.0: %s" % (off, c3.most_common(6)))
    print("      2.0.1a(+%d): %s" % (o2, c2.most_common(6)))
