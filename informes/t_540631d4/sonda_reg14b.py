#!/usr/bin/env python3
"""t_540631d4 — max |i16| por fichero en los multiplos de 14 de hex:00000000."""
import csv, json, os, struct, sys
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
cub = {int(k) for k in json.load(open(os.path.join(OUT, "modelo0001-cubiertos.json")))}
ids = [int(r["id"]) for r in filas if r["cat"] == "u32 0 (hex:00000000)" and int(r["id"]) not in cub]

for i in ids:
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    if len(b) % 14 or len(b) in (4, 4200):
        continue
    v = struct.unpack_from("<%dh" % (len(b) // 2), b, 0)
    print("  #%-6d %7d (%5d regs)  max|i16|=%6d  prim=%s" % (
        i, len(b), len(b) // 14, max(abs(x) for x in v), v[:8]))
# distribucion de max abs en los 4200
mx = Counter()
for i in ids:
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    if len(b) != 4200:
        continue
    v = struct.unpack_from("<%dh" % (len(b) // 2), b, 0)
    mx[max(abs(x) for x in v) // 50 * 50] += 1
print("4200: max|i16| por cubos:", sorted(mx.items()))
