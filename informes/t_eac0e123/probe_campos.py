#!/usr/bin/env python3
"""Sonda de campos de las 58 filas de disco (#1097) y de lo que apunta +12 (ref_a).
Solo lectura. Uso: python probe_campos.py <romfs>
"""
from __future__ import annotations
import json, os, struct, sys
from collections import Counter

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import read_container, unpack_entry

def u16(d, o): return struct.unpack_from("<H", d, o)[0]
def u32(d, o): return struct.unpack_from("<I", d, o)[0]

def main():
    romfs = sys.argv[1]
    e, d = read_container(os.path.join(romfs, "LI_C0_R.IDX"), os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)
    items, ords, cues = g(1097), g(537), g(23)
    ord_rows = {r for r in range(201) if ords[64+24*r:64+24*(r+1)] != bytes(24)}
    rows = [r for r in range(6000) if items[64+56*r+39] in ord_rows]
    print("filas disco:", len(rows), "ref_a distintos:", sorted({u16(items, 64+56*r+12) for r in rows}))
    print("u16_16:", Counter(u16(items, 64+56*r+16) for r in rows))
    print("u32_20:", Counter(u32(items, 64+56*r+20) for r in rows))
    print("u16_32:", Counter(u16(items, 64+56*r+32) for r in rows))
    print("u16_38:", Counter(u16(items, 64+56*r+38) for r in rows))
    for off in range(42, 56):
        print("b+%d:" % off, Counter(items[64+56*r+off] for r in rows))
    # comparar con no discos: firma (b44,b45,b46,b47,u32_48,b52,b53,b54,b55)
    sig = lambda r: tuple(items[64+56*r+o] for o in range(44, 56))
    sdisc = {sig(r) for r in rows}
    print("firmas 44..55 de discos:", {s.hex(): sum(1 for r in rows if sig(r)==s) for s in sdisc})
    iguales = [r for r in range(6000) if r not in rows and sig(r) in sdisc]
    print("no-discos con la misma firma 44..55:", len(iguales), iguales[:20])
    # ref_a -> tablas nuevas 40,41 (3.0.0) y 45 (variaciones), 44(piezas)
    for t in (40, 41, 45, 44):
        try:
            blob = g(t)
        except Exception as ex:
            print("tabla", t, "no legible:", ex); continue
        print("tabla %d: len=%d count=%d ver=%d" % (t, len(blob), u32(blob,0), u32(blob,4)),
              "stride? 56*? ", (len(blob)-64))
    t41 = g(41); t45 = g(45); t40 = g(40); t44 = g(44)
    print("#41 len", len(t41), "max ref_a", max(u16(items,64+56*r+12) for r in rows))
    # entrada de #41 (len 576 => 64 + 32*16) por cada ref_a de disco
    for r in rows[:80]:
        ra = u16(items, 64+56*r+12)
        if ra < 32:
            print("fila %d ref_a %d -> #41: %s" % (r, ra, t41[64+16*ra:64+16*(ra+1)].hex()))
        elif ra < 256:
            print("fila %d ref_a %d (fuera de #41 32 filas)" % (r, ra))
        else:
            print("fila %d ref_a %d" % (r, ra))
    # muestra de filas: hex completa de 3 filas
    for r in (2279, 2283, 3751):
        print("fila %d: %s" % (r, items[64+56*r:64+56*(r+1)].hex()))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
