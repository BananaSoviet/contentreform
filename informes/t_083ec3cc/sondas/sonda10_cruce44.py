# -*- coding: utf-8 -*-
"""t_083ec3cc — cruce de #48 (shape, clase95) con #44 (+20 placeClass, +24 categoryId, +28 surfaceId, +43)."""
import os
import sys
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas"))
from comun_aa import t48, t46, u16, v3, p3, nombre  # noqa: E402

pares = []
for r in range(4096):
    if any(v3[r]):
        m = u16(v3[r], 0)
        p = u16(v3[r], 4)
        pares.append((m, p, u16(p3[p], 6)))
print("pares #45 poblados: %d" % len(pares))

shape_cat = defaultdict(set)
shape_surf = defaultdict(set)
shape_place = defaultdict(set)
for m, p, it in pares:
    s = t48[m][91]
    shape_cat[s].add(p3[p][24])
    shape_surf[s].add(p3[p][28])
    shape_place[s].add(p3[p][20])
print("shapes usados: %d" % len(shape_cat))
print("shapes con una sola categoryId: %d ; con un solo surfaceId: %d ; con un solo placeClass: %d"
      % (sum(1 for s in shape_cat if len(shape_cat[s]) == 1),
         sum(1 for s in shape_surf if len(shape_surf[s]) == 1),
         sum(1 for s in shape_place if len(shape_place[s]) == 1)))
print("shape=1: categoryId distintos=%d, placeClass distintos=%d, surfaceId distintos=%d"
      % (len(shape_cat[1]), len(shape_place[1]), len(shape_surf[1])))
print("categoryId globales=%d ; surfaceId globales=%d ; placeClass globales=%d"
      % (len(set(p3[p][24] for m, p, it in pares)),
         len(set(p3[p][28] for m, p, it in pares)),
         len(set(p3[p][20] for m, p, it in pares))))

print("cruce clase95 (model) x placeClass (+20 de la pieza), top:")
ct = Counter((t48[m][95], p3[p][20]) for m, p, it in pares)
for k, c in ct.most_common(16):
    print("  m95=%d place=%d : %d" % (k[0], k[1], c))
print("cruce clase95 x categoryId (top 12):")
for k, c in Counter((t48[m][95], p3[p][24]) for m, p, it in pares).most_common(12):
    print("  m95=%d cat=%d : %d" % (k[0], k[1], c))

print("dims por shape: shapetuple -> dims (usados)")
for s in sorted(shape_cat, key=lambda s: -sum(1 for m, p, it in pares if t48[m][91] == s))[:25]:
    n = sum(1 for m, p, it in pares if t48[m][91] == s)
    print("  shape=%-4d n=%-4d dims=%s" % (s, n, tuple(t46[s][:3])))
