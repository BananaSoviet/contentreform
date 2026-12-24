"""Constantes y reglas medidas de los discos (CD de música) de Pokopia 3.0.0.

Fuente única para el guion H0 (`tools/h0/construir_guion_h0.py`) y el builder
(`tools/mixtapes`): lo que se escribe en la fila de `#1097`, en `#537`, en las
filas de `#23` de las listas A/B/C y en los slots de nombre sale de aquí.

Todo está medido en el dump 3.0.0 (informes/t_edf6ef56 y t_f44e3fe5):
  * las 58 filas de disco de `#1097` tienen la MISMA forma (56 B) salvo los
    campos +16, +26, +32, +34, +38 y el triplete de grupo (+42/+45/+48);
  * +26 = FAMILIA_BASE + fila_cabeza; las cabezas cd_visual (u16 +16 y +32
    = 9900, u32 +20 = 0) llevan su sprite `item_<cabeza>` en el atlas de
    iconos; 12 de ellas (3684..3694, 3700) no las usa ningún disco;
  * el grupo de la fila correlaciona 1:1 con las flags de la lista B de `#23`:
    (1,1,0) -> 0x100 (43 discos, srst externo), (10,3,1) -> 0xA00 (10),
    (11,4,2) -> 0xB00 (5); A y C siempre 0xB00;
  * la cola de `#537` son 6 bytes, un byte k por versión (k ∈ 1..4), y el
    resto ceros; k no tiene semántica medida [NP], se elige la moda por
    número de versiones;
  * los slots de nombre son 6 por fila: 0/2 = nombre base, 3/5 = formas con
    prefijo (es/fr "CD ", it "CD con ", en "copy of/copies of <ininameicon>…",
    de "CD mit/CDs mit <ininameicon>…" en 3..5), jp solo 0, zh-TW/kr/zh-CN
    repiten el nombre sin prefijo.
"""
from __future__ import annotations

import struct

FAMILIA_BASE = 11238
PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
FILA_CUE_VACIA = struct.pack("<IHHI", 0, 0, 0, 256)

LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
GRUPO = (1, 1, 0)             # discos con lista B 0x100 (srst externo)
FLAGS_LISTA = {"A": 0xB00, "B": 0x100, "C": 0xB00}
K_POR_NVER = {1: 1, 2: 1, 3: 2}   # moda de los discos vanilla con ese nº de versiones
MAS16_DESDE = 2600            # primer +16 libre >= 2600 (ninguna fila lo usa)
MAS32_DESDE = 7705            # primer +32 libre >= 7705 (el 1o libre es 7779)

#: Celdas del disco H0 del «banco único 3.0.0» firmado (ronda 3, t_a8f6fa17;
#: docs/GUION-BANCO-UNICO-3.0.0.md §tabla): fila 54 de #1097, ordinal 75 de
#: #537, filas 619/620 de #23, nameIndex 158 (texto 161) y cue_id 0xC0FFEE01 y
#: 0xC0FFEE02. Un pack del builder que conviva con el banco en el mismo .pkmod
#: no puede pisarlas: el reparto de `tools/mixtapes/construir.py` las salta y
#: `validar_asignacion` rechaza el plan si alguna se cuela.
BANCO_H0_FILA = 54
BANCO_H0_ORDINAL = 75
BANCO_H0_NAME_INDEX = 158
BANCO_H0_TEXT_ID = 161
BANCO_H0_CUE_ROWS = (619, 620)
BANCO_H0_CUE_IDS = (0xC0FFEE01, 0xC0FFEE02)

