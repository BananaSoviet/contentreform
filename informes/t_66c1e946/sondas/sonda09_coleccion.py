# -*- coding: utf-8 -*-
"""Sonda 09: cruce con la lista de la Collection Menu de Bulbapedia.

Uso:
  python sonda09_coleccion.py [seccion] [max]
Imprime los primeros items de una seccion con su fila de #1097 y campos.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa
import comun

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# nombres EN del dump
_ok, slots, count = comun.nombres3("en")
nom_en = {}
for ni in range(0, count + 1):
    k = 6 * (ni + 3 - 4)
    if 0 <= k < len(slots) and slots[k]:
        nom_en[ni] = slots[k].decode("utf-8", "replace").strip()

# indice nombre EN -> filas
por_nombre = {}
for r in range(N):
    if not viva(r):
        continue
    ni = f3(rows3[r], 34)
    n = nom_en.get(ni, "")
    por_nombre.setdefault(n, []).append(r)

col = json.load(open(os.path.join(RAIZ, "build", "bulba_collection.json"), encoding="utf-8"))

def campos(r):
    s = rows3[r]
    return ("16=%d 20=%d 24=%d 28=%d 30=%d 32=%d 36=%d 40=%d 42,%d 43=%d 44=%d 46=%d %d 48=%d 51=%d 52=%d 54=%d"
            % (f3(s, 16), f3(s, 20), f3(s, 24), f3(s, 28), f3(s, 30), f3(s, 32), f3(s, 36),
               f3(s, 40), s[42], s[43], f3(s, 44), f3(s, 46), s[47], s[48], s[51], f3(s, 52), s[54]))

sec = sys.argv[1] if len(sys.argv) > 1 else "Furniture"
maxn = int(sys.argv[2]) if len(sys.argv) > 2 else 30
n = 0
for it in col:
    if it["sec"] != sec:
        continue
    rs = por_nombre.get(it["name"], [])
    print("[%3d] %-32s -> filas=%s %s" % (it["idx"], it["name"][:32], rs[:4], it["cls"]))
    for r in rs[:2]:
        print("       ", campos(r))
    n += 1
    if n >= maxn:
        break
