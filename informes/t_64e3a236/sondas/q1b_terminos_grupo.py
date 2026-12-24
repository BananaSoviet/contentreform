import os, struct, sys
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import ktgl
from pokopia.tables import registry, textpool
ROM3 = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
LANGS = ("jp","en","fr","it","de","es","zh-TW","kr","zh-CN")
TERMS = ("césped","cesped","prado","hierba","terreno","suelo","tierra","pradera","arena","coral","marino","arrecife")
def u16(d,o): return struct.unpack_from("<H",d,o)[0]
registry.activate("3.0.0")
b = bases.by_name("3.0.0")
ents = ktgl.read_index(os.path.join(ROM3,"LI_C0_R.IDX"))
blob = ktgl.read_file(os.path.join(ROM3,"LD_C0_R.BIN"))
g = lambda i: ktgl.unpack_entry(blob, ents[i], i)
items = g(b.item_table)
nid = b.text_names_start + LANGS.index("es")
sp = registry.get(nid, "3.0.0")
slots = g(nid)[sp.pool_start:].split(b"\0")
def nombre(ni, slot=0):
    k = 6*((ni+3)-4)+slot
    return slots[k].decode("utf-8","replace") if 0<=k<len(slots) else ""
by_ni = {}
for r in range(b.item_count):
    f = items[64+56*r:64+56*(r+1)]
    by_ni.setdefault(u16(f,34), []).append((r, bytes(f)))
for r in range(b.text_count):
    ni = r-3
    nm = nombre(ni)
    if not nm or not any(t in nm.lower() for t in TERMS):
        continue
    for rr, f in by_ni.get(ni, []):
        if f[42] in (10, 11, 9):
            print("grp %2d fila %4d ni %4d +8=%-4d +12=%-4d +38=%-2d +45=%d +46=%d +47=%d +54=%d %r"
                  % (f[42], rr, ni, u16(f,8), u16(f,12), f[38], f[45], f[46], f[47], f[54], nm))
