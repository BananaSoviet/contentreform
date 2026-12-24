"""Localiza llamadas (BL/B) a un offset objetivo y las desensambla en contexto."""
import bisect
import os
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

NSO = os.environ.get("PKP_NSO_OUT", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
FUNCS = os.environ.get("PKP_FUNCS", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/functions.tsv")
BASE = 0x7100000000
txt = open(os.path.join(NSO, "text.bin"), "rb").read()
starts, ends = [], []
with open(FUNCS, encoding="utf-8") as f:
    f.readline()
    for line in f:
        a, b, *_ = line.split("\t")
        starts.append(int(a, 16))
        ends.append(int(b, 16))

tgt = int(sys.argv[1], 16)
ctx = int(sys.argv[2]) if len(sys.argv) > 2 else 0
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
n = len(txt) // 4
words = struct.unpack("<%dI" % n, txt[: n * 4])
callers = []
for i, w in enumerate(words):
    if (w & 0x7C000000) == 0x14000000:  # B o BL
        imm = w & 0x03FFFFFF
        if imm & 0x02000000:
            imm -= 0x04000000
        if i * 4 + imm * 4 == tgt:
            callers.append(i * 4)
print("llamadas a 0x%x: %d" % (tgt, len(callers)))
for pc in callers:
    j = bisect.bisect_right(starts, pc) - 1
    fn = starts[j] if j >= 0 and pc < ends[j] else None
    print("  pc=0x%x fn=0x%s" % (pc, ("%x" % fn) if fn else "?"))
    if ctx:
        a = max(fn if fn else pc - 16, pc - ctx)
        for ins in md.disasm(txt[a:pc + 16], BASE + a):
            off = ins.address - BASE
            print("      %x: %-10s %s%s" % (off, ins.mnemonic, ins.op_str, "  <== CALL" if off == pc else ""))
