#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""t_c64d2584 · ¿Qué son los seis int32 de un registro de #4919?

Mide en el dump (o una copia) la relación entre los 6 int32 del registro r y
los inicios/fines de sus seis slots en el pool. Compara dos hipótesis:
  H1: int32[r][j] es el offset ABSOLUTO del inicio del slot j
  H2: int32[r][j] es el offset ABSOLUTO del fin del slot j (el NUL incluido o no)
  H3: offset relativo al pool
"""
from __future__ import annotations

import os
import struct
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)

from pokopia import bases, tables  # noqa: E402
from pokopia.container import read_container, unpack_entry  # noqa: E402

TABLA = 4919


def main(argv):
    rom = argv[0]
    bases.set_active("3.0.0")
    tables.activate("3.0.0")
    idx, datos = read_container(os.path.join(rom, "LI_C0_R.IDX"),
                                os.path.join(rom, "LD_C0_R.BIN"))
    blob = unpack_entry(datos, idx[TABLA], index=TABLA)
    spec = tables.get(TABLA)
    slots, _ = tables.parse_pool(spec, blob)
    # inicios y fines absolutos
    inicios, p = [], spec.pool_start
    for s in slots:
        inicios.append(p)
        p += len(s) + 1
    fines = [x + len(s) for x, s in zip(inicios, slots)]          # fin sin NUL
    fines_nul = [x + len(s) + 1 for x, s in zip(inicios, slots)]  # fin con NUL

    for r in (0, 4, 5, 100, 131, 2282, 2965, 2966, 2967, 3999):
        if r >= spec.count:
            continue
        rec = spec.header + spec.stride * r
        ints = struct.unpack_from("<6i", blob, rec)
        print("r=%d ints=%s" % (r, list(ints)))
        for j in range(6):
            ordn = 6 * (r - 4) + j
            if ordn >= len(slots):
                print("   j=%d: slot %d no existe" % (j, ordn))
                continue
            print("   j=%d int=%d | inicio=%d fin=%d fin_nul=%d len=%d | "
                  "int-inicio=%d int-fin=%d int-pool=%d"
                  % (j, ints[j], inicios[ordn], fines[ordn], fines_nul[ordn],
                     len(slots[ordn]), ints[j] - inicios[ordn],
                     ints[j] - fines[ordn], ints[j] - spec.pool_start))

    # Agregados: en cuantos pares (r,j) coinciden las hipotesis
    n = 0
    c = {"inicio": 0, "fin": 0, "fin_nul": 0, "rel_pool_inicio": 0,
         "rel_pool_fin": 0, "rel_pool_fin_nul": 0}
    difs = []
    for r in range(4, spec.count):
        rec = spec.header + spec.stride * r
        ints = struct.unpack_from("<6i", blob, rec)
        for j in range(6):
            ordn = 6 * (r - 4) + j
            if ordn >= len(slots):
                continue
            n += 1
            v = ints[j]
            if v == inicios[ordn]: c["inicio"] += 1
            if v == fines[ordn]: c["fin"] += 1
            if v == fines_nul[ordn]: c["fin_nul"] += 1
            if v == inicios[ordn] - spec.pool_start: c["rel_pool_inicio"] += 1
            if v == fines[ordn] - spec.pool_start: c["rel_pool_fin"] += 1
            if v == fines_nul[ordn] - spec.pool_start: c["rel_pool_fin_nul"] += 1
            if len(difs) < 8:
                difs.append((r, j, v, inicios[ordn], fines[ordn], fines_nul[ordn]))
    print("pares medidos: %d" % n)
    for k, v in c.items():
        print("  %-18s %d" % (k, v))
    print("muestra (r, j, int, inicio, fin, fin_nul):")
    for d in difs:
        print("  %s" % (d,))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
