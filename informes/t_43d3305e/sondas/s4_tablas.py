#!/usr/bin/env python3
"""Sonda 4 (solo lectura, 3.0.0): tabla de zonas #5369 y tablas numericas de 32 / 501 filas.

(a) filas no vacias de #5369
(b) censo de tablas de registros con count 32 y 501 (cabecera 64 B): id, stride, perfil de columnas
Imprime cifras; texto solo con --mostrar (terminal).
"""
import hashlib
import os
import struct
import sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import textpool

ROMFS = os.environ.get("PKP_ROMFS", r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
MOSTRAR = "--mostrar" in sys.argv


def carga(i):
    return ktgl.unpack_entry(bin_data, entries[i], i)


def main():
    blob = carga(5369)
    tp = textpool.es_tabla(blob, 5369)
    slots = tp.slots(blob)
    print("== #5369 count=%d len=%d no_vacias=%d" % (tp.count, len(blob), sum(1 for s in slots if s)))
    for r, s in enumerate(slots):
        if s:
            print("  r%-2d len=%-3d sha=%s %s" % (r, len(s), hashlib.sha256(s).hexdigest()[:12],
                                                  repr(s[:50]) if MOSTRAR else ""))
    vacias = [r for r, s in enumerate(slots) if not s]
    print("  filas vacias:", vacias)

    print("== tablas de registros (64 + count*stride == len) con count en {32, 501}")
    for i, e in enumerate(entries):
        if e.raw_size <= 64 or e.raw_size > 4_000_000:
            continue
        b = carga(i)
        if len(b) < 64:
            continue
        count, ver = struct.unpack_from("<II", b, 0)
        if count not in (32, 501):
            continue
        resto = len(b) - 64
        if resto % count:
            continue
        stride = resto // count
        # perfil de las columnas u8 con pocos valores distintos
        perfil = []
        for off in range(stride):
            vals = Counter(b[64 + r * stride + off] for r in range(count))
            if len(vals) <= 5 and any(v for v in vals):
                perfil.append((off, dict(sorted(vals.items()))))
        print("  #%d count=%d ver=%d stride=%d len=%d cols_cortas=%s"
              % (i, count, ver, stride, len(b), perfil[:12]))


if __name__ == "__main__":
    main()
