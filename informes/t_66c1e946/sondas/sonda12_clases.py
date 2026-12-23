# -*- coding: utf-8 -*-
"""Sonda 12: clases +42/+43, mascara +52, +54, +46/+47: listas y cruces."""
import sys, os
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

print("=== filas con +43 != 0 ===")
for r in range(N):
    if rows3[r][43] != 0:
        s = rows3[r]
        print("%4d +42=%2d +43=%d +30=%4d +46=%2d +47=%d +48=%d +51=%d +52=%5d +54=%2d +8=%4d +20=%3d +24=%3d +28=%3d +16=%4d  %s"
              % (r, s[42], s[43], f3(s, 30), s[46], s[47], s[48], s[51], f3(s, 52), s[54],
                 f3(s, 8), f3(s, 20), f3(s, 24), f3(s, 28), f3(s, 16), nombre(r).split(" / ")[0][:34]))

print()
print("=== +52 mascara: valores completos ===")
by = defaultdict(list)
for r in range(N):
    if viva(r):
        by[f3(rows3[r], 52)].append(r)
for v in sorted(by, key=lambda v: -len(by[v])):
    rs = by[v]
    c30 = Counter(f3(rows3[r], 30) for r in rs).most_common(4)
    cpk = Counter(rows3[r][38] for r in rs).most_common(3)
    ej = "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:16]) for r in rs[:5])
    print("%6d (0x%04X) n=%4d pock=%s +30=%s  %s" % (v, v, len(rs), cpk, c30, ej))

print()
print("=== +54 y +46/+47/+48/+51: combinaciones por bolsillo ===")
for off in (54, 48, 51, 46, 47):
    by = defaultdict(Counter)
    for r in range(N):
        if viva(r):
            by[off][rows3[r][38]] += 1
    print("+%d:" % off)
    for v in sorted(by):
        print("   %3d -> pock %s" % (v, dict(by[v].most_common(8))))
