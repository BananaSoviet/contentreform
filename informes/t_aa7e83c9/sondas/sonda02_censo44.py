# -*- coding: utf-8 -*-
"""Censo de #44 (4096x84) y #40 (2.0.1a 4096x80): columnas y dominios. Solo lectura."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import p3, p2, u16, u32  # noqa: E402

SEP = "=" * 78


def resumen(rows, stride, nombre):
    print(SEP)
    print("%s  filas=%d stride=%d" % (nombre, len(rows), stride))
    cero = sum(1 for r in rows if not any(r))
    print("filas todo-cero: %d / %d" % (cero, len(rows)))
    for o in range(stride):
        c = Counter(r[o] for r in rows)
        nz = len(rows) - c.get(0, 0)
        print("  u8 +%-2d nz=%-5d dv=%-4d max=%-4d %s"
              % (o, nz, len(c), max(c), c.most_common(4)))


def u16s(rows, stride, nombre):
    print(SEP)
    print("%s (u16 pares)" % nombre)
    for o in range(0, stride - 1, 2):
        c = Counter(u16(r, o) for r in rows)
        nz = len(rows) - c.get(0, 0)
        print("  u16 +%-2d nz=%-5d dv=%-4d max=%-5d %s"
              % (o, nz, len(c), max(c), c.most_common(4)))


resumen(p3, 84, "#44 3.0.0")
u16s(p3, 84, "#44 3.0.0")
