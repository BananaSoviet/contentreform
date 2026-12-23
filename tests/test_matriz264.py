# -*- coding: utf-8 -*-
"""Cabecera 64 B + filas de 66 f32 finitos (`pokopia.tables.matriz264`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import matriz264 as M


def _filas(count=2):
    out = []
    for r in range(count):
        out.append(tuple((r + 1) * 0.5 + k * 0.25 for k in range(M.CAMPOS)))
    return out


def test_matriz264_roundtrip():
    filas = _filas()
    blob = M.reconstruir(0, filas)
    assert len(blob) == 64 + 2 * 264
    assert struct.unpack_from("<II", blob, 0) == (2, 0)
    r = M.parse(blob)
    assert r.version == 0 and r.count == 2
    assert r.filas[1][0] == 1.0 and r.filas[1][-1] == 17.25
    assert M.es_matriz264(blob) == r
    assert M.reconstruir(r.version, r.filas) == blob


def test_matriz264_rechaza():
    blob = M.reconstruir(0, _filas())
    assert M.es_matriz264(blob[:-4]) is None
    assert M.es_matriz264(blob + b"\x00" * 4) is None
    malo = bytearray(blob)
    malo[8] = 1
    assert M.es_matriz264(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 64 + 4 * 7, 0x7FC00000)   # NaN en fila 0
    assert M.es_matriz264(bytes(malo)) is None
    with pytest.raises(M.Matriz264Error):
        M.reconstruir(0, [tuple([0.0] * 65)])
    with pytest.raises(M.Matriz264Error):
        M.reconstruir(0, [tuple([float("inf")] * 66)])
    with pytest.raises(M.Matriz264Error):
        M.reconstruir(0, [tuple([1e300] * 66)])
