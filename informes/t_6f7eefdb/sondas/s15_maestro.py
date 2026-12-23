# -*- coding: utf-8 -*-
"""Tabla maestra de bloques: familia de firma + estado de referente + agregados."""
import sys, json, csv
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
tp = set(i for i, _ in censo300.TEXTPOOL)
TOT_TP = sum(idx[i].raw_size for i in tp)
REJ = {2358,2475,2484,3591,4131,4176,4932,4959,4374,4833,5094,5184,5202,4752,4761}
firma = {f["start"]: f for f in json.load(open(KIT + "/informes/t_6f7eefdb/out/firma.json"))}
mapas = json.load(open(KIT + "/informes/t_6f7eefdb/out/mapas.json"))
reft = json.load(open(KIT + "/informes/t_6f7eefdb/out/referentes_cand.json"))
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
per = defaultdict(list)
for r in mapas:
    start, end, N, ne, tid, off, nS, j = r
    if j >= 0.90 and ne >= 15 and ne / N <= 0.85:
        per[start].append((j, tid, off, nS))
VER = {
  4905: ("#1097.+34 nameIndex (desc = fila nameIndex)", "campo"),
  4914: ("#1097.+34 nameIndex (id = nameIndex+3)", "campo"),
  5211: ("#1654 fila=id de especie (402 con nombre)", "fila"),
  5220: ("#1187 fila=id de movimiento (61; fila 6)", "fila"),
  5229: ("#1187 fila=id de movimiento (61)", "fila"),
  5355: ("id de especialidad (64; 21 = pintar)", "fila"),
  5409: ("mensajes de pintura/ Camuflaje (354)", "contenido"),
  2412: ("#70 fila (1201; 614 con texto)", "fila"),
  2421: ("#70 fila (1201; 686 con titulo)", "fila"),
  4806: ("id de habitat (501; 277 con texto)", "fila"),
  5454: ("cuerpo de la ayuda (501; 220 con texto)", "contenido"),
  5463: ("titulos de la ayuda (501; 245 con texto)", "contenido"),
}
rows = []
for b in bl["bloques"]:
    st = b["start"]; f = firma[st]
    raw = sum(idx[i].raw_size for i in range(b["start"], b["end"] + 1))
    if st in VER:
        est, ref, via = "verificado", VER[st][0], VER[st][1]
    elif st in per:
        j, tid, off, nS = max(per[st])
        est, ref, via = "candidato_mapa", "#%d" % tid, "mapa filas J=%.2f" % j
    elif str(st) in reft and f["ne"] >= 15:
        c = sorted(reft[str(st)], key=lambda c: (-c["cov"], -c["dist"]))[0]
        est, ref, via = "candidato_columna", "#%d+%d u%d" % (c["tab"], c["off"], c["w"]), "valores hitd=%.2f cov=%.2f" % (c["hitd"], c["cov"])
    else:
        est, ref, via = "sin_referente", "", ""
    rows.append({"inicio": st, "fin": b["end"], "count": b["count"], "ne_es": f["ne"],
                 "bytes_es": f["bytes_es"], "razon_ne": round(f["ne"]/b["count"], 3),
                 "raw_bloque": raw, "familia": f["fam"], "idioma": "no" if st in REJ else "si",
                 "estado": est, "referente": ref, "via": via, "pct_scene": f["pct_scene"],
                 "pct_macro": f["pct_macro"], "mean_len": f["mean"], "maxlen": f["maxlen"]})
with open(KIT + "/informes/t_6f7eefdb/censo-bloques-3.0.0.tsv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter="\t"); w.writeheader(); w.writerows(rows)
ok = [r for r in rows if r["idioma"] == "si"]
print("tablas textpool censo: %d -> %d B" % (len(tp), TOT_TP))
print("298 bloques: %d tablas, %d B (%.2f%%)" % (298*9, sum(r["raw_bloque"] for r in rows), 100*sum(r["raw_bloque"] for r in rows)/TOT_TP))
print("283 con idioma: %d tablas, %d B (%.2f%%)" % (len(ok)*9, sum(r["raw_bloque"] for r in ok), 100*sum(r["raw_bloque"] for r in ok)/TOT_TP))
print("15 sin idioma: %d tablas, %d B" % (15*9, sum(r["raw_bloque"] for r in rows if r["idioma"]=="no")))
print("sueltos: 2 tablas, %d B" % (TOT_TP - sum(r["raw_bloque"] for r in rows)))
print("\n== estado (283 con idioma) ==")
for est in ("verificado", "candidato_mapa", "candidato_columna", "sin_referente"):
    g = [r for r in ok if r["estado"] == est]
    tb = sum(r["raw_bloque"] for r in g)
    print("%-18s bloques=%3d tablas=%4d raw=%9d (%.2f%% textpool)" % (est, len(g), len(g)*9, tb, 100*tb/TOT_TP))
print("\n== familia de firma (283 con idioma) ==")
for fam, n in Counter(r["familia"] for r in ok).most_common():
    tb = sum(r["raw_bloque"] for r in ok if r["familia"] == fam)
    print("%-18s bloques=%3d tablas=%4d raw=%9d (%.2f%%)" % (fam, n, n*9, tb, 100*tb/TOT_TP))
print("\n== verificados ==")
for r in ok:
    if r["estado"] == "verificado":
        print("  %d-%d N=%d ne=%d %s | %s | %s | %s" % (r["inicio"], r["fin"], r["count"], r["ne_es"], r["familia"], r["referente"], r["via"], r["raw_bloque"]))
print("\n== candidatos mapa con mas de un socio ==")
mult = [(k, v) for k, v in per.items() if len(v) > 1]
print("bloques con >1 socio:", len(mult))
print("\n== candidatos (mapa) fuera de dialogos: ==")
for r in ok:
    if r["estado"] == "candidato_mapa" and r["familia"] != "dialogo":
        print("  %d-%d N=%d ne=%d %s -> %s (%s)" % (r["inicio"], r["fin"], r["count"], r["ne_es"], r["familia"], r["referente"], r["via"]))
