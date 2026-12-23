# -*- coding: utf-8 -*-
"""Sonda 01: retrato de los 10 B sin nombre (censo + ejemplos con nombre ES)."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

V = vivas()
print("vivas: %d" % len(V))

# +24/+28 contra +30
print("\n=== +30 -> +24 / +28 (vivas) ===")
d30 = defaultdict(list)
for r in V:
    d30[f3(rows3[r], 30)].append(r)
for t in sorted(d30):
    rs = d30[t]
    c24 = Counter(f3(rows3[r], 24) for r in rs)
    c28 = Counter(f3(rows3[r], 28) for r in rs)
    ej = "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:16]) for r in rs[:3])
    print("+30=%-4d n=%4d  +24=%s  +28=%s  ej %s" % (t, len(rs), dict(c24), dict(c28), ej))

# +40 filas
print("\n=== +40 (vivas, no cero) ===")
for r in V:
    if rows3[r][40]:
        print("%4d +40=%-3d +16=%-5d +20=%-4d +30=%-4d +38=%-3d +42=%-3d +46=%-3d +48=%-2d +52=0x%04x +54=%-3d  %s | %s"
              % (r, rows3[r][40], f3(rows3[r], 16), f3(rows3[r], 20), f3(rows3[r], 30), rows3[r][38],
                 rows3[r][42], rows3[r][46], rows3[r][48], f3(rows3[r], 52), rows3[r][54],
                 nombre(r).split(" / ")[0][:30], (desc(r) or "")[:60]))

# +45
print("\n=== +45 (vivas) ===")
c = Counter(rows3[r][45] for r in V)
print(dict(c))
for v, n in c.most_common():
    rs = [r for r in V if rows3[r][45] == v]
    c46 = Counter(rows3[r][46] for r in rs).most_common(8)
    c42 = Counter(rows3[r][42] for r in rs)
    c54 = Counter(rows3[r][54] for r in rs)
    print("+45=%-2d n=%4d +46=%s +42=%s +54=%s" % (v, n, c46, dict(c42), dict(c54)))
    print("     ej:", "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:18]) for r in rs[:8]))

# +48
print("\n=== +48 (vivas) ===")
c = Counter(rows3[r][48] for r in V)
print(dict(c))
for v, n in c.most_common():
    rs = [r for r in V if rows3[r][48] == v]
    c42 = Counter(rows3[r][42] for r in rs)
    print("+48=%-2d n=%4d +42=%s" % (v, n, dict(c42)))
    print("     ej:", "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:20]) for r in rs[:10]))

# +54
print("\n=== +54 (vivas) ===")
c = Counter(rows3[r][54] for r in V)
print(dict(c))
for v, n in c.most_common():
    rs = [r for r in V if rows3[r][54] == v]
    c46 = Counter(rows3[r][46] for r in rs).most_common(6)
    c45 = Counter(rows3[r][45] for r in rs)
    print("+54=%-2d n=%4d +46=%s +45=%s" % (v, n, c46, dict(c45)))
    print("     ej:", "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:18]) for r in rs[:8]))

# +52
print("\n=== +52 (vivas) ===")
c = Counter(f3(rows3[r], 52) for r in V)
print("%d valores, %d filas no cero" % (len(c), sum(n for v, n in c.items() if v)))
for v, n in c.most_common():
    rs = [r for r in V if f3(rows3[r], 52) == v]
    c46 = Counter(rows3[r][46] for r in rs).most_common(4)
    c42 = Counter(rows3[r][42] for r in rs)
    print("+52=0x%04x n=%4d bits=%s +46=%s +42=%s ej %s"
          % (v, n, [b for b in range(16) if v & (1 << b)], c46, dict(c42),
             "; ".join("%d:%s" % (r, nombre(r).split(" / ")[0][:16]) for r in rs[:4])))
