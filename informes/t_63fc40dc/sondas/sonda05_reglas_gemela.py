# -*- coding: utf-8 -*-
"""Sonda 05: reglas de la gemela (+12/+16/+32), gemelas sin par, y cruces con las columnas de Bulbapedia."""
import sys, os, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

V = vivas()
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
b = json.load(open(os.path.join(RAIZ, "informes", "t_02b42898", "evidencia", "bulba2.json"), encoding="utf-8"))
col = json.load(open(os.path.join(RAIZ, "build", "bulba_collection.json"), encoding="utf-8"))
sb = json.load(open(os.path.join(RAIZ, "informes", "t_02b42898", "evidencia", "sb_parsed.json"), encoding="utf-8"))

d = por_nameindex()
gem = [r for r in V if rows3[r][38] == 18]
pares = []
for ni, rs in d.items():
    if len(rs) == 2:
        g = [r for r in rs if rows3[r][38] == 18]
        p = [r for r in rs if rows3[r][38] != 18]
        if len(g) == 1 and len(p) == 1:
            pares.append((p[0], g[0]))
con = set(p for p, g in pares)
gemp = set(g for p, g in pares)

print("=== +32: rango de orden de bolsa en primarias con gemela ===")
o = [f3(rows3[p], 32) for p in con]
print("primarias con gemela +32: min %d max %d" % (min(o), max(o)))
o2 = [f3(rows3[r], 32) for r in V if rows3[r][38] != 18 and f3(rows3[r], 32) != 9999]
print("todas las primarias +32 != 9999: n=%d min %d max %d" % (len(o2), min(o2), max(o2)))
print("primarias con +32 entre 9000 y 9998:", sum(1 for r in V if rows3[r][38] != 18 and 9000 <= f3(rows3[r], 32) < 9999))
print("gemelas +32: %s" % Counter(f3(rows3[g], 32) for g in gem))
print("gemela +32=9600 por bolsillo de la primaria:", sorted(Counter((rows3[p][38], f3(rows3[g], 32) == 9600) for p, g in pares).items())[:20])

print("\n=== gemela +32=9999 vs bolsillo +42/+45/+54 ===")
for k, off in (("+42", 42), ("+45", 45), ("+54", 54), ("+38", 38), ("+46", 46)):
    print(k, sorted(Counter((rows3[p][off], f3(rows3[g], 32) == 9600) for p, g in pares).items()))

print("\n=== gemela +16 vs bolsillo +46/+42/+45 ===")
for k, off in (("+46", 46), ("+42", 42), ("+45", 45), ("+47", 47)):
    t = defaultdict(Counter)
    for p, g in pares:
        t[rows3[p][off]][f3(rows3[g], 16)] += 1
    for v in sorted(t):
        print("  P%s=%-3d -> G+16 %s" % (k, v, t[v].most_common(4)))
print("gemela +16=8400 por bolsillo +46:", Counter(rows3[p][46] for p, g in pares if f3(rows3[g], 16) == 8400))
print("gemela +16=8400: bolsillo +20:", Counter(f3(rows3[p], 20) for p, g in pares if f3(rows3[g], 16) == 8400).most_common(5))

print("\n=== gemela +12: rango y relacion con bolsillo +12 ===")
t12 = [f3(rows3[g], 12) for g in gem]
print("gemela +12: min %d max %d distintos %d" % (min(t12), max(t12), len(set(t12))))
print("top:", Counter(t12).most_common(12))
p12 = [f3(rows3[p], 12) for p in con]
print("primarias +12: min %d max %d distintos %d" % (min(p12), max(p12), len(set(p12))))
print("iguales:", sum(1 for p, g in pares if f3(rows3[p], 12) == f3(rows3[g], 12)))
dif = Counter(f3(rows3[g], 12) - f3(rows3[p], 12) for p, g in pares)
print("diferencias top:", dif.most_common(5))
# +12 de gemela vs posicion dentro del grupo de +20 del bolsillo
print("gemela +12 por bolsillo +46:", {v: (min(f3(rows3[g], 12) for p, g in pares if rows3[p][46] == v), max(f3(rows3[g], 12) for p, g in pares if rows3[p][46] == v)) for v in sorted(set(rows3[p][46] for p, g in pares))})

