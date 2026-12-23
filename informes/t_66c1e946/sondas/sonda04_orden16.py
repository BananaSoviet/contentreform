# -*- coding: utf-8 -*-
"""Sonda 04: orden de +16 (es taxonomía o secuencia de diseño?) por tipo."""
import sys, os
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

v16 = [f3(rows3[r], 16) for r in range(N)]

def dump_tipo(t, maxn=200):
    rs = [r for r in range(N) if f3(rows3[r], 30) == t and v16[r] != 9999]
    rs.sort(key=lambda r: (v16[r], r))
    print("--- +30=%d n=%d ---" % (t, len(rs)))
    for r in rs[:maxn]:
        print("  %5d  fila %4d  n198=%s  %s" % (v16[r], r, nombre(r).split(" / ")[0][:40], desc(r)[:60]))

dump_tipo(0, 130)
print()
dump_tipo(1, 100)
print()
dump_tipo(9, 40)
print()
dump_tipo(10, 40)
print()
dump_tipo(14, 30)
print()
dump_tipo(932, 30)
print()
dump_tipo(939, 40)
