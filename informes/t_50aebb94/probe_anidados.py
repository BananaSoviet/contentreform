#!/usr/bin/env python3
"""Busqueda de magics anidados conocidos en entradas sueltas del bucket 'otro' (3.0.0, solo lectura)."""
import os, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
MAGICS = [b"GT1G", b"_M1G", b"G1TG", b"KA1A", b"KTSR", b"ASRS", b"TSRS", b"IDRK", b"PDRK",
          b"GT1S", b"_S2G", b"KID", b"DOK0", b"_DVS", b"3SPK", b"SPK", b"FTEX", b"BNTX",
          b"BNSH", b"MSBT", b"AAHS", b"SARC", b" Yaz0", b"Yaz0", b"KTGL", b"KTSS", b"KTSC",
          b"KSLC", b"kscl", b"ktid", b"oid", b"mtl", b"g1m", b"G1M_", b"G1TG", b"G1CS"]


def main():
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    for i in (6211, 6213, 6207, 6209, 6214, 6215, 12603, 6297, 6323, 11563, 11567, 12666):
        e = entries[i]
        b = ktgl.unpack_entry(bin_data, e, i)
        hits = []
        for m in MAGICS:
            pos = b.find(m)
            cnt = b.count(m)
            if cnt:
                hits.append((m.decode("latin1"), pos, cnt))
        print("#%d len=%d hits=%s" % (i, len(b), hits))
        # entropia aproximada y proporcion de ceros
        ceros = b.count(0)
        print("    ceros %.1f%%  primeros 24 B %s" % (100.0 * ceros / len(b), b[:24].hex()))


if __name__ == "__main__":
    main()
