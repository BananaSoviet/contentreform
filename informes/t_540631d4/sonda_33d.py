#!/usr/bin/env python3
"""t_540631d4 — prueba: hex:33000000 = u32 51 + 60 ceros + 510 u32 + cadenas UTF-8 NUL."""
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
ids = [int(r["id"]) for r in filas if r["cat"] == "u32 0x33 (hex:33000000)"]


def cadena(b, o):
    fin = b.find(b"\0", o)
    if fin < 0:
        return None, o
    try:
        return b[o:fin].decode("utf-8"), fin + 1
    except UnicodeDecodeError:
        return None, o


for i in (82, 152, 100, 92, 108, 102, 101, 107, 186, 213, 335):
    e = entries[i]
    b = ktgl.unpack_entry(bin_data, e, i)
    ok = b[:4] == struct.pack("<I", 51) and not any(b[4:64])
    arr = [struct.unpack_from("<I", b, o)[0] for o in range(0x40, 0x838, 4)]
    o = 0x838
    strs = []
    while o < len(b):
        s, o2 = cadena(b, o)
        if s is None:
            break
        strs.append(s)
        o = o2
    print("#%d n=%d ok_hdr=%s arr510: %s | cadenas=%d hasta 0x%x %s | corto=%s" % (
        i, len(b), ok, (arr[0], arr[9], arr[10], arr[11], arr[-1]),
        len(strs), o, "RESTA %d" % (len(b) - o),
        [(s, k) for s, k in Counter(strs).most_common(4)]))
