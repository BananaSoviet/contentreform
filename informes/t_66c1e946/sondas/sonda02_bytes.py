# -*- coding: utf-8 -*-
"""Sonda 02: censo byte a byte de la fila de 56 B y valores destacados."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

print("=== censo por byte (6000 filas) ===")
for o in range(56):
    c = Counter(rows3[r][o] for r in range(N))
    nz = sum(1 for r in range(N) if rows3[r][o])
    top = c.most_common(5)
    print("+%2d: distintos=%3d  no_cero=%4d  %s" % (o, len(c), nz, top))

print()
print("=== +16: top valores y ejemplos ===")
c16 = Counter(f3(rows3[r], 16) for r in range(N))
by16 = defaultdict(list)
for r in range(N):
    by16[f3(rows3[r], 16)].append(r)
for v, n in c16.most_common(20):
    ej = ["%d:%s" % (r, nombre(r).split(" / ")[0][:26]) for r in by16[v][:4]]
    print("+16=%-5d n=%4d  %s" % (v, n, " | ".join(ej)))
print("distintos +16:", len(c16), "min", min(c16), "max", max(c16))
# reparto de +16 por rangos
print("valores 1..50 mas frecuentes fuera de 9999:")
for v, n in sorted(((v, n) for v, n in c16.items() if v != 9999), key=lambda x: -x[1])[:12]:
    print("  ", v, n)
