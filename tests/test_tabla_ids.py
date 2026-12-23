# -*- coding: utf-8 -*-
"""Tabla con registros de 8 B, ids crecientes y cola max(id) (`pokopia.tables.tabla_ids`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import tabla_ids as T


def _tabla(bandera=0, regs=((5, 0, 3, 2, 1461),), ids=(1, 2, 4), cola=(7, 0, 8, 5)):
    return T.TablaIds(bandera=bandera, registros=tuple(regs), ids=tuple(ids),
                      cola=tuple(cola))


def test_tabla_ids_roundtrip():
    t = _tabla()
    blob = T.reconstruir(t)
    assert len(blob) == 4 + 8 * 1 + 4 + 4 * 3 + 4 * 4
    assert blob[4:12] == struct.pack("<4BI", 5, 0, 3, 2, 1461)
    assert struct.unpack_from("<I", blob, 12)[0] == 0
    r = T.parse(blob)
    assert r == t
    assert T.es_tabla_ids(blob) == r
    assert T.reconstruir(r) == blob
    # recuento 0 y cola minima (16 B: 0, 0, 1, 1)
    chica = T.reconstruir(_tabla(regs=(), ids=(1,), cola=(1,)))
    assert chica == struct.pack("<4I", 0, 0, 1, 1)
    assert T.parse(chica) == T.TablaIds(0, (), (1,), (1,))
    # bandera 1
    b2 = T.reconstruir(_tabla(bandera=1, ids=(2, 9), cola=tuple(range(9))))
    assert T.parse(b2).bandera == 1 and T.parse(b2).ids == (2, 9)


def test_tabla_ids_rechaza():
    blob = T.reconstruir(_tabla())
    assert T.es_tabla_ids(blob[:-4]) is None
    assert T.es_tabla_ids(blob + bytes(4)) is None
    malo = bytearray(blob)
    struct.pack_into("<H", malo, 2, 2)              # bandera fuera de {0, 1}
    assert T.es_tabla_ids(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 12, 1)              # u32 tras registros != 0
    assert T.es_tabla_ids(bytes(malo)) is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 16, 4)              # ids no crecientes (4, 2, ...)
    assert T.es_tabla_ids(bytes(malo)) is None
    assert T.es_tabla_ids(bytes(8)) is None
    assert T.es_tabla_ids(bytes(15)) is None
    with pytest.raises(T.TablaIdsError):
        T.reconstruir(_tabla(cola=(7, 0)))           # cola != max(id)
    with pytest.raises(T.TablaIdsError):
        T.reconstruir(_tabla(ids=(3, 3), cola=tuple(range(3))))
    with pytest.raises(T.TablaIdsError):
        T.reconstruir(_tabla(bandera=3))
    with pytest.raises(T.TablaIdsError):
        T.reconstruir(_tabla(regs=((300, 0, 0, 0, 1),)))
