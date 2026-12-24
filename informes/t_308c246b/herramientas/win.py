# -*- coding: utf-8 -*-
"""win.py: ventana de desensamblado alrededor de una direccion de texto de main 3.0.0.

uso: python3 win.py <hex_addr> [antes=0x30] [despues=0x60]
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


def prologue(addr):
    for off in range(addr & ~3, max(0, addr - 0xC00), -4):
        if struct.unpack_from("<I", T, off)[0] == 0xD503237F:
            return off
    return None


a = int(sys.argv[1], 16)
antes = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x30
despues = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x60
st = prologue(a)
print("#### site %#x  func %s" % (a, hex(st) if st else "?"))
lo = a - antes
for i in md.disasm(T[lo:lo + antes + despues], lo):
    mark = ">>" if i.address == a else "  "
    print("%s %#08x %-8s %s" % (mark, i.address, i.mnemonic, i.op_str))
