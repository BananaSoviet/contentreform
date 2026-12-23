# -*- coding: utf-8 -*-
"""Sonda 04: la fila gemela de colocacion (+38 = 18) frente a su fila de bolsillo."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

V = vivas()
d = por_nameindex()
gem = [r for r in V if rows3[r][38] == 18]
print("gemelas vivas: %d; nameIndex con 2 vivas: %d" % (len(gem), sum(1 for k, v in d.items() if len(v) == 2)))

# pares (bolsillo, gemela)
pares = []
for ni, rs in d.items():
    if len(rs) == 2:
        g = [r for r in rs if rows3[r][38] == 18]
        p = [r for r in rs if rows3[r][38] != 18]
        if len(g) == 1 and len(p) == 1:
            pares.append((p[0], g[0]))
print("pares bolsillo<->gemela: %d" % len(pares))
print("bolsillo!=18 en los pares: %s" % Counter(rows3[p][38] for p, g in pares))

# diferencias campo a campo (u8 y u16)
print("\n=== campo a campo: identicos / constante en gemela / variable ===")
for off in range(56):
    ig = sum(1 for p, g in pares if rows3[p][off] == rows3[g][off])
    cv = len(set(rows3[g][off] for p, g in pares))
    totg = Counter(rows3[g][off] for p, g in pares).most_common(3)
    if ig or cv < 5 or cv > 40:
        print("+%-2d identicos %4d/%d  valores_gemela=%3d top=%s" % (off, ig, len(pares), cv, totg))
print("\n=== u16 (mismo tratamiento en offsets pares) ===")
for off in (0, 8, 12, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 52):
    a = sum(1 for p, g in pares if f3(rows3[p], off) == f3(rows3[g], off))
    cv = len(set(f3(rows3[g], off) for p, g in pares))
    print("+%-2d identicos %4d/%d  valores_gemela=%3d top=%s" % (off, a, len(pares), cv,
          Counter(f3(rows3[g], off) for p, g in pares).most_common(4)))

# orden de filas
print("\n=== orden: fila gemela > fila bolsillo? ===")
print(sum(1 for p, g in pares if g > p), "/", len(pares))
print("rango de filas de gemelas:", min(gem), max(gem))
print("gemelas por tramos de 500:", Counter(g // 500 for g in gem))

# +18 nameGroupHead: los pares comparten grupo?
print("\n=== +18 nameGroupHead ===")
ng = Counter((f3(rows3[p], 18), f3(rows3[g], 18)) for p, g in pares)
print("pares (+18 bolsillo, +18 gemela) top:", ng.most_common(6))
print("gemelas con +18 != 0:", sum(1 for g in gem if f3(rows3[g], 18)))

# +26 familyHead: misma familia?
print("\n=== +26 familyHead ===")
print("mismo +26:", sum(1 for p, g in pares if f3(rows3[p], 26) == f3(rows3[g], 26)))
print("gemela +26 == 11238+p:", sum(1 for p, g in pares if f3(rows3[g], 26) == 11238 + p))
print("gemela +26 == 0:", sum(1 for p, g in pares if f3(rows3[g], 26) == 0))
print("gemela +26 == bolsillo +26:", sum(1 for p, g in pares if f3(rows3[g], 26) == f3(rows3[p], 26)))
cabeza = {}
for p, g in pares:
    h = f3(rows3[g], 26)
    cabeza[h] = cabeza.get(h, 0) + 1
print("destinos +26 de gemelas: %d, top %s" % (len(cabeza), Counter(cabeza).most_common(5)))
# de quien es cabeza: fila = h-11238
c0 = [h - 11238 for h, n in Counter(cabeza).most_common(8)]
for rr in c0:
    if 0 <= rr < N:
        print("   destino fila %d (+38=%d, +34=%d, %s) es gemela? %s" % (rr, rows3[rr][38], f3(rows3[rr], 34),
              nombre(rr).split(" / ")[0][:20], rows3[rr][38] == 18))

# que campos distinguen: mapa (bolsillo +42/+46/+30/+38) -> gemela +42/+46/+16/+32
print("\n=== mapa bolsillo -> gemela ===")
m = defaultdict(list)
for p, g in pares:
    m[(rows3[p][38], rows3[p][42], rows3[p][46], rows3[p][45], rows3[p][54])].append((p, g))
for k in sorted(m, key=lambda k: -len(m[k]))[:25]:
    pl = m[k]
    g42 = Counter(rows3[g][42] for p, g in pl)
    g46 = Counter(rows3[g][46] for p, g in pl)
    g16 = Counter(f3(rows3[g], 16) for p, g in pl).most_common(3)
    g32 = Counter(f3(rows3[g], 32) for p, g in pl)
    print("P(%s) n=%4d -> G +42=%s +46=%s +16=%s +32=%s" % (k, len(pl), dict(g42), dict(g46), g16, dict(g32)))

# cuantas primarias (+38 != 18) tienen gemela, por +46/+42/+45
print("\n=== primarias con gemela ===")
con = set(p for p, g in pares)
prim = [r for r in V if rows3[r][38] != 18]
print("primarias %d, con gemela %d" % (len(prim), len(con)))
for off, nom in ((46, "+46"), (42, "+42"), (45, "+45"), (54, "+54"), (47, "+47"), (30, "+30")):
    c = Counter((rows3[r][off], r in con) for r in prim)
    print(nom, sorted([(v, c[(v, True)], c[(v, False)]) for v in sorted(set(rows3[r][off] for r in prim))])[:14])
