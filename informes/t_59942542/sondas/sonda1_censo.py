# -*- coding: utf-8 -*-
"""Censo v3.0.0 de la fila de #1097 (6000x56) y contraste con #983 (4600x68).

Uso: python informes/t_59942542/sondas/sonda1_censo.py
Solo lectura del dump. No imprime texto del juego.
"""
import hashlib
import os
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from pokopia.container import read_container, unpack_entry  # noqa: E402
from rutas import R2, R3  # noqa: E402

HDR = 64


def load(romfs, idx, stride, count):
    e, d = read_container(os.path.join(romfs, "LI_C0_R.IDX"), os.path.join(romfs, "LD_C0_R.BIN"))
    raw = unpack_entry(d, e[idx], index=idx)
    return raw, [raw[HDR + r * stride:HDR + (r + 1) * stride] for r in range(count)]


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    print("md5 R3 BIN", md5(os.path.join(R3, "LD_C0_R.BIN")), "IDX", md5(os.path.join(R3, "LI_C0_R.IDX")))
    print("md5 R2 BIN", md5(os.path.join(R2, "LD_C0_R.BIN")), "IDX", md5(os.path.join(R2, "LI_C0_R.IDX")))
    raw3, rows3 = load(R3, 1097, 56, 6000)
    raw2, rows2 = load(R2, 983, 68, 4600)
    print("R3 #1097 len=%d count=%d ver=%d" % (len(raw3), struct.unpack_from("<I", raw3, 0)[0], struct.unpack_from("<I", raw3, 4)[0]))
    print("R2 #983  len=%d count=%d ver=%d" % (len(raw2), struct.unpack_from("<I", raw2, 0)[0], struct.unpack_from("<I", raw2, 4)[0]))

    # Mapeo medido: fila 3.0.0[j] = fila 2.0.1a[j] para j<44; 3.0.0[j] = 2.0.1a[j+12] para j in 44..55
    def mapped_old(r):
        o = rows2[r]
        return o[0:44] + o[56:68]

    print("\n## Filas 0..4599: identicas tras mapeo:", sum(1 for r in range(4600) if mapped_old(r) == rows3[r]))
    # vacias: 2.0.1a is_empty: row[:32]==0 and u16@32==9999 and row[34:]==0
    def vacia3(row):
        return (not any(row[:32])) and struct.unpack_from("<H", row, 32)[0] == 0x270F and not any(row[34:])
    n3 = sum(1 for row in rows3 if vacia3(row))
    v2 = sum(1 for row in rows2 if (not any(row[:32])) and struct.unpack_from("<H", row, 32)[0] == 0x270F and not any(row[34:]))
    print("vacias 3.0.0 (mismo criterio): %d / 6000 ; 2.0.1a: %d / 4600" % (n3, v2))

    print("\n## u16 en cada offset par de 3.0.0 (6000 filas)")
    print("off   distintos  min     max    ceros  no_cero  top5")
    for off in range(0, 56, 2):
        col = [struct.unpack_from("<H", row, off)[0] for row in rows3]
        c = Counter(col)
        vals = sorted(c)
        print("+%-3d %8d %8d %8d %7d %8d  %s" % (off, len(vals), vals[0], vals[-1], c.get(0, 0), sum(1 for v in col if v), c.most_common(5)))

    print("\n## Byte a byte de 3.0.0 (6000 filas): distintos, ceros, top5")
    for off in range(56):
        col = [row[off] for row in rows3]
        c = Counter(col)
        print("+%-2d d=%3d ceros=%5d top=%s" % (off, len(c), c.get(0, 0), c.most_common(5)))

    print("\n## Contraste campo a campo 2.0.1a (mapeado) vs 3.0.0, filas 0..4599")
    print("off  iguales/4600")
    for off in range(0, 44, 2):
        eq = sum(1 for r in range(4600) if struct.unpack_from("<H", rows2[r], off)[0] == struct.unpack_from("<H", rows3[r], off)[0])
        print("+%-3d %5d" % (off, eq))
    for off in range(44, 56, 2):
        eq = sum(1 for r in range(4600) if struct.unpack_from("<H", rows2[r], off + 12)[0] == struct.unpack_from("<H", rows3[r], off)[0])
        print("+%-3d %5d (old %d)" % (off, eq, off + 12))
    for off in (42, 43):
        eq = sum(1 for r in range(4600) if rows2[r][off] == rows3[r][off])
        print("b+%-2d %5d" % (off, eq))


if __name__ == "__main__":
    main()
