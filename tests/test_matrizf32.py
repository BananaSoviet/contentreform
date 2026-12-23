# -*- coding: utf-8 -*-
"""Matriz de f32 en dos formas: 320 x 412 y 512 x 92 (`pokopia.tables.matrizf32`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import matrizf32 as M


def _filas(k, r):
    return [tuple(float((i % 7) + j * 0.25) for j in range(r)) for i in range(k)]


def test_matrizf32_roundtrip():
    for k, r in ((320, 412), (512, 92)):
        filas = _filas(k, r)
        blob = M.reconstruir(filas)
        assert len(blob) == k * r * 4
        m = M.parse(blob)
        assert m.forma == (k, r)
        assert m.filas[1][0] == 1.0 and m.filas[1][-1] == 1.0 + 0.25 * (r - 1)
        assert M.es_matrizf32(blob) == m
        assert M.reconstruir(m.filas) == blob


def test_matrizf32_rechaza():
    blob = M.reconstruir(_filas(320, 412))
    assert M.es_matrizf32(blob[:-4]) is None
    assert M.es_matrizf32(blob + bytes(4)) is None
    assert M.es_matrizf32(bytes(527360 - 16)) is None       # a 16 B del tamano valido
    assert M.es_matrizf32(bytes(1234)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 4 * 412 * 7 + 4 * 3, 0x7FC00000)   # NaN
    assert M.es_matrizf32(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 0, 0x7F800000)                      # inf
    assert M.es_matrizf32(bytes(malo)) is None
    with pytest.raises(M.MatrizF32Error):
        M.reconstruir(_filas(3, 412))
    with pytest.raises(M.MatrizF32Error):
        M.reconstruir([tuple([0.0] * 411)] * 320)
    with pytest.raises(M.MatrizF32Error):
        M.reconstruir([tuple([float("inf")] * 412)] * 320)
    with pytest.raises(M.MatrizF32Error):
        M.reconstruir([tuple([1e300] * 412)] * 320)
