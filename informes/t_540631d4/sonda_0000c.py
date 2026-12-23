#!/usr/bin/env python3
"""t_540631d4 — las familias grandes de hex:00000000 (arrays de u32?) y los 4200 mixtos."""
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

for i in (12525, 12524, 11599, 11629, 11585, 11581):
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    n = len(b)
    u = [struct.unpack_from("<I", b, o)[0] for o in range(0, n - 3, 4)]
    crec = all(u[j] < u[j + 1] for j in range(len(u) - 1))
    print("#%d %d B: u32(F)=%d creciente=%s  primeros=%s ultimos=%s  resto_mod4=%d" % (
        i, n, len(u), crec, u[:12], u[-6:], n % 4))

# todos los demas (no 4200/4B)
resto = [i for i in ids if len(ktgl.unpack_entry(bin_data, entries[i], i)) not in (4, 4200)]
print("\nresto hex:00000000 (no 4 B ni 4200 B): %d" % len(resto))
for i in sorted(resto, key=lambda x: -len(ktgl.unpack_entry(bin_data, entries[x], x))):
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    n = len(b)
    u = [struct.unpack_from("<I", b, o)[0] for o in range(0, n - 3, 4)]
    inc = all(u[j] <= u[j + 1] for j in range(len(u) - 1)) if u else None
    asc = all(u[j] < u[j + 1] for j in range(len(u) - 1)) if u else None
    print("  #%-6d %7d B mod4=%d mod14=%d u32: inc=%s asc=%s pref=%s" % (
        i, n, n % 4, n % 14, inc, asc, b[:20].hex(" ")))
