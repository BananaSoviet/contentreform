#!/usr/bin/env python3
"""q5 (solo lectura 3.0.0): familias de nombres en los grupos 10 y 11, el
'cesped' marino (ES/EN), y los campos +8/+38 por grupo con su recuento."""
from __future__ import annotations
import os, struct, sys
from collections import Counter
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import ktgl
from pokopia.tables import registry
ROM = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
ROM2 = "C:/Proyectos/dev/" + "Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
LANGS = ("jp","en","fr","it","de","es","zh-TW","kr","zh-CN")
def u16(d,o): return struct.unpack_from("<H",d,o)[0]
def u32(d,o): return struct.unpack_from("<I",d,o)[0]
def cargar(rom, bn):
    registry.activate(bn); b = bases.by_name(bn)
    ents = ktgl.read_index(os.path.join(rom,"LI_C0_R.IDX")); blob = ktgl.read_file(os.path.join(rom,"LD_C0_R.BIN"))
    g = lambda i: ktgl.unpack_entry(blob, ents[i], i)
    items = g(b.item_table)
    nid = b.text_names_start + LANGS.index("es"); sp = registry.get(nid, bn)
    es = g(nid)[sp.pool_start:].split(b"\0")
    eid = b.text_names_start + LANGS.index("en"); sp2 = registry.get(eid, bn)
    en = g(eid)[sp2.pool_start:].split(b"\0")
    def nm(sl, ni, slot=0):
        k = 6*((ni+3)-4)+slot
        return sl[k].decode("utf-8","replace") if 0 <= k < len(sl) else ""
    return b, items, es, en, nm
def main():
    b, items, es, en, nm = cargar(ROM, "3.0.0")
    b2, items2, es2, en2, nm2 = cargar(ROM2, "2.0.1a")
    pool2 = set(s for s in (x.decode("utf-8","replace") for x in es2) if s)
    print("tabla nombres ES 3.0.0 #%d: slots=%d no_vacios=%d | 2.0.1a #%d slots=%d no_vacios=%d"
          % (b.text_names_start+5, len(es), len([s for s in es if s]), b2.text_names_start+5, len(es2), len([s for s in es2 if s])))
    rows = []
    for r in range(b.item_count):
        f = items[64+56*r:64+56*(r+1)]
        ni = u16(f, 34)
        rows.append((r, f[42], ni, nm(es,ni), nm(es,ni,2), nm(es,ni,3), nm(en,ni), nm(en,ni,3), u16(f,8), u16(f,12), f[38], f[45], f[46], f[47], f[54]))
    print("\n-- cesped/terreno marino: ES / EN / bloque / campos")
    for t in rows:
        if t[1] in (10, 11) and any(k in " ".join((t[3], t[4], t[5], t[6])).lower() for k in ("musgo","hierba","hierbajo","algas","hiedra","arrecife","coral")):
            print("   f%-4d g%d ni %-4d ES=%-28r EN=%-32r blk=%-30r +12=%-4d +38=%-2d +8=%d"
                  % (t[0], t[1], t[2], t[3], t[6], t[5], t[9], t[10], t[8]))
    print("\n-- reparto de +8 (u16) por grupo")
    for grp in (1, 9, 10, 11):
        c = Counter(t[8] for t in rows if t[1] == grp and t[3])
        print("   grupo %2d: %s" % (grp, c.most_common(14)))
    print("\n-- familias por prefijo de nombre (ES singular) y grupo")
    pref = Counter()
    for t in rows:
        if t[1] in (10, 11) and t[3]:
            w = t[3].split()[0].lower()
            pref[(t[1], w)] += 1
    for grp in (10, 11):
        top = [(w, n) for (g, w), n in pref.most_common() if g == grp][:22]
        print("   grupo %2d: %s" % (grp, top))
    print("\n-- nombres con prefijos-clave por grupo")
    for pre in ("kit ", "set ", "papel ", "regalo de", "póster", "vinilo", "batido", "semillas", "Diario", "Boletín", "Aviso", "Revista", "Poké", "♪"):
        c = Counter(t[1] for t in rows if t[3].lower().startswith(pre.lower()))
        print("   %-10r -> %s" % (pre, dict(sorted(c.items()))))
    print("\n-- nombres del grupo 10/11 que YA existian en 2.0.1a (set de cadenas):")
    for grp in (10, 11):
        ns = sorted({t[3] for t in rows if t[1] == grp and t[3]})
        old = [n for n in ns if n in pool2]
        print("   grupo %2d: %d nombres distintos; presentes en 2.0.1a: %d (ej %s)" % (grp, len(ns), len(old), old[:8]))
    print("\n-- texto: filas con nombre no vacío por grupo (3.0.0)")
    for grp in (1, 9, 10, 11):
        c = sum(1 for t in rows if t[1] == grp and t[3])
        d = sum(1 for t in rows if t[1] == grp and t[4])
        print("   grupo %2d: singulares=%d plurales=%d" % (grp, c, d))
if __name__ == "__main__":
    main()
