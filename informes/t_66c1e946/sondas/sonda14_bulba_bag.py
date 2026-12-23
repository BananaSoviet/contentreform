# -*- coding: utf-8 -*-
"""Sonda 14: lista de bolsa de Bulbapedia (recipe/paint/cat) contra los campos de #1097."""
import sys, os, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
b = json.load(open(os.path.join(RAIZ, "informes", "t_02b42898", "evidencia", "bulba2.json"), encoding="utf-8"))
print("items bulba2:", len(b), "con rows:", sum(1 for x in b if x.get("rows")))

pares = []
for it in b:
    for r in it.get("rows", []):
        if viva(r):
            pares.append((it, r))
print("pares:", len(pares))

def v(r, off):
    return rows3[r][off] if off in (42, 43, 54, 48, 51, 46, 47, 52, 53) else f3(rows3[r], off)

print()
print("=== recipe (Bulbapedia) vs campos ===")
for off in (20, 24, 28, 30, 36, 16, 40, 44, 42, 43, 46, 47, 48, 51, 52, 54):
    d = defaultdict(Counter)
    for it, r in pares:
        rec = "SI" if it.get("recipe") not in ("✘", "", None) else "NO"
        val = v(r, off)
        if off in (16, 36, 20, 40, 44, 52, 46):
            # resumir: cero / no cero
            val = "0" if val == 0 else ("9999" if val == 9999 else "nz")
        d[rec][val] += 1
    if d["SI"].total() and d["NO"].total():
        print("+%-2d  recipe=SI %s | NO %s" % (off, dict(d["SI"].most_common(6)), dict(d["NO"].most_common(6))))

print()
print("=== paint (Bulbapedia) vs +52 bit y +54 ===")
d = defaultdict(Counter)
for it, r in pares:
    p = "SI" if it.get("paint") not in ("✘", "", None) else "NO"
    d[p][hex(f3(rows3[r], 52))] += 1
print("+52:", {k: dict(d[k].most_common(8)) for k in d})
d = defaultdict(Counter)
for it, r in pares:
    p = "SI" if it.get("paint") not in ("✘", "", None) else "NO"
    d[p][rows3[r][54]] += 1
print("+54:", {k: dict(d[k].most_common(8)) for k in d})
d = defaultdict(Counter)
for it, r in pares:
    p = "SI" if it.get("paint") not in ("✘", "", None) else "NO"
    d[p][(rows3[r][42], rows3[r][43])] += 1
print("+42/43:", {k: dict(d[k].most_common(8)) for k in d})

print()
print("=== +20 == 0 vs +30 (vivos) ===")
d = defaultdict(Counter)
for r in range(N):
    if viva(r):
        d[f3(rows3[r], 30)]["0" if f3(rows3[r], 20) == 0 else "nz"] += 1
for k in sorted(d, key=lambda k: -sum(d[k].values())):
    print("+30=%-4d %s" % (k, dict(d[k])))
