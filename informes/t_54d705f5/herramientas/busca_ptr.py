# -*- coding: utf-8 -*-
"""busca_ptr.py — busca punteros (u64 little-endian) a una VA en los segmentos de main 3.0.0.

uso: python3 busca_ptr.py <hex_va> [<hex_va> ...]
Lee build/t_308c246b/nso300/{text,rodata,data}.bin (extraer_nso.py del kit).
"""
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
SEG = os.path.join(KIT, "build", "t_308c246b", "nso300")

SECS = [("text", 0x0, "text.bin"), ("rodata", None, "rodata.bin"), ("data", None, "data.bin")]
import json
meta = json.load(open(os.path.join(SEG, "segmentos.json"), encoding="utf-8"))
BASES = {s["name"]: s["base"] for s in meta["segments"]}


def busca(va):
    out = []
    for name in ("text", "rodata", "data"):
        base = BASES[name]
        raw = open(os.path.join(SEG, name + ".bin"), "rb").read()
        pat = struct.pack("<Q", va)
        i = raw.find(pat)
        while i != -1:
            out.append((name, base + i))
            i = raw.find(pat, i + 1)
    return out


if __name__ == "__main__":
    for a in sys.argv[1:]:
        va = int(a, 16)
        hits = busca(va)
        print("== ptr -> %#x: %d" % (va, len(hits)))
        for name, at in hits:
            print("   %s %#x" % (name, at))
