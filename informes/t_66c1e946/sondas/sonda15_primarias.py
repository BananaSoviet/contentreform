# -*- coding: utf-8 -*-
"""Sonda 15: recipe/paint de Bulbapedia contra la fila PRIMARIA (+38 != 18)."""
import sys, os, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
b = json.load(open(os.path.join(RAIZ, "informes", "t_02b42898", "evidencia", "bulba2.json"), encoding="utf-8"))

prim = []
for it in b:
    rs = [r for r in it.get("rows", []) if viva(r) and rows3[r][38] != 18]
    if not rs:
        continue
    for r in rs[:1]:
        prim.append((it, r))
print("items con fila primaria:", len(prim))
print("recipe col valores:", Counter(it.get("recipe") for it, r in prim))
print("paint col valores:", Counter(it.get("paint") for it, r in prim))

def v(r, off):
    return rows3[r][off] if off in (42, 43, 54, 48, 51, 46, 47, 52, 53) else f3(rows3[r], off)

print()
print("=== +20==0 vs receta ===")
ct = Counter()
for it, r in prim:
    rec = "con_receta" if it.get("recipe") not in ("✘", "", None) else "sin_receta"
    ct[(rec, f3(rows3[r], 20) == 0)] += 1
print(ct)
for it, r in prim:
    rec = "con_receta" if it.get("recipe") not in ("✘", "", None) else "sin_receta"
    if (rec == "con_receta") == (f3(rows3[r], 20) == 0):
        print("  DISCREPANCIA", r, rec, "+20=%d" % f3(rows3[r], 20), it["name"][:30], "+30=%d" % f3(rows3[r], 30), "+38=%d" % rows3[r][38])

print()
print("=== +24/+28/+30/+40/+44/+46/+52/+54 por receta ===")
for off in (24, 28, 30, 36, 40, 44, 42, 43, 46, 47, 48, 51, 52, 54):
    d = defaultdict(Counter)
    for it, r in prim:
        rec = "REC" if it.get("recipe") not in ("✘", "", None) else "no "
        d[rec][v(r, off)] += 1
    print("+%-2d REC=%s | no=%s" % (off, dict(d["REC"].most_common(7)), dict(d["no "].most_common(7))))

print()
print("=== paint vs +52/+54/+42/+43/+46 (primarias) ===")
for off in (52, 54, 42, 43, 46, 47, 48, 51, 44, 40, 28, 30):
    d = defaultdict(Counter)
    for it, r in prim:
        p = "PINT" if it.get("paint") not in ("✘", "", None) else "no  "
        d[p][v(r, off)] += 1
    print("+%-2d PINT=%s | no=%s" % (off, dict(d["PINT"].most_common(6)), dict(d["no  "].most_common(6))))
