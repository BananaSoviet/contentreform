#!/usr/bin/env python3
"""t_540631d4 — agrupa en registros de N B desde un offset dado y busca donde rompe."""
import os, struct, sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
from pokopia.container import ktgl
from probe_texto import ROMFS

ids = [int(x) for x in sys.argv[1].split(",")]
desde = int(sys.argv[2]) if len(sys.argv) > 2 else 4
rec = int(sys.argv[3]) if len(sys.argv) > 3 else 10
maximos = int(sys.argv[4]) if len(sys.argv) > 4 else 60
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
for i in ids:
    blob = ktgl.unpack_entry(bin_data, entries[i], i)
    n = len(blob)
    print("=== #%d %d B | desde %d, registro %d | (n-%d)%%%d = %d" % (
        i, n, desde, rec, desde, rec, (n - desde) % rec))
    for k in range(maximos):
        o = desde + k * rec
        if o + rec > n:
            break
        t = blob[o:o + rec]
        print("%3d %08x  %-36s  %s" % (k, o, t.hex(), " ".join(
            "%d" % b for b in t)))
