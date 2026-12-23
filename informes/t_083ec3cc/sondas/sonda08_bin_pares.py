# -*- coding: utf-8 -*-
"""t_083ec3cc — contextos de lecturas +0x5B/+0x5F; filtro por cercania entre ambos y por #0x64."""
import json
import os
import struct

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
NSO = os.path.join(RAIZ, "build", "t_308c246b", "nso300")
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM  # noqa: E402

info = json.load(open(os.path.join(NSO, "segmentos.json"), encoding="utf-8"))
base_t = [s["base"] for s in info["segments"] if s["name"] == "text"][0]
text = open(os.path.join(NSO, "text.bin"), "rb").read()
palabras = struct.unpack("<%dI" % (len(text) // 4), text)
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)

sitios = {0x5B: [], 0x5F: []}
for i, w in enumerate(palabras):
    if (w & 0xFFC00000) in (0x39400000,):  # ldrb (uimm)
        imm = (w >> 10) & 0xFFF
        if imm in sitios:
            sitios[imm].append(base_t + i * 4)

def win(a, antes=30, despues=10):
    lo = max(0, a - antes * 4 - base_t)
    hi = min(len(text), a + despues * 4 - base_t)
    return list(md.disasm(text[lo:hi], base_t + lo))

print("sitios 0x5B=%d 0x5F=%d" % (len(sitios[0x5B]), len(sitios[0x5F])))
# cercania
print("=" * 78)
print("pares (5B,5F) a distancia <= 0x400 bytes")
cerc = []
for a in sitios[0x5B]:
    for b in sitios[0x5F]:
        if abs(a - b) <= 0x400:
            cerc.append((min(a, b), abs(a - b), a, b))
cerc.sort()
for lo, d, a, b in cerc:
    print("  %08x  dist=%#x  5B@%08x 5F@%08x" % (lo, d, a, b))
print("total pares cercanos:", len(cerc))

# filtrar sitios 5B con #0x64 en +/-40 insns
print("=" * 78)
print("sitios 5B con #0x64/#100 cerca (<=40 insns)")
for a in sitios[0x5B]:
    ins = win(a, 40, 20)
    txt = " ".join(x.mnemonic + " " + x.op_str for x in ins)
    if "#0x64" in txt or "#100" in txt:
        print("  %08x  (0x64 cerca)" % a)

# imprimir contexto de los pares cercanos
for lo, d, a, b in cerc[:8]:
    print("=" * 78)
    print("CONTEXTO par %08x / %08x" % (a, b))
    for x in win(lo, 20, 30):
        marca = ">>" if x.address in (a, b) else "  "
        print("%s %08x %-8s %s" % (marca, x.address, x.mnemonic, x.op_str))
