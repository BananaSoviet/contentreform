#!/usr/bin/env python3
"""t_540631d4 — sonda de la clase 0x0001xxxx (313 entradas / 16.694.918 B, sin lector)."""
import csv, json, os, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")

from pokopia.container import ktgl
from probe_texto import classify_schema, fam_of, UNK_LIST, ROMFS


def cargar(cat_filtro):
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
           if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
    ids = [int(r["id"]) for r in filas if r["cat"] == cat_filtro]
    return [(i, entries[i], ktgl.unpack_entry(bin_data, entries[i], i)) for i in ids]


def main():
    ent = cargar("clase 0x0001xxxx")
    print("n=%d bytes=%d" % (len(ent), sum(e.raw_size for _, e, _ in ent)))
    print("\n== cabecera u32 w0..w3 y tamano: top 40 por bytes")
    for i, e, blob in sorted(ent, key=lambda x: -x[1].raw_size)[:40]:
        w = struct.unpack_from("<8I", blob, 0)
        print("%5d raw=%8d n=%8d w=%s" % (i, e.raw_size, len(blob),
                                          " ".join("%08x" % x for x in w)))
    print("\n== w0 alto y bajo, primer byte")
    c_hi = Counter(struct.unpack_from("<I", b, 0)[0] >> 16 for _, _, b in ent)
    c_lo = Counter(struct.unpack_from("<I", b, 0)[0] & 0xFFFF for _, _, b in ent)
    c_b0 = Counter(b[0] for _, _, b in ent)
    c_b1 = Counter(b[1] for _, _, b in ent)
    print("hi16:", c_hi.most_common(20))
    print("lo16:", c_lo.most_common(20))
    print("b0:", sorted(c_b0.items())[:40])
    print("b1:", sorted(c_b1.items())[:40])
    print("\n== tamanos mas frecuentes")
    print(Counter(e.raw_size for _, e, _ in ent).most_common(15))
    print("raw == len(blob):", sum(1 for _, e, b in ent if e.raw_size == len(b)), "/", len(ent))
    print("flags:", Counter(e.flag for _, e, _ in ent))
    print("\n== ejemplo #11563 y otros pequenos: hex de los primeros 128 B")
    for i, e, blob in sorted(ent, key=lambda x: x[1].raw_size)[:12]:
        print("%5d %6d B  %s" % (i, len(blob), blob[:96].hex()))
    print("\n== mayores completos en hex (64 B)")
    for i, e, blob in sorted(ent, key=lambda x: -x[1].raw_size)[:6]:
        print("%5d %8d B  %s" % (i, len(blob), blob[:64].hex()))


if __name__ == "__main__":
    main()
