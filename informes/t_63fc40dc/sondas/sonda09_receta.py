# -*- coding: utf-8 -*-
"""Sonda 09: receta medida de la gemela y recuento final de bytes (verificacion de cifras del informe)."""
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
P = [p for p, g in pares]; G = [g for p, g in pares]

print("gemelas vivas %d ; pares %d ; nameIndex con 2 vivas %d" % (len(gem), len(pares), sum(1 for v in d.values() if len(v) == 2)))
# invariantes en las 1007
inv = {"+0": lambda r: rows3[r][0], "+8 hi": lambda r: rows3[r][9], "+8": lambda r: f3(rows3[r], 8),
       "+18": lambda r: f3(rows3[r], 18), "+20": lambda r: f3(rows3[r], 20), "+22": lambda r: f3(rows3[r], 22),
       "+24": lambda r: f3(rows3[r], 24), "+28": lambda r: f3(rows3[r], 28), "+30": lambda r: f3(rows3[r], 30),
       "+36": lambda r: f3(rows3[r], 36), "+39": lambda r: rows3[r][39], "+40": lambda r: rows3[r][40],
       "+41": lambda r: rows3[r][41], "+43": lambda r: rows3[r][43], "+44": lambda r: rows3[r][44],
       "+45": lambda r: rows3[r][45], "+47": lambda r: rows3[r][47], "+48": lambda r: rows3[r][48],
       "+51": lambda r: rows3[r][51], "+52": lambda r: f3(rows3[r], 52), "+54": lambda r: rows3[r][54]}
print("invariantes (1007 gemelas):")
for k, fn in inv.items():
    print("  %-6s = 0 : %4d/1007" % (k, sum(1 for r in gem if fn(r) == 0)))
print("  +46: %s" % Counter(rows3[r][46] for r in gem).most_common())
print("  +32: %s" % Counter(f3(rows3[r], 32) for r in gem).most_common())
print("  +42: %s" % Counter(rows3[r][42] for r in gem).most_common())
print("  +16: %s" % Counter(f3(rows3[r], 16) for r in gem).most_common(8))

print("\nregla +16 gemela desde bolsillo (+42, +46): rendimiento de la regla 'bloque por +46'")
def pred16(p):
    if rows3[p][42] == 10 or rows3[p][45] == 6:
        return None  # suelto: no derivable
    return {1: 8000, 2: 8400, 6: 8800, 7: 8800}.get(rows3[p][46], 9999)
ok = bad = nd = 0
for p, g in pares:
    pr = pred16(p)
    if pr is None:
        nd += 1
    elif f3(rows3[g], 16) == pr:
        ok += 1
    else:
        bad += 1
print("  regla: aciertos %d, fallos %d, no derivables %d" % (ok, bad, nd))
print("  fallos:", [(p, g, rows3[p][42], rows3[p][46], rows3[p][45], f3(rows3[g], 16)) for p, g in pares if pred16(p) is not None and f3(rows3[g], 16) != pred16(p)][:10])
print("  sueltos por (bolsillo+42,+45,+46):", Counter((rows3[p][42], rows3[p][45], rows3[p][46]) for p, g in pares if pred16(p) is None).most_common(6))
print("  sueltos: gemela +32 =", Counter(f3(rows3[g], 32) for p, g in pares if pred16(p) is None))

print("\nregla +32 gemela: 9999 si bolsillo +42=10 o +45=6, si no 9600")
ok = bad = 0
fb = []
for p, g in pares:
    pr = 9999 if (rows3[p][42] == 10 or rows3[p][45] == 6) else 9600
    if f3(rows3[g], 32) == pr:
        ok += 1
    else:
        bad += 1; fb.append((p, g, rows3[p][42], rows3[p][45], f3(rows3[g], 32)))
print("  aciertos %d, fallos %d" % (ok, bad)); print("  fallos:", fb[:10])

print("\n+42 gemela == bolsillo: %d/914 ; excepciones %s" % (
    sum(1 for p, g in pares if rows3[p][42] == rows3[g][42]),
    [(p, g, rows3[p][42], rows3[g][42]) for p, g in pares if rows3[p][42] != rows3[g][42]]))
print("+46 gemela=15: %d/914 ; +46 gemela=21 en sueltas: %d" % (
    sum(1 for p, g in pares if rows3[g][46] == 15), sum(1 for r in gem if rows3[r][46] == 21)))
print("+26 gemela == bolsillo +26: %d/914 ; ==11238+bolsillo: %d/914" % (
    sum(1 for p, g in pares if f3(rows3[p], 26) == f3(rows3[g], 26)),
    sum(1 for p, g in pares if f3(rows3[g], 26) == 11238 + p)))
print("bolsillo +45 en pares: %s" % Counter(rows3[p][45] for p in P))
print("bolsillo +45=0 con gemela: %d" % sum(1 for r in V if rows3[r][45] == 0 and rows3[r][38] != 18 and f3(rows3[r], 34) in d and any(rows3[x][38] == 18 for x in d[f3(rows3[r], 34)])))

# +12 gemela -> #45
b45 = g3(45)
r45 = [b45[64 + 16 * i:64 + 16 * (i + 1)] for i in range(4096)]
pop45 = [any(x) for x in r45]
vals = [f3(rows3[g], 12) for g in gem]
nz = [v for v in vals if v]
hit = sum(1 for v in nz if v < 4096 and pop45[v])
base = sum(pop45) / 4096.0
print("\n+12 gemela -> #45: n=%d, no nulos %d, distintos %d, min %d max %d, en fila poblada %d/%d = %.3f (base %.3f)"
      % (len(vals), len(nz), len(set(nz)), min(nz), max(nz), hit, len(nz), hit / len(nz), base))
for sh in (-3, -2, -1, 0, 1, 2, 3):
    h = sum(1 for v in nz if 0 <= v + sh < 4096 and pop45[v + sh])
    print("   shift %+d: %.3f" % (sh, h / len(nz)))

# hueco: filas vivas sin gemela por +46
print("\nprimarias por +46 y con gemela:", sorted(Counter((rows3[r][46], any(rows3[x][38] == 18 for x in d[f3(rows3[r], 34)])) for r in V if rows3[r][38] != 18).items()))

# +40 detalle
print("\n+40 por nameIndex: filas y valores")
g40 = defaultdict(list)
for r in V:
    if rows3[r][40]:
        g40[f3(rows3[r], 34)].append((f3(rows3[r], 40), r))
print("nameIndex:", len(g40), "; filas:", sum(len(v) for v in g40.values()))
for k, v in sorted(g40.items()):
    print("  ni=%-5d n=%d +40=%s" % (k, len(v), sorted(x for x, r in v)))
