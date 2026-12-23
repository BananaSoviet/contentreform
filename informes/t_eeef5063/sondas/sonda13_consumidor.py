# -*- coding: utf-8 -*-
"""Filtro mas estricto: ventanas de codigo con >=6 offsets distintos 0..83 sobre el
mismo registro base, incluyendo al menos 2 offsets >=0x30 y 2 <=0x2f."""
import pickle, os, re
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
        acc.append((k, reg, v, a, m))
print("accesos:", len(acc))
# por registro: ventana deslizante de 400 instrucciones
from collections import defaultdict
porreg = defaultdict(list)
for k, reg, v, a, m in acc:
    porreg[reg].append((k, v, a, m))
cands = []
for reg, L in porreg.items():
    j = 0
    for i in range(len(L)):
        if j < i: j = i
        while j + 1 < len(L) and L[j + 1][0] - L[i][0] <= 400:
            j += 1
        win = L[i:j + 1]
        offs = sorted(set(x[1] for x in win))
        hi = [o for o in offs if o >= 0x30]
        lo = [o for o in offs if o <= 0x2f]
        if len(offs) >= 6 and len(hi) >= 2 and len(lo) >= 2:
            cands.append((len(offs), win[0][2], win[-1][2], reg, offs))
# dedupe por rango solapado
cands.sort(key=lambda x: -x[0])
vistos = []
out = []
for c in cands:
    if any(c[1] >= a and c[2] <= b for _, a, b, _, _ in vistos):
        continue
    vistos.append(c); out.append(c)
    if len(out) >= 15: break
print("ventanas candidatas:", len(out))
for n, a0, a1, reg, offs in out:
    print("  %2d offs %08x..%08x %s %s" % (n, a0, a1, reg, offs))
if out:
    n, a0, a1, reg, offs = out[0]
    print("\n--- instrucciones de la primera (offs %s)" % offs)
    for k, r, v, a, m in acc:
        if a0 <= a <= a1 and r == reg and v in offs:
            print("%08x %-8s %s" % (a, m, insns[k][2]))
