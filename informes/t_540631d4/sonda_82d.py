#!/usr/bin/env python3
"""t_540631d4 — #82: bytes exactos alrededor del fin de la serie y del tramo periodico."""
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
# ultimos 40 u32 pequenos de la serie
print("u32 desde 0x40 (ultimos 24 antes de 0x838):")
for k in range(0x40, 0x838, 4):
    pass
vals = [(o, struct.unpack_from("<I", b, o)[0]) for o in range(0x40, min(len(b) - 3, 0x880), 4)]
for o, v in vals[-30:]:
    print("  %04x  %10d  0x%08x" % (o, v, v))
print("\nbytes 0x828..0x8d0:")
for o in range(0x828, min(len(b), 0x8d0), 16):
    print("  %04x  %s" % (o, b[o:o + 16].hex(" ")))
# donde empieza la cola de 30 00
o = len(b)
while o >= 2 and b[o - 2:o] == b"\x30\x00":
    o -= 2
print("\ncola 30 00: %d repeticiones, desde 0x%x hasta 0x%x (fin %d)" % ((len(b) - o) // 2, o, len(b), len(b)))
print("  antes de la cola:")
for q in range(max(0, o - 64), min(len(b), o + 16), 16):
    print("    %04x  %s" % (q, b[q:q + 16].hex(" ")))
# longitud del tramo periodico
print("\ntramo 0x838..o (%d B):" % (o - 0x838))
seg = b[0x838:o]
for per in range(1, 40):
    if all(seg[j] == seg[j % per] for j in range(len(seg))):
        print("  periodo %d: %s" % (per, seg[:per].hex(" ")))
        break
else:
    print("  sin periodo <= 39")
