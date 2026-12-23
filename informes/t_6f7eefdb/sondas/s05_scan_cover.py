# -*- coding: utf-8 -*-
"""Barrido con cobertura: columnas de tablas estructuradas -> bloques textpool."""
import sys, os, json, struct
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bin_data = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = sorted(i for i, _ in censo300.TEXTPOOL)
info = {}
for i in tp:
    blob = ktgl.unpack_entry(bin_data, idx[i], i)
    t = textpool.parse(i, blob)
    textos = t.textos(blob)
    info[i] = {"count": t.count, "ne": frozenset(r for r, s in enumerate(textos) if s)}
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"] + 1))
    es = g[5] if len(g) == 9 else g[0]
    blocks.append({"start": b["start"], "ids": g, "count": b["count"], "ne": info[es]["ne"]})
# duplicate nonempty maps between blocks?
from collections import defaultdict
bymap = defaultdict(list)
for b in blocks:
    bymap[frozenset(b["ne"])].append(b["start"])
dups = {k: v for k, v in bymap.items() if len(v) > 1}
print("bloques con mapa no-vacias repetido:", len(dups), "grupos;", sum(len(v) for v in dups.values()), "bloques")
for k, v in sorted(dups.items(), key=lambda kv: -len(kv[1]))[:10]:
    print("   ne=%d -> %s" % (len(k), v))

# tablas fuente: spec records + censo300.RECORDS64
SRC = []
for tid, s in sorted(registry.TABLES.items()):
    if s.kind == "records":
        SRC.append((tid, s.count, s.stride, "spec"))
for (tid, cnt, stride, ver, tail) in censo300.RECORDS64:
    if tid not in registry.TABLES:
        SRC.append((tid, cnt, stride, "r64"))
print("tablas fuente", len(SRC))

def cols_of(blob, count, stride, hdr=64):
    # u16 en todos los offsets; u32 solo alineados a 2 (mitad de falsos)
    for off in range(0, stride - 1):
        yield off, 2, [struct.unpack_from("<H", blob, hdr + r * stride + off)[0] for r in range(count)]
    for off in range(0, stride - 3, 2):
        yield off, 4, [struct.unpack_from("<I", blob, hdr + r * stride + off)[0] for r in range(count)]

hits = []
for tid, cnt, stride, src in SRC:
    if cnt <= 0 or stride <= 0:
        continue
    blob = ktgl.unpack_entry(bin_data, idx[tid], tid)
    for off, size, vals in cols_of(blob, cnt, stride):
        if size == 4 and off + 4 > stride: continue
        nz = [v for v in vals if v]
        if len(nz) < 5: continue
        ds = set(nz)
        if len(ds) < 4: continue
        mx = max(ds)
        for b in blocks:
            N = b["count"]; ne = b["ne"]
            if mx >= N or not ne: continue
            inside = ds & ne
            if not inside: continue
            hitd = len(inside) / len(ds)
            cov = len(inside) / len(ne)
            if hitd >= 0.8 and cov >= 0.5:
                iocc = sum(1 for v in nz if v in ne)
                hits.append({"tab": tid, "src": src, "cnt": cnt, "stride": stride,
                             "off": off, "size": size, "blk": b["start"], "N": N,
                             "nez": len(ne), "nz": len(nz), "dist": len(ds),
                             "hitd": round(hitd, 3), "cov": round(cov, 3),
                             "hitocc": round(iocc / len(nz), 3)})
print("hits", len(hits))
json.dump(hits, open(KIT + "/informes/t_6f7eefdb/out/scan_cover.json", "w"))
# resumen por bloque: cuantos hits y mejores
from collections import defaultdict
per = defaultdict(list)
for h in hits:
    per[h["blk"]].append(h)
print("bloques con >=1 hit:", len(per), "de", len(blocks))
for b in sorted(per, key=lambda x: -len(per[x]))[:40]:
    hs = sorted(per[b], key=lambda h: (-h["cov"], -h["hitd"], -h["dist"]))[:4]
    print("blk %d (N=%d ne=%d): %d hits; top:" % (b, hs[0]["N"], hs[0]["nez"], len(per[b])))
    for h in hs:
        print("   #%d(+%d u%d) dist=%d hitd=%.2f cov=%.2f occ=%.2f" % (h["tab"], h["off"], h["size"], h["dist"], h["hitd"], h["cov"], h["hitocc"]))
