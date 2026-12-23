# -*- coding: utf-8 -*-
"""Cabecera u32 + filas de 10 B + indice u32 + filas de 6 B (`pokopia.tables.indice6`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import indice6


def _blob(c1=2, ver=1, filas10=((1, 2, 300, 40000, 0), (3, 4, 5, 6, 7)),
          indice=(0, 2, 5), filas6=((1, 2, 3), (4, 5, 6), (7, 8, 9), (10, 11, 12), (13, 14, 15))):
    out = bytearray(struct.pack("<I", (ver << 16) | c1))
    for f in filas10:
        out += indice6.FILA10.pack(*f)
    for x in indice:
        out += struct.pack("<I", x)
    for f in filas6:
        out += indice6.FILA6.pack(*f)
    return bytes(out)


def test_indice6_trocea_y_rehace_identico():
    blob = _blob()
    assert len(blob) == 4 + 2 * 10 + 3 * 4 + 5 * 6
    r = indice6.parse(blob)
    assert (r.c1, r.ver) == (2, 1)
    assert len(r.filas10) == 2 and len(r.filas6) == 5
    assert r.filas10[1] == (3, 4, 5, 6, 7)
    assert r.indice == (0, 2, 5)
    assert r.grupos == ((0, 0), (0, 2), (2, 5))
    assert indice6.reconstruir(r.c1, r.ver, r.filas10, r.indice, r.filas6) == blob
    assert indice6.es_indice6(blob) == r


def test_indice6_cabecera_es_ver_y_c1():
    # la clase 0x0001xxxx es (ver=1, c1=0x0500) en los 4 primeros bytes
    blob = _blob(c1=0, ver=1, filas10=(), indice=(0, 1), filas6=((1, 2, 3),))
    assert blob[:4] == bytes.fromhex("00000100")
    r = indice6.parse(blob)
    assert (r.c1, r.ver) == (0, 1)
    blob = _blob(c1=0x0500, ver=1,
                 filas10=tuple((0, 0, 0, 0, 0) for _ in range(0x0500)),
                 indice=(0, 1), filas6=((0, 0, 0),))
    assert blob[:4] == bytes.fromhex("00050100")
    assert indice6.parse(blob).c1 == 0x0500


def test_indice6_rechaza_lo_que_no_cuadra():
    blob = _blob()
    assert indice6.es_indice6(blob[:-1]) is None        # tamano no cuadra
    assert indice6.es_indice6(blob + b"\x00") is None
    assert indice6.es_indice6(b"") is None
    assert indice6.es_indice6(b"\x00" * 12) is None
    # indice no creciente
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 4 + 2 * 10 + 4, 6)     # indice = (0, 6, 5)
    assert indice6.es_indice6(bytes(malo)) is None
    # el ultimo del indice debe valer M
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 4 + 2 * 10 + 8, 6)
    assert indice6.es_indice6(bytes(malo)) is None
    with pytest.raises(indice6.Indice6Error):
        indice6.parse(bytes(malo))


def test_indice6_reconstruir_valida_forma():
    f10 = ((1, 2, 3, 4, 5),)
    f6 = ((1, 2, 3),)
    with pytest.raises(indice6.Indice6Error):          # c1 no cuadra con las filas
        indice6.reconstruir(2, 1, f10, (0, 1), f6)
    with pytest.raises(indice6.Indice6Error):          # indice no creciente
        indice6.reconstruir(1, 0, f10, (0, 3, 2), ((1, 2, 3),) * 2)
    with pytest.raises(indice6.Indice6Error):          # filas6 != indice[-1]
        indice6.reconstruir(1, 0, f10, (0, 2), f6)
    with pytest.raises(indice6.Indice6Error):          # a no cabe en u8
        indice6.reconstruir(1, 0, ((300, 0, 0, 0, 0),), (0, 1), f6)
    with pytest.raises(indice6.Indice6Error):          # cabecera fuera de u16
        indice6.reconstruir(0x10000, 0, (), (0, 1), f6)
    with pytest.raises(indice6.Indice6Error):          # indice de un solo valor
        indice6.reconstruir(0, 0, (), (1,), f6)
