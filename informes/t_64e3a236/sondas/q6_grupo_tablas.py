#!/usr/bin/env python3
"""q6 (solo lectura): tablas con columna de grupo en 3.0.0 y su homologa en
2.0.1a. Reutiliza el criterio de p4 (columna u8 con valores ⊆ {0,1,9,10,11},
>=10 filas en {9,10,11}) y empareja tablas homólogas por (count, stride) y
contenido (fraccion de filas identicas fuera de la columna). Salida: recuentos,
diferencias 3.0.0 vs 2.0.1a y la tabla de las 'fuertes'."""
from __future__ import annotations
import os, struct, sys, re
from collections import Counter
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import registry, textpool
ROM3 = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
ROM2 = "C:/Proyectos/dev/" + "Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
FIRMA = {0, 1, 9, 10, 11}
MAXB = 4_000_000
def u32(d, o): return struct.unpack_from("<I", d, o)[0]
def geos(blob):
    n = len(blob); out = []
    if n < 68: return out
    c = u32(blob, 0); v = u32(blob, 4)
    if 1 <= c <= 20000:
        for h in (64, 0):
            r = n - h
            if r < c: continue
            s, cola = divmod(r, c)
            if 1 <= s <= 512 and cola <= 16: out.append((h, c, s, v, cola))
    return out
def hits_u8(blob, h, c, s):
    out = []
    for off in range(s):
        cnt = Counter(blob[h + i*s + off] for i in range(c))
        if set(cnt) <= FIRMA and (9 in cnt or 10 in cnt or 11 in cnt) and sum(v for k, v in cnt.items() if k in (9,10,11)) >= 10:
            out.append((off, cnt))
    return out
def sweep(rom, base):
    registry.activate(base)
    ents = ktgl.read_index(os.path.join(rom, "LI_C0_R.IDX")); data = ktgl.read_file(os.path.join(rom, "LD_C0_R.BIN"))
    res = []
    for i, e in enumerate(ents):
        if e.raw_size == 0 or e.raw_size > MAXB: continue
        blob = ktgl.unpack_entry(data, e, i)
        if textpool.es_tabla(blob, i) is not None: continue
        gs = geos(blob)
        if not gs: continue
        gs.sort(key=lambda x: (0 if x[3] in (0,2,3) and x[0]==64 else 1, x[4], x[0]))
        h, c, s, v, cola = gs[0]
        for off, cnt in hits_u8(blob, h, c, s):
            res.append({"id": i, "h": h, "c": c, "s": s, "v": v, "cola": cola, "off": off, "cnt": dict(cnt), "blob": blob})
    return res
def main():
    t3 = sweep(ROM3, "3.0.0"); t2 = sweep(ROM2, "2.0.1a")
    strong = lambda t: t["c"] >= 32 and (t["cnt"].get(10, 0) + t["cnt"].get(11, 0)) >= 10 and t["cnt"].get(0, 0) + t["cnt"].get(1, 0) >= 10
    s3 = [t for t in t3 if strong(t)]; s2 = [t for t in t2 if strong(t)]
    print("3.0.0: entradas con columna u8 de grupo=%d; fuertes=%d (tablas=%d)"
          % (len(t3), len(s3), len({t["id"] for t in s3})))
    print("2.0.1a: entradas con columna u8 de grupo=%d; fuertes=%d (tablas=%d)"
          % (len(t2), len(s2), len({t["id"] for t in s2})))
    print("3.0.0 con valor 11 en la columna=%d (fuertes=%d); 2.0.1a con 11=%d"
          % (sum(1 for t in t3 if 11 in t["cnt"]), sum(1 for t in s3 if 11 in t["cnt"]), sum(1 for t in t2 if 11 in t["cnt"])))
    # homologia
    by2 = {}
    for t in t2: by2.setdefault((t["c"], t["s"]), []).append(t)
    rows = []
    for t in s3:
        cands = by2.get((t["c"], t["s"]), [])
        best = None
        for u in cands:
            same = sum(1 for r in range(t["c"]) if t["blob"][t["h"]+r*t["s"]:t["h"]+r*t["s"]+t["off"]] == u["blob"][u["h"]+r*u["s"]:u["h"]+r*u["s"]+u["off"]]
                       and t["blob"][t["h"]+r*t["s"]+t["off"]+1:t["h"]+(r+1)*t["s"]] == u["blob"][u["h"]+r*u["s"]+u["off"]+1:u["h"]+(r+1)*u["s"]])
            f = same / t["c"]
            if best is None or f > best[1]: best = (u, f, u["off"])
        rows.append((t, best))
    h_yes = [(t, b) for t, b in rows if b and b[1] >= 0.5]
    h_no = [(t, b) for t, b in rows if not (b and b[1] >= 0.5)]
    print("fuertes 3.0.0 con homologa en 2.0.1a (>=50%% filas identicas): %d; sin homologa: %d" % (len(h_yes), len(h_no)))
    gana11 = [(t, b) for t, b in h_yes if 11 in t["cnt"] and 11 not in b[0]["cnt"]]
    yatenia = [(t, b) for t, b in h_yes if 11 in t["cnt"] and 11 in b[0]["cnt"]]
    sin11 = [(t, b) for t, b in h_yes if 11 not in t["cnt"]]
    print("  homologa con 11 solo en 3.0.0 (tabla que gana DLC-2 en 3.0.0): %d" % len(gana11))
    print("  homologa con 11 ya en 2.0.1a: %d" % len(yatenia))
    print("  homologa sin 11 en ninguna: %d" % len(sin11))
    print("\n-- fuertes de 3.0.0 (id, count, stride, col, reparto 3.0.0 | homologa 2.0.1a id, reparto, identidad)")
    for t, b in sorted(rows, key=lambda x: x[0]["id"]):
        spec = registry.get(t["id"], "3.0.0")
        nom = (spec.note[:44] if spec else "")
        if b:
            u, f, uo = b
            print("#%-5d c=%4d s=%3d +%-3d %-46s | 2.0.1a #%-5d +%-3d %-40s ident %.2f %s"
                  % (t["id"], t["c"], t["s"], t["off"], str(dict(sorted(t["cnt"].items()))),
                     u["id"], uo, str(dict(sorted(u["cnt"].items()))), f, nom))
        else:
            print("#%-5d c=%4d s=%3d +%-3d %-46s | sin homologa %s"
                  % (t["id"], t["c"], t["s"], t["off"], str(dict(sorted(t["cnt"].items()))), nom))
    print("\n-- reparto de pares (n10,n11) entre las fuertes de 3.0.0 que NO tienen homologa o que ganan 11")
    fp = Counter((t["cnt"].get(10,0), t["cnt"].get(11,0)) for t in s3)
    print("  fingerprints mas repetidos:", fp.most_common(15))
    # chequeo de dos tablas dudosas
    for tid in (592, 1, 75, 38, 576, 1078, 22, 70):
        specs = [t for t in t3 if t["id"] == tid]
        for t in specs:
            b = t["blob"]; print("\n  #%d c=%d s=%d ver=%d col=%d cnt=%s; 2 filas hex: %s | %s"
                  % (tid, t["c"], t["s"], t["v"], t["off"], dict(sorted(t["cnt"].items())),
                     b[t["h"]:t["h"]+t["s"]].hex(), b[t["h"]+t["s"]:t["h"]+2*t["s"]].hex()))
if __name__ == "__main__":
    main()
