# -*- coding: utf-8 -*-
"""xref.py: referencias cruzadas sobre el text.bin de main 3.0.0.

uso:
  python3 xref.py va <hex_va> [...]    # ADRP+ADD / ADRP+LDR hacia una VA (rodata/data/bss)
  python3 xref.py bl <hex_addr> [...]  # BL/B hacia una direccion de texto (llamantes)
"""
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
TXT = os.environ.get("TEXT_BIN") or os.path.join(KIT, "build", "t_308c246b", "nso300", "text.bin")
T = open(TXT, "rb").read()


def prologue(addr):
    # ventana amplia: 0x164120 mide >0x1400 B y 0xa65958 >0xd00 B
    for off in range(addr & ~3, max(0, addr - 0x4000), -4):
        if struct.unpack_from("<I", T, off)[0] == 0xD503237F:
            return off
    return None


def xref_va(va):
    lo_page = va & ~0xFFF
    off_in = va & 0xFFF
    hits = []
    for off in range(0, len(T) - 4, 4):
        w = struct.unpack_from("<I", T, off)[0]
        if (w & 0x9F000000) != 0x90000000:
            continue
        immlo = (w >> 29) & 3
        immhi = (w >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & 0x100000:
            imm -= 0x200000
        if (off & ~0xFFF) + (imm << 12) != lo_page:
            continue
        rd = w & 0x1F
        for k in range(1, 7):
            o2 = off + k * 4
            if o2 >= len(T):
                break
            w2 = struct.unpack_from("<I", T, o2)[0]
            if (w2 & 0xFF800000) == 0x91000000 and ((w2 >> 5) & 0x1F) == rd and ((w2 >> 10) & 0xFFF) == off_in:
                hits.append((off, "add"))
                break
            if (w2 & 0xFFC00000) == 0xF9400000 and ((w2 >> 5) & 0x1F) == rd and (((w2 >> 10) & 0xFFF) * 8) == off_in:
                hits.append((off, "ldr"))
                break
    return hits


def xref_bl(target):
    hits = []
    for off in range(0, len(T) - 4, 4):
        w = struct.unpack_from("<I", T, off)[0]
        if (w & 0xFC000000) not in (0x94000000, 0x14000000):
            continue
        imm = w & 0x03FFFFFF
        if imm & 0x02000000:
            imm -= 0x04000000
        if off + imm * 4 == target:
            hits.append(off)
    return hits


if len(sys.argv) >= 3 and sys.argv[1] == "va":
    for a in sys.argv[2:]:
        va = int(a, 16)
        h = xref_va(va)
        print("== VA %#x: %d refs" % (va, len(h)))
        for off, kind in h:
            st = prologue(off)
            print("   %#x %s (func %s)" % (off, kind, hex(st) if st else "?"))
elif len(sys.argv) >= 3 and sys.argv[1] == "bl":
    for a in sys.argv[2:]:
        t = int(a, 16)
        h = xref_bl(t)
        print("== BL/B -> %#x: %d sitios" % (t, len(h)))
        for off in h:
            st = prologue(off)
            print("   %#x (func %s)" % (off, hex(st) if st else "?"))
