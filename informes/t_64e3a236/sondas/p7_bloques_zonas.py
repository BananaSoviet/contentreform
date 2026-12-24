#!/usr/bin/env python3
"""Sonda 7 (solo lectura, 3.0.0): los bloques de terreno del DLC 1 y donde se usan.

* Catalogo de bloques: u16 +12 de #1097 (1..2046) -> fila (medido en t_739db6cb).
* Recorre la rejilla de cada STGDATnn.BIN de los dos saves de Recompia (copias),
  cuenta celdas por id de bloque (11 bits bajos) y cruza con el catalogo para
  saber que celdas usan filas del grupo 10 (DLC 1), 11 (DLC 2) o 1 (base).
* Lista las filas del grupo 10 que tienen +12 en el catalogo (bloques DLC 1).

No escribe nada. Los ids de bloque no son ids de fila: la correspondencia es la
del campo +12 de #1097.
"""
from __future__ import annotations

import os
import struct
import sys
import zlib
from collections import Counter

import numpy as np

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)

from pokopia.container import ktgl  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
SAVES = [
    "C:/Games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341",
    "C:/Games/switch2/Recompia-0.25.5/save/account/7e1dc468cceac8f4cddfc8811ec5020e",
]
CHUNK_MAP = 0x58571B
GRID = 0x23FFEDC
CHUNK_CELLS = 0x20000
CELL = 3


def cargar_items():
    ents = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    items = ktgl.unpack_entry(blob, ents[1097], 1097)
    sp = None
    # nombres ES: #4919
    for i in (4919,):
        pass
    from pokopia.tables import registry, textpool
    registry.activate("3.0.0")
    names = ktgl.unpack_entry(blob, ents[4919], 4919)
    spec = registry.get(4919, "3.0.0")
    slots = names[spec.pool_start:].split(b"\0")
    desc = ktgl.unpack_entry(blob, ents[4910], 4910)
    dsp = registry.get(4910, "3.0.0")
    dslots = textpool.parse(4910, desc).slots(desc)

    def nombre(ni, slot=0):
        k = 6 * ((ni + 3) - 4) + slot
        if 0 <= k < len(slots):
            return slots[k].decode("utf-8", "replace")
        return ""

    cat = {}   # block_id -> (fila, grupo, nombre)
    sin_bloque = []
    for r in range(6000):
        f = items[64 + 56 * r:64 + 56 * (r + 1)]
        bid = struct.unpack_from("<H", f, 12)[0]
        grp = f[42]
        ni = struct.unpack_from("<H", f, 34)[0]
        if 1 <= bid <= 2046:
            cat[bid] = (r, grp, nombre(ni) if ni else "")
        elif grp == 10 and bid == 0:
            sin_bloque.append(r)
    return items, cat, nombre, dslots


def grp_counts(path):
    raw = open(path, "rb").read()
    version = struct.unpack_from("<I", raw, 4)[0]
    declared = struct.unpack_from("<i", raw, 0x10)[0]
    payload = zlib.decompress(raw[0x124:declared])
    if version != 0x0300018B:
        return version, -1, None
    cmap = np.frombuffer(payload, dtype="<u2", count=4096, offset=CHUNK_MAP)
    used = np.flatnonzero(cmap != 0xFFFF)
    cells = np.frombuffer(payload, dtype=np.uint8, count=len(used) * CHUNK_CELLS * CELL, offset=GRID)
    cells = cells.reshape(-1, CELL)
    bid = cells[:, 0].astype(np.uint16) | ((cells[:, 1].astype(np.uint16) & 0x07) << 8)
    cnt = np.bincount(bid, minlength=2048)
    return version, len(used), cnt


def main():
    items, cat, nombre, dslots = cargar_items()
    grp_cat = Counter(g for _r, g, _n in cat.values())
    print("catalogo de bloques (+12 u16 1..2046): %d ids; por grupo %s" % (len(cat), dict(sorted(grp_cat.items()))))
    g10 = sorted((bid, v) for bid, v in cat.items() if v[1] == 10)
    print("bloques del grupo 10 (DLC 1): %d" % len(g10))
    for bid, (r, g, n) in g10:
        ni = struct.unpack_from("<H", items, 64 + 56 * r + 34)[0]
        desc = dslots[ni].decode("utf-8", "replace")[:70] if ni < len(dslots) and dslots[ni] else ""
        print("   bloque %4d <- fila %4d ni %4d %-34r | %s" % (bid, r, ni, n, desc))
    print("filas grupo 10 sin +12 (no bloque): %d" % sum(1 for r in range(6000)
          if items[64 + 56 * r + 42] == 10 and struct.unpack_from("<H", items, 64 + 56 * r + 12)[0] == 0))

    for save in SAVES:
        print("\n### save", os.path.basename(save))
        for page in ("G00", "B00", "E00"):
            d = os.path.join(save, page)
            if not os.path.isdir(d):
                continue
            for f in sorted(os.listdir(d)):
                if not (f.startswith("STGDAT") and f.endswith(".BIN")):
                    continue
                p = os.path.join(d, f)
                version, nchunks, cnt = grp_counts(p)
                if cnt is None:
                    print("%s/%s  ver %#010x  geometria NO medida (solo 0300018b se lee con las constantes medidas)" % (page, f, version))
                    continue
                tot = int(cnt.sum())
                nz = tot - int(cnt[0])
                por = Counter()
                for bid in np.flatnonzero(cnt):
                    row = cat.get(int(bid))
                    if row is None:
                        por["sin_catalogo"] += int(cnt[bid])
                    else:
                        por[row[1]] += int(cnt[bid])
                d10 = [(int(bid), int(cnt[bid]), cat[int(bid)][2]) for bid in np.flatnonzero(cnt)
                       if int(bid) in cat and cat[int(bid)][1] == 10]
                d10.sort(key=lambda x: -x[1])
                print("%s/%s  ver %#010x chunks %3d celdas %9d no-cero %9d  celdas por grupo %s"
                      % (page, f, version, nchunks, tot, nz, dict(sorted(por.items(), key=lambda kv: str(kv[0])))))
                print("      bloques grupo 10 usados (%d): %s" % (len(d10), d10[:20]))


if __name__ == "__main__":
    main()
