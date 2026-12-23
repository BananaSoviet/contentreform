# -*- coding: utf-8 -*-
"""t_083ec3cc — barrido en text (NSO 3.0.0) de lecturas byte a +0x5B / +0x5F (shape / clase) y +0x5A."""
import json
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
NSO = os.path.join(RAIZ, "build", "t_308c246b", "nso300")
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM  # noqa: E402

info = json.load(open(os.path.join(NSO, "segmentos.json"), encoding="utf-8"))
base_t = [s["base"] for s in info["segments"] if s["name"] == "text"][0]
text = open(os.path.join(NSO, "text.bin"), "rb").read()
print("text base=%#x size=%d" % (base_t, len(text)))
palabras = struct.unpack("<%dI" % (len(text) // 4), text)

INM = {0x5B: "shape", 0x5F: "clase95", 0x5A: "prev5a", 0x5E: "prev5e"}
hallazgos = {k: [] for k in INM}
for i, w in enumerate(palabras):
    op = w & 0xFFC00000
    if op in (0x39400000, 0x39600000, 0x39800000, 0x39A00000, 0x39C00000, 0x39E00000):
        imm = (w >> 10) & 0xFFF
        if imm in INM:
            hallazgos[imm].append((base_t + i * 4, w, "ldr?"))
    if op in (0x39000000, 0x39200000, 0x39400000):
        pass
for imm, lst in hallazgos.items():
    print("  imm +%#x (%s): %d instrucciones" % (imm, INM[imm], len(lst)))
    for a, w, t in lst[:40]:
        print("    %08x %08x" % (a, w))

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
for imm in (0x5B, 0x5F):
    lst = hallazgos[imm]
    print("=" * 78)
    print("CONTEXTO de imm +%#x: %d sitios" % (imm, len(lst)))
    for a, w, t in lst[:25]:
        lo = max(0, a - 24 * 4 - base_t)
        hi = min(len(text), a + 12 * 4 - base_t)
        print("--- sitio %#x" % a)
        for ins in md.disasm(text[lo:hi], base_t + lo):
            marca = ">>" if ins.address == a else "  "
            print("%s %08x %-8s %s" % (marca, ins.address, ins.mnemonic, ins.op_str))
