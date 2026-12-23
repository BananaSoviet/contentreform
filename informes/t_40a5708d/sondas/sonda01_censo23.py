# -*- coding: utf-8 -*-
"""t_40a5708d — sonda 1: censo literal de #23 (3.0.0) y #19 (2.0.1a).

Solo lectura de los dumps. Guarda `cues23.json`/`cues19.json` en el directorio
de la sonda para las sondas siguientes y escribe el censo completo a stdout.
"""
from __future__ import annotations

import collections
import json
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import read_container, unpack_entry  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))

R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
R2 = "C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs"

E3, D3 = read_container(os.path.join(R3, "LI_C0_R.IDX"), os.path.join(R3, "LD_C0_R.BIN"))
E2, D2 = read_container(os.path.join(R2, "LI_C0_R.IDX"), os.path.join(R2, "LD_C0_R.BIN"))


def g(entry, which):
    idx, bin_data = (E3, D3) if which == 3 else (E2, D2)
    return unpack_entry(bin_data, idx[entry], index=entry)


def censo(blob, etiqueta):
    count, version = struct.unpack_from("<II", blob, 0)
    print("== #%s: blob %d B, count %d, version %d, cabecera 64 + %d*12 = %d (+%d de cola)"
          % (etiqueta, len(blob), count, version, count, 64 + count * 12,
             len(blob) - 64 - count * 12))
    print("   cabecera[8:64]:", blob[8:64].hex())
    filas = []
    for i in range(count):
        o = 64 + 12 * i
        cid, dur, buc, fl = struct.unpack_from("<IHHI", blob, o)
        filas.append({"fila": i, "cue_id": cid, "dur": dur, "bucle": buc, "flags": fl,
                      "hex": blob[o:o + 12].hex()})
    print("   filas: %d" % len(filas))
    print("   cue_id == 0      : %d" % sum(1 for f in filas if f["cue_id"] == 0))
    print("   cue_id != 0      : %d" % sum(1 for f in filas if f["cue_id"] != 0))
    print("   flags            :", dict(sorted(collections.Counter(f["flags"] for f in filas).items())))
    print("   duracion_s       :", dict(sorted(collections.Counter(f["dur"] for f in filas).items())))
    print("   bucle_s          :", dict(sorted(collections.Counter(f["bucle"] for f in filas).items())))
    nb = [f for f in filas if f["cue_id"] != 0]
    print("   no nulas: %d; flags:" % len(nb),
          dict(sorted(collections.Counter(f["flags"] for f in nb).items())))
    print("   no nulas duracion_s min/max: %d..%d; bucle_s min/max: %d..%d; bucle>dur: %d"
          % (min(f["dur"] for f in nb), max(f["dur"] for f in nb),
             min(f["bucle"] for f in nb), max(f["bucle"] for f in nb),
             sum(1 for f in nb if f["bucle"] > f["dur"])))
    print("   no nulas bucle_s == 0: %d; == dur: %d; < dur: %d"
          % (sum(1 for f in nb if f["bucle"] == 0),
             sum(1 for f in nb if f["bucle"] == f["dur"]),
             sum(1 for f in nb if 0 < f["bucle"] < f["dur"])))
    # cue_ids repetidos
    cc = collections.Counter(f["cue_id"] for f in nb)
    rep = {hex(k): v for k, v in cc.items() if v > 1}
    print("   cue_id distintos (no nulos): %d; repetidos: %d %s"
          % (len(cc), len(rep), sorted(rep.items())[:5]))
    # bloques
    print("   -- bloques por flags --")
    for nombre, lo, hi in (("0..299", 0, 300), ("300..618", 300, 619), ("619..1000", 619, 1001)):
        sub = filas[lo:hi]
        print("   %-9s nulas %3d no nulas %3d flags %s"
              % (nombre, sum(1 for f in sub if f["cue_id"] == 0),
                 sum(1 for f in sub if f["cue_id"] != 0),
                 dict(sorted(collections.Counter(f["flags"] for f in sub).items()))))
    # filas 0..130 literales para ver el patron de flags 0x201xx
    print("   -- filas 0..16 y 100..112 --")
    for f in filas[:17] + filas[100:113]:
        print("   %4d  cue 0x%08x  dur %3d  buc %3d  flags 0x%05x  %s"
              % (f["fila"], f["cue_id"], f["dur"], f["bucle"], f["flags"], f["hex"]))
    # filas que no encajan en 0, 0x100, 0xA00, 0xB00
    raras = [f for f in filas if f["flags"] not in (0, 0x100, 0xA00, 0xB00)]
    print("   filas con flags raros (%d):" % len(raras))
    for f in raras[:60]:
        print("   %4d  cue 0x%08x  dur %3d  buc %3d  flags 0x%05x"
              % (f["fila"], f["cue_id"], f["dur"], f["bucle"], f["flags"]))
    return filas


def main():
    f3 = censo(g(23, 3), "23 (3.0.0)")
    f2 = censo(g(19, 2), "19 (2.0.1a)")
    json.dump(f3, open(os.path.join(AQUI, "cues23.json"), "w"))
    json.dump(f2, open(os.path.join(AQUI, "cues19.json"), "w"))


if __name__ == "__main__":
    main()
