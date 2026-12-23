# -*- coding: utf-8 -*-
"""`_DVS1000` + u32 n + u32 0 + n registros de 20 B (`pokopia.tables.dvs1000`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import dvs1000

REGS = ((0.5, -0.5, 0.25, 3.125, 0xFFE6E602),
        (-0.25, 0.75, 1.0, 8.5, 0x0980FFFF))


def _blob(regs=REGS, magic=dvs1000.MAGIC, reservado=0, n=None):
    n = len(regs) if n is None else n
    out = bytearray(dvs1000.CABECERA.pack(magic, n, reservado))
    for f0, f1, f2, f3, t in regs:
        out += dvs1000.REGISTRO.pack(f0, f1, f2, f3, t)
    return bytes(out)


def test_dvs1000_trocea_y_rehace_identico():
    blob = _blob()
    assert len(blob) == 16 + 2 * 20
    r = dvs1000.parse(blob)
    assert r.n == 2
    assert r.registros == REGS
    assert dvs1000.reconstruir(r.registros) == blob
    assert dvs1000.es_dvs1000(blob) == r


def test_dvs1000_rechaza_lo_que_no_cuadra():
    blob = _blob()
    assert dvs1000.es_dvs1000(b"") is None
    assert dvs1000.es_dvs1000(blob[:-1]) is None
    assert dvs1000.es_dvs1000(blob + b"\x00") is None
    assert dvs1000.es_dvs1000(_blob(magic=b"_DVS2000")) is None
    assert dvs1000.es_dvs1000(_blob(reservado=1)) is None
    assert dvs1000.es_dvs1000(_blob(n=3)) is None           # n no cuadra con el tamano
    nan = ((float("nan"), 0.0, 0.0, 3.5, 1),)
    assert dvs1000.es_dvs1000(_blob(regs=nan)) is None
    inf = ((0.0, float("inf"), 0.0, 3.5, 1),)
    assert dvs1000.es_dvs1000(_blob(regs=inf)) is None
    with pytest.raises(dvs1000.Dvs1000Error):
        dvs1000.parse(_blob(n=5))


def test_dvs1000_reconstruir_valida_forma():
    with pytest.raises(dvs1000.Dvs1000Error):
        dvs1000.reconstruir(((0.0, 0.0, 0.0, 3.5, -1),))
    with pytest.raises(dvs1000.Dvs1000Error):
        dvs1000.reconstruir(((0.0, 0.0, 0.0, 3.5),))          # 4 campos, no 5
    with pytest.raises(dvs1000.Dvs1000Error):
        dvs1000.reconstruir(((float("nan"), 0.0, 0.0, 3.5, 1),))
