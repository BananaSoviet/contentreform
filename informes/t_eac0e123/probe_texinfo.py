#!/usr/bin/env python3
"""Busca en el dump 3.0.0 assets con nombres de disco/icono por texinfo y
resumen de tablas texinfo; tambien los 3 g1m del contenedor (nombres/bytes).
Solo lectura. Uso: python probe_texinfo.py <romfs>
"""
from __future__ import annotations
import os, struct, sys, re
from collections import Counter

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, KIT)
from pokopia import fdata
from pokopia.container import read_container, unpack_entry

TEXINFO = 0xF20DE437
PAT = re.compile(r"(cd|disc|music|item|icon|album|record|song|bgm)", re.I)

def parse_texinfo(blob):
    if len(blob) < 4:
        return None
    n = struct.unpack_from("<I", blob, 0)[0]
    if 4 + n * 104 != len(blob) or n == 0:
        return None
    out = []
    for i in range(n):
        rec = blob[4 + 104 * i: 4 + 104 * (i + 1)]
        name = rec[:64].split(b"\0", 1)[0].decode("ascii", "replace")
        page = struct.unpack_from("<I", rec, 64)[0]
        uv = struct.unpack_from("<8f", rec, 68)
        tail = struct.unpack_from("<I", rec, 100)[0]
        out.append((name, page, uv, tail))
    return out

def main():
    romfs = sys.argv[1]
    total = 0
    tablas = []
    hits = []
    tam_count = Counter()
    for ruta in fdata.find_fdata(romfs):
        rel = os.path.relpath(ruta, romfs)
        for e in fdata.iter_entries(ruta):
            if e.type_ktid != TEXINFO:
                continue
            try:
                blob = fdata.read_entry_from(ruta, e)
            except Exception:
                continue
            rows = parse_texinfo(blob)
            if rows is None:
                continue
            total += 1
            tam_count[len(rows)] += 1
            tablas.append((rel, e.name_hash, len(rows), rows[:2]))
            for nm, page, uv, tail in rows:
                if PAT.search(nm):
                    hits.append((rel, "0x%08x" % e.name_hash, len(rows), nm, page,
                                 [round(x, 4) for x in uv], tail))
            # tablas con exactamente 58/60 filas
            if len(rows) in (58, 60, 53, 56, 57, 59):
                print("TABLA %s %d filas: %s" % (rel, len(rows), [r[0] for r in rows[:70]]))
    print("texinfo total:", total, "tamanos (top):", tam_count.most_common(15))
    print("hits por patron:", len(hits))
    cd = [h for h in hits if re.search(r"(cd|disc|music|album|record|song|bgm)", h[3], re.I)]
    print("hits cd/disc/music/album/record/song/bgm:", len(cd))
    for h in cd[:200]:
        print("  ", h)
    items = [h for h in hits if h[3].startswith("item")]
    print("hits item*:", len(items))
    for h in items[:40]:
        print("  ", h)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
