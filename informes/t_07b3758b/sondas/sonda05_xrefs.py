# -*- coding: utf-8 -*-
"""t_07b3758b sonda 5 — quien referencia la vtable de clase de tabla y que
lee el loader compartido (posible lista de tablas con nombres).

Solo lectura de build/t_308c246b/nso300.
"""
from __future__ import annotations

import json
import os
import struct

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
NSO = os.path.join(RAIZ, "build", "t_308c246b", "nso300")

seg = json.load(open(os.path.join(NSO, "segmentos.json"), encoding="utf-8"))
BASE = {s["name"]: s["base"] for s in seg["segments"]}
DATA = {s["name"]: open(os.path.join(NSO, s["name"] + ".bin"), "rb").read()
        for s in seg["segments"]}
T = DATA["text"]
TB = BASE["text"]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)


def des(va, n_instr=60):
    off = va - TB
    out = []
    for i, ins in enumerate(md.disasm(T[off:off + n_instr * 4], va)):
        out.append("%08x: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
        if i + 1 >= n_instr:
            break
    return out


def xrefs_data(va, limite=5000000):
    """Referencias ADRP+ADD/LDR que construyen exactamente `va` en text."""
    hits = []
    # ADRP xN, page ; ADD xM, xN, #lo  -> page = pc&~0xfff + imm
    insns = list(md.disasm(T[:limite], TB))
    ult = {}
    for ins in insns:
        if ins.mnemonic == "adrp":
            try:
                reg, pag = ins.op_str.split(", ")
                val = int(pag, 0)
            except ValueError:
                continue
            ult[reg] = (val, ins.address)
        elif ins.mnemonic in ("add", "ldr", "str") and ult:
            try:
                partes = [p.strip() for p in ins.op_str.split(",")]
                reg_src = partes[1] if ins.mnemonic == "add" else None
                if ins.mnemonic == "add" and len(partes) == 3 and partes[2].startswith("#"):
                    base = partes[1]
                    if base in ult:
                        val = ult[base][0] + int(partes[2][1:], 0)
                        if val == va:
                            hits.append(ins.address)
            except Exception:
                pass
    return hits


# 1) cadenas de rodata con pinta de nombres de tabla
R = DATA["rodata"]
RB = BASE["rodata"]
import re
todas = [(m.start(), m.group().decode("ascii", "replace"))
         for m in re.finditer(rb"[ -~]{4,}", R)]
pat = re.compile(r"(?i)kid|table|\.tbl|dbdata|records")
cand = [(o, s) for o, s in todas if pat.search(s) and len(s) < 90]
print("cadenas rodata con kid/table/dbdata/records: %d (muestra 40)" % len(cand))
for o, s in cand[:40]:
    print("  %#x %r" % (RB + o, s))

# 2) referencias a la vtable de #1227
print("\n== xrefs a la vtable de #1227 (0x340fd20) ==")
for h in xrefs_data(0x340fd20)[:20]:
    print("  %#x" % h)

# 3) disasm de la funcion compartida de la vtable (0xb145c0) y del stub 0xbdd9bc
for va, nom in ((0xb145c0, "vtable[0] compartida"), (0xbdd9bc, "stub id 1227"),
                (0x340fd20, "vtable bytes")):
    if va >= TB + len(T):
        continue
    print("\n== %s @ %#x ==" % (nom, va))
    for l in des(va, 80 if "compartida" in nom else 12):
        print("  " + l)
