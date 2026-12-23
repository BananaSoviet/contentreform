# -*- coding: utf-8 -*-
"""Firma de contenido por bloque (ES) + bytes por tabla; salida JSON/TSV."""
import sys, os, json, re, statistics as st
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
SCENE = re.compile(r"<\$(voicel|motionoff|motion|emotion|facial|kfacial|comeff|comcan|lookat|se2d|pkcry|pkkindfp)\b")
MACRO = re.compile(r"<\$?[a-z]|[<>][a-z]+;|\$\w+")
TAG = re.compile(r"<[^>]*>")
REJ = {2358,2475,2484,3591,4131,4176,4932,4959,4374,4833,5094,5184,5202,4752,4761}
out = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"] + 1))
    es = g[5] if len(g) == 9 else g[0]
    blob = ktgl.unpack_entry(bd, idx[es], es)
    t = textpool.parse(es, blob)
    tx = t.textos(blob)
    ne = [s for s in tx if s]
    n = len(ne)
    scene = sum(1 for s in ne if SCENE.search(s))
    macro = sum(1 for s in ne if MACRO.search(s))
    tag = sum(1 for s in ne if TAG.search(s))
    lens = [len(s) for s in ne] or [0]
    out.append({"start": b["start"], "end": b["end"], "count": b["count"], "ne": n,
                "bytes_es": b["bytes_es"], "maxlen": b["maxlen_es"], "mean": round(sum(lens)/len(lens), 1),
                "scene": scene, "macro": macro, "tag": tag,
                "pct_scene": round(scene/max(1,n), 2), "pct_macro": round(macro/max(1,n), 2),
                "rej": b["start"] in REJ})
def fam(o):
    if o["pct_scene"] >= 0.5: return "dialogo"
    if o["pct_scene"] >= 0.2: return "dialogo_parcial"
    if o["mean"] <= 30 and o["maxlen"] <= 80: return "etiqueta_corta"
    if o["pct_macro"] >= 0.3: return "texto_con_marcas"
    return "texto_largo"
for o in out: o["fam"] = fam(o)
from collections import Counter
print("bloques:", len(out), "rechazados de idioma:", sum(1 for o in out if o["rej"]))
print(Counter(o["fam"] for o in out))
# bytes por bloque (raw_size de IDX)
def rsize(i):
    return idx[i].raw_size
print("muestra entrada idx:", idx[0])
tot_raw = 0
for o in out:
    bb = sum(rsize(i) for i in range(o["start"], o["end"] + 1))
    o["raw_bloque"] = bb
    tot_raw += bb
print("raw sum bloques:", tot_raw)
xs = sorted(out, key=lambda o: -o["raw_bloque"])
for o in xs[:10]: print("  ", o["start"], o["end"], o["count"], o["ne"], o["fam"], o["raw_bloque"])
json.dump(out, open(KIT + "/informes/t_6f7eefdb/out/firma.json", "w"))
# resumen por familia
agg = {}
for o in out:
    a = agg.setdefault(o["fam"], [0, 0, 0, 0])
    a[0] += 1; a[1] += 9; a[2] += o["raw_bloque"]; a[3] += o["bytes_es"]
for k, v in agg.items(): print(k, "bloques=%d tablas=%d raw=%d bytes_es=%d" % tuple(v))
