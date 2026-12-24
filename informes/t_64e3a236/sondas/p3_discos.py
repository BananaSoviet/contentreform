#!/usr/bin/env python3
"""Sonda 3 (solo lectura): los discos de musica en 3.0.0 y su grupo +42.

Lista los discos (fila #1097 cuyo +39 es ordinal con fila en #537), su nombre ES,
grupo +42, ordinal, filas #23, duraciones y set de #1227. Tambien lista las filas
de #23 con cue_id != 0 que ningun disco usa.
"""
from __future__ import annotations

import os
import struct
import sys

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)

from tools.mixtapes.inventario import Inventario  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")


def main():
    inv = Inventario(ROMFS)
    print("base", inv.base_name, "discos", len(inv.discos))
    # nombre ES + grupo de la fila
    from pokopia.container import ktgl
    from pokopia.tables import registry
    reg = registry.get(1097, "3.0.0")
    ents = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    items = ktgl.unpack_entry(blob, ents[1097], 1097)
    stride = reg.stride
    print("%-5s %-3s %-4s %-22s %-5s %-5s %-4s %-9s %s" % ("fila", "ord", "grp", "nombre_es", "+45", "+46", "+47", "estatico", "grupos69"))
    import collections
    por_grupo = collections.Counter()
    for d in sorted(inv.discos, key=lambda x: x.row):
        f = items[64 + stride * d.row:64 + stride * (d.row + 1)]
        por_grupo[f[42]] += 1
        print("%-5d %-3d %-4d %-30r %-5d %-5d %-4d %-9s %s"
              % (d.row, d.ordinal, f[42], d.nombre_es, f[45], f[46], f[47], d.estatico, d.grupos_69))
    print("discos por grupo +42:", dict(por_grupo))
    print("discos estaticos:", [(d.row, d.nombre_es) for d in inv.discos if d.estatico])
    usados = sorted({cr for d in inv.discos for cr in d.cue_rows})
    cues = inv.blobs[23]
    no_usados = [r for r in range(inv.cues_count)
                 if struct.unpack_from("<I", cues, 64 + 12 * r)[0] != 0 and r not in usados]
    print("filas #23 con cue != 0: %d; usadas por discos: %d; sin disco: %d"
          % (sum(1 for r in range(inv.cues_count) if struct.unpack_from("<I", cues, 64 + 12 * r)[0] != 0),
             len(usados), len(no_usados)))
    print("filas #23 sin disco:", no_usados[:40])
    for r in no_usados[:40]:
        cid, dur, loop, flags = struct.unpack_from("<IHHI", cues, 64 + 12 * r)
        print("   #23 fila %4d cue 0x%08X dur %3d loop %3d flags 0x%X" % (r, cid, dur, loop, flags))


if __name__ == "__main__":
    main()
