"""Desensamblado de las funciones que tocan kUiOwner y tienen un 0x10f8."""
import os
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_MEM

NSO = os.environ.get("PKP_NSO_OUT", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
BASE = 0x7100000000
txt = open(os.path.join(NSO, "text.bin"), "rb").read()
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
md.detail = True

RANGOS = [
    (0xB86460, 0xB86700), (0xF4C8C0, 0xF4CC94), (0xF5D800, 0xF5D924), (0xF5F020, 0xF5F130),
    (0xF5F140, 0xF5F290), (0xFA5280, 0xFA5500), (0xFB20A0, 0xFB2354), (0xFBCEA0, 0xFBD04C),
    (0xFBD160, 0xFBD30C), (0xFBD900, 0xFBDB68), (0xFF5820, 0xFF5964), (0x1026760, 0x1027A6C),
    (0x1028C60, 0x1028D84), (0x1037880, 0x10379C0), (0x1107FAC, 0x11081F8), (0x116C6D8, 0x116C868),
    (0x1170A5C, 0x1170BEC),
]
for s, e in RANGOS:
    print("==== fn 0x%x..0x%x" % (s, e))
    for ins in md.disasm(txt[s:e], BASE + s):
        off = ins.address - BASE
        mark = ""
        for op in ins.operands:
            if op.type == ARM64_OP_MEM and op.mem.disp in (0x10F8, 0x10F0, 0x1100):
                mark = "   <== stack?"
        print("  %x: %-10s %s%s" % (off, ins.mnemonic, ins.op_str, mark))
