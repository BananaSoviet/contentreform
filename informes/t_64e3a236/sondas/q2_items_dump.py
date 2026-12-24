#!/usr/bin/env python3
"""q2 (solo lectura 3.0.0): volcado tabular de #1097 con grupo +42 y nombre ES.
Escribe CSV en la ruta --csv (evidencia) y un resumen por grupo y categoria."""
import os, struct, sys, csv
from collections import Counter, defaultdict
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import ktgl
from pokopia.tables import registry, textpool
ROM = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
LANGS = ("jp","en","fr","it","de","es","zh-TW","kr","zh-CN")
def u16(d,o): return struct.unpack_from("<H",d,o)[0]
def u32(d,o): return struct.unpack_from("<I",d,o)[0]
registry.activate("3.0.0"); b = bases.by_name("3.0.0")
ents = ktgl.read_index(os.path.join(ROM,"LI_C0_R.IDX")); blob = ktgl.read_file(os.path.join(ROM,"LD_C0_R.BIN"))
g = lambda i: ktgl.unpack_entry(blob, ents[i], i)
items = g(b.item_table)
nid = b.text_names_start + LANGS.index("es"); sp = registry.get(nid, "3.0.0")
slots = g(nid)[sp.pool_start:].split(b"\0")
did = b.text_desc_start + LANGS.index("es")
dslots = textpool.parse(did, g(did)).slots(g(did))
def nombre(ni, slot=0):
    k = 6*((ni+3)-4)+slot
    return slots[k].decode("utf-8","replace") if 0 <= k < len(slots) else ""
def desc(ni):
    return dslots[ni].decode("utf-8","replace") if ni < len(dslots) and dslots[ni] else ""
out = sys.argv[sys.argv.index("--csv")+1] if "--csv" in sys.argv else None
rows = []
for r in range(b.item_count):
    f = items[64 + b.item_stride*r : 64 + b.item_stride*(r+1)]
    ni = u16(f, 34)
    rows.append({"fila": r, "grupo": f[42], "nameIndex": ni, "nombre_es": nombre(ni),
                 "plural_es": nombre(ni, 2), "bloque": nombre(ni, 3), "bloque_pl": nombre(ni, 5),
                 "desc_es": desc(ni), "len_desc": len(desc(ni)),
                 "off08": u16(f, 8), "off12": u16(f, 12), "off16": u16(f, 16), "off20": u32(f, 20),
                 "off26": u16(f, 26), "off32": u16(f, 32), "off38": f[38], "off39": f[39],
                 "off45": f[45], "off46": f[46], "off47": f[47], "off54": f[54]})
if out:
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("csv:", out, len(rows))
for grp in (0, 1, 9, 10, 11):
    sel = [x for x in rows if x["grupo"] == grp]
    named = [x for x in sel if x["nombre_es"]]
    nd = {x["nameIndex"] for x in named}
    withdesc = [x for x in sel if x["len_desc"] > 0]
    print("grupo %2d filas=%4d con_nombre=%4d nameIndex_distintos=%4d con_desc=%4d bloques(+12>0)=%4d +8=%s"
          % (grp, len(sel), len(named), len(nd), len(withdesc), sum(1 for x in sel if x["off12"]>0),
             dict(sorted(Counter(x["off08"] for x in sel).items()))[:6] if False else ""))
    print("   +38:", dict(sorted(Counter(x["off38"] for x in named).items())))
    print("   +45:", dict(sorted(Counter(x["off45"] for x in named).items())),
          " +46:", dict(sorted(Counter(x["off46"] for x in named).items())),
          " +47:", dict(sorted(Counter(x["off47"] for x in named).items())))
    # prefijos de nombre
    pref = Counter()
    for x in named:
        w0 = x["nombre_es"].split()[0].strip().lower() if x["nombre_es"].split() else ""
        pref[w0] += 1
    print("   primeras palabras top25:", pref.most_common(25))
    # nombres con mismo nameIndex (variantes)
    rep = Counter(x["nameIndex"] for x in named)
    print("   nameIndex repetidos:", sum(1 for k,v in rep.items() if v>1), "max", max(rep.values()) if rep else 0)
