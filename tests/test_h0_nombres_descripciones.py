"""H0 · la ficha nueva debe tener nombre con dos corcheas y descripcion visible.

Fallo de la ronda 2 del banco H0 (firma de Edu): el artefacto mostraba
`♪H0-NUEVO` (sin la corchea de cierre) y la descripcion en blanco. Este test fija
las dos correcciones para que no se repitan:

- el nombre se escribe en los seis slots que A6 demostro (mascara 0x01 en jp,
  0x3F en de, 0x2D en el resto) y **toda cadena escrita contiene ♪...♪**;
- la fila de descripcion lleva el flag `b=1`, que es lo que distinguen las
  1.639 filas con texto del dump de las filas vacias.

Los literales son marcadores propios del kit, no contenido del juego.
"""
from __future__ import annotations

import importlib.util
import os
import struct
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBES = os.path.join(RAIZ, "informes", "t_H0-PRUEBA-D", "probes")
if PROBES not in sys.path:
    sys.path.insert(0, PROBES)

_espec = importlib.util.spec_from_file_location(
    "construir_fila_h0", os.path.join(PROBES, "construir_fila.py"))
gen = importlib.util.module_from_spec(_espec)
assert _espec.loader is not None
_espec.loader.exec_module(gen)

from pokopia.container import read_container, unpack_entry  # noqa: E402

CORCHEA = b"\xe2\x99\xaa"
NOMBRE = "♪H0-NUEVO♪".encode("utf-8")
DESC = b"H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS"
IDIOMAS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
NOMBRES = list(range(4645, 4654))
DESCS = list(range(4636, 4645))
MASCARAS_A6 = {"jp": 0x01, "de": 0x3F}
MASCARAS_A6.update({k: 0x2D for k in IDIOMAS if k not in MASCARAS_A6})
CONTENEDOR = os.path.join(RAIZ, "build", "t_H0-PRUEBA-D", "romfs")
hay_contenedor = os.path.isfile(os.path.join(CONTENEDOR, "LD_C0_R.BIN")) and \
    os.path.isfile(os.path.join(CONTENEDOR, "LI_C0_R.IDX"))


def _slots(blob: bytes, count: int) -> list[bytes]:
    """Lector independiente: una cadena por NUL desde el pool de 32 B/slot."""
    p = 64 + 32 * count + 6
    out: list[bytes] = []
    while len(out) < 6 * count:
        q = blob.find(b"\x00", p)
        if q < 0:
            break
        out.append(blob[p:q])
        p = q + 1
    return out


def _fila_desc(blob: bytes, fila: int) -> tuple[int, bytes]:
    count = struct.unpack_from("<I", blob, 0)[0]
    pool = 64 + 8 * count
    a, b = struct.unpack_from("<II", blob, 64 + 8 * fila)
    txt = blob[pool + (a - 8 * (count - fila)):]
    return b, txt[:txt.index(b"\x00")]


def test_nombre_lleno_tiene_corchea_de_apertura_y_de_cierre():
    assert gen.NOMBRE == NOMBRE
    assert NOMBRE.startswith(CORCHEA) and NOMBRE.endswith(CORCHEA)
    assert NOMBRE.count(CORCHEA) == 2
    assert len(NOMBRE) == 14  # 8 caracteres + 2 × 3 B de la corchea


@pytest.mark.parametrize("lang", IDIOMAS)
def test_los_seis_slots_de_cada_idioma_siguen_a_a6(lang):
    textos = gen.NOMBRE_SLOTS[lang]
    assert len(textos) == 6
    mascara = sum(1 << i for i, t in enumerate(textos) if t)
    assert mascara == MASCARAS_A6[lang]
    for i, t in enumerate(textos):
        if not t:
            continue
        codificado = t.encode("utf-8")
        assert NOMBRE in codificado, (lang, i, t)
        assert codificado.count(CORCHEA) == 2, (lang, i, t)


def test_desc_rebuild_marca_la_fila_y_no_anosla_un_nul_extra():
    """Tabla sintetica de 2001 filas (como el dump): la fila 131 esta vacia."""
    count, fila = 2001, 131
    textos = [b"fila%d" % i if i != fila else b"" for i in range(count)]
    pool = b"\x00".join(textos) + b"\x00"
    blob = bytearray(struct.pack("<II", count, 2) + bytes(56)
                     + bytes(8 * count) + pool)
    offset = 0
    for i in range(count):
        struct.pack_into("<II", blob, 64 + 8 * i,
                         8 * (count - i) + offset, 0)
        offset += len(textos[i]) + 1
    antes = bytes(blob)
    salida = gen.desc_rebuild(antes, fila, DESC)
    assert len(salida) == len(antes) + len(DESC)

    count2 = struct.unpack_from("<I", salida, 0)[0]
    pool2 = 64 + 8 * count2
    for i in range(count2):
        a, b = struct.unpack_from("<II", salida, 64 + 8 * i)
        esperado = DESC if i == fila else textos[i]
        inicio = pool2 + (a - 8 * (count2 - i))
        assert salida[inicio:salida.index(b"\x00", inicio)] == esperado, i
        assert b == (1 if i == fila else 0), (i, b)
    assert salida[-4:] == antes[-4:], "no se sobrescribe la cola de relleno"


@pytest.mark.skipif(not hay_contenedor, reason="sin contenedor derivado H0 en build/")
def test_contenedor_derivado_tiene_nombre_y_descripcion_en_las_9_tablas():
    entradas, datos = read_container(
        os.path.join(CONTENEDOR, "LI_C0_R.IDX"),
        os.path.join(CONTENEDOR, "LD_C0_R.BIN"))
    k = 6 * (131 - 4)
    for lang, e_n, e_d in zip(IDIOMAS, NOMBRES, DESCS):
        bloque = _slots(unpack_entry(datos, entradas[e_n], e_n),
                        struct.unpack_from("<I", unpack_entry(
                            datos, entradas[e_n], e_n), 0)[0])[k:k + 6]
        assert bloque == [t.encode("utf-8") for t in gen.NOMBRE_SLOTS[lang]], lang
        for t in bloque:
            assert not t or (NOMBRE in t and t.count(CORCHEA) == 2), (lang, t)
        b, texto = _fila_desc(unpack_entry(datos, entradas[e_d], e_d), 131)
        assert texto == DESC, lang
        assert b == 1, (lang, b)
