#!/usr/bin/env python3
"""t_3dbf0a2f — cierre del residuo de 34 entradas del censo de lectura 3.0.0.

  1. lee los 34 blobs ya extraidos (`build/t_3dbf0a2f/blobs/`)
  2. pasa los tres lectores nuevos (`ficha56`, `matrizf32`, `tabla_ids`) con
     round-trip byte a byte
  3. barre las 10.479 no vacias sin spec del dump (solo lectura): coincidencias
     dentro del residuo, solapes con lectores ya publicados y falsos positivos
  4. deja `out/lecturas-3dbf.csv`, `out/cierre.json`, `out/residuo12.csv` y la
     foto final del censo (lectores previos manda; sin doble cuenta)
"""
import csv
import hashlib
import json
import os
import sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))

from pokopia.container import ktgl                    # noqa: E402
from pokopia.tables import ficha56, matrizf32, tabla_ids   # noqa: E402
from pokopia.tables import registro8, indice6               # noqa: E402
from probe_texto import ROMFS, UNK_LIST, fam_of       # noqa: E402

BLOBS = os.path.join(KIT, "build", "t_3dbf0a2f", "blobs")
NUEVOS = (
    ("ficha56", ficha56.es_ficha56, lambda r: ficha56.reconstruir(r.registros)),
    ("matrizf32", matrizf32.es_matrizf32, lambda r: matrizf32.reconstruir(r.filas)),
    ("tabla_ids", tabla_ids.es_tabla_ids, tabla_ids.reconstruir),
)
# lectores ya publicados que reclaman parte de los solapes (del censo previo)
PREVIOS = {}


def _previos():
    for csv_path in ("informes/t_540631d4/out/lecturas-nuevas.csv",
                     "informes/t_ae341b70/out/lecturas-ae.csv"):
        with open(os.path.join(KIT, csv_path), encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                PREVIOS[int(r["id"])] = r["lector"]


def main():
    _previos()
    residuo = json.load(open(os.path.join(OUT, "residuo34.json")))
    filas, nuevos_n, nuevos_b, cierran = [], 0, 0, set()
    for f in residuo:
        b = open(os.path.join(BLOBS, "%05d.bin" % f["id"]), "rb").read()
        assert hashlib.md5(b).hexdigest() == f["md5"], f["id"]
        for nombre, es, rec in NUEVOS:
            r = es(b)
            if r is None:
                continue
            ok = rec(r) == b
            assert ok, f["id"]
            filas.append({"id": f["id"], "lector": nombre, "bytes": len(b),
                          "fam": f["fam"], "roundtrip": ok})
            cierran.add(f["id"])
            nuevos_n += 1
            nuevos_b += len(b)
            break
    with open(os.path.join(OUT, "lecturas-3dbf.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "lector", "bytes", "fam", "roundtrip"])
        w.writeheader()
        w.writerows(filas)
    print("cierran: %d entradas / %d B (round-trip identico en todas)" % (nuevos_n, nuevos_b))
    for x in filas:
        print("  #%d %-10s %8d B  %-13s roundtrip=%s" % (
            x["id"], x["lector"], x["bytes"], x["fam"], x["roundtrip"]))

    # residuo que queda
    quedan = [f for f in residuo if f["id"] not in cierran]
    with open(os.path.join(OUT, "residuo12.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "bytes", "fam"])
        for f in sorted(quedan, key=lambda x: -x["bytes"]):
            w.writerow([f["id"], f["bytes"], f["fam"]])
    print("quedan sin lector: %d entradas / %d B en %d familias" % (
        len(quedan), sum(f["bytes"] for f in quedan), len({f["fam"] for f in quedan})))

    # selectividad: barrido de las 10.479 no vacias sin spec
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    ids_unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
               if l.strip() and not l.startswith("#")]
    dentro = {f["id"] for f in residuo}
    cuenta = {n: [0, 0, 0] for n, *_ in NUEVOS}       # dentro, solape, bytes
    solapes = []
    raros = []
    tot = 0
    for i in ids_unk:
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        if not b:
            continue
        tot += 1
        for nombre, es, _ in NUEVOS:
            if es(b) is None:
                continue
            if i in dentro:
                cuenta[nombre][0] += 1
                cuenta[nombre][2] += len(b)
            else:
                dueno = ("registro8" if registro8.es_registro8(b) is not None
                         else "indice6" if indice6.es_indice6(b) is not None
                         else PREVIOS.get(i))
                if dueno is not None:
                    cuenta[nombre][1] += 1
                    solapes.append((nombre, i, len(b), dueno))
                else:
                    raros.append((nombre, i, len(b)))
    print("barrido %d no vacias sin spec: dentro / solape con lector previo / sin lector previo" % tot)
    for n in cuenta:
        print("  %-10s dentro=%d  solape=%d  bytes=%d" % (n, cuenta[n][0], cuenta[n][1], cuenta[n][2]))
    print("  solapes por lector previo:", Counter((s[0], s[3]) for s in solapes))
    print("  sin lector previo (falsos positivos):", raros[:20], len(raros))
    for nombre, i, ln, prev in solapes:
        if prev != "registro8":
            print("  solape %s #%d %d B ya leido como %s" % (nombre, i, ln, prev))

    # foto final del censo (base: informes/t_ae341b70/out/censo-final.json)
    base = json.load(open(os.path.join(KIT, "informes", "t_ae341b70", "out", "censo-final.json")))
    con_n, con_b = base["despues"]["con_lector"]
    sin_n, sin_b = base["despues"]["sin_lector"]
    rec_n, rec_b = base["despues"]["records64"]
    final = {
        "antes": {"con_lector": [con_n, con_b], "sin_lector": [sin_n, sin_b]},
        "nuevo": {"entradas": nuevos_n, "bytes": nuevos_b,
                  "por_lector": {n: [sum(1 for x in filas if x["lector"] == n),
                                     sum(x["bytes"] for x in filas if x["lector"] == n)]
                                 for n, *_ in NUEVOS}},
        "despues": {"con_lector": [con_n + nuevos_n, con_b + nuevos_b],
                    "sin_lector": [sin_n - nuevos_n, sin_b - nuevos_b],
                    "records64": [rec_n, rec_b]},
        "denominador": base["denominador"],
        "pct_con_lector": round(100.0 * (con_b + nuevos_b) / base["denominador"], 4),
        "pct_sin_lector": round(100.0 * (sin_b - nuevos_b) / base["denominador"], 4),
        "pct_nuevo": round(100.0 * nuevos_b / base["denominador"], 4),
        "selectividad": {n: {"dentro": cuenta[n][0], "solape": cuenta[n][1]} for n in cuenta},
        "solapes": solapes,
        "falsos_positivos": raros,
        "quedan": [{"id": f["id"], "bytes": f["bytes"], "fam": f["fam"]} for f in quedan],
    }
    d = final["despues"]
    final["cuadra"] = (d["con_lector"][0] + d["sin_lector"][0] + d["records64"][0] == 10_479
                       and d["con_lector"][1] + d["sin_lector"][1] + d["records64"][1]
                       == base["denominador"])
    json.dump(final, open(os.path.join(OUT, "cierre.json"), "w"), indent=1)
    print("censo final: con lector %d / %d B (%.2f %%); sin lector %d / %d B (%.3f %%);"
          " records64 %d / %d B; cuadra=%s" % (
              d["con_lector"][0], d["con_lector"][1], final["pct_con_lector"],
              d["sin_lector"][0], d["sin_lector"][1], final["pct_sin_lector"],
              rec_n, rec_b, final["cuadra"]))


if __name__ == "__main__":
    main()
