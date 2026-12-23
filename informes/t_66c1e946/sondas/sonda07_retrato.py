# -*- coding: utf-8 -*-
"""Sonda 07: retrato de cada offset sin nombre (valores, ejemplos, dependencias)."""
import sys, os
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

def V(r, o):
    if o in (42, 43, 45, 46, 47, 48, 51, 52, 53, 54, 55):
        return rows3[r][o]
    return f3(rows3[r], o)

OFFS = [(20, 2), (22, 2), (36, 2), (40, 2), (41, 1), (44, 2), (45, 1), (46, 1), (47, 1),
        (48, 1), (51, 1), (52, 1), (53, 1), (54, 1), (24, 2), (28, 2), (30, 2), (42, 1), (43, 1)]

for o, sz in OFFS:
    by = defaultdict(list)
    for r in range(N):
        by[V(r, o)].append(r)
    viv = {v: rs for v, rs in by.items() if any(viva(r) for r in rs)}
    print("### +%d (%s) distintos=%d  no_cero=%d" % (o, "u8" if sz == 1 else "u16", len(by), sum(len(rs) for v, rs in by.items() if v)))
    for v, n in sorted(viv.items(), key=lambda x: -len(x[1]))[:12]:
        rs = viv[v]
        ej = "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:22]) for r in rs[:3])
        print("   %-6d n=%4d  %s" % (v, len(rs), ej))
    print()

print("=== dependencias: +45 dado +30 ===")
d = defaultdict(Counter)
for r in range(N):
    if viva(r):
        d[f3(rows3[r], 30)][rows3[r][45]] += 1
for t in sorted(d):
    print("+30=%-4d +45=%s" % (t, dict(d[t].most_common(6))))

print()
print("=== +46/+47 por +30 (vivos) ===")
d = defaultdict(Counter)
for r in range(N):
    if viva(r):
        d[f3(rows3[r], 30)][(rows3[r][46], rows3[r][47])] += 1
for t in sorted(d):
    print("+30=%-4d %s" % (t, d[t].most_common(5)))

print()
print("=== +52/+53/+54 por +30 (vivos) ===")
d = defaultdict(Counter)
for r in range(N):
    if viva(r):
        d[f3(rows3[r], 30)][(rows3[r][52], rows3[r][53], rows3[r][54])] += 1
for t in sorted(d):
    print("+30=%-4d %s" % (t, d[t].most_common(4)))
