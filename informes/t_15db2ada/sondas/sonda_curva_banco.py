#!/usr/bin/env python3
"""t_15db2ada sonda 1 — curva de compresion del banco 0x3a160928 vs streams nuevos.

Parte del payload real del banco (121.520 B, 145 streams) y le anade N clones del
donante externo 0x0EF35FB0 (par cfg+sound) con cue_id/nombre nuevos. Mide el tamano
comprimido del payload resultante con chunked_size a nivel 6 y 9, y compara con la
ranura (compressed_size = 19.180). Solo lectura del dump.
"""
from __future__ import annotations

import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata, snd  # noqa: E402

ROMFS = os.environ.get("ROMFS", r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
FDATA = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x05d525ae.fdata")
BANCO = 0x3A160928
DONANTE_SID = 0x0EF35FB0


def _u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def main():
    ent = fdata.find_entry(FDATA, BANCO)
    banco = fdata.read_entry_from(FDATA, ent)
    b = snd.parse(banco)
    print("banco 0x%08X: payload %d B; streams %d chunks %d audio_id 0x%08X"
          % (BANCO, len(banco), len(b.streams), len(b.chunks), b.audio_id))
    print("ranura: compressed_size %d  entry_size %d  metadata %d  flags 0x%08X"
          % (ent.compressed_size, ent.entry_size, ent.metadata_size, ent.flags))
    for lvl in (6, 9):
        print("payload actual: chunked_size nivel %d = %d -> hueco %+d"
              % (lvl, fdata.chunked_size(banco, level=lvl), ent.compressed_size - fdata.chunked_size(banco, level=lvl)))

    bodies0 = [banco[c.offset:c.end] for c in b.chunks]
    donor = next(s for s in b.streams if s.sound_id == DONANTE_SID)
    print("donante 0x%08X: chunk_off 0x%x chunk_size 0x%x external %s header_off_rel 0x%x name %r"
          % (donor.sound_id, donor.chunk_offset, donor.chunk_size, donor.external,
             donor.header_offset - donor.chunk_offset, donor.name))
    sc0 = banco[donor.chunk_offset:donor.chunk_offset + donor.chunk_size]
    cfg = next(c for c in b.chunks if c.type == 0xBD888C36 and _u32(banco, c.offset + 8) == DONANTE_SID)
    cc0 = banco[cfg.offset:cfg.end]
    hoff_rel = donor.header_offset - donor.chunk_offset
    pat = struct.pack("<I", DONANTE_SID)

    bodies = list(bodies0)
    print("\n N   raw      lvl6   hueco6   lvl9   hueco9")
    for n in range(0, 41):
        if n:
            cid = 0xC0FFEE00 + n
            sc = bytearray(sc0)
            struct.pack_into("<I", sc, 0x08, cid)
            # nombre de 22 B en claro dentro del chunk (el cifrado no cambia el tamano)
            nm = ("BGM_T%03d_%03d_000_0000" % (n, n))[:22].encode()
            sc[0x1C:0x1C + 22] = nm + b"x" * (22 - len(nm))
            struct.pack_into("<I", sc, hoff_rel + 0x0C, 2)
            struct.pack_into("<I", sc, hoff_rel + 0x18, 48000)
            struct.pack_into("<I", sc, hoff_rel + 0x1C, 10000000 + n)
            struct.pack_into("<i", sc, hoff_rel + 0x20, 0)
            struct.pack_into("<I", sc, hoff_rel + 0x24, 0)
            struct.pack_into("<I", sc, hoff_rel + 0x34, 0x100000 + n * 4096)
            struct.pack_into("<I", sc, hoff_rel + 0x38, 4096)
            struct.pack_into("<I", sc, hoff_rel + 0x48, 4096)
            cc = bytearray(cc0)
            pos = [k for k in range(len(cc) - 3) if cc[k:k + 4] == pat]
            for k in pos:
                cc[k:k + 4] = struct.pack("<I", cid)
            bodies += [bytes(cc), bytes(sc)]
        payload = snd.assemble(banco, bodies)
        s6 = fdata.chunked_size(payload, level=6)
        s9 = fdata.chunked_size(payload, level=9)
        print("%3d %7d %8d %+7d %8d %+7d" % (n, len(payload), s6, ent.compressed_size - s6,
                                             s9, ent.compressed_size - s9))


if __name__ == "__main__":
    main()
