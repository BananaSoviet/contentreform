# -*- coding: utf-8 -*-
"""Sonda 03: estructura de +16 (rango, monotonía, grupos, duplicados, bases)."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

v16 = [f3(rows3[r], 16) for r in range(N)]
v32 = [f3(rows3[r], 32) for r in range(N)]

print("=== +16 no-9999: unicidad ===")
nz = [r for r in range(N) if v16[r] != 9999]
print("filas no-9999:", len(nz), "distintos:", len(set(v16[r] for r in nz)))
dup = Counter(v16[r] for r in nz)
print("valores repetidos:", sum(1 for v, n in dup.items() if n > 1),
      "filas en valores repetidos:", sum(n for n in dup.values() if n > 1))
for v, n in sorted(((v, n) for v, n in dup.items() if n > 1), key=lambda x: -x[1])[:8]:
    rs = [r for r in nz if v16[r] == v]
    print("  +16=%-5d n=%d filas=%s cls=%s +30=%s +34=%s" % (
        v, n, rs[:8], [(rows3[r][42], rows3[r][43]) for r in rs[:8]],
        [f3(rows3[r], 30) for r in rs[:8]], [f3(rows3[r], 34) for r in rs[:8]]))
    for r in rs[:4]:
        print("        ", r, nombre(r)[:50])

print()
print("=== +16 vs +32: pares concordantes ===")
a = [(v16[r], v32[r]) for r in nz if v32[r] != 9999]
conc = tot = 0
for i in range(len(a)):
    for j in range(i + 1, len(a)):
        if a[i][0] == a[j][0] or a[i][1] == a[j][1]:
            continue
        tot += 1
        if (a[i][0] < a[j][0]) == (a[i][1] < a[j][1]):
            conc += 1
print("pares:", tot, "concordantes:", conc, "%.2f%%" % (100.0 * conc / tot))
# idem +16 vs fila
conc = tot = 0
for i in range(len(nz)):
    for j in range(i + 1, len(nz)):
        if v16[nz[i]] == v16[nz[j]]:
            continue
        tot += 1
        if (v16[nz[i]] < v16[nz[j]]) == (nz[i] < nz[j]):
            conc += 1
print("+16 vs fila: pares:", tot, "concordantes: %.2f%%" % (100.0 * conc / tot))

print()
print("=== +16 por tipo (+30): rangos y consecutividad ===")
by30 = defaultdict(list)
for r in range(N):
    if v16[r] != 9999:
        by30[f3(rows3[r], 30)].append(r)
for t in sorted(by30):
    rs = by30[t]
    vs = sorted(set(v16[r] for r in rs))
    nconsec = sum(1 for k in range(1, len(vs)) if vs[k] == vs[k - 1] + 1)
    print("+30=%-4d filas=%4d rango=%d..%d valores=%d consecutivos=%d  ej=%s" % (
        t, len(rs), vs[0], vs[-1], len(vs), nconsec,
        [(v16[r], nombre(r).split(" / ")[0][:20]) for r in rs[:4]]))

print()
print("=== +16 por rango de filas (bloques de 200) ===")
for b in range(0, N, 200):
    rs = [r for r in range(b, min(b + 200, N)) if v16[r] != 9999]
    if not rs:
        print("%4d..%4d: sin +16" % (b, b + 199))
        continue
    vs = [v16[r] for r in rs]
    print("%4d..%4d: n=%3d min=%4d max=%4d  distintos=%3d  ej=%s" % (
        b, b + 199, len(rs), min(vs), max(vs), len(set(vs)),
        " ".join("%d=%d" % (r, v16[r]) for r in rs[:5])))
