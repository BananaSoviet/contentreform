# -*- coding: utf-8 -*-
"""Carga comun de t_66c1e946 (solo lectura).

Reutiliza las sondas de t_59942542/t_02b42898 (rutas, lectura del dump,
nombres ES) sin tocar sus ficheros.
"""
import os
import sys
import struct

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
S2 = os.path.join(RAIZ, "informes", "t_02b42898", "sondas")
S5 = os.path.join(RAIZ, "informes", "t_59942542", "sondas")
for p in (AQUI, S2, S5, RAIZ):
    if p not in sys.path:
        sys.path.insert(0, p)

import importlib.util
_sp = importlib.util.spec_from_file_location("base02", os.path.join(S2, "base.py"))
_b2 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_b2)
comun = _b2.comun
rows3 = _b2.rows3
rows2 = _b2.rows2
f3 = _b2.f3
u8 = lambda r, o: r[o]
N = 6000


def u16(r, o):
    return struct.unpack_from("<H", r, o)[0]


def u32(r, o):
    return struct.unpack_from("<I", r, o)[0]


def g3(i):
    return comun.g3(i)


def nombre(r):
    return comun.texto_es(r)[0]


def desc(r):
    return comun.texto_es(r)[1]


def fila(r, off):
    return f3(rows3[r], off)


def censo(off, size=2, rows=None):
    from collections import Counter
    rows = range(N) if rows is None else rows
    fn = (lambda r: rows3[r][off]) if size == 1 else (lambda r: f3(rows3[r], off))
    return Counter(fn(r) for r in rows)


def viva(r):
    """Fila no vacia: +42 != 0."""
    return rows3[r][42] != 0
