#!/usr/bin/env python3
"""t_540631d4 — #82: tramo 0x838..0xc68 en u32 y float32."""
import os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
i = int(sys.argv[1]) if len(sys.argv) > 1 else 82
b = ktgl.unpack_entry(bin_data, entries[i], i)
print("=== #%d %d B" % (i, len(b)))
print("primeros 0x40:")
for o in range(0, 0x40, 16):
    print("  %06x  %s" % (o, b[o:o + 16].hex(" ")))
o = 0x838
vals = [struct.unpack_from("<I", b, o + 4 * k)[0] for k in range((len(b) - o) // 4)]
print("desde 0x838, %d u32:" % len(vals))
for k in range(0, min(len(vals), 280), 8):
    print("  +%3d  %s" % (k, " ".join("%08x" % v for v in vals[k:k + 8])))
fl = struct.unpack_from("<%df" % ((len(b) - o) // 4), b, o)
print("como float32 primeros 40:", [round(x, 4) for x in fl[:40]])
print("distintos u32 en el tramo:", len(set(vals)))