NOMBRES_POR_IDIOMA = {
    "jp": ((0, "{n}"),),
    "en": ((0, "{n}"), (2, "{n}"), (3, "copy of <ininameicon>\u201c{n}\u201d"),
           (5, "copies of <ininameicon>\u201c{n}\u201d")),
    "fr": ((0, "{n}"), (2, "{n}"), (3, "CD {n}"), (5, "CD {n}")),
    "it": ((0, "{n}"), (2, "{n}"), (3, "CD con {n}"), (5, "CD con {n}")),
    "de": ((0, "{n}"), (1, "{n}"), (2, "{n}"), (3, "CD mit <ininameicon>{n}"),
           (4, "CD mit <ininameicon>{n}"), (5, "CDs mit <ininameicon>{n}")),
    "es": ((0, "{n}"), (2, "{n}"), (3, "CD {n}"), (5, "CD {n}")),
    "zh-TW": ((0, "{n}"), (2, "{n}"), (3, "{n}"), (5, "{n}")),
    "kr": ((0, "{n}"), (2, "{n}"), (3, "{n}"), (5, "{n}")),
    "zh-CN": ((0, "{n}"), (2, "{n}"), (3, "{n}"), (5, "{n}")),
}


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def cola_ordinario(nver: int) -> bytes:
    """6 bytes de cola de #537: k repetido una vez por version, resto ceros."""
    if nver not in K_POR_NVER:
        raise ValueError("nver fuera de 1..3: %r" % (nver,))
    k = K_POR_NVER[nver]
    return bytes([k] * nver + [0] * (6 - nver))


def nombres_por_slot(base: str) -> list[tuple[str, int, str]]:
    """[(idioma, slot, texto)] con las formas de nombre medidas en vanilla."""
    salida = []
    for lang in LANGS:
        for sl, tpl in NOMBRES_POR_IDIOMA[lang]:
            salida.append((lang, sl, tpl.replace("{n}", base)))
    return salida


def cabezas_cd_visual(items: bytes) -> list[int]:
    """Filas de #1097 con forma de cabeza cd_visual (mismo criterio que inventario)."""
    out = []
    for r in range(6000):
        f = items[64 + 56 * r:64 + 56 * (r + 1)]
        if (u16(f, 26) == FAMILIA_BASE + r and u16(f, 16) == 9900
                and u32(f, 20) == 0 and u16(f, 12) == 0 and u16(f, 32) == 9900
                and f[42] in (1, 10) and f[45] == 0):
            out.append(r)
    return out


def cabezas_sin_discos(items: bytes) -> list[int]:
    """Cabezas cd_visual que ninguna otra fila referencia por +26 (icono propio).

    La propia cabeza cuenta 1 (su +26 apunta a su sprite); sin discos = 1.
    """
    cuenta: dict[int, int] = {}
    for r in range(6000):
        v = u16(items, 64 + 56 * r + 26)
        cuenta[v] = cuenta.get(v, 0) + 1
    return [h for h in cabezas_cd_visual(items) if cuenta.get(FAMILIA_BASE + h, 0) == 1]


def huecos_campo(items: bytes, offset: int, desde: int) -> list[int]:
    """Valores u16 libres (ninguna fila de #1097 los usa) desde `desde`, hasta 9998."""
    usados = {u16(items, 64 + 56 * r + offset) for r in range(6000)}
    return [v for v in range(desde, 9999) if v not in usados]


def fila_disco_nueva(plantilla_fila: bytes, *, mas16: int, mas32: int, head: int,
                     name_index: int, ordinal: int, grupo: tuple[int, int, int] = GRUPO) -> bytes:
    """Fila de #1097 de un disco nuevo: forma común + campos propios."""
    if len(plantilla_fila) != 56:
        raise ValueError("la fila plantilla debe medir 56 B")
    nueva = bytearray(plantilla_fila)
    struct.pack_into("<H", nueva, 16, mas16)
    struct.pack_into("<H", nueva, 26, FAMILIA_BASE + head)
    struct.pack_into("<H", nueva, 32, mas32)
    nueva[42], nueva[45], nueva[48] = grupo
    struct.pack_into("<H", nueva, 34, name_index)
    struct.pack_into("<H", nueva, 38, 256 * ordinal + 6)
    nueva[39] = ordinal
    return bytes(nueva)


def fila_ord_nueva(cue_rows_por_version: list[dict[str, int]]) -> bytes:
    """Fila de #537 (24 B): listas A, B y C de 3 u16 + cola de 6 B."""
    n = len(cue_rows_por_version)
    listas = {k: [v[k] for v in cue_rows_por_version] + [0] * (3 - n) for k in ("A", "B", "C")}
    return struct.pack("<9H", *(listas["A"] + listas["B"] + listas["C"])) + cola_ordinario(n)
