#!/usr/bin/env python3
"""t_540631d4 — lista de tamanos de la clase 0x0001xxxx (para escoger muestras)."""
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
tam = [(i, len(blobs[i])) for i in orden]
print("tamanos (id, B):")
for j in range(0, len(tam), 6):
    print("  " + "  ".join("%5d:%6d" % t for t in tam[j:j + 6]))
