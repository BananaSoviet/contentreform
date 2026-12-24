"""Resuelve referencias ADRP(+ADD/LDR/STR) de main 3.0.0 a direcciones del
modulo (text/rodata/data) y las guarda en un TSV para consultas.

Uso: python p04_refs.py            -> escribe refs.tsv en scratch
"""
import os
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_REG, ARM64_OP_IMM, ARM64_OP_MEM

NSO = os.environ.get("PKP_NSO_OUT", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
FUNCS = os.environ.get("PKP_FUNCS", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/functions.tsv")
OUT = os.path.join(NSO, "refs.tsv")
BASE = 0x7100000000

txt = open(os.path.join(NSO, "text.bin"), "rb").read()
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
md.detail = True

funcs = []
with open(FUNCS, "r", encoding="utf-8") as f:
    f.readline()
    for line in f:
        a, b, sz, src, ef, sym = line.rstrip("\n").split("\t")
        funcs.append((int(a, 16), int(b, 16)))

out = open(OUT, "w", encoding="utf-8")
n_ref = 0
for fi, (s, e) in enumerate(funcs):
    code = txt[s:e]
    regs = {}
    for ins in md.disasm(code, BASE + s):
        pc = ins.address - BASE
        m = ins.mnemonic
        ops = ins.operands
        if m == "adrp" and len(ops) == 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_IMM:
            regs[ins.reg_name(ops[0].reg)] = ops[1].imm - BASE
            continue
        if m in ("add", "ldr", "str", "ldrb", "strb", "ldrh", "strh", "ldrsw", "ldrsb", "ldrsh", "ldrsh") and len(ops) >= 2:
            if ops[1].type == ARM64_OP_REG:
                rn = ins.reg_name(ops[1].reg)
                if rn in regs and ops[2].type == ARM64_OP_IMM:
                    tgt = regs[rn] + ops[2].imm
                    out.write("%x\t%x\t%s\t%s %s\n" % (pc, tgt, ins.mnemonic, ins.mnemonic, ins.op_str))
                    n_ref += 1
                continue
            if ops[1].type == ARM64_OP_MEM:
                rn = ins.reg_name(ops[1].mem.base)
                if rn in regs:
                    tgt = regs[rn] + ops[1].mem.disp
                    out.write("%x\t%x\t%s\t%s %s\n" % (pc, tgt, ins.mnemonic, ins.mnemonic, ins.op_str))
                    n_ref += 1
                    continue
            if ops[0].type == ARM64_OP_REG and len(ops) == 2 and ops[1].type == ARM64_OP_REG and m in ("mov",):
                d = ins.reg_name(ops[0].reg)
                rn = ins.reg_name(ops[1].reg)
                if rn in regs:
                    regs[d] = regs[rn]
        # kill dest for other instructions writing a register that held an address
        if ops and ops[0].type == ARM64_OP_REG and m not in ("cmp", "cmn", "tst", "str", "stp", "strb", "strh", "stur", "b", "bl", "ret", "cbz", "cbnz", "tbz", "tbnz"):
            if m not in ("adrp", "add", "ldr", "ldrb", "ldrh", "ldrsw", "ldrsb", "ldrsh", "mov"):
                regs.pop(ins.reg_name(ops[0].reg), None)
    if fi % 10000 == 0:
        print("fn %d/%d refs %d" % (fi, len(funcs), n_ref), flush=True)
out.close()
print("total refs %d -> %s" % (n_ref, OUT))
