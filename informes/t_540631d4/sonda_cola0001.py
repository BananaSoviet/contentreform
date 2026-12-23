#!/usr/bin/env python3
"""t_540631d4 — clase 0x0001xxxx: forma de la cola tras la serie u32 (6 B records?)."""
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
ids = [int(r["id"]) for r in filas if r["cat"] == "clase 0x0001xxxx"]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}


def asc_run(b, p):
    n = len(b)
    k = 1
    prev = struct.unpack_from("<I", b, p)[0]
    while p + 4 * (k + 1) <= n:
        v = struct.unpack_from("<I", b, p + 4 * k)[0]
        if v <= prev:
            break
        prev = v
        k += 1
    return k


def corte(b):
    n = len(b)
    best = (0, 4, 0)
    for k in range(0, (n - 4) // 10 + 1):
        p = 4 + 10 * k
        if p + 8 > n:
            break
        r = asc_run(b, p)
        if r > best[0]:
            best = (r, p, k)
    return best


por_mod = defaultdict(list)
for i in ids:
    b = blobs[i]
    r, p, k = corte(b)
    if r < 3:
        continue
    q = p + 4 * r
    rest = len(b) - q
    por_mod[rest % 6].append((i, k, r, q, rest, b))

for m in (0, 2, 4):
    print("== resto%%6 == %d : %d archivos" % (m, len(por_mod[m])))
    for i, k, r, q, rest, b in por_mod[m][:6]:
        print("  #%d n=%d regs10=%d u32=%d resto=%d" % (i, len(b), k, r, rest))
        print("     q-8..q+40:", b[q - 8:q + 40].hex(" "))
        print("     cola 48 :", b[-48:].hex(" "))
