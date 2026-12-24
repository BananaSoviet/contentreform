"""Barrido de main (3.0.0) buscando accesos a offsets de la pila de pantallas.

Filtra palabras ARM64 cuyo imm12 (bits 21:10) valga un multiplo escalado de
0x10f8 y desensambla alrededor con capstone para confirmar el operando.
Imprime la funcion (de functions.tsv) que contiene cada acierto.
"""
import array
import bisect
import os
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM

NSO = os.environ.get("PKP_NSO_OUT", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
FUNCS = os.environ.get("PKP_FUNCS", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/functions.tsv")
BASE = 0x7100000000
TARGETS = [int(x, 0) for x in (sys.argv[1:] or ["0x10f8"])] if len(sys.argv) > 1 else [0x10F8]

txt = open(os.path.join(NSO, "text.bin"), "rb").read()
words = array.array("I")
words.frombytes(txt[: len(txt) // 4 * 4])

starts, ends, srcs = [], [], []
with open(FUNCS, "r", encoding="utf-8") as f:
    f.readline()
    for line in f:
        a, b, sz, src, ef, sym = line.rstrip("\n").split("\t")
        starts.append(int(a, 16))
        ends.append(int(b, 16))
        srcs.append(sym)

md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
md.detail = True


def fn_of(off):
    i = bisect.bisect_right(starts, off) - 1
    if i >= 0 and off < ends[i]:
        return starts[i], ends[i], srcs[i]
    return None


def imm12_candidates(t):
    vals = {t}
    for sh in (2, 3, 4):
        if t % (1 << sh) == 0:
            vals.add(t >> sh)
    return vals


for t in TARGETS:
    cand = imm12_candidates(t)
    print("target 0x%x: imm12 candidatos %s" % (t, sorted(hex(c) for c in cand)))
    hits = []
    for i, w in enumerate(words):
        if ((w >> 10) & 0xFFF) in cand:
            hits.append(i)
    print("  palabras candidatas: %d" % len(hits))
    seen_fn = {}
    for i in hits:
        off = i * 4
        code = txt[max(0, off - 16): min(len(txt), off + 20)]
        lo = max(0, off - 16)
        ok = False
        desc = []
        for ins in md.disasm(code, BASE + lo):
            val = None
            for op in ins.operands:
                if op.type == ARM64_OP_IMM:
                    val = op.imm
                elif op.type == ARM64_OP_MEM:
                    val = op.mem.disp
                if val == t:
                    ok = True
                    desc.append("%x: %s %s" % (ins.address - BASE, ins.mnemonic, ins.op_str))
            if ins.address - BASE > off + 12:
                break
        if ok:
            f = fn_of(off)
            key = f[0] if f else None
            if key not in seen_fn:
                seen_fn[key] = (off, desc[:2])
    print("  funciones con acceso real: %d" % len(seen_fn))
    for k in sorted(seen_fn, key=lambda x: (x is None, x)):
        off, desc = seen_fn[k]
        f = fn_of(off)
        print("    fn 0x%x..0x%x src=%s  (acc 0x%x): %s" % (f[0], f[1], f[2] or "-", off, "; ".join(desc)))
