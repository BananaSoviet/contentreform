# -*- coding: utf-8 -*-
"""Bloque de 4.200 B = 300 filas de 7 i16 con signo (`pokopia.tables.registro14`)."""
from __future__ import annotations

import pytest

from pokopia.tables import registro14

FILA0 = (0, 1, -2, 3, -4, 5, -6)
FILA_EXT = (569, -259, 460, 360, 365, 270, 201)


def _filas(v0=0):
    return [(v0,) + FILA0[1:]] + [FILA_EXT] + [(0,) * 7 for _ in range(298)]


def _blob(v0=0):
    return b"".join(registro14.FILA.pack(*f) for f in _filas(v0))


def test_registro14_trocea_y_rehace_identico():
    blob = _blob()
    assert len(blob) == 4_200
    r = registro14.parse(blob)
    assert len(r.filas) == 300
    assert r.filas[0] == FILA0
    assert r.filas[1] == FILA_EXT
    assert r.filas[-1] == (0,) * 7
    assert registro14.reconstruir(r.filas) == blob
    assert registro14.es_registro14(blob) == r


def test_registro14_rechaza_tamano_y_rango():
    blob = _blob()
    assert registro14.es_registro14(blob[:-2]) is None
    assert registro14.es_registro14(blob + b"\x00\x00") is None
    assert registro14.es_registro14(b"") is None
    assert registro14.es_registro14(_blob(v0=601)) is None      # supera |v| <= 600
    assert registro14.es_registro14(_blob(v0=600)) is not None
    with pytest.raises(registro14.Registro14Error):
        registro14.parse(_blob(v0=-601))


def test_registro14_reconstruir_valida_forma():
    filas = _filas()
    with pytest.raises(registro14.Registro14Error):
        registro14.reconstruir(filas[:-1])
    with pytest.raises(registro14.Registro14Error):
        registro14.reconstruir(filas + [(0,) * 7])
    malo = list(filas)
    malo[3] = (0, 0, 0, 0, 0, 0)                 # 6 valores, no 7
    with pytest.raises(registro14.Registro14Error):
        registro14.reconstruir(malo)
    malo = list(filas)
    malo[3] = (0, 0, 0, 0, 0, 0, 700)            # fuera del rango medido
    with pytest.raises(registro14.Registro14Error):
        registro14.reconstruir(malo)
