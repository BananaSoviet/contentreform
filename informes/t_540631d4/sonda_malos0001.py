#!/usr/bin/env python3
"""t_540631d4 — los 88 de clase 0x0001xxxx que no cuadran el modelo estricto."""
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
cub = {int(k) for k in __import__("json").load(open(os.path.join(OUT, "modelo0001-cubiertos.json")))}
malos = [i for i in ids if i not in cub]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in malos}
print("no cubiertos: %d" % len(malos))

motivos = Counter()
detalle = []
for i in malos:
    b = blobs[i]
    n = len(b)
    c1, ver = struct.unpack_from("<HH", b, 0)
    base = 4 + 10 * c1
    if base + 8 > n:
        motivos["c1_no_cabe"] += 1
        detalle.append((i, n, c1, ver, "c1"))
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
        if M <= 0:
            continue
        v = struct.unpack_from("<I", b, base + 4 * (k - 1))[0]
        if v == M:
            cands.append((k, M))
    if not cands:
        motivos["sin_candidato"] += 1
    else:
        asc = []
        for k, M in cands:
            arr = struct.unpack_from("<%dI" % k, b, base)
            asc.append(all(arr[j] < arr[j + 1] for j in range(k - 1)))
        motivos["cands_%d_asc_%s" % (len(cands), "".join("1" if x else "0" for x in asc))] += 1
    detalle.append((i, n, c1, ver, "cands=%d %s" % (len(cands), cands[:4])))
print(detalle and motivos.most_common(20))
for d in detalle[:25]:
    print("   ", d)
print("ejemplos de bytes:")
for i in malos[:4]:
    b = blobs[i]
    print("  #%d n=%d:" % (i, len(b)), b[:64].hex(" "))
    print("     cola:", b[-48:].hex(" "))
