#!/usr/bin/env python3
"""t_540631d4 — lectores del resto sin lector de 3.0.0 (dump solo lectura).

Parte de las 3.524 entradas / 35.694.306 B que `t_f243f319` dejo sin lector
(`out/resto-entradas.csv`), aplica en orden los lectores nuevos del kit y
comprueba `parse` + `reconstruir` byte a byte contra el payload original:

  - pokopia.tables.dvs1000      `_DVS1000` + u32 n + u32 0 + n x 20 B (4 f32, u32)
  - pokopia.tables.tabla33      u32 51 + 60 ceros + 510 u32 + cadenas UTF-8 NUL
  - pokopia.tables.ficha9       cabecera de 9 B + c filas de 8 B (4 u8, u32)
  - pokopia.tables.registro14   4.200 B = 300 filas de 7 i16 con signo
  - pokopia.tables.indice6      u32 cabecera + c1 filas de 10 B + indice u32 + M filas de 6 B

Ademas barre las 10.479 entradas sin spec NO vacias del contenedor con cada
lector (selectividad: cuantas entran fuera del resto) y escribe:

  out/lecturas-nuevas.csv    id, lector, bytes, cat, fam, roundtrip
  out/residuo-familias.csv   familias que siguen sin lector
  out/estadisticas.json      magnitudes de campo de cada lector
  out/censo-final.json       totales del censo antes y despues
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

from pokopia.container import ktgl                      # noqa: E402
from pokopia.tables import dvs1000, tabla33, ficha9     # noqa: E402
from pokopia.tables import registro14, indice6          # noqa: E402
from probe_texto import ROMFS, fam_of, classify_schema, UNK_LIST  # noqa: E402

#: lectores en orden de aplicacion (del mas restrictivo al mas general)
LECTORES = (
    ("dvs1000", dvs1000.es_dvs1000, dvs1000.reconstruir, "parse"),
    ("tabla33", tabla33.es_tabla33, tabla33.reconstruir, "parse"),
    ("ficha9", ficha9.es_ficha9, ficha9.reconstruir, "parse"),
    ("registro14", registro14.es_registro14, registro14.reconstruir, "parse"),
    ("indice6", indice6.es_indice6, indice6.reconstruir, "parse"),
)

#: cifras del censo antes de esta tarjeta (docs/CENSO-3.0.0.md §6.3 y
#: informes/t_f243f319/INFORME.md §1-2)
TOTAL_NO_IDENT_B = 596_596_454
CON_LECTOR_N, CON_LECTOR_B = 4_501, 554_888_268
SIN_LECTOR_N, SIN_LECTOR_B = 3_524, 35_694_306
RECORDS64_N, RECORDS64_B = 2_454, 6_013_880


def reconstruir(nombre, leido, blob):
    if nombre == "dvs1000":
        return dvs1000.reconstruir(leido.registros)
    if nombre == "tabla33":
        return tabla33.reconstruir(leido.valores, leido.cadenas)
    if nombre == "ficha9":
        return ficha9.reconstruir(leido.cabecera, leido.filas)
    if nombre == "registro14":
        return registro14.reconstruir(leido.filas)
    if nombre == "indice6":
        return indice6.reconstruir(leido.c1, leido.ver, leido.filas10, leido.indice, leido.filas6)
    raise AssertionError(nombre)


def flotantes4(blob):
    """Criterio candidato para los arrays de float32: 4 f32 por fila, >= 50 %
    de filas repetidas. Devuelve True/False; se usa solo para medir selectividad."""
    n = len(blob)
    if n < 64 or n % 16:
        return False
    fl = struct.unpack_from("<%df" % (n // 4), blob, 0)
    if any(x != x or x in (float("inf"), float("-inf")) for x in fl):
        return False
    filas = [tuple(fl[j:j + 4]) for j in range(0, n // 4, 4)]
    return len(set(filas)) * 2 <= len(filas)


def leer(blob):
    for nombre, es, _rec, _ in LECTORES:
        r = es(blob)
        if r is not None:
            return nombre, r
    return None, None


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

    filas_resto = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"),
                                           encoding="utf-8")))
    resto = {int(r["id"]): (r["cat"], r["fam"]) for r in filas_resto}
    blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in resto}
    print("resto sin lector: %d entradas / %d B" % (len(blobs), sum(len(b) for b in blobs.values())))

    # ---- 1. lectores nuevos sobre las 3.524
    nuevas = []
    est = {}
    for i in sorted(blobs):
        b = blobs[i]
        nombre, leido = leer(b)
        if nombre is None:
            continue
        rb = reconstruir(nombre, leido, b)
        ok = rb == b
        nuevas.append({"id": i, "lector": nombre, "bytes": len(b),
                       "cat": resto[i][0], "fam": resto[i][1], "roundtrip": ok})
        est.setdefault(nombre, []).append((i, b, leido))
    assert all(x["roundtrip"] for x in nuevas), "hay round-trip roto"

    total_n, total_b = len(nuevas), sum(x["bytes"] for x in nuevas)
    print("lectores nuevos: %d entradas / %d B" % (total_n, total_b))
    for nombre in [l[0] for l in LECTORES]:
        xs = [x for x in nuevas if x["lector"] == nombre]
        print("  %-11s %5d / %10d B  roundtrip %d/%d" % (
            nombre, len(xs), sum(x["bytes"] for x in xs),
            sum(1 for x in xs if x["roundtrip"]), len(xs)))
        cats = Counter(x["cat"] for x in xs)
        print("      cats: %s" % cats.most_common())

    # ---- 2. estadisticas de campo de cada lector
    e = {}
    xs = est.get("indice6", [])
    if xs:
        c1s = [l.c1 for _, _, l in xs]
        ks = [len(l.indice) for _, _, l in xs]
        ms = [len(l.filas6) for _, _, l in xs]
        ver = Counter(l.ver for _, _, l in xs)
        f10 = [f for _, _, l in xs for f in l.filas10]
        f6 = [f for _, _, l in xs for f in l.filas6]
        col10 = [Counter(f[k] for f in f10) for k in range(5)]
        col6 = [Counter(f[k] for f in f6) for k in range(3)]
        e["indice6"] = {
            "c1": [min(c1s), max(c1s), sum(c1s)],
            "k": [min(ks), max(ks), sum(ks)],
            "m": [min(ms), max(ms), sum(ms)],
            "ver": dict(ver),
            "familias": len(set(fam_of(b) for _, b, _ in xs)),
            "idx0_cero": sum(1 for _, _, l in xs if l.indice[0] == 0),
            "col10": [[c.most_common(3), len(c)] for c in col10],
            "col6": [[c.most_common(3), len(c)] for c in col6],
            "filas10_e_cero": sum(1 for f in f10 if f[4] == 0),
            "n_filas10": len(f10), "n_filas6": len(f6),
        }
    xs = est.get("tabla33", [])
    if xs:
        strs = [s for _, _, l in xs for s in l.cadenas]
        c = Counter(strs)
        e["tabla33"] = {
            "cadenas": len(strs), "distintas": len(c), "vacias": c.get("", 0),
            "no_ascii": sum(1 for s in strs if any(ord(ch) > 127 for ch in s)),
            "top": c.most_common(1)[0][1],
            "por_fichero": [min(len(l.cadenas) for _, _, l in xs), max(len(l.cadenas) for _, _, l in xs)],
            "valores": [min(min(l.valores) for _, _, l in xs), max(max(l.valores) for _, _, l in xs)],
            "arr0_2040": sum(1 for _, _, l in xs if l.valores[0] == 2040),
            "arr_last_pool": sum(1 for _, b, l in xs
                                 if l.valores[-1] == len(b) - tabla33.POOL),
        }
    xs = est.get("registro14", [])
    if xs:
        vals = [v for _, _, l in xs for f in l.filas for v in f]
        col = [Counter(f[k] for _, _, l in xs for f in l.filas) for k in range(7)]
        e["registro14"] = {
            "valores": len(vals), "ceros": sum(1 for v in vals if v == 0),
            "distintos": len(set(vals)), "min": min(vals), "max": max(vals),
            "cols": [[min(c), max(c), len(c), c.most_common(3)] for c in col],
            "filas_no_nulas": [min(sum(1 for f in l.filas if any(f)) for _, _, l in xs),
                               max(sum(1 for f in l.filas if any(f)) for _, _, l in xs)],
        }
    xs = est.get("ficha9", [])
    if xs:
        filas = [f for _, _, l in xs for f in l.filas]
        e["ficha9"] = {
            "filas": len(filas), "c_max": max(l.c for _, _, l in xs),
            "c_cero": sum(1 for _, _, l in xs if l.c == 0),
            "c_col": [[c.most_common(3), len(c)] for c in
                      (Counter(f[k] for f in filas) for k in range(5))],
            "c5": len(set(l.campo5 for _, _, l in xs)),
        }
    xs = est.get("dvs1000", [])
    if xs:
        regs = [r for _, _, l in xs for r in l.registros]
        e["dvs1000"] = {
            "n": [min(len(l.registros) for _, _, l in xs), max(len(l.registros) for _, _, l in xs)],
            "rangos": [[min(r[k] for r in regs), max(r[k] for r in regs)] for k in range(4)],
            "t_distintos": len(set(r[4] for r in regs)),
        }
    json.dump(e, open(os.path.join(OUT, "estadisticas.json"), "w"), indent=1)
    print("estadisticas:", json.dumps(e)[:1500])

    with open(os.path.join(OUT, "lecturas-nuevas.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "lector", "bytes", "cat", "fam", "roundtrip"])
        w.writeheader()
        w.writerows(nuevas)

    # ---- 3. residuo
    asignados = {x["id"] for x in nuevas}
    residuo = sorted(i for i in blobs if i not in asignados)
    fams = defaultdict(lambda: [0, 0])
    for i in residuo:
        f = fam_of(blobs[i])
        fams[f][0] += 1
        fams[f][1] += len(blobs[i])
    fams_ord = sorted(fams.items(), key=lambda kv: -kv[1][1])
    print("\nresiduo: %d entradas / %d B / %d familias" % (
        len(residuo), sum(len(blobs[i]) for i in residuo), len(fams)))
    for f, (n_, b_) in fams_ord[:25]:
        print("  %-16s n=%-4d %9d B" % (f, n_, b_))
    with open(os.path.join(OUT, "residuo-familias.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["familia", "entradas", "bytes"])
        for f, (n_, b_) in fams_ord:
            w.writerow([f, n_, b_])

    # ---- 4. selectividad: barrido completo de las no vacias sin spec
    ids_unk = []
    for line in open(UNK_LIST, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        p = line.split("\t")
        ids_unk.append(int(p[0]))
    barrido = Counter()
    fuera = defaultdict(list)
    fuera_flot = []
    for i in ids_unk:
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        if not b:
            continue
        nombre, _ = leer(b)
        if nombre is not None:
            barrido[nombre] += 1
            if i not in resto:
                fuera[nombre].append((i, len(b), classify_schema(i, b)))
        elif flotantes4(b):
            fuera_flot.append((i, len(b), classify_schema(i, b)))
    print("\nbarrido de las 10.479 no vacias sin spec: %s" % dict(barrido))
    for nombre, xs in fuera.items():
        print("  fuera del resto %-11s %3d: %s" % (nombre, len(xs), xs[:12]))
    print("  candidato flotantes4 (4 f32/fila, >=50%% repetidas): %d; en resto: %s; fuera: %s" % (
        len(fuera_flot),
        sorted(i for i, _, _ in fuera_flot if i in resto),
        [x for x in fuera_flot if x[0] not in resto][:20]))

    # ---- 5. censo
    con_n, con_b = CON_LECTOR_N + total_n, CON_LECTOR_B + total_b
    sin_n, sin_b = SIN_LECTOR_N - total_n, SIN_LECTOR_B - total_b
    censo = {
        "antes": {"con_lector": [CON_LECTOR_N, CON_LECTOR_B], "sin_lector": [SIN_LECTOR_N, SIN_LECTOR_B],
                  "records64": [RECORDS64_N, RECORDS64_B]},
        "nuevo": {"entradas": total_n, "bytes": total_b},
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
