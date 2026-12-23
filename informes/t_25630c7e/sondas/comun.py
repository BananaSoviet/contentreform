# -*- coding: utf-8 -*-
"""Carga comun de t_25630c7e (solo lectura).

Lee del dump 3.0.0 y del dump 2.0.1a el contenedor por `pokopia.container`.
Nada escribe en los dumps: solo se leen IDX/BIN y se desempacan entradas.
"""
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from pokopia.container import read_container, unpack_entry  # noqa: E402

R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
R2 = "C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs"

E3, D3 = read_container(os.path.join(R3, "LI_C0_R.IDX"),
                        os.path.join(R3, "LD_C0_R.BIN"))
E2, D2 = read_container(os.path.join(R2, "LI_C0_R.IDX"),
                        os.path.join(R2, "LD_C0_R.BIN"))
_CACHE = {}


def g3(i):
    k = (3, i)
    if k not in _CACHE:
        _CACHE[k] = unpack_entry(D3, E3[i], index=i)
    return _CACHE[k]


def g2(i):
    k = (2, i)
    if k not in _CACHE:
        _CACHE[k] = unpack_entry(D2, E2[i], index=i)
    return _CACHE[k]


def rows(blob, stride, count, header=64):
    return [blob[header + stride * r:header + stride * (r + 1)] for r in range(count)]


def u8(r, o):
    return r[o]


def u16(r, o):
    return struct.unpack_from("<H", r, o)[0]


def u32(r, o):
    return struct.unpack_from("<I", r, o)[0]


def s16(r, o):
    return struct.unpack_from("<h", r, o)[0]


def nombre(r):
    """Nombre ES de la fila de #1097 (slot 0 de #4914)."""
    global _NOM
    try:
        _NOM
    except NameError:
        blob = g3(4914)
        from pokopia import tables
        spec = tables.get(4914, "3.0.0")
        assert spec is not None, "falta el TableSpec de #4914"
        slots, _n = tables.parse_pool(spec, blob)
        _NOM = slots
    ni = u16(r, 34)
    k = 6 * (ni + 3 - 4)
    if ni and 0 <= k < len(_NOM):
        return _NOM[k].decode("utf-8", "replace")
    return ""
