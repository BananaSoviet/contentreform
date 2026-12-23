# -*- coding: utf-8 -*-
"""Censo bruto de #45 (4096x16, v3) y #44 (4096x84) en 3.0.0. Solo lectura."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, v2, p2, u16, u32  # noqa: E402

SEP = "=" * 78


def censo(rows, stride, nombre, top=18):
    print(SEP)
    print("%s  filas=%d stride=%d" % (nombre, len(rows), stride))
    # filas a cero
    cero = sum(1 for r in rows if not any(r))
    print("filas todo-cero: %d / %d" % (cero, len(rows)))
    # u8 por offset
    for o in range(stride):
        c = Counter(r[o] for r in rows)
        nz = len(rows) - c.get(0, 0)
        top3 = c.most_common(6)
        print("  u8 +%-2d nz=%-5d dv=%-4d %s" % (o, nz, len(c), top3[:6]))
    print("  -- u16 pares")
    for o in range(0, stride - 1, 2):
        c = Counter(u16(r, o) for r in rows)
        nz = len(rows) - c.get(0, 0)
        print("  u16 +%-2d nz=%-5d dv=%-4d %s" % (o, nz, len(c), c.most_common(6)))
    print("  -- u32")
    for o in range(0, stride - 3, 4):
        c = Counter(u32(r, o) for r in rows)
        nz = len(rows) - c.get(0, 0)
        print("  u32 +%-2d nz=%-5d dv=%-4d %s" % (o, nz, len(c), c.most_common(4)))


censo(v3, 16, "#45 (3.0.0 variaciones)", 12)
censo(v2, 16, "#41 (2.0.1a variaciones)", 12)
