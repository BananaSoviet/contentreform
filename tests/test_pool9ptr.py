# -*- coding: utf-8 -*-
"""Tabla 1201 x 40 B con 9 punteros y flag + pool UTF-8 (`pokopia.tables.pool9ptr`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import pool9ptr as P

FILAS = (
    (b"", b"", b"", b"", b"", b"", b"", b"", b""),
    (b"Alfa", b"", b"Beta", b"", b"\xe3\x82\xbf\xe3\x83\x9e", b"", b"", b"", b"G"),
)


def _tabla():
    return P.Pool9Ptr(version=0, filas=FILAS, flags=(0, 1), cola=4)


def test_pool9ptr_roundtrip():
    blob = P.reconstruir(_tabla())
    assert struct.unpack_from("<II", blob, 0) == (2, 0)
    assert len(blob) == 64 + 2 * 40 + sum(len(s) + 1 for f in FILAS for s in f) + 4
    assert blob[8:64] == bytes(56)
    r = P.parse(blob)
    assert r.count == 2 and r.flags == (0, 1) and r.cola == 4
    assert r.filas == FILAS
    assert r.textos()[:2] == ("", "") and "Alfa" in r.textos() and "タマ" in r.textos()
    assert P.es_pool9ptr(blob) == r
    assert P.reconstruir(r) == blob


def test_pool9ptr_rechaza():
    blob = P.reconstruir(_tabla())
    assert P.es_pool9ptr(blob[:-1] + b"") is None  # cola no toda a cero
    r2 = P.es_pool9ptr(blob + b"\x00" * 5)
    assert r2 is not None and r2.cola == 9   # la cola de ceros crece
    malo = bytearray(blob)
    malo[-1] = 1
    assert P.es_pool9ptr(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 64, 0)              # primer puntero roto
    assert P.es_pool9ptr(bytes(malo)) is None
    malo = bytearray(blob)
    malo[68] = 0xFF                                  # UTF-8 invalido en la primera cadena
    assert P.es_pool9ptr(bytes(malo)) is None
    with pytest.raises(P.Pool9PtrError):
        P.reconstruir(P.Pool9Ptr(version=0, filas=(FILAS[0],), flags=(0, 1), cola=0))
