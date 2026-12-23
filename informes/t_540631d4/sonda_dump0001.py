#!/usr/bin/env python3
"""t_540631d4 — volcado anotado de la clase 0x0001xxxx (para leer a mano la estructura)."""
import os, struct, sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
from pokopia.container import ktgl
from probe_texto import UNK_LIST, ROMFS

ids = [int(x) for x in sys.argv[1:]] or [11563]
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
for i in ids:
    blob = ktgl.unpack_entry(bin_data, entries[i], i)
    n = len(blob)
    print("=== #%d %d B" % (i, n))
    tope = min(n, 256)
    for off in range(0, tope, 16):
        trozo = blob[off:off + 16]
        hexa = " ".join("%02x" % b for b in trozo)
        ascii_ = "".join(chr(b) if 32 <= b < 127 else "." for b in trozo)
        print("%06x  %-47s  %s" % (off, hexa, ascii_))
    if n > 256:
        print("... cola:")
        for off in range(max(0, n - 64), n, 16):
            trozo = blob[off:off + 16]
            hexa = " ".join("%02x" % b for b in trozo)
            print("%06x  %-47s" % (off, hexa))
