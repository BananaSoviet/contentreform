# -*- coding: utf-8 -*-
"""Sonda 10: reproduce las cifras de la receta de la gemela (revision ronda 1).

(a) nameIndex con >2 vivas y gemela: cuantos y con cuantas gemelas.
(b) pares con bolsillo de clase 10 o 9: total, +16 de bloque vs suelto, +32.
(c) regla de +16 por bloque de +16 del bolsillo (fuera de clase 10/9).
(d) +32 = 9999 en los pares de clase 10/9.
"""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

V = vivas()
d = por_nameindex()
gem = [r for r in V if rows3[r][38] == 18]
pares = []
for ni, rs in d.items():
    if len(rs) == 2:
        g = [r for r in rs if rows3[r][38] == 18]
        p = [r for r in rs if rows3[r][38] != 18]
        if len(g) == 1 and len(p) == 1:
            pares.append((p[0], g[0]))

print("gemelas vivas %d ; pares %d" % (len(gem), len(pares)))

# (a) grupos de nameIndex que contienen al menos una gemela
print("\n=== (a) nameIndex con gemela: tamano del grupo y gemelas por grupo ===")
tam = Counter()
gxs = Counter()  # (tamano grupo, n gemelas) -> grupos
ej = []
for ni, rs in d.items():
    if not any(rows3[r][38] == 18 for r in rs):
        continue
    ng = sum(1 for r in rs if rows3[r][38] == 18)
    tam[len(rs)] += 1
    gxs[(len(rs), ng)] += 1
    if len(rs) > 2 and ng == 2:
        ej.append((ni, rs))
print("grupos con gemela: %d ; por tamano: %s" % (sum(tam.values()), sorted(tam.items())))
print("(tamano grupo, gemelas) -> grupos: %s" % sorted(gxs.items()))
print("grupos >2 vivas con gemela: %d ; con dos gemelas: %d ; con una gemela: %d"
      % (sum(1 for k in gxs if k[0] > 2 for _ in range(gxs[k])),
         sum(v for k, v in gxs.items() if k[0] > 2 and k[1] == 2),
         sum(v for k, v in gxs.items() if k[0] > 2 and k[1] == 1)))
for ni, rs in ej[:2]:
    print("  ejemplo ni=%d filas=%s" % (ni, [(r, rows3[r][38], f3(rows3[r], 16)) for r in rs]))

# (b) y (d) pares con bolsillo de clase 10 o 9
BLOQUE = {8000, 8400, 8800, 8900, 9600, 9800, 9900, 9999, 9700}
c10 = [(p, g) for p, g in pares if rows3[p][42] == 10]
c9 = [(p, g) for p, g in pares if rows3[p][42] == 9]
cj = c10 + c9
print("\n=== (b) pares cuyo bolsillo es clase 10 o 9 ===")
print("total clase 10 o 9: %d (clase 10: %d, clase 9: %d)" % (len(cj), len(c10), len(c9)))
for nombre_c, cc in (("clase 10", c10), ("clase 9", c9)):
    bl = [(p, g) for p, g in cc if f3(rows3[g], 16) in BLOQUE]
    su = [(p, g) for p, g in cc if f3(rows3[g], 16) not in BLOQUE]
    print("  %s: %d -> +16 de bloque %d %s ; suelto %d"
          % (nombre_c, len(cc), len(bl), sorted(Counter(f3(rows3[g], 16) for p, g in bl).items()), len(su)))
bl_all = [(p, g) for p, g in cj if f3(rows3[g], 16) in BLOQUE]
su_all = [(p, g) for p, g in cj if f3(rows3[g], 16) not in BLOQUE]
print("  total: de bloque %d %s ; suelto %d"
      % (len(bl_all), sorted(Counter(f3(rows3[g], 16) for p, g in bl_all).items()), len(su_all)))

print("\n=== (d) +32 de la gemela en los pares de clase 10/9 ===")
print("+32 = 9999 en los 136: %d ; en clase 10: %d/%d ; en clase 9: %d/%d"
      % (sum(1 for p, g in cj if f3(rows3[g], 32) == 9999),
         sum(1 for p, g in c10 if f3(rows3[g], 32) == 9999), len(c10),
         sum(1 for p, g in c9 if f3(rows3[g], 32) == 9999), len(c9)))
print("+32 en los 136: %s" % sorted(Counter(f3(rows3[g], 32) for p, g in cj).items()))

# (c) regla de +16 por bloque de +16 del bolsillo (fuera de clase 10/9)
def pred_bloque(p):
    x = f3(rows3[p], 16)
    b = x // 1000
    if b == 0:
        u = rows3[p][46]
        if u == 2:
            return 8400
        if u == 1:
            return 8000
        return None
    if b == 1:
        return 8800
    if b == 3:
        return 8000
    if 4 <= b <= 7:
        return 8400
    if b == 2:
        return 9999
    if b == 9:
        return 9999
    return None

fuera = [(p, g) for p, g in pares if rows3[p][42] not in (10, 9)]
print("\n=== (c) regla +16 por bloque del bolsillo (pares fuera de clase 10/9) ===")
print("pares fuera de clase 10/9 (derivables): %d" % len(fuera))
ok = bad = nd = 0
fb = []; sd = []
for p, g in fuera:
    pr = pred_bloque(p)
    if pr is None:
        nd += 1; sd.append((p, g, f3(rows3[p], 16), rows3[p][42], rows3[p][46], f3(rows3[g], 16)))
    elif f3(rows3[g], 16) == pr:
        ok += 1
    else:
        bad += 1; fb.append((p, g, f3(rows3[p], 16), rows3[p][42], rows3[p][46], pr, f3(rows3[g], 16)))
print("aciertos %d, fallos %d, sin regla %d ; evaluables %d" % (ok, bad, nd, ok + bad))
print("tasa %d/%d = %.1f %%" % (ok, ok + bad, 100.0 * ok / (ok + bad)))
print("sin regla:", sd)
print("fallos (%d):" % bad)
for x in fb:
    print("   ", x)
