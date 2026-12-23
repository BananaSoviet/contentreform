#!/usr/bin/env python3
"""t_540631d4 — sondeo de hex:00000000 (1132 / 3.044.326 B), 3SPK, floats, hex:21000000."""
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
por_cat = defaultdict(list)
for r in filas:
    por_cat[r["cat"]].append(int(r["id"]))
blobs = {}


def blob(i):
    if i not in blobs:
        blobs[i] = ktgl.unpack_entry(bin_data, entries[i], i)
    return blobs[i]


ids = por_cat["u32 0 (hex:00000000)"]
print("== hex:00000000 n=%d" % len(ids))
tam = Counter(len(blob(i)) for i in ids)
print("  tamanos:", tam.most_common(15))
# los de 4200
g4200 = [i for i in ids if len(blob(i)) == 4200]
b0 = blob(g4200[0])
print("  de 4200 B: n=%d" % len(g4200))
for o in range(0, min(140, len(b0)), 14):
    print("    %04x  %s" % (o, b0[o:o + 14].hex(" ")))
print("  md5 distintos 4200:", len({__import__('hashlib').md5(blob(i)).hexdigest() for i in g4200}))
# 4B a cero
z4 = [i for i in ids if len(blob(i)) == 4]
print("  de 4 B: n=%d todos cero=%s" % (len(z4), all(blob(i) == b"\0\0\0\0" for i in z4)))
# otros: muestra de tamanos y primeros 64 B
otros = sorted([i for i in ids if len(blob(i)) not in (4, 4200)], key=lambda i: len(blob(i)))
print("  otros n=%d; tamanos top:" % len(otros), Counter(len(blob(i)) for i in otros).most_common(15))
for i in otros[:8]:
    b = blob(i)
    print("   #%d %d B: %s" % (i, len(b), b[:48].hex(" ")))
for i in otros[-6:]:
    b = blob(i)
    print("   #%d %d B: %s" % (i, len(b), b[:48].hex(" ")))
# cuantos otros tienen (n-4)%10==0 o similar
print("  otros: (n-4)%10:", Counter((len(blob(i)) - 4) % 10 for i in otros).most_common(6))
print("  otros: n%14:", Counter(len(blob(i)) % 14 for i in otros).most_common(6))
print("  otros: n%8:", Counter(len(blob(i)) % 8 for i in otros).most_common(6))
