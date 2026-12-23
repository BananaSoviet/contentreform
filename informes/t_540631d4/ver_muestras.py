#!/usr/bin/env python3
"""t_540631d4 — volcado de muestras de las familias pequenas sin lector (dump solo lectura)."""
import csv, os, struct, sys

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
POR_ID = {int(r["id"]): r for r in filas}


def dump(i, lim=256, desde=0):
    e = entries[i]
    b = ktgl.unpack_entry(bin_data, e, i)
    r = POR_ID.get(i, {})
    print("=== #%d cat=%s fam=%s raw=%d n=%d flag=%d" % (i, r.get("cat"), r.get("fam"), e.raw_size, len(b), e.flag))
    for o in range(desde, min(len(b), desde + lim), 16):
        t = b[o:o + 16]
        print("  %06x  %-47s %s" % (o, t.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in t)))


if __name__ == "__main__":
    modo = sys.argv[1]
    if modo == "ids":
        for x in sys.argv[2:]:
            dump(int(x), int(os.environ.get("LIM", "256")), int(os.environ.get("DESDE", "0")))
    elif modo == "cat":
        cat = sys.argv[2]
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 3
        sel = [int(r["id"]) for r in filas if r["cat"] == cat]
        sel.sort(key=lambda i: entries[i].raw_size)
        for i in sel[:n]:
            dump(i)
    elif modo == "fam":
        fam = sys.argv[2]
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 2
        sel = [int(r["id"]) for r in filas if r["fam"] == fam]
        sel.sort(key=lambda i: entries[i].raw_size, reverse=True)
        for i in sel[:n]:
            dump(i)
