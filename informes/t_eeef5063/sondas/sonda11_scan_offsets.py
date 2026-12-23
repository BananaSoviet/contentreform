# -*- coding: utf-8 -*-
"""Barrido heuristico del text 3.0.0: funciones/ventanas que acceden a >=5 offsets
distintos en 0..83 sobre un mismo registro base (candidatas a consumir una fila de 84 B)."""
import pickle, os, re
from collections import defaultdict, deque
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evidencia", "insns.pkl")
insns = pickle.load(open(CACHE, "rb"))
rx = re.compile(r"\[(x\d+)(?:, #(0x[0-9a-f]+))?\]")
acc = []
for k, (a, m, o) in enumerate(insns):
    if not (m.startswith("ldr") or m.startswith("str")):
        continue
    mm = rx.search(o)
    if not mm: continue
    reg, off = mm.group(1), mm.group(2)
    if reg == "sp" or off is None: continue
    v = int(off, 16)
    if 0 < v <= 0x53:
        acc.append((k, reg, v, m))
print("accesos a offsets 1..0x53:", len(acc))
# ventanas por funcion aproximada: agrupa accesos con gaps < 150 instrucciones
grupos = []
cur = [acc[0]]
for x in acc[1:]:
    if x[0] - cur[-1][0] <= 150:
        cur.append(x)
    else:
        grupos.append(cur); cur = [x]
grupos.append(cur)
print("grupos:", len(grupos))
cands = []
for g in grupos:
    offs = defaultdict(set)
    for k, reg, v, m in g:
        offs[reg].add(v)
    for reg, s in offs.items():
        if len(s) >= 5:
            cands.append((len(s), g[0][0], g[-1][0], reg, sorted(s)))
cands.sort(reverse=True)
print("grupos con >=5 offsets distintos sobre un registro:", len(cands))
for n, k0, k1, reg, s in cands[:25]:
    print("  %2d offs %08x..%08x reg %s : %s" % (n, insns[k0][0], insns[k1][0], reg, s))
if cands:
    n, k0, k1, reg, s = cands[0]
    print("\n--- volcado del mayor: %08x..%08x (%d insns, reg %s, offs %s)" % (
        insns[k0][0], insns[k1][0], k1 - k0 + 1, reg, s))
    for a, m, o in insns[max(0, k0 - 20): min(len(insns), k1 + 20)]:
        print("%08x: %-8s %s" % (a, m, o))
