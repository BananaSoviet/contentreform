"""Lote E · localización del diálogo y de los nombres de especialidad.

Los textos inventados de los tests sintéticos son inventados: ni una cadena del
juego entra en el repo (CANON regla 7 / D-020). Los tests con dump se saltan si
no está configurado, con el mismo criterio que `test_container_roundtrip.py`.

Fuentes medidas: `wiki/pokopia/TEXTO-LARGO.md` del vault §esquema y
§nueve idiomas, `especialidades.md` §familia `#5077`–`#5085`, y el criterio
estricto de `informes/censo-enchufes/probes/t_2097af8d/medir_capas.py`.
En 3.0.0 el diálogo medido es `#3456`–`#3464` (391 filas, 371 con texto) y la
familia 64×33 de especialidades no reaparece: se salta declarado, sin inventar.
"""

from __future__ import annotations

import hashlib
import os
import struct

import pytest

from pokopia import bases, paths
from pokopia.container import read_container, unpack_entry
from pokopia.tables import textpool

ROM = paths.configured_romfs()
IDX = os.path.join(ROM, paths.IDX_NAME)
BIN = os.path.join(ROM, paths.BIN_NAME)
HAY_DUMP = os.path.isfile(IDX) and os.path.isfile(BIN)
necesita_dump = pytest.mark.skipif(not HAY_DUMP, reason="sin dump del juego")

_B = bases.current()
if _B.name == "3.0.0":
    FAMILIA_DIALOGO = tuple(range(3456, 3465))
    DIALOGO_NE = 371
    DIALOGO_SHA_IDX = 3461
    SHA_DIALOGO = "0d896dbd5d0c70684aebb229800d07e43d365655a5c8f5aec070d8cd1fe1ad8a"
    DIALOGO_CITADO = (2238, 2400, 4533, 5154, 5172, 5181, 5190)
    MACRO_ALL5 = 5436
    FAMILIA_ESPECIALIDAD = ()
    ESPERADO_MACROS = {
        2530: {"$cname(": 36},
        5454: {"$cname(": 16},
        5436: {"$cname(": 21, "$hatname(": 5},
    }
else:
    FAMILIA_DIALOGO = tuple(range(3250, 3259))
    DIALOGO_NE = 370
    DIALOGO_SHA_IDX = 3255
    SHA_DIALOGO = "ba78c5d5380187d26e631f70e5b3eaf50141449ac626a6b29aad35ff78cd755f"
    DIALOGO_CITADO = (2238, 2400, 4533, 5154, 5172, 5181, 5190, 1910, 1913)
    MACRO_ALL5 = 5154
    FAMILIA_ESPECIALIDAD = tuple(range(5077, 5086))
    ESPERADO_MACROS = {
        5154: {"$cname(": 16},
        5172: {"$cname(": 15},
        5190: {"$cname(": 95, "$hatname(": 21},
    }


def tabla_sintetica(textos: list[bytes], cola: int = 0) -> bytes:
    """Payload con el esquema medido; textos inventados, en orden de fila."""
    pool = b"".join(t + b"\x00" for t in textos) + b"\x00" * cola
    inicios: list[int] = []
    pos = 0
    for texto in textos:
        inicios.append(pos)
        pos += len(texto) + 1
    count = len(textos)
    registro = bytearray()
    for fila, inicio in enumerate(inicios):
        registro += struct.pack("<II", inicio + 8 * (count - fila), fila)
    cabeza = struct.pack("<II", count, 2) + b"\x00" * 56
    return cabeza + bytes(registro) + pool


# ---------------------------------------------------------------------------
# Sintéticos: fallan antes de escribir el módulo, pasan después
# ---------------------------------------------------------------------------

def test_tabla_sintetica_detecta_y_recupera_filas():
    textos = [b"ALFA-INVENTADO", b"", b"BETA-INVENTADO", b"GAMMA"]
    blob = tabla_sintetica(textos)
    tabla = textpool.es_tabla(blob, index=7)
    assert tabla is not None
    assert textpool.validar(tabla, blob) == []
    assert tabla.slots(blob) == textos
    assert tabla.starts(blob) == [0, 15, 16, 31]
    assert 7 == tabla.index


def test_offset_directo_no_cuadra():
    """El campo `a` no es un offset: usarlo tal cual rompe la contigüidad."""
    blob = bytearray(tabla_sintetica([b"UNO", b"DOS", b"TRES"]))
    struct.pack_into("<I", blob, 64, 0)      # a[0] = inicio real, no 0 + 8*3
    assert textpool.es_tabla(bytes(blob)) is None


