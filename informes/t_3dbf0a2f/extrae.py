#!/usr/bin/env python3
"""t_3dbf0a2f — extrae las 34 entradas del residuo final a build/t_3dbf0a2f/blobs.

Solo lectura sobre el dump 3.0.0. Lista id, bytes, familia, md5.
"""
import csv
import hashlib
import json
import os
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BLOBS = os.path.join(KIT, "build", "t_3dbf0a2f", "blobs")
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))

from pokopia.container import ktgl          # noqa: E402
from probe_texto import ROMFS, fam_of       # noqa: E402


def ids_residuo():
    resto = [int(r["id"]) for r in csv.DictReader(open(
        os.path.join(KIT, "informes", "t_540631d4", "out", "resto-entradas.csv"),
        encoding="utf-8"))]
    leidos = {int(r["id"]) for r in csv.DictReader(open(
        os.path.join(KIT, "informes", "t_ae341b70", "out", "lecturas-ae.csv"),
        encoding="utf-8"))}
    leidos |= {int(r["id"]) for r in csv.DictReader(open(
        os.path.join(KIT, "informes", "t_540631d4", "out", "lecturas-nuevas.csv"),
        encoding="utf-8"))}
    return sorted(set(resto) - leidos)


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(BLOBS, exist_ok=True)
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    ids = ids_residuo()
    filas = []
    for i in ids:
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        open(os.path.join(BLOBS, "%05d.bin" % i), "wb").write(b)
        filas.append({"id": i, "bytes": len(b), "fam": fam_of(b),
                      "md5": hashlib.md5(b).hexdigest()})
    json.dump(filas, open(os.path.join(OUT, "residuo34.json"), "w"), indent=1)
    print("entradas: %d  bytes: %d" % (len(filas), sum(f["bytes"] for f in filas)))
    for f in filas:
        print("%6d %9d  %-14s %s" % (f["id"], f["bytes"], f["fam"], f["md5"]))


if __name__ == "__main__":
    main()
