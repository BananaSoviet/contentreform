#!/usr/bin/env python3
"""t_540631d4 — volcado legible de la cola de #11434 y #82 por registros de 6 B/u32."""
import os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def hexdump(b, d0, d1):
    for o in range(d0, min(d1, len(b)), 16):
        print("  %06x  %s" % (o, b[o:o + 16].hex(" ")))


for i in [int(x) for x in sys.argv[1:]] or [11434]:
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    print("=== #%d %d B" % (i, len(b)))
    print("  cabecera:", b[:4].hex(" "), "| w0 =", struct.unpack_from("<I", b, 0)[0])
    # 6-byte desde 0x392
    for d in (0x392, 0x394, 0x396, 0x398):
        recs = []
        for o in range(d, min(len(b), d + 6 * 60), 6):
            if o + 6 <= len(b):
                recs.append(struct.unpack_from("<HHH", b, o))
        print("  desde %#x: %s" % (d, recs[:30]))
    hexdump(b, 0x380, 0x410)
    hexdump(b, len(b) - 96, len(b))
