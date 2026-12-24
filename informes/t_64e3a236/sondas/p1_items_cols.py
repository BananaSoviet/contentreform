#!/usr/bin/env python3
"""Sonda 1 (solo lectura, 3.0.0): estructura por columnas de #1097 y pistas de grupo.

Lee #1097 (items, 6000 x 56), #4919 (nombres ES) y #4910 (desc ES), y para las
filas con nombre calcula la distribucion de cada byte / u16 de la fila. Busca
columnas con alfabeto pequeno (candidatas a "grupo de contenido", como el +8 de
#1654 que da los grupos 10/11 de especies).

No imprime texto del juego salvo las muestras de nombres que se pidan con --nombres.
"""
from __future__ import annotations

import os
import struct
import sys
from collections import Counter, defaultdict

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)

from pokopia import bases  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def main():
    base = bases.detect_romfs(ROMFS)
    assert base is not None and base.name == "3.0.0", base
    registry.activate("3.0.0")
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    g = lambda i: ktgl.unpack_entry(blob, entries[i], i)  # noqa: E731

    items = g(base.item_table)
    es_idx = LANGS.index("es")
    sp = registry.get(base.text_names_start + es_idx, "3.0.0")
    slots_es = g(base.text_names_start + es_idx)[sp.pool_start:].split(b"\0")
    desc_es = textpool.parse(base.text_desc_start + es_idx, g(base.text_desc_start + es_idx))
    dslots = desc_es.slots(g(base.text_desc_start + es_idx))

    def nombre(ni, slot=0):
        k = 6 * ((ni + 3) - 4) + slot
        if k < 0 or k >= len(slots_es):
            return None
        return slots_es[k].decode("utf-8", "replace")

    stride = base.item_stride
    rows = []
    for r in range(base.item_count):
        f = items[64 + stride * r:64 + stride * (r + 1)]
        ni = u16(f, 34)
        rows.append((r, f, ni))

    con_nombre = [(r, f, ni) for r, f, ni in rows if ni and nombre(ni)]
    con_desc = [(r, f, ni) for r, f, ni in rows if ni < len(dslots) and dslots[ni]]
    print("filas #%d: %d; count %d ver %d" % (base.item_table, len(rows), u32(items, 0), u32(items, 4)))
    print("nameIndex != 0: %d; con nombre ES: %d; nameIndex con desc ES: %d"
          % (sum(1 for _, _, ni in rows if ni), len(con_nombre), len(con_desc)))
    print("slots 0..5 de la fila 1324 (nameIndex %d): %r"
          % (u16(rows[1324][1], 34), [nombre(u16(rows[1324][1], 34), s) for s in range(6)]))

    # columnas byte a byte sobre filas con nombre
    print("\n== columnas byte (filas con nombre ES, n=%d) ==" % len(con_nombre))
    for off in range(stride):
        c = Counter(f[off] for _, f, _ in con_nombre)
        if len(c) <= 24:
            top = ", ".join("%d:%d" % (k, v) for k, v in sorted(c.items()))
            print("  +%02d u8  distintos=%2d  %s" % (off, len(c), top))
        else:
            top = ", ".join("%d:%d" % (k, v) for k, v in c.most_common(6))
            print("  +%02d u8  distintos=%2d  top %s" % (off, len(c), top))

    print("\n== columnas u16 (filas con nombre ES) ==")
    for off in range(0, stride - 1, 2):
        c = Counter(u16(f, off) for _, f, _ in con_nombre)
        if len(c) <= 16:
            top = ", ".join("%d:%d" % (k, v) for k, v in sorted(c.items()))
            print("  +%02d u16 distintos=%2d  %s" % (off, len(c), top))

    # filas que tienen el mismo valor en cada columna candidata: tamanos de grupo
    print("\n== grupos por valor (columnas con <= 12 valores, sobre las 6000 filas) ==")
    for off in range(stride):
        c = Counter(f[off] for _, f, _ in rows)
        if len(c) <= 12 and off in (42, 43, 44, 45, 46, 47):
            print("  +%02d: %s" % (off, dict(sorted(c.items()))))
    for off in (42, 43, 44, 45, 46, 47):
        c = Counter(f[off] for _, f, _ in con_nombre)
        print("  con-nombre +%02d: %s" % (off, dict(sorted(c.items()))))


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


if __name__ == "__main__":
    main()
