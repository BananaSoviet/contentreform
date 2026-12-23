#!/usr/bin/env python3
"""t_3dbf0a2f — invariantes de las dos formas que cierran + selectividad.

Mide sobre las 10.479 entradas no vacías sin spec (dump 3.0.0, solo lectura):
  - ficha56: 1.848 B = 33 registros de 56 B = u32 (id | kind<<16) + 13 f32
  - parametros_f32: 527.360 B = 320 x 412 f32; 188.416 B = 512 x 92 f32
"""
import json
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))

from pokopia.container import ktgl        # noqa: E402
from probe_texto import ROMFS, UNK_LIST   # noqa: E402

BLOBS = os.path.join(KIT, "build", "t_3dbf0a2f", "blobs")


def es_ficha56(b):
    if len(b) != 1848:
        return None
    recs = [struct.unpack_from("<I13f", b, 56 * k) for k in range(33)]
    if any(recs[0]):
        return None
    ids = {}
    for r in recs[1:]:
        w = r[0]
        if w == 0:
            continue
        idv, kind = w & 0xFFFF, w >> 16
        if kind not in (1, 2, 9) or idv > 255:
            return None
        ids[idv] = kind
    if not ids:
        return None
    return len(ids)


def es_f32(b):
    n = len(b)
    if n == 527360:
        k, r = 320, 412
    elif n == 188416:
        k, r = 512, 92
    else:
        return None
    v = struct.unpack("<%df" % (k * r), b)
    for x in v:
        if x != x or x in (float("inf"), float("-inf")):
            return None
    return (k, r)


def main():
    ids = json.load(open(os.path.join(OUT, "residuo34.json")))
    res = {}
    for f in ids:
        b = open(os.path.join(BLOBS, "%05d.bin" % f["id"]), "rb").read()
        f56 = es_ficha56(b)
        f32 = es_f32(b)
        if f56 or f32:
            res[f["id"]] = {"bytes": len(b), "ficha56": f56, "f32": f32}
    print("residuo 34 -> cierran: %d entradas / %d B" % (
        len(res), sum(x["bytes"] for x in res.values())))
    for k, v in res.items():
        print("  #%d %s" % (k, v))

    # invariantes ficha56 sobre las 10
    for f in ids:
        b = open(os.path.join(BLOBS, "%05d.bin" % f["id"]), "rb").read()
        if len(b) != 1848:
            continue
        recs = [struct.unpack_from("<I13f", b, 56 * k) for k in range(33)]
        nz = [(k, r) for k, r in enumerate(recs) if r[0]]
        kinds = sorted({r[0] >> 16 for k, r in nz})
        idv = [r[0] & 0xFFFF for k, r in nz]
        finite = all(all(x == x and abs(x) != float("inf") for x in r[1:]) for k, r in nz)
        print("#%d  nz=%d kinds=%s id_max=%d id_min=%d finite=%s rec0_cero=%s" % (
            f["id"], len(nz), kinds, max(idv), min(idv), finite, not any(recs[0])))

    # selectividad sobre las 10.479 no vacias sin spec
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    ids_unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
               if l.strip() and not l.startswith("#")]
    dentro = {f["id"] for f in ids}
    fuera56 = []
    fuera32 = []
    tot = 0
    for i in ids_unk:
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        if not b:
            continue
        tot += 1
        if es_ficha56(b) is not None:
            if i not in dentro:
                fuera56.append((i, len(b)))
        if es_f32(b) is not None:
            if i not in dentro:
                fuera32.append((i, len(b)))
    print("barrido %d no vacias: ficha56 fuera=%d %s ; f32 fuera=%d %s" % (
        tot, len(fuera56), fuera56[:12], len(fuera32), fuera32[:12]))
    json.dump({"cierran": res, "fuera_ficha56": fuera56, "fuera_f32": fuera32},
              open(os.path.join(OUT, "barrido-cierres.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
