#!/usr/bin/env python3
"""t_ae341b70 — inventario del residuo sin lector de 3.0.0 (dump solo lectura).

Parte de `informes/t_f243f319/out/resto-entradas.csv` (3.524 entradas) y de
`informes/t_540631d4/out/lecturas-nuevas.csv` (2.483 asignadas por los cinco
lectores nuevos). Residuo = las 1.041 entradas / 46 familias.

Escribe en `informes/t_ae341b70/out/`:
  residuo-entradas.csv   id, familia, bytes, ceros_pct, u32[0..7], n_ascii6, md5
  residuo-familias.csv   familia, entradas, bytes, tamaños (min..max), ceros_pct medio, u32-0 top3
  residuo-out.txt        salida literal del resumen
"""
import csv
import hashlib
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
from probe_texto import ROMFS, fam_of                    # noqa: E402

TOTAL_NO_IDENT_B = 596_596_454


def n_ascii6(b):
    """Cadenas ASCII imprimibles de longitud >= 6 separadas por bytes no ASCII."""
    cur = 0
    runs = 0
    for c in b:
        if 32 <= c < 127:
            cur += 1
        else:
            if cur >= 6:
                runs += 1
            cur = 0
    if cur >= 6:
        runs += 1
    return runs


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

    lid = set()
    for r in csv.DictReader(open(os.path.join(KIT, "informes", "t_540631d4", "out",
                                              "lecturas-nuevas.csv"), encoding="utf-8")):
        lid.add(int(r["id"]))
    ids_resto = []
    for r in csv.DictReader(open(os.path.join(KIT, "informes", "t_540631d4", "out",
                                               "resto-entradas.csv"), encoding="utf-8")):
        ids_resto.append(int(r["id"]))
    residuo = sorted(i for i in ids_resto if i not in lid)
    blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in residuo}
    assert all(blobs.values())

    rows = []
    for i in residuo:
        b = blobs[i]
        n = len(b)
        zeros = b.count(0)
        u = struct.unpack_from("<8I", b + b"\0" * 32, 0)
        rows.append({
            "id": i, "familia": fam_of(b), "bytes": n,
            "ceros_pct": round(100.0 * zeros / n, 2),
            "u32_0": u[0], "u32_1": u[1], "u32_2": u[2], "u32_3": u[3],
            "u32_4": u[4], "u32_5": u[5], "u32_6": u[6], "u32_7": u[7],
            "n_ascii6": n_ascii6(b),
            "md5": hashlib.md5(b).hexdigest(),
        })
    with open(os.path.join(OUT, "residuo-entradas.csv"), "w", newline="",
              encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fam = defaultdict(list)
    for r in rows:
        fam[r["familia"]].append(r)
    fam_rows = sorted(fam.items(), key=lambda kv: (-sum(x["bytes"] for x in kv[1]),
                                                    kv[0]))
    lines = []
    lines.append("residuo: %d entradas / %d B / %d familias"
                 % (len(rows), sum(r["bytes"] for r in rows), len(fam_rows)))
    lines.append("%-18s %4s %10s %8s %8s %-28s %s"
                 % ("familia", "n", "bytes", "min", "max", "tamaños (top3)",
                    "u32[0] top3"))
    with open(os.path.join(OUT, "residuo-familias.csv"), "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["familia", "entradas", "bytes", "min", "max",
                    "ceros_pct_medio", "tamanos_top", "u32_0_top", "z6_pct"])
        for f, xs in fam_rows:
            bs = [x["bytes"] for x in xs]
            tam = Counter(bs).most_common(3)
            u0 = Counter(x["u32_0"] for x in xs).most_common(3)
            z6 = round(100.0 * sum(x["ceros_pct"] for x in xs) / len(xs), 1)
            w.writerow([f, len(xs), sum(bs), min(bs), max(bs), z6, tam, u0,
                        round(sum(x["n_ascii6"] for x in xs) / len(xs), 1)])
            lines.append("%-18s %4d %10d %8d %8d %-28s %s"
                         % (f, len(xs), sum(bs), min(bs), max(bs),
                            str(tam), str(u0)))
    txt = "\n".join(lines) + "\nelapsed %.1f s\n" % (time.time() - t0)
    print(txt)
    open(os.path.join(OUT, "residuo-out.txt"), "w", encoding="utf-8").write(txt)
    # comprobacion de cuadre con el censo
    con_n, con_b = 6_984, 586_726_090
    rec_n, rec_b = 2_454, 6_013_880
    tot_n, tot_b = len(rows), sum(r["bytes"] for r in rows)
    print("cuadra:", con_n + tot_n + rec_n == 10_479,
          con_b + tot_b + rec_b == TOTAL_NO_IDENT_B,
          "sin lector pct=%.4f" % (100.0 * tot_b / TOTAL_NO_IDENT_B))


if __name__ == "__main__":
    main()
