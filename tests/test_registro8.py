# -*- coding: utf-8 -*-
"""Registro de 8 B `(u32, u16, u16)` x 254 con firma (`pokopia.tables.registro8`).

Cubre: troceo y reconstruccion byte a byte, rechazo de tamano y firma que no
cuadran, y validacion de rango al reconstruir.
"""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import registro8

FIRMA = (33, 12, 513)


def _filas() -> list[tuple[int, int, int]]:
    return [FIRMA] + [(k * 1000, k & 0xFFFF, (k * 3) & 0xFFFF) for k in range(1, 254)]


def _blob() -> bytes:
    return b"".join(registro8.FILA.pack(*f) for f in _filas())


def test_registro8_trocea_y_rehace_identico():
    blob = _blob()
    assert len(blob) == 2_032
    assert blob[:8] == bytes.fromhex("210000000c000102")
    r = registro8.parse(blob)
    assert len(r.filas) == 254
    assert r.filas[0] == FIRMA
    assert r.filas[-1] == _filas()[-1]
    assert registro8.reconstruir(r.filas) == blob
    assert registro8.es_registro8(blob) == r


def test_registro8_rechaza_tamano_o_firma():
    blob = _blob()
    assert registro8.es_registro8(blob[:-1]) is None
    assert registro8.es_registro8(blob + b"\x00") is None
    assert registro8.es_registro8(b"") is None
    assert registro8.es_registro8(b"\x00" * 2_032) is None

    otra = bytearray(blob)
    struct.pack_into("<H", otra, 6, 514)       # c de la primera fila
    assert registro8.es_registro8(bytes(otra)) is None
    with pytest.raises(registro8.Registro8Error):
        registro8.parse(bytes(otra))


def test_registro8_reconstruir_valida_forma():
    filas = _filas()
    with pytest.raises(registro8.Registro8Error):
        registro8.reconstruir(filas[:-1])
    with pytest.raises(registro8.Registro8Error):
        registro8.reconstruir(filas + [FIRMA])
    malo = list(filas)
    malo[3] = (0, 0, 0x10000)                  # c no cabe en u16
    with pytest.raises(registro8.Registro8Error):
        registro8.reconstruir(malo)
    malo = list(filas)
    malo[3] = (0x1_0000_0000, 0, 0)            # a no cabe en u32
    with pytest.raises(registro8.Registro8Error):
        registro8.reconstruir(malo)
    malo = list(filas)
    malo[3] = (1, 2)                           # no es triplete
    with pytest.raises(registro8.Registro8Error):
        registro8.reconstruir(malo)
