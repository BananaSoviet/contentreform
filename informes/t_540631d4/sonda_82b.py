#!/usr/bin/env python3
"""t_540631d4 — #82/#152: segmentos de #82 por valores u32 (hex:33000000)."""
import os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

for i in [int(x) for x in sys.argv[1:]] or [82]:
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    print("=== #%d %d B" % (i, len(b)))
    vals = [struct.unpack_from("<I", b, o)[0] for o in range(0, len(b) - 3, 4)]
    # segmentar: valores pequenos (<65536) seguidos
    seg = []
    cur = None
    for k, v in enumerate(vals):
        small = v < 0x10000
        if cur is None or cur[0] != small:
            if cur:
                seg.append(cur)
            cur = [small, k]
    seg.append(cur)
    for small, k0 in seg:
        k1 = k0 + 1
        while k1 < len(vals) and ((vals[k1] < 0x10000) == small):
            k1 += 1
        print("  %s [%d..%d) offsets 0x%x..0x%x  n=%d" % (
            "peq" if small else "BIG", k0, k1, k0 * 4, k1 * 4, k1 - k0))
    # primeros y ultimos de cada segmento pequeno
    k = 0
    while k < len(vals):
        if vals[k] < 0x10000:
            j = k
            while j < len(vals) and vals[j] < 0x10000:
                j += 1
            sub = vals[k:j]
            print("   peq[%d..%d) n=%d: %s ... %s" % (k, j, len(sub), sub[:14], sub[-8:]))
            k = j
        else:
            k += 1
    # cola en u16
    print("  ultimos 160 B:")
    for o in range(max(0, len(b) - 160), len(b), 16):
        print("    %06x  %s" % (o, b[o:o + 16].hex(" ")))
