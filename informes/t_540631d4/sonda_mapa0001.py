#!/usr/bin/env python3
"""t_540631d4 — mapa de regiones de #11563 y #11567: tras la corrida de 10 B que viene."""
import csv, os, struct, sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import UNK_LIST, ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

for i in [int(x) for x in sys.argv[1:]] or [11563]:
    b = ktgl.unpack_entry(bin_data, entries[i], i)
    n = len(b)
    print("=== #%d %d B" % (i, n))
    k = 0
    while 4 + (k + 1) * 10 <= n and struct.unpack_from("<H", b, 4 + k * 10 + 8)[0] == 0:
        k += 1
    p = 4 + k * 10
    print("  cabecera %s (w0=%08x) + %d regs de 10 B -> %d" % (
        b[:4].hex(), struct.unpack_from("<I", b, 0)[0], k, p))
    # u32 crecientes desde p
    q = p
    prev = None
    val = []
    while q + 4 <= n:
        v = struct.unpack_from("<I", b, q)[0]
        if prev is not None and v < prev:
            break
        val.append(v)
        prev = v
        q += 4
    print("  array u32 creciente: %d valores (%d..%d), hasta offset %d; ultimos 12: %s" % (
        len(val), val[0] if val else None, val[-1] if val else None, q, val[-12:]))
    print("  primeros 24:", val[:24])
    print("  siguiente u32 en %d: %s | restante %d B" % (
        q, b[q:q + 32].hex(" "), n - q))
    # cola
    print("  cola 128 B:")
    for o in range(max(q, n - 128), n, 16):
        print("    %06x  %s  %s" % (o, b[o:o + 16].hex(" "),
                                    "".join(chr(c) if 32 <= c < 127 else "." for c in b[o:o + 16])))
