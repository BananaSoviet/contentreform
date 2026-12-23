# -*- coding: utf-8 -*-
"""Tabla 1001 x 44 B con 8 punteros desde +4 + pool UTF-8 (`pokopia.tables.pool8ptr`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import pool8ptr as P

FILAS = (
    (b"", b"", b"", b"", b"", b"", b"", b""),
    (b"uno", b"", b"dos", b"", b"", b"", b"", b"tres"),
    (b"\xc3\xa1", b"", b"", b"", b"", b"", b"", b""),
)


def _tabla():
    return P.Pool8Ptr(version=0, pre=(0, 6300, 0), filas=FILAS,
                      post0=(0, 3000, 0), post1=(0, 0x10000000, 0), cola=6)


def test_pool8ptr_roundtrip():
    blob = P.reconstruir(_tabla())
    assert struct.unpack_from("<II", blob, 0) == (3, 0)
    assert len(blob) == 64 + 3 * 44 + sum(len(s) + 1 for f in FILAS for s in f) + 6
    assert blob[8:64] == bytes(56)
    r = P.parse(blob)
    assert r.count == 3 and r.cola == 6
    assert r.pre == (0, 6300, 0)
    assert r.post0 == (0, 3000, 0)
    assert r.post1 == (0, 0x10000000, 0)
    assert r.filas == FILAS
    assert P.es_pool8ptr(blob) == r
    assert P.reconstruir(r) == blob


def test_pool8ptr_rechaza():
    blob = P.reconstruir(_tabla())
    assert P.es_pool8ptr(blob[:-1] + b"") is None
    r2 = P.es_pool8ptr(blob + b"\x00")
    assert r2 is not None and r2.cola == 7   # la cola de ceros crece
    malo = bytearray(blob)
    malo[-1] = 2
    assert P.es_pool8ptr(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 64 + 4, 0)          # puntero de la fila 0 roto
    assert P.es_pool8ptr(bytes(malo)) is None
    malo = bytearray(blob)
    malo[64 + 44 + 4] = 0xFF                         # UTF-8 invalido en fila 1
    assert P.es_pool8ptr(bytes(malo)) is None
    with pytest.raises(P.Pool8PtrError):
        P.reconstruir(P.Pool8Ptr(version=0, pre=(0,), filas=(FILAS[0][:7],),
                                 post0=(0,), post1=(0,), cola=0))
