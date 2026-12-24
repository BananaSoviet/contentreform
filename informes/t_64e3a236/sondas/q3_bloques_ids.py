#!/usr/bin/env python3
"""q3: ids de bloque (+12) de #1097, duplicados entre grupos, filas sin nombre y
bloques del grupo 10/11 usados en los saves. Solo lectura."""
import os, struct, sys
from collections import Counter, defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import ktgl
from pokopia.tables import registry, textpool
ROM = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
SAVES = ("C:/Games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341",
         "C:/Games/switch2/Recompia-0.25.5/save/account/7e1dc468cceac8f4cddfc8811ec5020e")
LANGS = ("jp","en","fr","it","de","es","zh-TW","kr","zh-CN")
def u16(d,o): return struct.unpack_from("<H",d,o)[0]
registry.activate("3.0.0"); b = bases.by_name("3.0.0")
ents = ktgl.read_index(os.path.join(ROM,"LI_C0_R.IDX")); blob = ktgl.read_file(os.path.join(ROM,"LD_C0_R.BIN"))
g = lambda i: ktgl.unpack_entry(blob, ents[i], i)
items = g(b.item_table)
nid = b.text_names_start + LANGS.index("es"); sp = registry.get(nid, "3.0.0")
slots = g(nid)[sp.pool_start:].split(b"\0")
def nombre(ni, slot=0):
    k = 6*((ni+3)-4)+slot
    return slots[k].decode("utf-8","replace") if 0 <= k < len(slots) else ""
rows = []
for r in range(b.item_count):
    f = bytes(items[64+56*r:64+56*(r+1)])
    rows.append((r, f[42], u16(f,34), u16(f,12), f[38], u16(f,8), f[45], f[46], f[47], f[54]))
by_bid = defaultdict(list)
for t in rows:
    if 1 <= t[3] <= 2046:
        by_bid[t[3]].append(t)
dup = {k: v for k, v in by_bid.items() if len(v) > 1}
print("ids de bloque (1..2046) en #1097: %d; con >1 fila: %d; filas en ids duplicados: %d" % (len(by_bid), len(dup), sum(len(v) for v in dup.values())))
mix = {k: v for k, v in dup.items() if len({x[1] for x in v}) > 1}
print("ids de bloque con filas de grupos distintos: %d" % len(mix))
for k in sorted(mix)[:20]:
    print("   bid %4d: %s" % (k, [(x[0], x[1], nombre(x[2])) for x in mix[k]]))
# duplicados dentro del mismo grupo
same = {k: v for k, v in dup.items() if len({x[1] for x in v}) == 1}
print("ids de bloque con >1 fila del MISMO grupo: %d; ejemplo:" % len(same))
for k in sorted(same)[:7]:
    print("   bid %4d grp %d: %s" % (k, same[k][0][1], [(x[0], nombre(x[2])) for x in same[k]]))
# filas sin nombre por grupo
print("\nfilas sin nombre ES por grupo:")
for grp in (10, 11):
    sel = [t for t in rows if t[1] == grp and not nombre(t[2])]
    print("  grupo %d: %d filas sin nombre (nameIndex %s)" % (grp, len(sel), sorted({t[2] for t in sel})))
    for t in sel[:40]:
        print("    fila %4d ni %4d bid %4d +38=%d +8=%d +45=%d +46=%d +47=%d +54=%d" % (t[0], t[2], t[3], t[4], t[5], t[6], t[7], t[8], t[9]))
# bloques de grupo 11: nombres y uso en STGDAT01
g11 = sorted(k for k, v in by_bid.items() if any(x[1] == 11 for x in v))
print("\nbloques (bid) con fila de grupo 11: %d" % len(g11))
for k in g11:
    v = by_bid[k]
    names = [nombre(x[2]) for x in v]
    print("   bid %4d %s" % (k, [(x[1], names[i]) for i, x in enumerate(v)]))
