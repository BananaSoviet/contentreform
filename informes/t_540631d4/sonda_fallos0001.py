#!/usr/bin/env python3
"""t_540631d4 — los 70 fallos de candidatos unicos en la clase 0x0001xxxx."""
import csv, os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
ids = [int(r["id"]) for r in filas if r["cat"] == "clase 0x0001xxxx"]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}

# fallos: probar c1 = u16(w0) y ver que sobra / que valores tiene
malos = []
for i in ids:
    b = blobs[i]
    n = len(b)
    c1, ver = struct.unpack_from("<HH", b, 0)
    base = 4 + 10 * c1
    if base > n:
        malos.append((i, "c1", c1, ver, n))
        continue
    resto = n - base
    cands = []
    for k in range(1, resto // 4 + 1):
        r2 = resto - 4 * k
        if r2 < 0:
            break
        if r2 % 6:
            continue
        M = r2 // 6
        v = struct.unpack_from("<I", b, base + 4 * (k - 1))[0]
        if v == M:
            cands.append((k, M))
    if len(cands) != 1:
        malos.append((i, "cand=%d" % len(cands), c1, ver, n, base, resto, cands[:4]))

print("fallos:", len(malos))
for m in malos[:25]:
    print("  ", m)

# uno de los fallos: volcado del comienzo y de la zona del array
ej = [m for m in malos if m[1] != "c1"][0][0]
b = blobs[ej]
print("\nejemplo #%d n=%d w0=%s" % (ej, len(b), b[:4].hex(" ")))
for o in range(0, min(len(b), 160), 16):
    print("  %06x  %s" % (o, b[o:o + 16].hex(" ")))

# buscar donde termina el array u32 ascendente en el
c1, ver = struct.unpack_from("<HH", b, 0)
base = 4 + 10 * c1
print("c1=%d ver=%d base=%d" % (c1, ver, base))
print("bytes en base-8..base+48:", b[base - 8:base + 48].hex(" "))
# buscar M = cuantos registros 6B caben desde el final: probar todos los inicios plausibles
for k in range(1, (len(b) - base) // 4 + 1):
    r2 = len(b) - base - 4 * k
    if r2 >= 0 and r2 % 6 == 0:
        M = r2 // 6
        v = struct.unpack_from("<I", b, base + 4 * (k - 1))[0]
        if M and abs(v - M) < 2000 and k in (1, 2) or (r2 % 6 == 0 and abs(v - M) < 1000):
            print("   k=%d M=%d v=%d  (delta %d)" % (k, M, v, v - M))
