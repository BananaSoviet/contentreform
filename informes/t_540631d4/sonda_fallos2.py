#!/usr/bin/env python3
"""t_540631d4 — fallos reales (M>0) del modelo en la clase 0x0001xxxx."""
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
ids = [int(r["id"]) for r in filas if r["cat"] == "clase 0x0001xxxx"]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}


def cands(b):
    n = len(b)
    c1, ver = struct.unpack_from("<HH", b, 0)
    base = 4 + 10 * c1
    out = []
    if base > n:
        return c1, ver, base, out
    resto = n - base
    for k in range(1, resto // 4 + 1):
        r2 = resto - 4 * k
        if r2 < 0:
            break
        if r2 % 6:
            continue
        M = r2 // 6
        if M <= 0:
            continue
        v = struct.unpack_from("<I", b, base + 4 * (k - 1))[0]
        if v == M:
            out.append((k, M))
    return c1, ver, base, out


fallos = []
for i in ids:
    c1, ver, base, cs = cands(blobs[i])
    if len(cs) != 1:
        fallos.append((i, len(blobs[i]), c1, ver, base, len(cs), cs[:6]))
print("fallos modelos (M>0):", len(fallos))
for f in fallos[:40]:
    print("  #%d n=%d c1=%d ver=%d base=%d cands=%d %s" % f)
