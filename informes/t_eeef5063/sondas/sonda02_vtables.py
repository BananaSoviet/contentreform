# -*- coding: utf-8 -*-
"""Desensambla las vtables candidatas de las clases de tabla 44 y sus funciones."""
from comun_ee import va_leer, seg
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
import struct
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
VTS = [0x33c3a9c, 0x33c002c, 0x33fe4dc, 0x3400b6c, 0x34024cc, 0x3404bc4,
       0x34099b4, 0x340a1dc, 0x340df7c, 0x341537c, 0x341c2f4, 0x341f214,
       0x35a8d84]
def dis(va, n):
    b = va_leer(va, n * 4)
    return list(md.disasm(b, va))[:n]
for vt in VTS:
    q = [struct.unpack("<Q", va_leer(vt + 8 * k, 8))[0] for k in range(12)]
    print("\n=== vtable %#x" % vt)
    for k, p in enumerate(q):
        if p and p < 0x2890000:
            ins = dis(p, 6)
            txt = "; ".join("%s %s" % (i.mnemonic, i.op_str) for i in ins[:4])
            print("  +%02x %#x: %s" % (k * 8, p, txt))
        elif p:
            print("  +%02x %#x (fuera de text)" % (k * 8, p))
