#!/usr/bin/env python3
"""Negativas acotadas: magics de audio/modelo/escena en las 10.479 no identificadas no vacias (3.0.0)."""
import os, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")
MAGICS = [b"_M1G", b"GT1M", b"G1M_", b"KTSR", b"ASRS", b"KA1A", b"TSRS", b"_S2G7", b"GT1S",
          b"_D3S", b"BNTX", b"FTEX", b"MSBT", b"Yaz0"]


def main():
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8") if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    hits = {m: [] for m in MAGICS}
    n = 0
    for i in unk:
        e = entries[i]
        if e.raw_size == 0:
            continue
        b = ktgl.unpack_entry(bin_data, e, i)
        if not b:
            continue
        n += 1
        for m in MAGICS:
            if m in b:
                hits[m].append(i)
    print("entradas no vacias examinadas:", n)
    for m in MAGICS:
        v = hits[m]
        print("%-8s entradas=%d  ids=%s" % (m.decode("latin1"), len(v), v[:12]))


if __name__ == "__main__":
    main()