print("\n=== gemelas sin par (nameIndex con 1 o >2 vivas) ===")
solo = [g for g in gem if g not in gemp]
print("gemelas fuera de pares: %d" % len(solo))
print("+46:", Counter(rows3[g][46] for g in solo))
print("nameIndex de esas:", Counter(len(d[f3(rows3[g], 34)]) for g in solo))
# gemelas con +46=21: pareja entre gemelas?
g21 = [g for g in gem if rows3[g][46] == 21]
print("gemelas +46=21: %d" % len(g21))
print("nameIndex con 2 gemelas +46=21:", sum(1 for ni, rs in d.items() if len(rs) == 2 and all(rows3[r][38] == 18 for r in rs)))
print("ej:", "; ".join("%d:%s" % (g, nombre(g).split(" / ")[0][:20]) for g in g21[:6]))
# filas con +38=18 y nameIndex con >2 vivas
print("nameIndex con >2 vivas y alguna gemela:", sum(1 for ni, rs in d.items() if len(rs) > 2 and any(rows3[r][38] == 18 for r in rs)))

# ===== externos =====
row2item = {}
for it in b:
    for r in it.get("rows", []):
        row2item[r] = it
secby = {it["name"].strip().lower(): it["sec"] for it in col}
row2sb = {}
for x in sb:
    for r in x.get("rows", []):
        row2sb[r] = x

print("\n=== cobertura externa de las gemelas ===")
print("gemelas en bulba rows: %d/%d" % (sum(1 for g in gem if g in row2item), len(gem)))
print("gemelas en sb rows: %d/%d" % (sum(1 for g in gem if g in row2sb), len(gem)))
print("primarias en pares en bulba rows: %d/%d" % (sum(1 for p in con if p in row2item), len(con)))

def cat_of(r):
    it = row2item.get(r)
    if not it:
        return "?"
    c = (it.get("cat") or "").replace("*", "").strip()
    return c
print("\n=== +45 vs cat (bulba, primarias no gemelas) ===")
prim = [r for r in V if rows3[r][38] != 18]
for v in sorted(set(rows3[r][45] for r in prim)):
    rs = [r for r in prim if rows3[r][45] == v]
    print("+45=%d n=%4d %s" % (v, len(rs), Counter(cat_of(r) for r in rs).most_common(6)))
print("\n=== +54 vs cat ===")
for v in sorted(set(rows3[r][54] for r in prim)):
    rs = [r for r in prim if rows3[r][54] == v]
    print("+54=%2d n=%4d %s" % (v, len(rs), Counter(cat_of(r) for r in rs).most_common(6)))
print("\n=== +48 vs cat ===")
for v in (1, 2):
    rs = [r for r in prim if rows3[r][48] == v]
    print("+48=%d n=%4d %s" % (v, len(rs), Counter(cat_of(r) for r in rs).most_common(6)))
print("\n=== (24,28) vs cat ===")
for k in sorted(set((f3(rows3[r], 24), f3(rows3[r], 28)) for r in prim), key=lambda k: -sum(1 for r in prim if (f3(rows3[r], 24), f3(rows3[r], 28)) == k)):
    rs = [r for r in prim if (f3(rows3[r], 24), f3(rows3[r], 28)) == k]
    print("(%3d,%3d) n=%4d %s" % (k[0], k[1], len(rs), Counter(cat_of(r) for r in rs).most_common(5)))

print("\n=== +52 bits vs cat ===")
for bit in range(16):
    rs = [r for r in V if (f3(rows3[r], 52) >> bit) & 1]
    if not rs:
        continue
    print("bit %2d n=%4d %s" % (bit, len(rs), Counter(cat_of(r) for r in rs).most_common(5)))
print("base cat:", Counter(cat_of(r) for r in V).most_common(8))

print("\n=== paint (n de partes pintables) de Bulbapedia vs +52 ===")
def paintval(r):
    it = row2item.get(r)
    if not it:
        return None
    p = (it.get("paint") or "").strip()
    if p in ("✘", ""):
        return "no"
    return "si"
for bit in range(16):
    rs = [r for r in V if (f3(rows3[r], 52) >> bit) & 1]
    if not rs:
        continue
    c = Counter(paintval(r) for r in rs)
    print("bit %2d n=%4d paint=%s" % (bit, len(rs), dict(c)))
print("base paint:", dict(Counter(paintval(r) for r in V)))
