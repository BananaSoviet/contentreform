# -*- coding: utf-8 -*-
"""Carga comun de las sondas de t_59942542 (solo lectura).

Expone:
  rows3  -> 6000 filas de 56 B de #1097 (3.0.0)
  rows2  -> 4600 filas de 68 B de #983 (2.0.1a)
  raw3, raw2
  f3(row, off) u16 ; b3(row, off) u8
  nombres_ok(lang) -> set de nameIndex (ni) con nombre no vacio en el slot singular
  desc_ok(lang)    -> set de filas (nameIndex) con descripcion no vacia
  NOMBRES_IDX: idioma -> entrada (4914+i en 3.0.0 / 4645+i en 2.0.1a)
  DESC_IDX: idioma -> entrada (4905+i en 3.0.0 / 4636+i en 2.0.1a)
"""
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
for p in (AQUI, RAIZ):
    if p not in sys.path:
        sys.path.insert(0, p)

from pokopia.container import read_container, unpack_entry  # noqa: E402
from pokopia import tables  # noqa: E402
from rutas import R2, R3  # noqa: E402

LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")


def load(romfs, idx, stride, count):
    e, d = read_container(os.path.join(romfs, "LI_C0_R.IDX"), os.path.join(romfs, "LD_C0_R.BIN"))
    raw = unpack_entry(d, e[idx], index=idx)
    return raw, [raw[64 + stride * r:64 + stride * (r + 1)] for r in range(count)], e, d


raw3, rows3, E3, D3 = load(R3, 1097, 56, 6000)
raw2, rows2, E2, D2 = load(R2, 983, 68, 4600)


def g3(i):
    return unpack_entry(D3, E3[i], index=i)


def g2(i):
    return unpack_entry(D2, E2[i], index=i)


def f3(row, off):
    return struct.unpack_from("<H", row, off)[0]


def f2(row, off):
    return struct.unpack_from("<H", row, off)[0]


def u32(row, off):
    return struct.unpack_from("<I", row, off)[0]


def _slots_nombres(blob, spec):
    """Slots de la tabla de nombres (kind=text): chunks NUL desde pool_start."""
    slots, _term = tables.parse_pool(spec, blob)
    return slots, spec.count


def nombres3(lang):
    i = LANGS.index(lang)
    blob = g3(4914 + i)
    spec = tables.get(4914 + i, "3.0.0")
    slots, count = _slots_nombres(blob, spec)
    ok = set()
    for r in range(4, count + 4):
        k = 6 * (r - 4)
        if k < len(slots) and slots[k].strip():
            ok.add(r - 3)          # nameIndex = id - 3
    return ok, slots, count


def descs3(lang):
    i = LANGS.index(lang)
    blob = g3(4905 + i)
    spec = tables.get(4905 + i, "3.0.0")
    rows, _ok = tables.parse_textpool(spec, blob)
    ok = {r for r, b in enumerate(rows) if b.strip()}
    return ok, rows


# --- lectura interna de textos (solo para diagnosis; no se copia a informes) ---
_TXT = {}


def texto_es(r):
    """(nombre, descripcion) de la fila r en ES; cadena vacia si no hay."""
    if not _TXT:
        _TXT["nok"], _TXT["nslots"], _ = nombres3("es")
        _TXT["dok"], _TXT["drows"] = descs3("es")
    ni = f3(rows3[r], 34)
    nom = desc = ""
    if ni:
        k = 6 * (ni + 3 - 4)
        if 0 <= k < len(_TXT["nslots"]) and _TXT["nslots"][k]:
            nom = _TXT["nslots"][k].decode("utf-8", "replace")
        if 0 <= ni < len(_TXT["drows"]) and _TXT["drows"][ni]:
            desc = _TXT["drows"][ni].decode("utf-8", "replace")
    return nom, desc
