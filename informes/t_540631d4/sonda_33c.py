#!/usr/bin/env python3
"""t_540631d4 — hex:33000000: comparacion entre los de 3176 B y con los de 3184."""
import csv, hashlib, os, struct, sys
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
ids = [int(r["id"]) for r in filas if r["cat"] == "u32 0x33 (hex:33000000)"]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}

por_tam = defaultdict(list)
for i in ids:
    por_tam[len(blobs[i])].append(i)
for t, xs in sorted(por_tam.items()):
    mds = Counter(hashlib.md5(blobs[i]).hexdigest() for i in xs)
    print("tam %d: n=%d md5 distintos=%d  ej=%s" % (t, len(xs), len(mds), xs[:5]))

g = por_tam[3176]
a, bb = blobs[g[0]], blobs[g[1]]
print("\n#%d vs #%d: difieren en %d de %d bytes" % (g[0], g[1], sum(1 for x, y in zip(a, bb) if x != y), len(a)))
difs = [k for k in range(len(a)) if a[k] != bb[k]]
print("  primeras diferencias:", difs[:20])
for k in difs[:10]:
    print("   %#x: %02x vs %02x" % (k, a[k], bb[k]))

# regiones de #82
b = blobs[g[0]]
print("\n#%d: regiones:" % g[0])
seq = [struct.unpack_from("<I", b, o)[0] for o in range(0x40, 0x838, 4)]
print("  0x40..0x838: %d u32  primero=%d ultimo=%d" % (len(seq), seq[0], seq[-1]))
print("  0x838..0x880:", b[0x838:0x880].hex(" "))
print("  0x870..0x890:", b[0x870:0x890].hex(" "))
# localizar inicio de la cola de 30 00
for o in range(0x838, len(b) - 2):
    if b[o:o + 6] == b"\x30\x00\x30\x00\x30\x00":
        print("  cola 30 00 empieza en 0x%x ; hasta 0x%x" % (o, len(b)))
        break
print("  ultimos 16: %s" % b[-16:].hex(" "))
print("  en 0x838..o: %d B = %s" % (o - 0x838, b[0x838:o].hex(" ")))
