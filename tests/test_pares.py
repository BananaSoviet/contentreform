"""`pares.py`: lector de las tablas de pares `(u32 a, u32 b)`.

Sintetico para la suite; contra el dump real (si `PKP_ROMFS` apunta a un
contenedor) comprueba el barrido completo y el round-trip 17/17.
"""

from __future__ import annotations

import os
import struct

import pytest

from pokopia import paths
from pokopia.container import ktgl
from pokopia.tables import pares


def _payload(pares_seq: list[tuple[int, int]], cabecera: int = 1) -> bytes:
    buf = bytearray(struct.pack("<II", cabecera, len(pares_seq)))
    for a, b in pares_seq:
        buf += struct.pack("<II", a, b)
    return bytes(buf)


# ---------------------------------------------------------------------------
# Sinteticos
# ---------------------------------------------------------------------------


def test_parse_roundtrip_sintetico():
    pares_seq = [(0, 0x66761574), (1, 0x9E9C850F), (17, 0x89068F5C)]
    blob = _payload(pares_seq)
    tabla = pares.parse(blob, index=7)
    assert tabla.count == 3
    assert tabla.payload_size == len(blob)
    assert list(tabla.iter_pares(blob)) == pares_seq
    assert tabla.columna_a(blob) == [0, 1, 17]
    assert tabla.columna_b(blob) == [0x66761574, 0x9E9C850F, 0x89068F5C]
    assert pares.validar(tabla, blob) == []
    assert pares.rebuild(tabla, blob) == blob
    assert pares.es_tabla(blob, index=7) == tabla


def test_cabecera_distinta_no_es_tabla():
    blob = _payload([(0, 1), (2, 3)], cabecera=2)
    assert pares.es_tabla(blob) is None
    with pytest.raises(pares.ParesError):
        pares.parse(blob, index=9)


def test_tamano_no_cuadra_no_es_tabla():
    valido = _payload([(0, 1), (2, 3)])
    assert pares.es_tabla(valido + b"\x00") is None          # sobra 1 B
    assert pares.es_tabla(valido[:-1]) is None               # falta 1 B
    # N declarado mayor que los pares presentes
    truncado = struct.pack("<II", 1, 3) + valido[8:]
    assert pares.es_tabla(truncado) is None
    with pytest.raises(pares.ParesError):
        pares.parse(truncado, index=10)


def test_a_no_estrictamente_creciente_no_es_tabla():
    igual = _payload([(0, 1), (2, 3), (2, 4)])
    decreciente = _payload([(5, 1), (4, 2)])
    assert pares.es_tabla(igual) is None
    assert pares.es_tabla(decreciente) is None
    with pytest.raises(pares.ParesError):
        pares.parse(igual, index=11)


def test_vacia_no_es_tabla():
    assert pares.es_tabla(b"") is None
    assert pares.es_tabla(struct.pack("<II", 1, 0)) is None


def test_validar_detecta_problemas():
    blob = _payload([(0, 1), (5, 2), (6, 3)])
    tabla = pares.ParesTable(index=1, count=3)
    assert pares.validar(tabla, blob) == []
    malo = _payload([(0, 1), (0, 2), (6, 3)])
    problemas = pares.validar(tabla, malo)
    assert problemas and "no es >" in problemas[0]
    corto = _payload([(0, 1)])
    assert pares.validar(tabla, corto)
    assert pares.validar(tabla, b"") == ["payload de 0 B, no llega a la cabecera de 8 B"]


def test_build_reproduce_el_payload():
    pares_seq = [(0, 0xFFFFFFFF), (1, 0), (1 << 31, 12345)]
    assert pares.build(iter(pares_seq)) == _payload(pares_seq)


# ---------------------------------------------------------------------------
# Dump real (se salta si no esta)
# ---------------------------------------------------------------------------

ROMFS = paths.configured_romfs()
IDX = os.path.join(ROMFS, paths.IDX_NAME)
BIN = os.path.join(ROMFS, paths.BIN_NAME)
HAY_CONTENEDOR = os.path.isfile(IDX) and os.path.isfile(BIN)
necesita_dump = pytest.mark.skipif(
    not HAY_CONTENEDOR, reason="sin contenedor del juego (exporta PKP_ROMFS)")


@necesita_dump
def test_barrido_del_contenedor_real():
    """Todo el contenedor: solo caen en el esquema las tablas de pares y validan."""
    hallazgos = pares.buscar_tablas(IDX, BIN)
    assert hallazgos, "ninguna tabla de pares en el contenedor"
    indices = [i for i, _ in hallazgos]
    assert indices == sorted(indices)
    # en 3.0.0 son 17 (12878..12894); en 2.0.1a 13 (12283..12295)
    assert len(indices) in (13, 17), indices
    datos = ktgl.read_file(BIN)
    idx = ktgl.read_index(IDX)
    for i, tabla in hallazgos:
        blob = ktgl.unpack_entry(datos, idx[i], i)
        assert pares.validar(tabla, blob) == []
        assert pares.rebuild(tabla, blob) == blob
