#!/usr/bin/env python3
"""q8 (solo lectura): que son las entradas nuevas de 3.0.0 (id >= 12298)."""
import os, struct, sys
from collections import Counter
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia.container import ktgl
ROM3 = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
ROM2 = "C:/Proyectos/dev/" + "Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
e3 = ktgl.read_index(os.path.join(ROM3, "LI_C0_R.IDX"))
d3 = ktgl.read_file(os.path.join(ROM3, "LD_C0_R.BIN"))
e2 = ktgl.read_index(os.path.join(ROM2, "LI_C0_R.IDX"))
n2 = len(e2)
nuevas = [(i, e) for i, e in enumerate(e3) if i >= n2 and e.raw_size > 0]
print("entradas nuevas (id >= %d) con payload: %d" % (n2, len(nuevas)))
print("tamanos: min=%d max=%d suma=%d" % (min(e.raw_size for _, e in nuevas), max(e.raw_size for _, e in nuevas), sum(e.raw_size for _, e in nuevas)))
C1000 = bytes.fromhex("e8030000")
h1000 = sum(1 for i, e in nuevas if ktgl.unpack_entry(d3, e, i)[:4] == C1000)
print("con cabecera count=1000 (e8 03 00 00): %d" % h1000)
mag = Counter()
for i, e in nuevas:
    b = ktgl.unpack_entry(d3, e, i)
    mag[(e.flag, b[:4].hex(), b[4:8].hex() if len(b) >= 8 else "", e.raw_size > 100000)] += 1
for k, v in mag.most_common(12):
    print("   flag=%d magic=%s/%s grande=%s -> %d" % (k[0], k[1], k[2], k[3], v))
big = sorted(nuevas, key=lambda x: -x[1].raw_size)[:12]
for i, e in big:
    b = ktgl.unpack_entry(d3, e, i)
    print("   #%d size=%d md5=%s head=%s" % (i, e.raw_size, __import__("hashlib").md5(b).hexdigest()[:10], b[:16].hex()))
