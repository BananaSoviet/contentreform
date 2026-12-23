# -*- coding: utf-8 -*-
"""Sonda 11: valores de +36, +20, +24, +28 (todos) con conteo y ejemplos."""
import sys, os
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

def dump(off, maxv=200):
    by = defaultdict(list)
    for r in range(N):
        if viva(r):
            by[f3(rows3[r], off)].append(r)
    print("### +%d: %d valores en filas vivas" % (off, len(by)))
    for v in sorted(by):
        rs = by[v]
        ej = "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:18]) for r in rs[:5])
        print("  %-5d n=%4d  %s" % (v, len(rs), ej))
    print()

dump(36)
dump(20)
