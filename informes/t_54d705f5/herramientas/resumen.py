# -*- coding: utf-8 -*-
"""resumen.py — resumen de una funcion de main 3.0.0: llamadas, stores, literales.

uso: python3 resumen.py <hex_ini> <n_insns_hex|dec> [--all]
Lista solo:
 - bl / b / b.cond / blr / br  (con destino)
 - str/strb/strh/str w/ offsets de struct > 0x100
 - adrp (+ offset) y add de literales
 - cbz/cbnz/tbz/tbnz con destino
Con --all imprime todas las instrucciones.
"""
import os
import sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
T = open(os.path.join(KIT, "build", "t_308c246b", "nso300", "text.bin"), "rb").read()
MD = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

if __name__ == "__main__":
    a = int(sys.argv[1], 16)
    n = int(sys.argv[2], 0)
    todo = "--all" in sys.argv
    for i in MD.disasm(T[a:a + n * 4], a):
        s = "%s %s" % (i.mnemonic, i.op_str)
        if todo:
            print("  %#08x %s" % (i.address, s))
            continue
        m = i.mnemonic
        keep = False
        if m in ("bl", "b", "br", "blr") or m.startswith("b."):
            keep = True
        elif m in ("cbz", "cbnz", "tbz", "tbnz"):
            keep = True
        elif m.startswith("str") or m.startswith("stur"):
            keep = True
        elif m.startswith("ldr") or m.startswith("ldur"):
            keep = True
        elif m.startswith("adrp") or m == "add" or m == "mov" or m == "movz" or m == "movn" or m == "movk":
            keep = "#" in s or "0x" in s
        elif m.startswith("cmp") or m.startswith("sub") and "#0x" in s:
            keep = "#" in s
        if keep:
            print("  %#08x %s" % (i.address, s))
