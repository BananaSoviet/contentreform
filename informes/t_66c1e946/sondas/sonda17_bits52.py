# -*- coding: utf-8 -*-
"""Sonda 17: bits de +52 y campos con nombre frente a propiedades externas."""
import sys, os, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
b = json.load(open(os.path.join(RAIZ, "informes", "t_02b42898", "evidencia", "bulba2.json"), encoding="utf-8"))
col = json.load(open(os.path.join(RAIZ, "build", "bulba_collection.json"), encoding="utf-8"))
sb = json.load(open(os.path.join(RAIZ, "informes", "t_02b42898", "evidencia", "sb_parsed.json"), encoding="utf-8"))

# propiedades por fila
prop = {}
for it in b:
    for r in it.get("rows", []):
        if not viva(r):
            continue
        prop.setdefault(r, {})
        prop[r]["recipe"] = it.get("recipe") not in ("✘", "", None)
        p = it.get("paint")
        prop[r]["paint"] = p not in ("✘", "", None)
        prop[r]["cat"] = it.get("cat")
for it in col:
    pass
for x in sb:
    for r in x.get("rows", []):
        if viva(r):
            prop.setdefault(r, {})
            prop[r]["paint_parts"] = x.get("paint")
            prop[r]["print_cost"] = x.get("print_cost")
            prop[r]["tag"] = x.get("tag")
            prop[r]["tv"] = x.get("tv")
            prop[r]["tvf"] = x.get("tvf")

# gemela: existe otra fila viva con mismo nameIndex
viv = defaultdict(list)
for r in range(N):
    if viva(r) and f3(rows3[r], 34):
        viv[f3(rows3[r], 34)].append(r)
for r in range(N):
    if viva(r):
        prop.setdefault(r, {})
        prop[r]["twin"] = len(viv.get(f3(rows3[r], 34), [])) > 1 and rows3[r][38] == 18
        prop[r]["has_18"] = any(rows3[x][38] == 18 for x in viv.get(f3(rows3[r], 34), []))
        prop[r]["desc"] = bool(desc(r))

print("=== +52: cada bit ===")
bits = sorted(set(f3(rows3[r], 52) for r in range(N) if viva(r)))
allbits = sorted(set(b for v in bits for b in range(16) if v & (1 << b)))
for bit in allbits:
    rs = [r for r in range(N) if viva(r) and (f3(rows3[r], 52) >> bit) & 1]
    if not rs:
        continue
    n = len(rs)
    def pct(key, val=True):
        k = [r for r in rs if prop.get(r, {}).get(key) is val]
        return 100.0 * len(k) / n
    pock = Counter(rows3[r][38] for r in rs).most_common(3)
    print("bit %2d (0x%04X) n=%4d  pocket=%s  paint=%.0f%% recipe=%.0f%% twin18=%.0f%% desc=%.0f%%"
          % (bit, 1 << bit, n, pock, pct("paint"), pct("recipe"), pct("twin"), pct("desc")))
    if n <= 60:
        print("      ", "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:20]) for r in rs[:8]))

# base rates
tot = [r for r in range(N) if viva(r)]
print()
print("base: paint=%.0f%% recipe=%.0f%% twin18=%.0f%% desc=%.0f%%" % (
    100.0 * sum(1 for r in tot if prop.get(r, {}).get("paint")) / len(tot),
    100.0 * sum(1 for r in tot if prop.get(r, {}).get("recipe")) / len(tot),
    100.0 * sum(1 for r in tot if prop.get(r, {}).get("twin")) / len(tot),
    100.0 * sum(1 for r in tot if prop.get(r, {}).get("desc")) / len(tot)))
