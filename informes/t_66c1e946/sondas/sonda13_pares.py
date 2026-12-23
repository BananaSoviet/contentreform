# -*- coding: utf-8 -*-
"""Sonda 13: +16 frente a +38=18 (fila secundaria), +12, +34 y gemelas de fila."""
import sys, os
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

v16 = [f3(rows3[r], 16) for r in range(N)]
p18 = [r for r in range(N) if rows3[r][38] == 18]
print("filas +38=18:", len(p18))
print("  +16=9999:", sum(1 for r in p18 if v16[r] == 9999))
print("  +16 top:", Counter(v16[r] for r in p18).most_common(12))
print("  +42:", Counter(rows3[r][42] for r in p18).most_common(5))

print()
print("=== pares de fila: misma (+34,+12) o mismo +34; que difieren ===")
by34 = defaultdict(list)
for r in range(N):
    if viva(r) and f3(rows3[r], 34):
        by34[f3(rows3[r], 34)].append(r)
grupos = {k: v for k, v in by34.items() if len(v) > 1}
print("nameIndex con >1 fila viva:", len(grupos), "filas:", sum(len(v) for v in grupos.values()))
cnt = 0
for ni, rs in grupos.items():
    if len(rs) != 2:
        continue
    a, b = rs
    dif = [o for o in range(56) if rows3[a][o] != rows3[b][o]]
    if cnt < 15:
        print("ni=%d filas %d,%d difieren en %s | %s | %s" % (
            ni, a, b, dif, nombre(a)[:26], nombre(b)[:26]))
        print("     A:", " ".join("%d:%d" % (o, rows3[a][o]) for o in dif))
        print("     B:", " ".join("%d:%d" % (o, rows3[b][o]) for o in dif))
    cnt += 1
print("pares con len 2:", cnt)
print("distribucion tamanos:", Counter(len(v) for v in grupos.values()))

print()
print("=== +16 por bolsillo (filas vivas) ===")
for pk in range(0, 20):
    rs = [r for r in range(N) if viva(r) and rows3[r][38] == pk]
    if not rs:
        continue
    c = Counter(v16[r] for r in rs)
    print("pock=%2d n=%4d distintos=%4d top=%s" % (pk, len(rs), len(c), c.most_common(4)))
