#!/usr/bin/env python3
"""t_540631d4 — los ficheros de 8k+1 B de `otros` (9, 17, 25, 33, ...) vistos por familias."""
import csv, json, os, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import ROMFS, fam_of

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
cub = {int(k) for k in json.load(open(os.path.join(OUT, "modelo0001-cubiertos.json")))}
ids = [int(r["id"]) for r in filas if r["cat"].startswith("otros") and int(r["id"]) not in cub]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}

c81 = [i for i in ids if len(blobs[i]) % 8 == 1]
print("8k+1: %d entradas / %d B" % (len(c81), sum(len(blobs[i]) for i in c81)))
print("por tamano:", Counter(len(blobs[i]) for i in c81).most_common(20))
print("familias:", Counter(fam_of(blobs[i]) for i in c81).most_common(15))
for i in sorted(c81, key=lambda x: len(blobs[x]))[:6] + sorted(c81, key=lambda x: -len(blobs[x]))[:3]:
    print("  #%-6d %4d B  %s" % (i, len(blobs[i]), blobs[i].hex(" ")[:200]))
# estructura: primer byte + u32s?
ej = [i for i in c81 if len(blobs[i]) == 9]
print("\n9 B: %d; primeros bytes:", Counter(blobs[i][0] for i in ej).most_common(8))
print("   u32@1:", Counter(struct.unpack_from("<I", blobs[i], 1)[0] for i in ej).most_common(8))
print("   u32@5:", Counter(struct.unpack_from("<I", blobs[i], 5)[0] for i in ej).most_common(8))
print("   u64@1:", Counter(struct.unpack_from("<Q", blobs[i], 1)[0] for i in ej).most_common(8))
for i in ej[:6]:
    print("   ", blobs[i].hex(" "))
