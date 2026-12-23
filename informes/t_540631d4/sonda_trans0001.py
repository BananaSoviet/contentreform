#!/usr/bin/env python3
"""t_540631d4 — transicion de la corrida de registros de 10 B (clase 0x0001xxxx)."""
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

def volcar(b, d0, d1):
    for o in range(d0, min(d1, len(b)), 10):
        t = b[o:o + 10]
        print("   %06x  %-30s  %s" % (o, t.hex(), " ".join("%3d" % x for x in t)))

for i in (11563, 11322, 11567):
    b = blobs[i]
    n = len(b)
    k = 0
    while 4 + (k + 1) * 10 <= n:
        if struct.unpack_from("<H", b, 4 + k * 10 + 8)[0] != 0:
            break
        k += 1
    p = 4 + k * 10
    print("=== #%d n=%d: corrida %d regs -> pos %d; restantes %d (%%10=%d, %%6=%d, %%2=%d)" % (
        i, n, k, p, n - p, (n - p) % 10, (n - p) % 6, (n - p) % 2))
    volcar(b, max(4, p - 30), min(n, p + 90))
