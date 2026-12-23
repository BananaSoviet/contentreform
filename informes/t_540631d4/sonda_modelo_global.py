#!/usr/bin/env python3
"""t_540631d4 — modelo0001 estricto v2: filtra candidatos por array creciente."""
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


def modelo(b):
    n = len(b)
    if n < 12:
        return None
    c1, ver = struct.unpack_from("<HH", b, 0)
    base = 4 + 10 * c1
    if base + 8 > n:
        return None
    resto = n - base
    buenos = []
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
        if v != M:
            continue
        arr = struct.unpack_from("<%dI" % k, b, base)
        if all(arr[j] < arr[j + 1] for j in range(k - 1)):
            buenos.append((k, M))
    if len(buenos) != 1:
        return None
    k, M = buenos[0]
    return {"c1": c1, "ver": ver, "k": k, "M": M}


ok = {}
por_cat = Counter()
bytes_cat = Counter()
for r in filas:
    i = int(r["id"])
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    m = modelo(b)
    if m:
        ok[i] = m
        por_cat[r["cat"]] += 1
        bytes_cat[r["cat"]] += len(b)

print("modelo0001 v2: %d entradas / %d B" % (len(ok), sum(bytes_cat.values())))
for c, n in por_cat.most_common():
    print("   %-28s %5d / %9d B" % (c, n, bytes_cat[c]))
print("versiones:", Counter(m["ver"] for m in ok.values()))
print("ver==1 por cat:", {c: sum(1 for i in ok if ok[i]["ver"] == 1) for c in por_cat})
json.dump({str(k): v for k, v in ok.items()}, open(os.path.join(OUT, "modelo0001-cubiertos.json"), "w"))
