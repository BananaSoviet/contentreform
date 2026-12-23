#!/usr/bin/env python3
"""t_540631d4 — hex:33000000: serie completa de #82 y diferencia con #152 (3184) y #11434."""
import os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def vals(i):
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    return b, [struct.unpack_from("<I", b, o)[0] for o in range(0x40, len(b) - 3, 4)]


for i in (82, 152):
    b, v = vals(i)
    print("=== #%d %d B: %d u32 tras 0x40" % (i, len(b), len(v)))
    # resumen: primer tramo, segundo tramo, etc
    print("  primeros 20:", v[:20])
    print("  v[9:30]:", v[9:30])
    # busca indices donde el patron cambia
    print("  ultimos 20:", v[-20:])
    print("  distintos:", len(set(v)), "min/max:", min(v), max(v))
    # segmentar por pasos
    pasos = Counter()
    for a, c in zip(v, v[1:]):
        pasos[c - a] += 1
    print("  pasos mas frecuentes:", pasos.most_common(12))
    print("  donde paso != -2:", [(k, v[k], v[k + 1]) for k in range(len(v) - 1) if v[k + 1] - v[k] != -2][:25])
    # cola no-u32
    print("  bytes 0x%x..:" % (0x40 + 4 * len(v)), b[0x40 + 4 * len(v):0x40 + 4 * len(v) + 40].hex(" "))
