#!/usr/bin/env python3
"""Sonda 9: propiedades aritmeticas de b, y kt_hash de cadenas de exefs y .fdata."""
import os, struct, sys, collections, re

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import catalog

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

bs = set()
for i in range(12878, 12895):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    bs.update(arr[1::2])
print("b unicos:", len(bs))
for m in (2, 3, 4, 5, 7, 8, 16, 31, 33, 37, 255):
    c = collections.Counter(v % m for v in bs)
    print("mod %d: %d residuos distintos, top %s" % (m, len(c), c.most_common(3)))
# bits
low = collections.Counter(v & 0xF for v in bs)
print("low nibble:", sorted(low.items()))
hi = collections.Counter(v >> 28 for v in bs)
print("high nibble:", sorted(hi.items()))
# kt_hash de cadenas ASCII de exefs
base = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/exefs"
strs = set()
pat = re.compile(rb"[\x20-\x7e]{4,}")
for fn in ("main", "subsdk0", "sdk", "rtld"):
    p = os.path.join(base, fn)
    if not os.path.exists(p):
        continue
    data = open(p, "rb").read()
    n = 0
    for m in pat.finditer(data):
        s = m.group().decode("ascii")
        strs.add(s)
        n += 1
    print(fn, len(data), "cadenas:", n)
print("cadenas unicas exefs:", len(strs))
hits = 0
for s in strs:
    try:
        if catalog.kt_hash(s) in bs:
            hits += 1
            if hits <= 10:
                print(" HIT kt:", repr(s))
    except Exception:
        pass
print("kt_hash aciertos exefs:", hits)
hits = 0
import zlib
for s in strs:
    if (zlib.crc32(s.encode()) & 0xFFFFFFFF) in bs:
        hits += 1
        if hits <= 5:
            print(" HIT crc:", repr(s))
print("crc32 aciertos exefs:", hits)
