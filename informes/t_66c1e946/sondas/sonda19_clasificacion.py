# -*- coding: utf-8 -*-
"""Sonda 19: columna 'Classification' de Bulbapedia (tag de la ficha) contra todos los campos."""
import sys, os, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa
import comun

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
col = json.load(open(os.path.join(RAIZ, "build", "bulba_collection.json"), encoding="utf-8"))

_ok, slots, count = comun.nombres3("en")
nom_en = {}
for ni in range(0, count + 1):
    k = 6 * (ni + 3 - 4)
    if 0 <= k < len(slots) and slots[k]:
        nom_en[ni] = slots[k].decode("utf-8", "replace").strip()

por_nombre = defaultdict(list)
for r in range(N):
    if not viva(r):
        continue
    por_nombre[nom_en.get(f3(rows3[r], 34), "").lower()].append(r)

pares = []
for it in col:
    for r in por_nombre.get(it["name"].strip().lower(), []):
        pares.append((it, r))
print("pares:", len(pares), "items de coleccion con fila:",
      sum(1 for it in col if por_nombre.get(it["name"].strip().lower())))
print("clases:", Counter(((",".join(sorted(set(it.get("cls") or []))) or "N/A")) for it, r in pares))

def v(r, off):
    return rows3[r][off] if off in (42, 43, 54, 48, 51, 46, 47, 52, 53) else f3(rows3[r], off)

for off in (30, 20, 16, 36, 42, 43, 46, 47, 48, 51, 52, 54, 24, 28, 38):
    d = defaultdict(Counter)
    for it, r in pares:
        if rows3[r][38] == 18:
            continue
        d[(",".join(sorted(set(it.get("cls") or []))) or "N/A")][v(r, off)] += 1
    print()
    print("### +%d (primarias)" % off)
    for k in sorted(d, key=lambda k: -sum(d[k].values())):
        print("  %-12s n=%4d %s" % (k, sum(d[k].values()), d[k].most_common(6)))
