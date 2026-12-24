#!/usr/bin/env python3
"""Sonda 5b (solo lectura, 3.0.0): los cue_id de los discos del DLC 1 contra los
bancos de audio de 0x05d525ae.fdata.

Lee los 5 bancos del .fdata (name_hash 0xb02fe669, 0x1e474a88, 0x3a160928,
0x38602648, 0x0a00e0e7) y busca el sound_id de cada fila #23 de los 58 discos.
"""
from __future__ import annotations

import os
import struct
import sys

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)

from pokopia import fdata, snd  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from tools.mixtapes.inventario import cargar  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
FDATA = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x05d525ae.fdata")
BANCOS = (0xB02FE669, 0x1E474A88, 0x3A160928, 0x38602648, 0x0A00E0E7)


def main():
    inv = cargar(ROMFS)
    ents = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    items = ktgl.unpack_entry(blob, ents[1097], 1097)
    t23 = ktgl.unpack_entry(blob, ents[23], 23)

    ids = {}
    for h in BANCOS:
        try:
            e = fdata.find_entry(FDATA, h)
        except Exception as exc:  # noqa: BLE001
            print("banco 0x%08x: no encontrado (%s)" % (h, exc))
            continue
        payload = fdata.read_entry_from(FDATA, e)
        bank = snd.parse(payload)
        ids[h] = {s.sound_id: (s.index, s.duration, s.external, s.codec) for s in bank.streams}
        print("banco 0x%08x: %d streams, %d ids, externos %d"
              % (h, len(bank.streams), len(ids[h]), sum(1 for v in ids[h].values() if v[2])))

    tot = 0
    en_banco = 0
    for d in inv.discos:
        f = items[64 + 56 * d.row:64 + 56 * (d.row + 1)]
        grp = f[42]
        for cr in d.cue_rows:
            cid, dur, loop, flags = struct.unpack_from("<IHHI", t23, 64 + 12 * cr)
            if cid == 0:
                continue
            tot += 1
            hit = [(h, v) for h, m in ids.items() for sid, v in m.items() if sid == cid]
            if hit:
                en_banco += 1
            if grp == 10:
                print("grupo 10 fila %d cue r%-4d 0x%08X flags 0x%04X dur %3d -> %s"
                      % (d.row, cr, cid, flags, dur,
                         ", ".join("banco 0x%08X stream %d %.1fs external=%s %s" % (h, v[0], v[1], v[2], v[3])
                                   for h, v in hit) or "NO ENCONTRADO"))
    print("cues de los 58 discos: %d; con sound_id en algun banco: %d" % (tot, en_banco))
    # por grupo
    for grp in (1, 10, 11):
        n = k = 0
        for d in inv.discos:
            f = items[64 + 56 * d.row:64 + 56 * (d.row + 1)]
            if f[42] != grp:
                continue
            for cr in d.cue_rows:
                cid = struct.unpack_from("<I", t23, 64 + 12 * cr)[0]
                if cid == 0:
                    continue
                n += 1
                k += any(sid == cid for m in ids.values() for sid in m)
        print("  grupo %2d: %d cues, %d en banco" % (grp, n, k))
    # bancos por flag de las filas de disco
    import collections
    fl = collections.Counter()
    for d in inv.discos:
        for cr in d.cue_rows:
            fl[struct.unpack_from("<H", t23, 64 + 12 * cr + 8)[0]] += 1
    print("flags de #23 en filas de disco:", {("0x%04X" % k): v for k, v in sorted(fl.items())})


if __name__ == "__main__":
    main()
