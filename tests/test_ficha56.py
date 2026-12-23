# -*- coding: utf-8 -*-
"""Ficha de 33 registros de 56 B (`pokopia.tables.ficha56`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import ficha56 as F


def _registros():
    out = [(0, 0, tuple([0.0] * F.CAMPOS))]
    out.append((38, 2, tuple([20.0] + [0.0] * 12)))
    out.append((71, 1, tuple([300.0, 200.0] + [0.0] * 11)))
    out.append((1, 9, tuple([5.0, 7.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -2.7, -2.0] + [0.0] * 3)))
    out += [(0, 0, tuple([0.0] * F.CAMPOS)) for _ in range(F.REGISTROS - len(out))]
    return out


def test_ficha56_roundtrip():
    blob = F.reconstruir(_registros())
    assert len(blob) == 1848
    assert struct.unpack_from("<I", blob, 56)[0] == (2 << 16) | 38
    r = F.parse(blob)
    assert r.no_nulos == 3
    assert r.registros[1] == (38, 2, (20.0,) + (0.0,) * 12)
    assert r.registros[2][0] == 71 and r.registros[2][1] == 1
    assert F.es_ficha56(blob) == r
    assert F.reconstruir(r.registros) == blob


def test_ficha56_rechaza():
    blob = F.reconstruir(_registros())
    assert F.es_ficha56(blob[:-8]) is None
    assert F.es_ficha56(blob + bytes(8)) is None
    malo = bytearray(blob)
    malo[3] = 1                                   # registro 0 no nulo
    assert F.es_ficha56(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 56 * 5, 1)       # no nulo tras uno nulo
    assert F.es_ficha56(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 56 * 1, 5 << 16 | 38)   # clase no admitida
    assert F.es_ficha56(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 56 * 2, 2 << 16 | 38)   # id repetido
    assert F.es_ficha56(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 56 * 1 + 8, 0x7FC00000)  # NaN en una columna
    assert F.es_ficha56(bytes(malo)) is None
    assert F.es_ficha56(bytes(1848)) is None               # todo cero: sin registros
    with pytest.raises(F.Ficha56Error):
        F.reconstruir(_registros()[:10])
    with pytest.raises(F.Ficha56Error):
        F.reconstruir([(0, 0, tuple([0.0] * 12))] + [(0, 0, tuple([0.0] * 12))] * 32)
