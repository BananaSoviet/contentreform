# -*- coding: utf-8 -*-
"""llamadores.py — quien llama (BL/B) a una VA en text.bin de main 3.0.0.

uso: python3 llamadores.py <hex_va> [<hex_va> ...]
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
sys.path.insert(0, os.path.join(KIT, "informes", "t_308c246b", "herramientas"))
import xref  # noqa: E402


def dentro_de(addr):
    """prologo (pacibsp/autibsp) mas cercano hacia atras"""
    return xref.prologue(addr)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        va = int(a, 16)
        calls = sorted(xref.xref_bl(va))
        print("== %#x  (%d llamadores)" % (va, len(calls)))
        for c in calls:
            st = dentro_de(c)
            print("   en %#x  (func %#x)  word=%#010x" % (c, st if st else 0, int.from_bytes(xref.T[c:c + 4], "little")))
