# -*- coding: utf-8 -*-
"""Rejilla `80 80` + 16.384 celdas de 25 B (`pokopia.tables.rejilla25`), sintetica.

Cubre: troceo y reconstruccion byte a byte, rechazo de tamano y cabecera que no
cuadran, y validacion de forma al reconstruir.
"""
from __future__ import annotations

import pytest

from pokopia.tables import rejilla25


def _celda(k: int) -> bytes:
    resto = bytes([(k * 7 + j) & 0xFF for j in range(rejilla25.CELDA - 2)])
    return bytes([k & 0xFF, (k >> 8) & 0xFF]) + resto


def _blob() -> bytes:
    celdas = [_celda(k) for k in range(rejilla25.CELDAS)]
    return rejilla25.CABECERA + b"".join(celdas)


def test_rejilla_trocea_y_rehace_identico():
    blob = _blob()
    assert len(blob) == 409_602
    r = rejilla25.parse(blob)
    assert r.cabecera == b"\x80\x80"
    assert len(r.celdas) == 16_384
    assert r.celdas[0] == _celda(0) and r.celdas[-1] == _celda(16_383)
    assert r.celdas_distintas == 16_384   # en el sintetico todas difieren
    assert rejilla25.reconstruir(r.cabecera, r.celdas) == blob
    assert rejilla25.es_rejilla(blob) == r


def test_rejilla_admite_celdas_repetidas_y_a_cero():
    ceros = b"\x00" * rejilla25.CELDA
    celdas = [ceros] * 16_383 + [_celda(1)]
    blob = rejilla25.reconstruir(rejilla25.CABECERA, celdas)
    r = rejilla25.parse(blob)
    assert r.celdas_distintas == 2
    assert r.celdas[0] == ceros and r.celdas[-1] == _celda(1)
    assert rejilla25.reconstruir(r.cabecera, r.celdas) == blob


def test_rejilla_rechaza_tamano_o_cabecera():
    blob = _blob()
    assert rejilla25.es_rejilla(blob[:-1]) is None
    assert rejilla25.es_rejilla(blob + b"X") is None
    assert rejilla25.es_rejilla(b"") is None
    assert rejilla25.es_rejilla(b"\x80\x80") is None

    otra = b"\x80\x81" + blob[2:]
    assert rejilla25.es_rejilla(otra) is None
    with pytest.raises(rejilla25.RejillaError):
        rejilla25.parse(otra)


def test_rejilla_reconstruir_valida_forma():
    celdas = [b"\x00" * rejilla25.CELDA] * 16_384
    with pytest.raises(rejilla25.RejillaError):
        rejilla25.reconstruir(rejilla25.CABECERA, celdas[:-1])
    with pytest.raises(rejilla25.RejillaError):
        rejilla25.reconstruir(b"\x80", celdas)
    malas = list(celdas)
    malas[7] = b"\x00" * 24
    with pytest.raises(rejilla25.RejillaError):
        rejilla25.reconstruir(rejilla25.CABECERA, malas)
