#!/usr/bin/env python3
"""t_540631d4 — comprueba forma `tabla33`: 64 B (u32 51 + 60 ceros) + 510 u32 + cadenas UTF-8 NUL."""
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
ids = [int(r["id"]) for r in filas if r["cat"] == "u32 0x33 (hex:33000000)"]


def parse33(b):
    n = len(b)
    if n < 64 + 4 * 510 + 2:
        return None
    w0 = struct.unpack_from("<I", b, 0)[0]
    if w0 != 51 or any(b[4:64]):
        return None
    arr = struct.unpack_from("<510I", b, 64)
    o = 64 + 4 * 510
    strs = []
    while o < n:
        fin = b.find(b"\0", o)
        if fin < 0:
            return None
        try:
            s = b[o:fin].decode("utf-8")
        except UnicodeDecodeError:
            return None
        strs.append(s)
        o = fin + 1
    return {"arr": arr, "cadenas": strs}


ok = 0
fallos = []
cads = Counter()
arrs = Counter()
tam = Counter()
for i in ids:
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    r = parse33(b)
    if r:
        ok += 1
        tam[len(b)] += 1
        cads[len(r["cadenas"])] += 1
        arrs[(r["arr"][0], r["arr"][9], r["arr"][10], r["arr"][11], r["arr"][-1], r["arr"][-2])] += 1
        for s in r["cadenas"]:
            cads["s:" + s] += 0
        # cadena vacia?
    else:
        fallos.append(i)
print("tabla33: %d / %d ok; fallos: %s" % (ok, len(ids), fallos[:20]))
print("cadenas por fichero:", [(k, v) for k, v in cads.items() if not str(k).startswith("s:")])
print("arr firma top:", arrs.most_common(8))
# contenido de cadenas: recuento global y rarezas
todas = Counter()
vacias = 0
noascii = 0
for i in ids:
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    r = parse33(b)
    if r:
        for s in r["cadenas"]:
            todas[s] += 1
            if s == "":
                vacias += 1
            if any(ord(ch) > 127 for ch in s):
                noascii += 1
print("cadenas totales: %d, distintas %d, vacias %d, no-ascii %d" % (
    sum(todas.values()), len(todas), vacias, noascii))
print("top:", todas.most_common(15))
print("raras:", [s for s, k in todas.items() if not s.startswith("P_")][:20], "...")
