# -*- coding: utf-8 -*-
"""Referencias a la vtable de tabla 44 (0x33fe518) y volcado del objeto/registro en data."""
from comun_ee import seg, va_leer
import struct, pickle, os
VT = 0x33fe518
info_bases = {"rodata": 0x2890000, "data": 0x3394000}
for nombre in ("rodata", "data"):
    d = seg(nombre); base = info_bases[nombre]
    pat = struct.pack("<Q", VT)
    pos = 0
    while True:
        i = d.find(pat, pos)
        if i < 0: break
        pos = i + 1
        va = base + i
        ctx = d[max(0, i - 32): i + 64]
        print("puntero a vtable en %s %#x" % (nombre, va))
        for k in range(0, len(ctx), 8):
            print("   %+04x: %s" % (k - 32, ctx[k:k+8].hex()))
# referencias por adrp/add en text
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evidencia", "insns.pkl")
insns = pickle.load(open(CACHE, "rb"))
pag = VT & ~0xFFF
hits = []
for k in range(len(insns) - 4):
    a, m, o = insns[k]
    if m == "adrp" and ("#0x%x" % pag) in o:
        reg = o.split(",")[0]
        for j in range(k + 1, min(k + 5, len(insns))):
            a2, m2, o2 = insns[j]
            if m2 in ("add", "ldr") and o2.startswith(reg + ",") and ("#0x%x" % (VT & 0xFFF)) in o2:
                hits.append((a, k, j))
print("refs adrp/add text a vtable %#x: %d" % (VT, len(hits)))
for a, k, j in hits[:20]:
    print("\n--- ref en %#x" % a)
    for a2, m2, o2 in insns[max(0, k - 30): j + 30]:
        print("%08x: %-8s %s" % (a2, m2, o2))
