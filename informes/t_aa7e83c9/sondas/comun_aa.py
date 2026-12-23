# -*- coding: utf-8 -*-
"""Carga comun de t_aa7e83c9 (solo lectura).

Reutiliza comun63.py (t_63fc40dc) -> comun66.py -> comun.py (t_59942542).
Expone:
  rows3      -> 6000 filas de 56 B de #1097 (3.0.0)
  rows2      -> 4600 filas de 68 B de #983 (2.0.1a)
  v3 (4096x16), p3 (4096x84), p2 (4096x80), v2 (4096x16),
  t47 (4096x8), t48 (4096x100), t41 (32x16), t46 (256x4)
"""
import os
import sys
import struct

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
S63 = os.path.join(RAIZ, "informes", "t_63fc40dc", "sondas")
for p in (AQUI, S63, RAIZ):
    if p not in sys.path:
        sys.path.insert(0, p)

from comun63 import rows3, rows2, N, viva, f3, g3, nombre, desc  # noqa: F401
from comun import g2, raw2, raw3  # noqa: F401


def tabla(indice, stride, count, g=g3):
    raw = g(indice)
    return raw, [raw[64 + stride * r:64 + stride * (r + 1)] for r in range(count)]


# 3.0.0
rawV3, v3 = tabla(45, 16, 4096)
rawP3, p3 = tabla(44, 84, 4096)
raw47, t47 = tabla(47, 8, 4096)
raw48, t48 = tabla(48, 100, 4096)
raw46, t46 = tabla(46, 4, 256)
raw41, t41 = tabla(41, 16, 32)
# 2.0.1a
rawV2, v2 = tabla(41, 16, 4096, g=g2)
rawP2, p2 = tabla(40, 80, 4096, g=g2)
raw43, t43 = tabla(43, 8, 4096, g=g2)
raw44, t44 = tabla(44, 100, 4096, g=g2)


def u8(row, o):
    return row[o]


def u16(row, o):
    return struct.unpack_from("<H", row, o)[0]


def u32(row, o):
    return struct.unpack_from("<I", row, o)[0]


def s16(row, o):
    return struct.unpack_from("<h", row, o)[0]


def var_idx(r):
    """#1097[r].+12 (indice de #45)."""
    return f3(rows3[r], 12)


def uso_variaciones():
    """valor -> filas de #1097 con ese +12 (filas vivas y todas)."""
    from collections import defaultdict
    d = defaultdict(list)
    for r in range(N):
        v = var_idx(r)
        if v:
            d[v].append(r)
    return d