def test_rechaza_version_cola_y_utf8_invalido():
    base = tabla_sintetica([b"UNO", b"DOS", b"TRES"])
    assert textpool.es_tabla(base) is not None
    version = bytearray(base)
    struct.pack_into("<I", version, 4, 3)
    assert textpool.es_tabla(bytes(version)) is None
    assert textpool.es_tabla(tabla_sintetica([b"UNO", b"DOS"], cola=17)) is None
    assert textpool.es_tabla(tabla_sintetica([b"UNO", b"\xff\xfe", b"TRES"])) is None


def test_parse_no_acepta_cabecera_de_otra_geometria():
    blob = struct.pack("<II", 3, 2) + b"\x00" * 56 + b"x" * 23
    with pytest.raises(textpool.PoolError):
        textpool.parse(0, blob)


def test_contar_macros_no_devuelve_texto():
    blob = tabla_sintetica([b"$spwname(1) y $hatname(3)", b"DOS"])
    tabla = textpool.es_tabla(blob)
    assert tabla is not None
    conteos = textpool.contar_macros(tabla, blob, ("$spwname(", "$hatname("))
    assert conteos == {"$spwname(": 1, "$hatname(": 1}


def test_contar_macros_cuenta_sufijos():
    """`$nombre;N(` cuenta como uso de `$nombre(` (falla con count literal)."""
    blob = tabla_sintetica([
        b"$cname(1) $cname;0(2) $cname;2(3)",
        b"$hatname(4) y $hatname;0(5)",
    ])
    tabla = textpool.es_tabla(blob)
    assert tabla is not None
    conteos = textpool.contar_macros(tabla, blob, ("$cname(", "$hatname("))
    assert conteos == {"$cname(": 3, "$hatname(": 2}


# ---------------------------------------------------------------------------
# Dump real: regiones localizadas, sin imprimir ni guardar texto del juego
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def contenedor():
    entries, data = read_container(IDX, BIN)
    return entries, data


@necesita_dump
def test_familia_de_dialogo_3250_3258(contenedor):
    entries, data = contenedor
    for indice in FAMILIA_DIALOGO:
        blob = unpack_entry(data, entries[indice])
        tabla = textpool.es_tabla(blob, index=indice)
        assert tabla is not None, "entrada #%d no cuadra" % indice
        assert textpool.validar(tabla, blob) == []
        assert (tabla.count, tabla.version) == (391, 2)
        assert len(tabla.slots(blob)) == 391
        assert sum(1 for s in tabla.slots(blob) if s) == DIALOGO_NE
    es = unpack_entry(data, entries[DIALOGO_SHA_IDX])
    assert hashlib.sha256(es).hexdigest() == SHA_DIALOGO


@necesita_dump
def test_dialogo_citado_en_el_vault_tiene_macros(contenedor):
    entries, data = contenedor
    for indice in DIALOGO_CITADO:
        blob = unpack_entry(data, entries[indice])
        tabla = textpool.es_tabla(blob, index=indice)
        assert tabla is not None, "entrada #%d no cuadra" % indice
        assert textpool.validar(tabla, blob) == []
    es5154 = unpack_entry(data, entries[MACRO_ALL5])
    t5154 = textpool.parse(MACRO_ALL5, es5154)
    conteos = textpool.contar_macros(
        t5154, es5154, ("$spwname(", "$spwfull(", "$hatname(", "$cname(", "$ifull("))
    assert all(conteos[k] > 0 for k in conteos)


@necesita_dump
@pytest.mark.skipif(_B.name != "2.0.1a",
                    reason="la familia 64×33 de 2.0.1a (#5077–#5085) no reaparece en 3.0.0; sin equivalencia medida")
def test_familia_de_nombres_de_especialidad(contenedor):
    entries, data = contenedor
    for indice in FAMILIA_ESPECIALIDAD:
        blob = unpack_entry(data, entries[indice])
        tabla = textpool.es_tabla(blob, index=indice)
        assert tabla is not None, "entrada #%d no cuadra" % indice
        assert textpool.validar(tabla, blob) == []
        assert (tabla.count, tabla.version) == (64, 2)
        assert sum(1 for s in tabla.slots(blob) if s) == 33


@necesita_dump
def test_contar_macros_reproduce_valores_del_informe(contenedor):
    """Los recuentos medidos en la base activa salen del helper del kit."""
    entries, data = contenedor
    for indice, valores in ESPERADO_MACROS.items():
        blob = unpack_entry(data, entries[indice])
        tabla = textpool.parse(indice, blob)
        assert textpool.contar_macros(tabla, blob, tuple(valores)) == valores
