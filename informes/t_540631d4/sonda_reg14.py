#!/usr/bin/env python3
"""t_540631d4 — registro14: analisis de los ficheros de 4200 B (=300 x 14 B) y afines."""
import csv, os, struct, sys
from collections import Counter, defaultdict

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
ids = [int(r["id"]) for r in filas if r["cat"] == "u32 0 (hex:00000000)"]
blobs = {}
for i in ids:
    blobs[i] = ktgl.unpack_entry(bin_data, entries[i], i)

# reparto de las hex:00000000 por tamano y por divisibilidad
tam = Counter(len(b) for b in blobs.values())
print("tamanos top:", tam.most_common(12))
r14 = [i for i in ids if len(blobs[i]) % 14 == 0 and len(blobs[i]) >= 14]
print("multiplos de 14: %d; tamanos:" % len(r14), Counter(len(blobs[i]) for i in r14).most_common(20))
# posiciones que varian en los 4200 B
g = [i for i in r14 if len(blobs[i]) == 4200]
print("4200: %d" % len(g))
# agregado posicion a posicion (14) sobre todos los registros de los 4200
var = [Counter() for _ in range(14)]
cero = [0] * 14
tot = 0
for i in g[:50]:
    b = blobs[i]
    for r in range(300):
        rec = b[r * 14:(r + 1) * 14]
        tot += 1
        for j in range(14):
            var[j][rec[j]] += 1
            if rec[j] == 0:
                cero[j] += 1
print("total regs:", tot)
for j in range(14):
    print("  %2d: cero %5d (%.1f%%)  distintos %3d  top %s" % (
        j, cero[j], 100.0 * cero[j] / tot, len(var[j]), var[j].most_common(5)))

# pares u16 en offsets 0,2,4,6,8,10,12 u otras vistas u32
for off, fmt, sz in ((0, "<I", 4), (4, "<I", 4), (8, "<I", 4), (10, "<I", 4)):
    c = Counter()
    for i in g[:50]:
        b = blobs[i]
        for r in range(300):
            c[struct.unpack_from(fmt, b, r * 14 + off)[0]] += 1
    print("  u32@+%d: distintos %d top %s" % (off, len(c), c.most_common(8)))
for off in (0, 2, 4, 6, 8, 10, 12):
    c = Counter()
    for i in g[:50]:
        b = blobs[i]
        for r in range(300):
            c[struct.unpack_from("<H", b, r * 14 + off)[0]] += 1
    print("  u16@+%d: distintos %d top %s" % (off, len(c), c.most_common(8)))
