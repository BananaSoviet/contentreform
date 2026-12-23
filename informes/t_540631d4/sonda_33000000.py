#!/usr/bin/env python3
"""t_540631d4 — analisis de hex:33000000 (438 sin lector): tamanos y forma."""
import csv, os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
ids = [int(r["id"]) for r in filas if r["cat"] == "u32 0x33 (hex:33000000)"]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}
print("n=%d bytes=%d" % (len(ids), sum(len(b) for b in blobs.values())))
print("tamanos:", Counter(len(b) for b in blobs.values()).most_common(12))
print("(n-4)%10:", Counter((len(b) - 4) % 10 for b in blobs.values()))
print("w0:", Counter(struct.unpack_from("<I", b, 0)[0] for b in blobs.values()).most_common(5))
print("w1:", Counter(struct.unpack_from("<I", b, 4)[0] for b in blobs.values()).most_common(8))

# el de 3176: cuantos; y el resto
g3176 = [i for i in ids if len(blobs[i]) == 3176]
print("de 3176 B:", len(g3176), g3176[:10], "...")
otros = sorted([i for i in ids if len(blobs[i]) != 3176], key=lambda i: len(blobs[i]))
print("otros (%d):" % len(otros))
for i in otros[:30]:
    print("   #%d %d" % (i, len(blobs[i])))

def dump(i, lim=64, desde=0):
    b = blobs[i]
    print("--- #%d %d B" % (i, len(b)))
    for o in range(desde, min(len(b), desde + lim), 16):
        print("  %06x  %s" % (o, b[o:o + 16].hex(" ")))

print("\n== tail de #82 (3176) y de #11434 (2442)")
for i in (82, 11434):
    b = blobs[i]
    dump(i, 16 * 4, max(0, len(b) - 64))

print("\n== #82: los u32 desde 0x40 (primeros 120, en filas de 12)")
b = blobs[82]
vals = [struct.unpack_from("<I", b, o)[0] for o in range(0x40, len(b), 4)]
for k in range(0, min(len(vals), 120), 12):
    print("  " + " ".join("%5d" % v for v in vals[k:k + 12]))
print("  n u32 =", len(vals), "| min/max:", min(vals), max(vals))
