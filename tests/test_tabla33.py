# -*- coding: utf-8 -*-
"""Tabla `u32 51` + 510 u32 + pool UTF-8 tras NUL (`pokopia.tables.tabla33`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import tabla33


def _blob(valores=None, cadenas=("0", "0", "a", "", "ñ", "xyz")):
    if valores is None:
        valores = tuple(range(510))
    cab = struct.pack("<I", 51) + b"\x00" * 60
    medio = b"".join(struct.pack("<I", v) for v in valores)
    pool = b"".join(s.encode("utf-8") + b"\x00" for s in cadenas)
    return cab + medio + pool


def test_tabla33_trocea_y_rehace_identico():
    blob = _blob()
    assert blob[:2104].__len__() == 2104
    assert len(blob) == 2104 + sum(len(s.encode()) + 1 for s in ("0", "0", "a", "", "ñ", "xyz"))
    t = tabla33.parse(blob)
    assert len(t.valores) == 510
    assert t.valores[509] == 509
    assert t.cadenas == ("0", "0", "a", "", "ñ", "xyz")
    assert t.pool_bytes == len(blob) - 2104
    assert tabla33.reconstruir(t.valores, t.cadenas) == blob
    assert tabla33.es_tabla33(blob) == t


def test_tabla33_rechaza_lo_que_no_cuadra():
    blob = _blob()
    # cabecera distinta de 51
    malo = bytearray(blob)
    malo[0] = 52
    assert tabla33.es_tabla33(bytes(malo)) is None
    # bytes 4..64 no nulos
    malo = bytearray(blob)
    malo[10] = 1
    assert tabla33.es_tabla33(bytes(malo)) is None
    # cadena sin NUL al final
    assert tabla33.es_tabla33(blob[:-1]) is None
    # UTF-8 invalido en el pool
    malo = bytearray(blob)
    malo[-4] = 0xFF
    assert tabla33.es_tabla33(bytes(malo)) is None
    # pool vacio
    assert tabla33.es_tabla33(_blob(cadenas=())) is None
    with pytest.raises(tabla33.Tabla33Error):
        tabla33.parse(blob[:2104])
    assert tabla33.es_tabla33(b"") is None


def test_tabla33_reconstruir_valida_forma():
    v = tuple(range(510))
    with pytest.raises(tabla33.Tabla33Error):
        tabla33.reconstruir(v[:-1], ("a",))
    with pytest.raises(tabla33.Tabla33Error):
        tabla33.reconstruir(v, ())
    with pytest.raises(tabla33.Tabla33Error):
        tabla33.reconstruir(v, ("a\x00b",))
    with pytest.raises(tabla33.Tabla33Error):
        tabla33.reconstruir((0,) * 509 + (-1,), ("a",))
