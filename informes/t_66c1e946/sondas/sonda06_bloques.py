# -*- coding: utf-8 -*-
"""Sonda 06: bloques altos de +16 (7999..9900) con nombres y rasgos."""
import sys, os
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

v16 = [f3(rows3[r], 16) for r in range(N)]
by = defaultdict(list)
for r in range(N):
    by[v16[r]].append(r)

for v in (7999, 8000, 8400, 8800, 8900, 9009, 9010, 9011, 9600, 9700, 9800, 9900):
    rs = by[v]
    print("### +16=%d n=%d" % (v, len(rs)))
    print("   filas:", rs[:12], "...", rs[-4:] if len(rs) > 12 else "")
    c50 = Counter(rows3[r][50] for r in rs)
    c48 = Counter(rows3[r][48] for r in rs)
    c51 = Counter(rows3[r][51] for r in rs)
    c46 = Counter(f3(rows3[r], 46) for r in rs)
    c52 = Counter(f3(rows3[r], 52) for r in rs)
    c44 = Counter(f3(rows3[r], 44) for r in rs)
    c54 = Counter(rows3[r][54] for r in rs)
    c40 = Counter(f3(rows3[r], 40) for r in rs)
    c22 = Counter(f3(rows3[r], 22) for r in rs)
    c20 = Counter(f3(rows3[r], 20) for r in rs)
    c36 = Counter(f3(rows3[r], 36) for r in rs)
    print("   +20=%s +22=%s +36=%s +40=%s" % (c20.most_common(3), c22.most_common(3), c36.most_common(3), c40.most_common(3)))
    print("   +44=%s +46=%s +48=%s +51=%s +52=%s +54=%s" % (
        c44.most_common(3), c46.most_common(3), c48.most_common(3), c51.most_common(3),
        c52.most_common(3), c54.most_common(3)))
    nombres = [nombre(r).split(" / ")[0][:26] for r in rs]
    print("   nombres:", " | ".join(nombres[:14]))
    print()
