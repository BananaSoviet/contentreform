# -*- coding: utf-8 -*-
"""Sonda 05: valores altos de +16 (>=1000) agrupados, con nombres y rasgos."""
import sys, os
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

v16 = [f3(rows3[r], 16) for r in range(N)]
by = defaultdict(list)
for r in range(N):
    if v16[r] != 9999:
        by[v16[r]].append(r)

print("=== valores +16 >= 1000: n, filas, +30, cls, nombres ===")
for v in sorted(by):
    if v < 1000:
        continue
    rs = by[v]
    c30 = Counter(f3(rows3[r], 30) for r in rs).most_common(3)
    ccl = Counter((rows3[r][42], rows3[r][43]) for r in rs).most_common(2)
    ej = "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:22]) for r in rs[:3])
    print("%5d n=%3d +30=%s cls=%s  %s" % (v, len(rs), c30, ccl, ej))
