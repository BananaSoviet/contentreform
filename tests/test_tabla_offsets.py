# -*- coding: utf-8 -*-
"""Tabla u32 n + n offsets + n registros de 4 B x k (`pokopia.tables.tabla_offsets`)."""
from __future__ import annotations

import struct

import pytest

from pokopia.tables import tabla_offsets as T


def test_tabla_offsets_roundtrip():
    regs = [b"\x01\x02\x03\x04" * 3, b"\xaa" * 8, b"\x00" * 60]
    blob = T.reconstruir(regs)
    assert struct.unpack_from("<I", blob, 0)[0] == 3
    assert struct.unpack_from("<3I", blob, 4) == (16, 28, 36)
    r = T.parse(blob)
    assert r.n == 3
    assert r.offsets == (16, 28, 36)
    assert r.registros == tuple(regs)
    assert T.es_tabla_offsets(blob) == r
    assert T.reconstruir(r.registros) == blob


def test_tabla_offsets_n_cero():
    blob = b"\x00\x00\x00\x00"
    r = T.parse(blob)
    assert r.n == 0 and r.offsets == () and r.registros == ()
    assert T.reconstruir([]) == blob
    assert T.es_tabla_offsets(b"\x00" * 5) is None


def test_tabla_offsets_rechaza():
    blob = T.reconstruir([b"\x01" * 4, b"\x02" * 8])
    assert T.es_tabla_offsets(blob[:-1]) is None
    assert T.es_tabla_offsets(blob + b"\x00") is None
    malo = bytearray(blob)
    struct.pack_into("<I", malo, 4, 9)           # offsets[0] != 4 + 4*n
    assert T.es_tabla_offsets(bytes(malo)) is None
    with pytest.raises(T.TablaOffsetsError):
        T.reconstruir([b"\x01\x02"])              # registro no multiplo de 4
    with pytest.raises(T.TablaOffsetsError):
        T.reconstruir([b""])                      # registro vacio
    with pytest.raises(T.TablaOffsetsError):
        T.parse(blob[:8])
