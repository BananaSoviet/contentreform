# -*- coding: utf-8 -*-
"""Sonda 06: listados con nombre y descripcion para bits y valores sin nombre."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

V = vivas()

def fila(r):
    return ("%4d +16=%-5d +20=%-4d +30=%-4d +38=%-2d +42=%-2d +45=%-2d +46=%-2d +47=%-2d +48=%-2d +52=0x%04x +54=%-2d %s"
            % (r, f3(rows3[r], 16), f3(rows3[r], 20), f3(rows3[r], 30), rows3[r][38], rows3[r][42],
               rows3[r][45], rows3[r][46], rows3[r][47], rows3[r][48], f3(rows3[r], 52), rows3[r][54],
               nombre(r).split(" / ")[0][:34]))

def muestra(titulo, rs, n=14, con_desc=False):
    print("\n=== %s (n=%d) ===" % (titulo, len(rs)))
    for r in rs[:n]:
        print(" ", fila(r))
        if con_desc:
            print("      desc:", (desc(r) or "").replace("<br>", " ")[:150])

# (a) bit13 dentro de +46=2
b13 = [r for r in V if (f3(rows3[r], 52) >> 13) & 1]
d2 = [r for r in V if rows3[r][46] == 2]
muestra("bit13=1 (+52=0x2000)", [r for r in b13 if f3(rows3[r], 52) == 0x2000], 12)
muestra("+46=2 con +52=0", [r for r in d2 if f3(rows3[r], 52) == 0], 14)
print("\n+46=2 +52:", Counter(f3(rows3[r], 52) for r in d2).most_common(10))
print("bit13 por +47:", sorted(Counter((rows3[r][47], (f3(rows3[r],52)>>13)&1) for r in d2).items()))

# (b) bit11
muestra("bit11 0x0800", [r for r in V if (f3(rows3[r], 52) >> 11) & 1], 35, True)

# (c) bit0
muestra("bit0 0x0001", [r for r in V if (f3(rows3[r], 52) >> 0) & 1], 25, True)

# (d) bit9
muestra("bit9 0x0200", [r for r in V if (f3(rows3[r], 52) >> 9) & 1], 25, True)

# (e) bit14
muestra("bit14 0x4000", [r for r in V if (f3(rows3[r], 52) >> 14) & 1], 20)

# (f) +45 por valor: nombres mas frecuentes (palabra)
print("\n=== +45: familias de nombre (dos primeras palabras) ===")
for v in sorted(set(rows3[r][45] for r in V)):
    rs = [r for r in V if rows3[r][45] == v]
    c = Counter(" ".join(nombre(r).split(" / ")[0].split()[:2]) for r in rs)
    print("+45=%d n=%4d %s" % (v, len(rs), c.most_common(10)))

print("\n=== +48 por +42: familias ===")
for v in (1, 2):
    rs = [r for r in V if rows3[r][48] == v]
    c = Counter(" ".join(nombre(r).split(" / ")[0].split()[:2]) for r in rs)
    print("+48=%d n=%4d %s" % (v, len(rs), c.most_common(8)))

# (g) filas 252..269
muestra("filas 250..272", [r for r in range(250, 273)], 23, True)

# (h) +54=1 semillas y +54=10 brotes: nombres
for v in (1, 10, 12):
    rs = [r for r in V if rows3[r][54] == v]
    print("\n+54=%d n=%d: %s" % (v, len(rs), "; ".join(nombre(r).split(" / ")[0][:18] for r in rs[:20])))
