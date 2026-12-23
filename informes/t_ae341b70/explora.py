#!/usr/bin/env python3
"""t_ae341b70 — explorador generico de las entradas grandes del residuo."""
import os
import struct
import sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"


def get(i):
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    return ktgl.unpack_entry(bin_data, entries[i], i)


def runs_nz(b, minrun=1):
    """Rangos de bytes no nulos (maximos)."""
    out = []
    i = 0
    n = len(b)
    while i < n:
        if b[i]:
            j = i
            while j < n and b[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def main():
    ids = [int(x) for x in sys.argv[1:]]
    for i in ids:
        b = get(i)
        n = len(b)
        print("=" * 72)
        print("#%d  %d B  ceros=%.1f%%" % (i, n, 100.0 * b.count(0) / n))
        print("u32[0:16]:", list(struct.unpack_from("<16I", b, 0)))
        rz = runs_nz(b)
        # resumen de bloques de no-cero por cuartiles
        print("no-cero: %d tramos; primer no-cero en %d; ultimo en %d" % (
            len(rz), rz[0][0] if rz else -1, rz[-1][1] if rz else -1))
        # huecos de cero >= 64 B
        gaps = []
        prev = 0
        for a, c in rz:
            if a - prev >= 64:
                gaps.append((prev, a, a - prev))
            prev = c
        if n - prev >= 64:
            gaps.append((prev, n, n - prev))
        print("huecos >=64 B:", gaps[:20])
        # primeros 24 tramos no nulos de >= 8 B
        big = [(a, c, c - a) for a, c in rz if c - a >= 8][:16]
        print("tramos >=8 B:", big)
        # offsets de strings/ascii
        import re
        ss = [(m.start(), m.end() - m.start(), m.group()[:40]) for m in re.finditer(rb"[\x20-\x7e]{6,}", b)]
        if ss:
            print("ascii>=6: n=%d primero=%s ultimo=%s" % (
                len(ss), (ss[0][0], ss[0][2]), (ss[-1][0], ss[-1][2])))


if __name__ == "__main__":
    main()
