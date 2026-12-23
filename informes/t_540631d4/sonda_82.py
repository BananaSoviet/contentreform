#!/usr/bin/env python3
"""t_540631d4 — detalle de #82 (hex:33000000, 3176 B): donde acaba la serie."""
import os, struct, sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def ver(i):
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    print("=== #%d %d B" % (i, len(b)))
    o = 0x40
    prev = None
    while o + 4 <= len(b):
        v = struct.unpack_from("<I", b, o)[0]
        if prev is not None and v >= prev:
            break
        prev = v
        o += 4
    print("serie u32 desde 0x40: %d valores, termina en 0x%x (ult=%s)" % (
        (o - 0x40) // 4, o, prev))
    for q in range(max(0, o - 32), min(len(b), o + 96), 16):
        print("  %06x  %s  %s" % (q, b[q:q + 16].hex(" "),
                                  "".join(chr(c) if 32 <= c < 127 else "." for c in b[q:q + 16])))
    print("  resto de 0x%x a final: %d B" % (o, len(b) - o))
    # como u16
    us = struct.unpack_from("<%dH" % ((len(b) - o) // 2), b, o)
    from collections import Counter
    print("  u16:", Counter(us).most_common(8))
    # como u32
    print("  primeros 16 u16 tras o:", list(us[:16]))


for i in (82, 152, 11434):
    ver(i)
