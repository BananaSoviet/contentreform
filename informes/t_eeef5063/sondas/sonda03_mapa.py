# -*- coding: utf-8 -*-
"""Mapa de los 84 B de #44 3.0.0: dominio por byte, contraste 2.0.1a (corrimiento +5),
duplicados exactos y columnas constantes."""
from comun_ee import p3, p2, u8
from collections import Counter

def top(vals, k=4):
    c = Counter(vals)
    return ", ".join("%d:%d" % kv for kv in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:k])

print("off base2 igual dv3 nz3 top3                              | top2(2.0.1a)")
for o in range(84):
    c3 = Counter(u8(r, o) for r in p3)
    if o < 38:
        o2 = o; etq = "%2d" % o
    elif o < 43:
        o2 = None; etq = "nv"
    else:
        o2 = o - 5; etq = "%2d" % o2
    nz3 = 4096 - c3.get(0, 0)
    dv3 = len(c3)
    if o2 is None:
        eq = "-"; t2 = "-"
    else:
        c2 = Counter(u8(r, o2) for r in p2)
        eq = sum(1 for i in range(4096) if p3[i][o] == p2[i][o2])
        t2 = top(u8(r, o2) for r in p2)
    print("%2d  %-2s  %5s  %3d %4d  %-33s | %s" % (o, etq, eq, dv3, nz3, top(u8(r, o) for r in p3), t2))

print("\n=== u16 pares 3.0.0 (offset par) ===")
for o in range(0, 84, 2):
    v = [int.from_bytes(r[o:o+2], "little") for r in p3]
    c = Counter(v)
    print("u16 +%02d dv=%3d nz=%4d max=%5d top=%s" % (
        o, len(c), 4096 - c.get(0, 0), max(v), top(v, 5)))

print("\n=== duplicados exactos entre columnas 3.0.0 ===")
cols = [[r[o] for r in p3] for o in range(84)]
for i in range(84):
    for j in range(i + 1, 84):
        eq = sum(1 for k in range(4096) if cols[i][k] == cols[j][k])
        if eq >= 4090:
            print("  u8 %2d == u8 %2d : %d/4096" % (i, j, eq))
print("=== u16 identicos ===")
u16s = [[int.from_bytes(r[o:o+2], "little") for r in p3] for o in range(0, 84, 2)]
for i in range(len(u16s)):
    for j in range(i + 1, len(u16s)):
        eq = sum(1 for k in range(4096) if u16s[i][k] == u16s[j][k])
        if eq >= 4000:
            print("  u16 %2d == u16 %2d : %d/4096" % (i * 2, j * 2, eq))
