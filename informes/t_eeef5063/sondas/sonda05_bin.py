# -*- coding: utf-8 -*-
"""Barrido del text 3.0.0: funciones que leen [x, #0x2b] (43) junto a [x, #0x5f] (modelo)
o ldrh [x, #6] (item) y offset de pieza; imprime ventanas de codigo."""
from comun_ee import seg
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
import pickle, os

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evidencia", "insns.pkl")
if os.path.exists(CACHE):
    insns = pickle.load(open(CACHE, "rb"))
else:
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    md.detail = False
    md.skipdata = True
    text = seg("text")
    insns = []
    for i in md.disasm(text, 0):
        insns.append((i.address, i.mnemonic, i.op_str))
    pickle.dump(insns, open(CACHE, "wb"))
print("instrucciones", len(insns))
# localizar ldrb/ldrh/ldr con offsets concretos
from collections import defaultdict
hits = defaultdict(list)
for k, (a, m, o) in enumerate(insns):
    if m.startswith("ldr") or m.startswith("str"):
        for off in ("#0x2b]", "#0x5f]", "#0x26]", "#0x54", "#0x2a]", "#0x26,", "#0x27]", "#0x28]", "#0x29]"):
            if off in o:
                hits[off].append(k)
for off in hits:
    print("  %-8s %d" % (off, len(hits[off])))
# funciones con ldrb [x,#0x2b] y ldrb [x,#0x5f] en ventana de 150 insns
cand = []
for k in hits["#0x2b]"]:
    for k2 in hits["#0x5f]"]:
        if abs(k - k2) <= 120:
            cand.append((k, k2))
print("pares 0x2b/0x5f cercanos:", len(cand))
print("ejs", cand[:30])
# ventanas
for k, k2 in cand[:6]:
    lo = max(0, min(k, k2) - 40); hi = min(len(insns), max(k, k2) + 40)
    print("\n--- ventana %#x .. %#x" % (insns[lo][0], insns[hi-1][0]))
    for a, m, o in insns[lo:hi]:
        mark = " <<<" if (a == insns[k][0] or a == insns[k2][0]) else ""
        print("%08x: %-8s %s%s" % (a, m, o, mark))
