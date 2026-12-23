#!/usr/bin/env python3
"""t_ae341b70 — cierre del censo de lectura 3.0.0 (dump solo lectura).

Parte del residuo de `t_540631d4`: 1.041 entradas / 3.856.484 B / 46 familias
(`out/resto-entradas.csv` menos `out/lecturas-nuevas.csv`), aplica los cinco
lectores nuevos y comprueba `parse` + `reconstruir` byte a byte:

  - pokopia.tables.tabla_offsets  u32 n + n offsets + n registros de 4 B x k
  - pokopia.tables.registro296    64 B cab + count filas de 74 u32 (296 B)
  - pokopia.tables.pool9ptr       64 B cab + count filas de 40 B (9 ptr + u32) + pool
  - pokopia.tables.pool8ptr       64 B cab + count filas de 44 B (u32 + 8 ptr + 2 u32) + pool
  - pokopia.tables.matriz264      64 B cab + count filas de 66 f32 finitos (264 B)

Barre ademas las 10.479 no vacias sin spec para medir selectividad y escribe:

  out/lecturas-ae.csv       id, lector, bytes, fam, roundtrip
  out/residuo-final.csv     familias que siguen sin lector
  out/censo-final.json      totales y comprobacion de suma
"""
import csv
import json
import os
import struct
import sys
import time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))

from pokopia.container import ktgl                                  # noqa: E402
from pokopia.tables import tabla_offsets, registro296, pool9ptr     # noqa: E402
from pokopia.tables import pool8ptr, matriz264                      # noqa: E402
from probe_texto import ROMFS, fam_of, UNK_LIST                     # noqa: E402

TOTAL_NO_IDENT_B = 596_596_454
CON_LECTOR_N, CON_LECTOR_B = 6_984, 586_726_090
SIN_LECTOR_N, SIN_LECTOR_B = 1_041, 3_856_484
RECORDS64_N, RECORDS64_B = 2_454, 6_013_880


def leer(blob):
    r = tabla_offsets.es_tabla_offsets(blob)
    if r is not None:
        return "tabla_offsets", tabla_offsets.reconstruir(r.registros)
    r = registro296.es_registro296(blob)
    if r is not None:
        return "registro296", registro296.reconstruir(r.version, r.filas)
    r = pool9ptr.es_pool9ptr(blob)
    if r is not None:
        return "pool9ptr", pool9ptr.reconstruir(r)
    r = pool8ptr.es_pool8ptr(blob)
    if r is not None:
        return "pool8ptr", pool8ptr.reconstruir(r)
    r = matriz264.es_matriz264(blob)
    if r is not None:
        return "matriz264", matriz264.reconstruir(r.version, r.filas)
    return None, None


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

    resto = {int(r["id"]): (r["fam"], int(r["n"]))
             for r in csv.DictReader(open(os.path.join(KIT, "informes", "t_540631d4",
                                                       "out", "resto-entradas.csv"),
                                          encoding="utf-8"))}
    nuevas_pre = {int(r["id"]) for r in csv.DictReader(open(
        os.path.join(KIT, "informes", "t_540631d4", "out", "lecturas-nuevas.csv"),
        encoding="utf-8"))}
    resid = sorted(set(resto) - nuevas_pre)
    blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in resid}
    print("residuo de partida: %d entradas / %d B" % (
        len(blobs), sum(len(b) for b in blobs.values())))

    # --- lectores nuevos sobre el residuo
    lecturas = []
    for i in resid:
        b = blobs[i]
        nombre, rb = leer(b)
        if nombre is None:
            continue
        lecturas.append({"id": i, "lector": nombre, "bytes": len(b),
                         "fam": fam_of(b), "roundtrip": rb == b})
    assert all(x["roundtrip"] for x in lecturas), "roundtrip roto"
    total_n = len(lecturas)
    total_b = sum(x["bytes"] for x in lecturas)
    print("lectores nuevos: %d entradas / %d B" % (total_n, total_b))
    por_lector = defaultdict(list)
    for x in lecturas:
        por_lector[x["lector"]].append(x)
    for nombre in ("tabla_offsets", "registro296", "pool9ptr", "pool8ptr", "matriz264"):
        xs = por_lector[nombre]
        print("  %-13s %5d / %9d B  roundtrip %d/%d" % (
            nombre, len(xs), sum(x["bytes"] for x in xs),
            sum(1 for x in xs if x["roundtrip"]), len(xs)))

    # --- selectividad sobre las 10.479 no vacias sin spec
    ids_unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
               if l.strip() and not l.startswith("#")]
    env = set(resid)
    total_sw = Counter()
    fuera = defaultdict(list)
    for i in ids_unk:
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        if not b:
            continue
        nombre, _ = leer(b)
        if nombre is not None:
            total_sw[nombre] += 1
            if i not in env:
                fuera[nombre].append((i, len(b)))
    print("\nbarrido 10.479 no vacias sin spec:", dict(total_sw))
    for nombre, xs in fuera.items():
        print("  fuera del residuo %-13s %d: %s" % (nombre, len(xs), xs[:10]))

    # --- residuo final
    asignados = {x["id"] for x in lecturas}
    left = [i for i in resid if i not in asignados]
    fams = defaultdict(lambda: [0, 0, Counter()])
    for i in left:
        f = fam_of(blobs[i])
        fams[f][0] += 1
        fams[f][1] += len(blobs[i])
    print("\nresiduo final: %d entradas / %d B / %d familias" % (
        len(left), sum(len(blobs[i]) for i in left), len(fams)))
    for f, (n_, b_, _) in sorted(fams.items(), key=lambda kv: -kv[1][1]):
        print("  %-16s n=%-3d %8d B" % (f, n_, b_))

    with open(os.path.join(OUT, "lecturas-ae.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "lector", "bytes", "fam", "roundtrip"])
        w.writeheader()
        w.writerows(lecturas)
    with open(os.path.join(OUT, "residuo-final.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["familia", "entradas", "bytes"])
        for f, (n_, b_, _) in sorted(fams.items(), key=lambda kv: -kv[1][1]):
            w.writerow([f, n_, b_])

    con_n, con_b = CON_LECTOR_N + total_n, CON_LECTOR_B + total_b
    sin_n, sin_b = SIN_LECTOR_N - total_n, SIN_LECTOR_B - total_b
    censo = {
        "antes": {"con_lector": [CON_LECTOR_N, CON_LECTOR_B],
                  "sin_lector": [SIN_LECTOR_N, SIN_LECTOR_B],
                  "records64": [RECORDS64_N, RECORDS64_B]},
        "nuevo": {"entradas": total_n, "bytes": total_b,
                  "por_lector": {k: [len(v), sum(x["bytes"] for x in v)]
                                 for k, v in por_lector.items()}},
        "despues": {"con_lector": [con_n, con_b], "sin_lector": [sin_n, sin_b],
                    "records64": [RECORDS64_N, RECORDS64_B]},
        "denominador": TOTAL_NO_IDENT_B,
        "pct_con_lector": round(100.0 * con_b / TOTAL_NO_IDENT_B, 4),
        "pct_sin_lector": round(100.0 * sin_b / TOTAL_NO_IDENT_B, 4),
        "pct_nuevo": round(100.0 * total_b / TOTAL_NO_IDENT_B, 4),
        "cuadra": con_n + sin_n + RECORDS64_N == 10_479
                  and con_b + sin_b + RECORDS64_B == TOTAL_NO_IDENT_B,
    }
    json.dump(censo, open(os.path.join(OUT, "censo-final.json"), "w"), indent=1)
    print("\ncenso:", json.dumps(censo))
    print("elapsed %.1f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
