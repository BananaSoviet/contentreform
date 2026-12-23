#!/usr/bin/env python3
"""t_540631d4 — volcado completo de las entradas pequenas de la clase 0x0001xxxx."""
import csv, os, struct, sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import UNK_LIST, ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
ids = [int(r["id"]) for r in filas if r["cat"] == "clase 0x0001xxxx"]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}
orden = sorted(ids, key=lambda i: len(blobs[i]))
print("menores:")
for i in orden[:6]:
    print("  #%d %d B" % (i, len(blobs[i])))
print("mayores:")
for i in orden[-3:]:
    print("  #%d %d B" % (i, len(blobs[i])))

# hexdump completo de las 6 menores
for i in orden[:6]:
    b = blobs[i]
    print("=== #%d %d B" % (i, len(b)))
    for o in range(0, len(b), 10):
        print("  %04x  %s" % (o, b[o:o + 10].hex(" ")))
