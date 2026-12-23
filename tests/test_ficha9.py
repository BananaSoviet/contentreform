# -*- coding: utf-8 -*-
"""Cabecera de 9 B con contador + filas de 8 B (`pokopia.tables.ficha9`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import ficha9


def _cab(c=2, campo5=7, extras=(1, 2, 3)):
    return bytes((extras[0], extras[1], extras[2], 0, 0)) + struct.pack("<H", campo5) + struct.pack("<H", c)[:1] + b"\x00"


def _cab9(c=2, campo5=7):
    """9 B: u8[4] + 0 + u16@5 + u16@7 (byte +8 a cero)."""
    if c > 0xFF:
        raise ValueError
    return bytes((1, 2, 3, 4, 0)) + struct.pack("<H", campo5) + bytes((c, 0))


def _blob(c=2, campo5=7, filas=((4, 5, 6, 0, 1), (7, 8, 9, 3, 2))):
    out = _cab9(c, campo5)
    for a, b, cc, d, e in filas:
        out += ficha9.FILA.pack(a, b, cc, d, e)
    return out


def test_ficha9_trocea_y_rehace_identico():
    blob = _blob()
    assert len(blob) == 9 + 2 * 8
    r = ficha9.parse(blob)
    assert r.c == 2 and r.campo5 == 7
    assert r.filas == ((4, 5, 6, 0, 1), (7, 8, 9, 3, 2))
    assert ficha9.reconstruir(r.cabecera, r.filas) == blob
    assert ficha9.es_ficha9(blob) == r


def test_ficha9_solo_cabecera():
    blob = _blob(c=0, filas=())
    assert len(blob) == 9
    r = ficha9.parse(blob)
    assert r.c == 0 and r.filas == ()
    assert ficha9.reconstruir(r.cabecera, r.filas) == blob


def test_ficha9_rechaza_lo_que_no_cuadra():
    blob = _blob()
    assert ficha9.es_ficha9(blob[:-1]) is None      # falta un byte de fila
    assert ficha9.es_ficha9(blob + b"\x00") is None
    assert ficha9.es_ficha9(b"") is None
    assert ficha9.es_ficha9(blob[:8]) is None
    # ceros fijos de cabecera (+4, +6, +8)
    for pos in (4, 6, 8):
        malo = bytearray(blob)
        malo[pos] = 1
        assert ficha9.es_ficha9(bytes(malo)) is None
    with pytest.raises(ficha9.Ficha9Error):
        ficha9.parse(bytes(bytearray(blob[:4]) + b"\x01" + blob[5:]))


def test_ficha9_reconstruir_valida_forma():
    cab = _cab9(2, 7)
    with pytest.raises(ficha9.Ficha9Error):
        ficha9.reconstruir(cab, ((1, 2, 3, 0, 1),))
    with pytest.raises(ficha9.Ficha9Error):
        ficha9.reconstruir(cab[:8], ())
    with pytest.raises(ficha9.Ficha9Error):
        ficha9.reconstruir(cab[:4] + b"\x01" + cab[5:], ((1, 2, 3, 0, 1), (1, 2, 3, 0, 2)))
    with pytest.raises(ficha9.Ficha9Error):
        ficha9.reconstruir(cab, ((300, 2, 3, 0, 1), (1, 2, 3, 0, 2)))
    with pytest.raises(ficha9.Ficha9Error):
        ficha9.reconstruir(cab, ((1, 2, 3, 0, 1, 9), (1, 2, 3, 0, 2)))
