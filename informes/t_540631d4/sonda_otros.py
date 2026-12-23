#!/usr/bin/env python3
"""t_540631d4 — las 1.249 de `otros` que quedan tras modelo0001: familias y formas."""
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
print("otros restantes: %d / %d B" % (len(ids), sum(len(b) for b in blobs.values())))
fam = defaultdict(list)
for i in ids:
    fam[fam_of(blobs[i])].append(i)
print("familias: %d" % len(fam))
top = sorted(fam.items(), key=lambda kv: -sum(len(blobs[i]) for i in kv[1]))
print("\ntop 30 familias por bytes:")
for f, xs in top[:30]:
    tam = Counter(len(blobs[i]) for i in xs)
    print("  %-16s n=%-3d %8d B  tam=%s" % (f, len(xs), sum(len(blobs[i]) for i in xs), tam.most_common(4)))
print("\ntamanos globales:", Counter(len(b) for b in blobs.values()).most_common(15))

# forma por entrada
formas = Counter()
ejemplos = {}
for i in ids:
    b = blobs[i]
    n = len(b)
    f = None
    if n == 0:
        f = "vacio"
    elif all(c == 0 for c in b):
        f = "ceros"
    elif n % 4 == 0:
        u = struct.unpack_from("<%dI" % (n // 4), b, 0)
        if all(u[j] < u[j + 1] for j in range(len(u) - 1)):
            f = "u32 ascendente"
        elif all(u[j] <= u[j + 1] for j in range(len(u) - 1)):
            f = "u32 no decreciente"
        # float32?
        fl = struct.unpack_from("<%df" % (n // 4), b, 0)
        if all(x == x and (abs(x) < 1e6) and (abs(x) > 1e-6 or x == 0) for x in fl) and any(abs(x) > 1e-6 for x in fl):
            f = f or "float32?"
    if f is None:
        if b[:1] == b"\0":
            f = "empieza 00"
        else:
            f = "otro"
    formas[f] += 1
    ejemplos.setdefault(f, i)
print("\nformas:", formas.most_common())
for f, i in ejemplos.items():
    b = blobs[i]
    print("  %-18s #%-6d %6d B  %s" % (f, i, len(b), b[:32].hex(" ")))
