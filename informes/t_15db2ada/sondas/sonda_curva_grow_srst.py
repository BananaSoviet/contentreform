#!/usr/bin/env python3
"""t_15db2ada sonda 3 — hasta donde llega el banco 0x3a160928 CON route="grow" y el srst.

1) Curva con N clones del donante 0x0EF35FB0 (mismo experimento que la sonda 1)
   pero con N hasta 800: cuanto excede el payload comprimido a la ranura
   (19.180 B) -> desplazamiento que aplicaria `fdata.inject(route="grow")`.
2) Cupo del srst 0x272c6efb: bytes de audio por segundo medidos en sus 145
   pistas y cuanto sitio queda hasta el tope u32 `size_in_container` (4 GiB).
Solo lectura del dump.
"""
from __future__ import annotations

import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata, snd, srst  # noqa: E402

ROMFS = os.environ.get("ROMFS", r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
BASE = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE")
FDATA = os.path.join(BASE, "0x05d525ae.fdata")
SRST = os.path.join(BASE, "data", "0x272c6efb.file")
BANCO = 0x3A160928
DONANTE_SID = 0x0EF35FB0
U32 = 0xFFFFFFFF


def _u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def cupo_srst():
    s, datos = srst.read(SRST)
    dur = sum(t.num_samples / float(t.sample_rate) for t in s.tracks)
    audio = sum(t.data_size for t in s.tracks)
    total = os.path.getsize(SRST)
    b_s = audio / dur if dur else 0
    libre = U32 - total
    print("== srst 0x272c6efb ==")
    print("fichero %d B ; pistas %d ; duracion total %.1f s (%.2f h) ; audio %d B"
          % (total, len(s.tracks), dur, dur / 3600.0, audio))
    print("bytes de audio por segundo: %.1f B/s (%.1f kbps)" % (b_s, b_s * 8 / 1000.0))
    print("tamano medio por pista: %.0f B ; duracion media %.1f s"
          % (audio / len(s.tracks), dur / len(s.tracks)))
    print("tope u32 size_in_container: %d B -> libre %.0f B (%.2f GB)"
          % (U32, libre, libre / 1e9))
    print("pistas de 180 s que caben en ese libre: %d" % (libre / (b_s * 180) if b_s else 0))
    print("pistas de 360 s que caben en ese libre: %d" % (libre / (b_s * 360) if b_s else 0))
    hor = libre / b_s / 3600.0
    print("horas de audio que caben en ese libre: %.1f h" % hor)
    print("payload_size u64 en cabecera: %d ; claves del prefijo: %d B (offset al KTSR)"
          % (s.payload_size, s.prefix))
    return b_s, libre


def curva():
    ent = fdata.find_entry(FDATA, BANCO)
    banco = fdata.read_entry_from(FDATA, ent)
    b = snd.parse(banco)
    bodies0 = [banco[c.offset:c.end] for c in b.chunks]
    donor = next(s for s in b.streams if s.sound_id == DONANTE_SID)
    sc0 = banco[donor.chunk_offset:donor.chunk_offset + donor.chunk_size]
    cfg = next(c for c in b.chunks if c.type == 0xBD888C36 and _u32(banco, c.offset + 8) == DONANTE_SID)
    cc0 = banco[cfg.offset:cfg.end]
    hoff_rel = donor.header_offset - donor.chunk_offset
    pat = struct.pack("<I", DONANTE_SID)
    ranura = ent.compressed_size
    print("\n== curva del banco 0x%08X con route=grow (ranura %d B, entry_size %d) =="
          % (BANCO, ranura, ent.entry_size))
    print("   N      raw   lvl9   exceso_vs_ranura   banco_final   desplazamiento_aprox")
    bodies = list(bodies0)
    ns = [0, 1, 17, 18, 25, 30, 60, 120, 240, 423, 600, 800]
    for n in range(1, max(ns) + 1):
        cid = 0xC0FFEE00 + n
        sc = bytearray(sc0)
        struct.pack_into("<I", sc, 0x08, cid)
        nm = ("GBS_MIX_D%02dV%d_%03d" % (n % 100, n % 3 + 1, n % 1000))[:22].encode()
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
        for k in [k for k in range(len(cc) - 3) if cc[k:k + 4] == pat]:
            cc[k:k + 4] = struct.pack("<I", cid)
        bodies += [bytes(cc), bytes(sc)]
        if n in ns:
            payload = snd.assemble(banco, bodies)
            s9 = fdata.chunked_size(payload, level=9)
            exceso = max(0, s9 - ranura)
            # la ranura crece hasta el blob; entry_size = 0x30 + meta (8) + comprimido
            # y se alinea a 16 -> desplazamiento = fin_nuevo - fin_viejo (ambos alineados)
            entry_size = 0x30 + ent.metadata_size + max(ranura, s9)
            fin_viejo = ent.offset + ent.entry_size
            fin_nuevo = (ent.offset + entry_size + 15) & ~15
            print("%4d %8d %7d %+10d %14d %14d"
                  % (n, len(payload), s9, s9 - ranura, entry_size, fin_nuevo - fin_viejo))


if __name__ == "__main__":
    cupo_srst()
    curva()
