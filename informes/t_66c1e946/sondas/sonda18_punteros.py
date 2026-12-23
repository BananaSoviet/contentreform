# -*- coding: utf-8 -*-
"""Sonda 18: hipotesis de puntero: campo -> fila de tabla (poblada vs base)."""
import sys, os
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

TABLAS = {44: (84, 4096), 45: (16, 4096), 46: (4, 256), 47: (8, 4096), 48: (100, 4096),
          23: (12, 1001), 537: (24, 201), 69: (12, 512), 1227: (28, 5500)}

poblado = {}
for tid, (stride, count) in TABLAS.items():
    raw = g3(tid)
    s = set()
    for r in range(count):
        row = raw[64 + r * stride:64 + (r + 1) * stride]
        if len(row) < stride:
            continue
        if any(row):
            s.add(r)
    poblado[tid] = s
    print("#%d: filas pobladas %d / %d (%.1f%%)" % (tid, len(s), count, 100.0 * len(s) / count))

print()
campos = [(12, 2, False), (16, 2, False), (20, 2, False), (22, 2, False), (24, 2, False),
          (28, 2, False), (30, 2, False), (36, 2, False), (40, 2, False), (44, 2, False),
          (46, 2, False), (52, 2, False)]
for off, sz, _ in campos:
    vals = []
    for r in range(N):
        if not viva(r):
            continue
        v = f3(rows3[r], off)
        if v == 0:
            continue
        vals.append(v)
    if not vals:
        continue
    linea = "+%d (n=%d):" % (off, len(vals))
    for tid, (stride, count) in TABLAS.items():
        enr = sum(1 for v in vals if v < count)
        hit = sum(1 for v in vals if v < count and v in poblado[tid])
        base = len(poblado[tid]) / count
        if enr == 0:
            continue
        tasa = hit / enr
        lift = tasa / base if base else 0
        if lift > 1.15:
            linea += "  #%d: enr=%d hit=%.1f%% base=%.1f%% lift=%.2f" % (
                tid, enr, 100 * tasa, 100 * base, lift)
    print(linea)
