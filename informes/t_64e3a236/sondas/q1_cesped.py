#!/usr/bin/env python3
"""q1 (solo lectura 3.0.0 y 2.0.1a): el cesped nuevo del DLC y la familia de cespedes.

Busca en la tabla de nombres ES (#4919 en 3.0.0; #4650 en 2.0.1a) las filas cuyo
nombre/plural/bloque contiene terminos de cesped/suelo, y las cruza con #1097:
fila (por nameIndex), grupo +42, +8, +12 (bloque), +38, +26 y descripcion.
Salida: solo recuentos, ids y las cadenas que pide el informe (con --texto).
"""
from __future__ import annotations
import os, struct, sys, hashlib
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import ktgl
from pokopia.tables import registry, textpool

ROM3 = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
ROM2 = os.path.join(KIT, "build", "dump-2.0.1a", "romfs")
LANGS = ("jp","en","fr","it","de","es","zh-TW","kr","zh-CN")
TERMS = ("césped","cesped","prado","hierba","terreno","suelo","tierra","pradera")

def u16(d,o): return struct.unpack_from("<H",d,o)[0]
def u32(d,o): return struct.unpack_from("<I",d,o)[0]

def cargar(romfs, base_name):
    registry.activate(base_name)
    b = bases.by_name(base_name)
    ents = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: ktgl.unpack_entry(blob, ents[i], i)
    items = g(b.item_table)
    names_id = b.text_names_start + LANGS.index("es")
    sp = registry.get(names_id, base_name)
    slots = g(names_id)[sp.pool_start:].split(b"\0")
    desc_id = b.text_desc_start + LANGS.index("es")
    dslots = textpool.parse(desc_id, g(desc_id)).slots(g(desc_id))
    return b, items, slots, dslots

def nombre(slots, ni, slot=0):
    k = 6*((ni+3)-4)+slot
    if 0 <= k < len(slots):
        return slots[k].decode("utf-8","replace")
    return ""

def filas_items(b, items):
    out = []
    for r in range(b.item_count):
        f = items[b.header + b.item_stride*r : b.header + b.item_stride*(r+1)]
        out.append((r, bytes(f)))
    return out

def main():
    show_text = "--texto" in sys.argv
    for rom, bn in ((ROM3,"3.0.0"), (ROM2,"2.0.1a")):
        b, items, slots, dslots = cargar(rom, bn)
        rs = filas_items(b, items)
        by_ni = {}
        for r, f in rs:
            ni = u16(f, 34)
            by_ni.setdefault(ni, []).append((r, f))
        print("== base %s #%d count=%d" % (bn, b.item_table, b.item_count))
        hits = []
        for r in range(b.text_count):
            ni = r - 3
            nm = nombre(slots, ni, 0)
            if not nm:
                continue
            if any(t in nm.lower() for t in TERMS):
                hits.append((r, ni, nm, nombre(slots, ni, 2), nombre(slots, ni, 3),
                             nombre(slots, ni, 5)))
        print("   filas de texto con termino de cesped/tierra/suelo: %d" % len(hits))
        # reparto por grupo y por termino
        from collections import Counter
        c = Counter()
        for r, ni, nm, pl, bl, blpl in hits:
            for rr, f in by_ni.get(ni, []):
                c[f[42]] += 1
        print("   #%d filas de item que resuelven esas filas por nameIndex: %d; grupos %s"
              % (b.item_table, sum(c.values()), dict(sorted(c.items()))))
        # solo cesped / cesped seco / bloque de cesped
        cesp = [h for h in hits if "cés" in h[2].lower() or "cesp" in h[2].lower()]
        print("   -- nombres de cesped (%d):" % len(cesp))
        for r, ni, nm, pl, bl, blpl in cesp:
            irs = by_ni.get(ni, [])
            if show_text:
                print("      texto r%-4d ni %-4d %r | plural %r | %r | %r" % (r, ni, nm, pl, bl, blpl))
            for rr, f in irs:
                desc = dslots[ni].decode("utf-8","replace") if ni < len(dslots) and dslots[ni] else ""
                print("      item f%-4d ni %-4d grp %2d +8=%-4d +12=%-4d +16=%-5d +26=%-5d +38=%-2d +45=%d +46=%d +47=%d +54=%d desc_len=%d %s"
                      % (rr, ni, f[42], u16(f,8), u16(f,12), u16(f,16), u16(f,26), f[38], f[45], f[46], f[47], f[54], len(desc),
                         (repr(nm) if show_text else "")))
            if not irs:
                print("      texto r%-4d ni %-4d sin fila en #%d" % (r, ni, b.item_table))

if __name__ == "__main__":
    main()
