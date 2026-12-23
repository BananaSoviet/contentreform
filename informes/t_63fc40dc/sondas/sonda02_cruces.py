# -*- coding: utf-8 -*-
"""Sonda 02: cruces de +24/+28, +40, +45, +48, +54 y +52 con nombres, bolsillo, +46/+42 y Collection."""
import sys, os, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

V = vivas()
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
col = json.load(open(os.path.join(RAIZ, "build", "bulba_collection.json"), encoding="utf-8"))
b = json.load(open(os.path.join(RAIZ, "informes", "t_02b42898", "evidencia", "bulba2.json"), encoding="utf-8"))
sb = json.load(open(os.path.join(RAIZ, "informes", "t_02b42898", "evidencia", "sb_parsed.json"), encoding="utf-8"))

# name ES -> fila
es2row = {}
for r in V:
    n = nombre(r).split(" / ")[0].strip().lower()
    if n:
        es2row.setdefault(n, []).append(r)

sec_of = {}
for it in col:
    for r in es2row.get(it["name"].strip().lower(), []):
        sec_of[r] = it["sec"]

ext = defaultdict(dict)
for it in b:
    for r in it.get("rows", []):
        if viva(r):
            ext[r]["recipe"] = it.get("recipe") not in ("✘", "", None)
            ext[r]["paint"] = it.get("paint") not in ("✘", "", None)
            ext[r]["cat"] = it.get("cat")
            ext[r]["order"] = it.get("order")
for x in sb:
    for r in x.get("rows", []):
        if viva(r):
            ext[r]["tag"] = x.get("tag")
            ext[r]["tv"] = x.get("tv")
            ext[r]["print_cost"] = x.get("print_cost")
            ext[r]["paint_parts"] = x.get("paint")
            ext[r]["sec_sb"] = x.get("sec")

print("=== (24,28) pares ===")
d = defaultdict(list)
for r in V:
    d[(f3(rows3[r], 24), f3(rows3[r], 28))].append(r)
for k in sorted(d, key=lambda k: -len(d[k])):
    rs = d[k]
    c30 = Counter(f3(rows3[r], 30) for r in rs).most_common(6)
    c42 = Counter(rows3[r][42] for r in rs)
    c46 = Counter(rows3[r][46] for r in rs).most_common(5)
    print("(%3d,%3d) n=%4d +30=%s +42=%s +46=%s" % (k[0], k[1], len(rs), c30, dict(c42), c46))
    print("    ej:", "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:22]) for r in rs[:8]))

print("\n=== +40: agrupado por prefijo de nombre ===")
g40 = defaultdict(list)
for r in V:
    if rows3[r][40]:
        nm = nombre(r).split(" / ")[0].strip()
        g40[nm].append((rows3[r][40], r))
for nm in sorted(g40):
    vals = sorted(v for v, _ in g40[nm])
    print("%-28s n=%2d +40=%s" % (nm[:28], len(vals), vals))

print("\n=== +45 vs seccion Collection (bulba) ===")
c = Counter()
for r in V:
    c[(rows3[r][45], sec_of.get(r, "?"))] += 1
secs = sorted(set(sec_of.values()))
for v in sorted(set(rows3[r][45] for r in V)):
    tot = sum(1 for r in V if rows3[r][45] == v)
    row = []
    for s in secs:
        n = sum(1 for r in V if rows3[r][45] == v and sec_of.get(r) == s)
        if n:
            row.append("%s:%d(%.0f%%)" % (s[:10], n, 100.0 * n / tot))
    print("+45=%d n=%4d %s" % (v, tot, " ".join(row)))

print("\n=== +54 vs seccion Collection (bulba) ===")
for v in sorted(set(rows3[r][54] for r in V)):
    tot = sum(1 for r in V if rows3[r][54] == v)
    row = []
    for s in secs:
        n = sum(1 for r in V if rows3[r][54] == v and sec_of.get(r) == s)
        if n:
            row.append("%s:%d(%.0f%%)" % (s[:12], n, 100.0 * n / tot))
    print("+54=%d n=%4d %s" % (v, tot, " ".join(row)))

print("\n=== +48: cruce con +42, +46 y tamano de grupo +20 / +36 ===")
for v in (1, 2):
    rs = [r for r in V if rows3[r][48] == v]
    print("+48=%d n=%d +46=%s" % (v, len(rs), Counter(rows3[r][46] for r in rs).most_common()))
    for key, off in (("+20", 20), ("+36", 36), ("+16", 16)):
        grp = Counter(f3(rows3[r], off) for r in rs)
        print("   %s: %d valores, top %s" % (key, len(grp), grp.most_common(5)))
    c82 = Counter(rows3[r][38] for r in rs)
    print("   +38:", dict(c82))

print("\n=== +52 bits vs externos ===")
def prop(r, k):
    return ext.get(r, {}).get(k)
tot = len(V)
base = {k: sum(1 for r in V if prop(r, k)) for k in ("recipe", "paint", "tv", "print_cost")}
print("base:", base, "n=", tot)
for bit in range(16):
    rs = [r for r in V if (f3(rows3[r], 52) >> bit) & 1]
    if not rs:
        continue
    print("bit %2d 0x%04x n=%4d  recipe=%.0f%% paint=%.0f%% tv=%.0f%% print=%.0f%%  +45=%s"
          % (bit, 1 << bit, len(rs),
             100.0 * sum(1 for r in rs if prop(r, "recipe")) / len(rs),
             100.0 * sum(1 for r in rs if prop(r, "paint")) / len(rs),
             100.0 * sum(1 for r in rs if prop(r, "tv")) / len(rs),
             100.0 * sum(1 for r in rs if prop(r, "print_cost")) / len(rs),
             dict(Counter(rows3[r][45] for r in rs))))
