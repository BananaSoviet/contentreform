# -*- coding: utf-8 -*-
"""Carga comun de t_63fc40dc (solo lectura). Reutiliza comun66.py."""
import os
import sys
import struct

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
S66 = os.path.join(RAIZ, "informes", "t_66c1e946", "sondas")
for p in (AQUI, S66, RAIZ):
    if p not in sys.path:
        sys.path.insert(0, p)

from comun66 import *  # noqa: F401,F403
from comun66 import rows3, f3, rows2, N, viva, nombre, desc, g3, comun

u8 = lambda r, o: rows3[r][o]
def u16(r, o):
    return struct.unpack_from("<H", rows3[r], o)[0]

def vivas():
    return [r for r in range(N) if viva(r)]

# nombreIndex -> filas vivas
from collections import defaultdict
def por_nameindex():
    d = defaultdict(list)
    for r in range(N):
        if viva(r) and f3(rows3[r], 34):
            d[f3(rows3[r], 34)].append(r)
    return d
