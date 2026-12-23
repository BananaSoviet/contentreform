# -*- coding: utf-8 -*-
"""Cabecera 64 B + filas de 296 B = 74 u32 (`pokopia.tables.registro296`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import registro296 as R


def _filas(count=3):
    out = []
    for r in range(count):
        fila = [(r * 100 + k) & 0xFFFFFFFF for k in range(R.CAMPOS)]
        if r:
            fila[0] = 0
        out.append(tuple(fila))
    return out


def test_registro296_roundtrip():
    filas = _filas()
    blob = R.reconstruir(3, filas)
    assert len(blob) == 64 + 3 * 296
    assert struct.unpack_from("<II", blob, 0) == (3, 3)
    r = R.parse(blob)
    assert r.version == 3 and r.count == 3
    assert r.filas[1][0] == 0 and r.filas[1][1] == 101
    assert R.es_registro296(blob) == r
    assert R.reconstruir(r.version, r.filas) == blob


def test_registro296_rechaza():
    blob = R.reconstruir(0, _filas(2))
    assert R.es_registro296(blob[:-4]) is None
    assert R.es_registro296(blob + b"\x00" * 4) is None
    malo = bytearray(blob)
    malo[8] = 1                                  # +8..+64 no nulos
    assert R.es_registro296(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 4, 9)           # version no admitida
    assert R.es_registro296(bytes(malo)) is None
    with pytest.raises(R.Registro296Error):
        R.reconstruir(3, [tuple(range(73))] * 2)  # 73 valores, no 74
    with pytest.raises(R.Registro296Error):
        R.reconstruir(3, [[0] * 74, [-1] * 74])  # fuera de u32
