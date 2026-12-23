# -*- coding: utf-8 -*-
"""Sonda 10: la lista de la Collection Menu (Bulbapedia) contra los campos de #1097."""
import sys, os, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa
import comun

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_ok, slots, count = comun.nombres3("en")

def en_name(r):
    ni = f3(rows3[r], 34)
    if not ni:
        return ""
    k = 6 * (ni + 3 - 4)
    b = slots[k] if 0 <= k < len(slots) else b""
    return b.decode("utf-8", "replace").strip()

byname = defaultdict(list)
for r in range(N):
    if viva(r):
        n = en_name(r).lower()
        if n:
            byname[n].append(r)

col = json.load(open(os.path.join(RAIZ, "build", "bulba_collection.json"), encoding="utf-8"))

# asignar a cada item de la coleccion su(s) fila(s): preferir fila con +30==1/+38 en el bolsillo de la seccion
pares = []
for it in col:
    rs = byname.get(it["name"].lower(), [])
    for r in rs:
        pares.append((it, r))
print("pares coleccion-fila:", len(pares), "items con fila:", len(set(id(it) for it, r in pares)))

print()
print("=== seccion de la coleccion x +38 bolsillo ===")
d = defaultdict(Counter)
for it, r in pares:
    d[it["sec"]][rows3[r][38]] += 1
for k in d:
    print("%-34s %s" % (k[:34], d[k].most_common(6)))

print()
print("=== seccion x (+30) ===")
d = defaultdict(Counter)
for it, r in pares:
    d[it["sec"]][f3(rows3[r], 30)] += 1
for k in d:
    print("%-34s %s" % (k[:34], d[k].most_common(8)))

print()
print("=== seccion x (+42,+43) ===")
d = defaultdict(Counter)
for it, r in pares:
    d[it["sec"]][(rows3[r][42], rows3[r][43])] += 1
for k in d:
    print("%-34s %s" % (k[:34], d[k].most_common(5)))

print()
print("=== clasificacion (icono) x campos ===")
d = defaultdict(Counter)
for it, r in pares:
    ic = it["cls"][0] if it["cls"] else "none"
    d[ic][f3(rows3[r], 30)] += 1
for k in d:
    print("%-16s n=%4d %s" % (k, sum(d[k].values()), d[k].most_common(6)))

print()
print("=== dentro de cada seccion: indice de coleccion vs campos (pares concordantes) ===")
secs = defaultdict(list)
for it, r in pares:
    if it["sec"].startswith("Items not"):
        continue
    secs[it["sec"]].append((it["idx"], r))
for sec, lst in secs.items():
    # una fila por indice (la primera)
    seen = {}
    for idx, r in lst:
        seen.setdefault(idx, r)
    items = sorted(seen.items())
    if len(items) < 20:
        continue
    res = []
    for field, fn in (("+16", lambda r: f3(rows3[r], 16)), ("+20", lambda r: f3(rows3[r], 20)),
                      ("+32", lambda r: f3(rows3[r], 32)), ("+36", lambda r: f3(rows3[r], 36)),
                      ("+12", lambda r: f3(rows3[r], 12))):
        c = t = 0
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = fn(items[i][1]), fn(items[j][1])
                if a == b:
                    continue
                t += 1
                if (a < b) == (items[i][0] < items[j][0]):
                    c += 1
        res.append("%s=%.1f%%(%d)" % (field, 100.0 * c / t if t else 0, t))
    print("%-14s n=%3d  %s" % (sec, len(items), "  ".join(res)))
