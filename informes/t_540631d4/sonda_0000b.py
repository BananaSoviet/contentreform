#!/usr/bin/env python3
"""t_540631d4 — fabrica de formas del hex:00000000 restante (tras modelo0001)."""
import csv, json, os, struct, sys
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
cub = {int(k) for k in json.load(open(os.path.join(OUT, "modelo0001-cubiertos.json")))}
ids = [int(r["id"]) for r in filas if r["cat"] == "u32 0 (hex:00000000)" and int(r["id"]) not in cub]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}
print("hex:00000000 restantes: %d / %d B" % (len(ids), sum(len(b) for b in blobs.values())))


def es_reg14(b):
    if len(b) % 14 or len(b) < 14:
        return False
    v = struct.unpack_from("<%dh" % (len(b) // 2), b, 0)
    altos = b[1::2]
    return all(h in (0, 255) for h in altos) and max(abs(x) for x in v) <= 1000


r14 = [i for i in ids if es_reg14(blobs[i])]
print("registro14 (7 x i16, byte alto 00/FF): %d / %d B" % (len(r14), sum(len(blobs[i]) for i in r14)))
print("   tamanos:", Counter(len(blobs[i]) for i in r14).most_common(10))
maxabs = 0
for i in r14:
    v = struct.unpack_from("<%dh" % (len(blobs[i]) // 2), blobs[i], 0)
    maxabs = max(maxabs, max(abs(x) for x in v))
print("   max |v| en r14:", maxabs)

resto = [i for i in ids if i not in set(r14)]
print("\nresto hex:00000000: %d / %d B" % (len(resto), sum(len(blobs[i]) for i in resto)))
tam = Counter(len(blobs[i]) for i in resto)
print("  tamanos:", tam.most_common(20))
# clasificar por forma del prefijo
for i in sorted(resto, key=lambda x: -len(blobs[x]))[:12]:
    b = blobs[i]
    print("  #%d %d B  pref=%s" % (i, len(b), b[:24].hex(" ")))
    print("      cola=%s" % b[-16:].hex(" "))
ceros4 = [i for i in resto if len(blobs[i]) == 4]
print("  4 B: %d (todos cero: %s)" % (len(ceros4), all(blobs[i] == b"\0\0\0\0" for i in ceros4)))
resto2 = [i for i in resto if len(blobs[i]) != 4]
print("  resto tras 4B: %d / %d B" % (len(resto2), sum(len(blobs[i]) for i in resto2)))
print("  tamanos de resto2:", Counter(len(blobs[i]) for i in resto2).most_common(30))
