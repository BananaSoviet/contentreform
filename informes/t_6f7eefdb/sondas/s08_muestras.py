# -*- coding: utf-8 -*-
"""Muestras para identificar bloques (salida a build/, fuera del repo)."""
import sys, os, json
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bin_data = ktgl.read_file(ROM + "/LD_C0_R.BIN")
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
outdir = KIT + "/build/t_6f7eefdb"
os.makedirs(outdir, exist_ok=True)
f = open(outdir + "/muestras.txt", "w", encoding="utf-8")
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"] + 1))
    es = g[5] if len(g) == 9 else g[0]
    blob = ktgl.unpack_entry(bin_data, idx[es], es)
    t = textpool.parse(es, blob)
    tx = t.textos(blob)
    ne = [(r, s) for r, s in enumerate(tx) if s]
    f.write(f"\n## {b['start']}-{b['end']} count={b['count']} ne={len(ne)} bytes={b['bytes_es']}\n")
    for r, s in ne[:4]:
        s = s.replace("\n", " ").replace("\r", " ")
        f.write(f"  [{r}] {s[:90]}\n")
    # longest sample
    if ne:
        rl, sl = max(ne, key=lambda x: len(x[1]))
        f.write(f"  [max {rl}] {sl[:110].replace(chr(10),' ')}\n")
f.close()
print("escrito", outdir + "/muestras.txt")
