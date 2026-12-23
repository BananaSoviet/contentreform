# -*- coding: utf-8 -*-
"""Tablas auxiliares de 3.0.0 que pueden ser destino de campos de #1097.

#40 256x4 ; #41 32x16 ; #42 256x4 ; #43 64x4 ; #44 4096x84 ; #45 4096x16 ;
#46 256x4 ; #47 4096x8 ; #48 4096x100
y sus pares 2.0.1a #40 4096x80, #41 4096x16, #42 256x4, #43 4096x8, #44 4096x100.
Solo lectura; solo cifras.
"""
import os
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import (raw3, rows3, f3, g3, g2, rows2, f2, LANGS)  # noqa: E402

HDR = 64


def table3(eid, stride, count):
    b = g3(eid)
    return [b[HDR + stride * r:HDR + stride * (r + 1)] for r in range(count)], len(b)


def table2(eid, stride, count):
    b = g2(eid)
    return [b[HDR + stride * r:HDR + stride * (r + 1)] for r in range(count)], len(b)


def percol(rows, stride, label):
    print("\n== %s: %d filas de %d B" % (label, len(rows), stride))
    for off in range(0, stride, 2):
        col = [struct.unpack_from("<H", r, off)[0] for r in rows]
        c = Counter(col)
        vals = sorted(c)
        print("  +%-3d u16: distintos %4d min %6d max %6d ceros %5d top %s"
              % (off, len(vals), vals[0], vals[-1], c.get(0, 0), c.most_common(4)))
    for off in range(stride):
        col = [r[off] for r in rows]
        c = Counter(col)
        if len(c) == 1:
            continue
        if len(c) <= 12:
            print("  b+%-3d: %s" % (off, c.most_common()))


for eid, stride, count in ((40, 4, 256), (41, 16, 32), (42, 4, 256), (43, 4, 64)):
    t, n = table3(eid, stride, count)
    print("#%d payload %d B" % (eid, n))
    percol(t, stride, "#%d 3.0.0" % eid)

for eid, stride, count in ((45, 16, 4096), (44, 84, 4096), (46, 4, 256), (47, 8, 4096), (48, 100, 4096)):
    t, n = table3(eid, stride, count)
    print("#%d payload %d B" % (eid, n))
    if stride <= 16:
        percol(t, stride, "#%d 3.0.0" % eid)
    else:
        # resumen: cuantas filas no nulas y columnas constantes
        nz = sum(1 for r in t if any(r))
        print("  #%d 3.0.0: %d/%d filas no nulas; primeros 3 hex: %s"
              % (eid, nz, len(t), [r.hex() for r in t[:3]]))
        cols = []
        for off in range(0, stride, 2):
            col = [struct.unpack_from("<H", r, off)[0] for r in t]
            c = Counter(col)
            if len(c) > 1:
                cols.append((off, len(c), min(col), max(col), c.most_common(2)))
        print("  columnas u16 con >1 valor: %s" % (cols[:20],))
