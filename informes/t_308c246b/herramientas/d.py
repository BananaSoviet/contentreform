# -*- coding: utf-8 -*-
"""d.py: desensambla main 3.0.0 (ARM64) con capstone.

Requiere: python3 con capstone (en este PC: python3/py 3.14 + capstone 5.0.7)
y el text.bin extraido con extraer_nso.py (build/t_308c246b/nso300/text.bin).

uso:
  python3 d.py <hex_addr> [n_insns=0x40]
  python3 d.py func <hex_addr> [max_insns=0x400]
"""
import os
import struct
import sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
TXT = os.environ.get("TEXT_BIN") or os.path.join(KIT, "build", "t_308c246b", "nso300", "text.bin")
T = open(TXT, "rb").read()
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)


def dis(addr, n):
    base = addr
    for i in md.disasm(T[base:base + n * 4], base):
        print("  %#08x %-8s %s" % (i.address, i.mnemonic, i.op_str))


def prologue(addr):
    for off in range(addr & ~3, max(0, addr - 0xC00), -4):
        if struct.unpack_from("<I", T, off)[0] == 0xD503237F:
            return off
    return None


if __name__ == "__main__":
    if sys.argv[1] == "func":
        a = int(sys.argv[2], 16)
        n = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x400
        st = prologue(a)
        print("#### func %s (site %#x)" % (hex(st) if st else "?", a))
        dis(st if st else a, n)
    else:
        a = int(sys.argv[1], 16)
        n = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x40
        dis(a, n)
