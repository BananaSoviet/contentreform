# -*- coding: utf-8 -*-
"""Sonda 20: censo byte a byte de la cola +40..+55 con ejemplos (filas vivas)."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

for off in range(40, 56):
    c = Counter(rows3[r][off] for r in range(N) if viva(r))
    print("+%d: %d valores, %d no ceros; %s" % (off, len(c), sum(n for v, n in c.items() if v), c.most_common(8)))
    for v, n in c.most_common(6):
        rs = [r for r in range(N) if viva(r) and rows3[r][off] == v]
        ej = "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:18]) for r in rs[:4])
        print("     %-4d %4d  %s" % (v, n, ej))
    print()
