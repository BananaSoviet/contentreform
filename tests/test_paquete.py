# -*- coding: utf-8 -*-
"""Marco de paquete de secciones (`pokopia.paquete`), sintetico y sin dump.

Cubre: (offset, tamano) contiguos con la tabla en 4 + 8*count, secciones
vacias (las 1.000 ranuras dispersas de `#12670`), reconstruccion byte a byte,
rechazo de tablas rotas y que un paquete g1s valido tambien cuadra aqui.
"""
from __future__ import annotations

import struct

import pytest

from pokopia import paquete
from pokopia.g1s import Package, pack_package, parse_package, parse_shader


def _shader(nombre: bytes, size: int = 0x80) -> bytearray:
    data = bytearray(size)
    data[0:8] = b"_S2G7000"
    struct.pack_into("<I", data, 8, size)
    data[16:16 + len(nombre)] = nombre
    return data


def test_paquete_trocea_y_rehace_identico():
    partes = [b"uno", b"dosdos", b"3", b"cuatro!!"]
    blob = paquete.reconstruir(partes)
    assert struct.unpack_from("<I", blob, 0)[0] == 4
    assert struct.unpack_from("<II", blob, 4) == (4 + 8 * 4, 3)
    p = paquete.parse(blob)
    assert p.count == 4 and p.fin_tabla == 36
    assert paquete.secciones(blob, p) == partes
    assert paquete.reconstruir(paquete.secciones(blob, p)) == blob
    assert paquete.es_paquete(blob) == p


def test_paquete_admite_secciones_vacias_como_las_de_1000():
    partes = [b"", b"abc", b"", b"", b"z"]
    blob = paquete.reconstruir(partes)
    p = paquete.parse(blob)
    assert p.count == 5 and p.sizes == (0, 3, 0, 0, 1)
    assert p.offsets[2] == p.offsets[1] + 3
    assert paquete.secciones(blob, p) == partes
    assert paquete.reconstruir(paquete.secciones(blob, p)) == blob


def test_paquete_rechaza_tabla_rota():
    bueno = paquete.reconstruir([b"aaa", b"bbb"])
    assert paquete.es_paquete(bueno) is not None

    salto = bytearray(bueno)
    struct.pack_into("<I", salto, 4, 21)  # offset 0 no es 4+8*2
    assert paquete.es_paquete(bytes(salto)) is None

    sobra = bueno + b"X"
    assert paquete.es_paquete(sobra) is None

    corto = bueno[:-1]
    assert paquete.es_paquete(corto) is None

    cero = struct.pack("<I", 0)
    assert paquete.es_paquete(cero) is None
    assert paquete.es_paquete(b"\x01" * 8) is None


def test_paquete_reconstruir_valida_forma():
    with pytest.raises(paquete.PaqueteError):
        paquete.reconstruir([])
    with pytest.raises(paquete.PaqueteError):
        paquete.seccion(paquete.reconstruir([b"a"]), paquete.parse(paquete.reconstruir([b"a"])), 1)


def test_paquete_cuadra_con_un_paquete_g1s():
    shaders = [parse_shader(bytes(_shader(n))) for n in (b"A", b"B")]
    blob = pack_package(Package(shaders))
    assert len(parse_package(blob).shaders) == 2
    p = paquete.parse(blob)
    assert p.count == 2 and p.offsets[0] == 4 + 8 * 2
    assert paquete.secciones(blob, p)[0][:8] == b"_S2G7000"
    assert paquete.reconstruir(paquete.secciones(blob, p)) == blob
