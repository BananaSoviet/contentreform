#!/usr/bin/env python3
"""t_ae341b70 — inspector: volcado de las entradas del residuo (solo lectura)."""
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
sys.path.insert(0, HERE)

from pokopia.container import ktgl
from probe_texto import ROMFS, fam_of
import probe_residuo as pr


def hexdump(b, n=128):
    b = b[:n]
    out = []
    for k in range(0, len(b), 16):
        c = b[k:k + 16]
        out.append("%04x  %-47s  %s" % (k, " ".join("%02x" % x for x in c),
                                        "".join(chr(x) if 32 <= x < 127 else "." for x in c)))
    return "\n".join(out)


def u32s(b, n=24):
    return list(struct.unpack_from("<%dI" % min(n, len(b) // 4), b, 0))


def u16s(b, n=32):
    return list(struct.unpack_from("<%dH" % min(n, len(b) // 2), b, 0))


def f32s(b, n=16):
    return [round(x, 4) for x in struct.unpack_from("<%df" % min(n, len(b) // 4), b, 0)]


def main():
    fams = sys.argv[1:]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    import csv
    lid = {int(r["id"]) for r in csv.DictReader(open(os.path.join(KIT, "informes", "t_540631d4", "out", "lecturas-nuevas.csv"), encoding="utf-8"))}
    ids = [int(r["id"]) for r in csv.DictReader(open(os.path.join(KIT, "informes", "t_540631d4", "out", "resto-entradas.csv"), encoding="utf-8")) if int(r["id"]) not in lid]
    for i in ids:
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        f = fam_of(b)
        if fams and f not in fams and str(i) not in fams:
            continue
        if not fams and i not in (ids[0],):
            pass
        print("=" * 70)
        print("#%d  fam=%s  bytes=%d  md5=%s" % (i, f, len(b), __import__("hashlib").md5(b).hexdigest()))
        print("u32:", u32s(b, 32))
        print("u16:", u16s(b, 32))
        print("f32:", f32s(b, 12))
        print(hexdump(b, 160))
        print("...tail:")
        print(hexdump(b[-64:] if len(b) > 64 else b, 64))


if __name__ == "__main__":
    main()
