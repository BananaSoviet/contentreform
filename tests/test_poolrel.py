# -*- coding: utf-8 -*-
"""Tablas de texto con pool y punteros relativos (`pokopia.tables.poolrel`).

Todo sintetico, byte a byte: no se lee el dump. Se cubre lo que el lector
afirma: la regla `destino = posicion_del_campo + valor`, las variantes de
`(stride, nptrs, version)` que `textpool.py` no reconoce, la reconstruccion
byte a byte y el rechazo cuando un puntero o el UTF-8 no cuadran.
"""
from __future__ import annotations

import struct
from dataclasses import replace

import pytest

from pokopia.tables import poolrel


def _tabla(version, stride, nptrs, cadenas, extra=None, cola=b"") -> bytes:
    """Payload sintetico: `cadenas[r][j]` es la cadena de la ranura j de la fila r."""
    count = len(cadenas)
    pool_start = 64 + count * stride
    buf = bytearray(64)
    struct.pack_into("<II", buf, 0, count, version)
    buf += bytearray(count * stride)
    for r, fila in enumerate(cadenas):
        assert len(fila) == nptrs
        base = 64 + r * stride
        if extra is not None:
            buf[base + 4 * nptrs:base + stride] = extra[r]
    pool = bytearray()
    for r, fila in enumerate(cadenas):
        base = 64 + r * stride
        for j, s in enumerate(fila):
            struct.pack_into("<I", buf, base + 4 * j,
                             (pool_start + len(pool)) - (base + 4 * j))
            pool += s + b"\x00"
    return bytes(buf) + bytes(pool) + cola


def test_poolrel_detecta_pool_tipico_y_rehace_identico():
    blob = _tabla(2, 8, 1, [[b""], [b"hola"], [b"mundo"]])
    # fila 0 vacia: `a` baja 7 por fila y las cadenas avanzan 1 B, como en #4641
    forma = poolrel.detectar(blob)
    assert (forma.stride, forma.nptrs, forma.version) == (8, 1, 2)
    assert forma.count == 3 and forma.cola == 0
    tabla = poolrel.leer(blob)
    assert tabla.textos() == ("", "hola", "mundo")
    assert poolrel.validar(tabla) == []
    assert poolrel.reconstruir(tabla) == blob


def test_poolrel_detecta_seis_punteros_de_32_y_pool_vacio():
    blob = _tabla(2, 32, 6, [[b"", b"", b"", b"", b"", b""]] * 2)
    forma = poolrel.detectar(blob)
    assert (forma.stride, forma.nptrs, forma.version) == (32, 6, 2)
    tabla = poolrel.leer(blob, forma)
    assert tabla.textos() == ("",) * 12
    assert poolrel.validar(tabla) == []
    assert poolrel.reconstruir(tabla) == blob


@pytest.mark.parametrize("version,stride,nptrs", [
    (0, 4, 1), (0, 12, 2), (3, 12, 2), (0, 16, 1), (0, 24, 4), (0, 28, 5), (3, 8, 2),
])
def test_poolrel_variantes_fuera_de_textpool(version, stride, nptrs):
    filas = [[("f%d-s%d" % (r, j)).encode() for j in range(nptrs)]
             for r in range(3)]
    blob = _tabla(version, stride, nptrs, filas)
    forma = poolrel.detectar(blob)
    assert (forma.stride, forma.nptrs, forma.version) == (stride, nptrs, version)
    tabla = poolrel.leer(blob)
    assert tabla.filas == tuple(tuple(f) for f in filas)
    assert poolrel.reconstruir(tabla) == blob


def test_poolrel_reconstruir_con_texto_nuevo_conserva_campos_y_cola():
    extra = [bytes([0x11, 0x22, 0x33, 0x44]), bytes([0x05, 0, 0, 0]),
             bytes([0x99, 0x88, 0x77, 0x66])]
    blob = _tabla(0, 12, 2, [[b"uno", b"dos"], [b"tres", b"cuatro"],
                             [b"", b"cinco"]], extra=extra, cola=b"\xaa\xbb")
    tabla = poolrel.leer(blob)
    assert tabla.forma.cola == 2
    filas = [[b"uno!", b"dos dos"], [b"tres", b""], [b"nuevo", b"cinco"]] 
    nuevo = poolrel.reconstruir(tabla, tuple(tuple(f) for f in filas))
    assert nuevo != blob
    otra = poolrel.leer(nuevo)
    assert otra.filas == tuple(tuple(f) for f in filas)
    for r in range(3):
        base = 64 + r * 12
        assert nuevo[base + 8:base + 12] == extra[r]
    assert nuevo[-2:] == b"\xaa\xbb"


def test_poolrel_rechaza_puntero_incoherente_y_utf8_invalido():
    bueno = _tabla(0, 8, 1, [[b"abc"], [b"de"]])
    malo = bytearray(bueno)
    struct.pack_into("<I", malo, 64, 999999)
    assert poolrel.detectar(bytes(malo)) is None
    with pytest.raises(poolrel.PoolRelError):
        poolrel.leer(bytes(malo))

    roto = bytearray(bueno)
    roto[80] = 0xFF  # primer byte de "abc" (pool en 64+2*8) no es UTF-8
    assert poolrel.detectar(bytes(roto)) is None


def test_poolrel_rechaza_cabecera_con_ceros_sucios_y_cola_grande():
    blob = bytearray(_tabla(0, 8, 1, [[b"abc"]]))
    blob[10] = 1
    assert poolrel.detectar(bytes(blob)) is None
    con_cola = _tabla(0, 8, 1, [[b"abc"]], cola=b"\x00" * 20)
    assert poolrel.detectar(con_cola) is None


def test_poolrel_formas_validas_y_validar():
    blob = _tabla(2, 8, 1, [[b""], [b"x"]])
    formas = poolrel.formas_validas(blob)
    assert formas and todas_un_strided(formas)
    tabla = poolrel.leer(blob)
    assert poolrel.validar(tabla) == []
    mala = replace(tabla, forma=replace(tabla.forma, count=tabla.forma.count + 1))
    assert poolrel.validar(mala)


def todas_un_strided(formas):
    # el orden es determinista: de menor a mayor stride
    return [f.stride for f in formas] == sorted(f.stride for f in formas)
