#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""t_c64d2584 · Mide el daño de #4919 tras aplicar el banco en lote 3.0.0.

Compara, sobre el contenedor original y la copia aplicada:
  - el pool de #4919 slot a slot (parse_pool);
  - los 4.000 bloques de 6 slots (id 4..4003) -> qué ids cambian de texto;
  - los 6 int32 de cada registro de 32 B -> qué registros cambian y si su
    desplazamiento cuadra con el delta de bytes del pool delante de su bloque.

Uso:
  python probe_dano.py <romfs_original> <romfs_aplicado>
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


def cargar(rom: str):
    bases.set_active("3.0.0")
    tables.activate("3.0.0")
    idx, datos = read_container(os.path.join(rom, "LI_C0_R.IDX"),
                                os.path.join(rom, "LD_C0_R.BIN"))
    blob = unpack_entry(datos, idx[TABLA], index=TABLA)
    return blob


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    orig = cargar(argv[0])
    apl = cargar(argv[1])
    spec = tables.get(TABLA)
    print("tabla #%d kind=%s count=%d stride=%d pool_start=%d"
          % (TABLA, spec.kind, spec.count, spec.stride, spec.pool_start))
    slots0, term0 = tables.parse_pool(spec, orig)
    slots1, term1 = tables.parse_pool(spec, apl)
    print("payload: %d -> %d B (delta %+d)" % (len(orig), len(apl), len(apl) - len(orig)))
    print("slots: %d (term=%s) -> %d (term=%s)" % (len(slots0), term0, len(slots1), term1))

    # bloques de 6 slots por id de texto (id = 4..count+3)
    tocados = []
    for tid in range(tables.TEXT_FIRST_ID, spec.count + 4):
        b0 = tables.block_slots(spec, slots0, tid)
        b1 = tables.block_slots(spec, slots1, tid)
        if b0 != b1:
            tocados.append((tid, [(j, len(a), len(b)) for j, (a, b) in enumerate(zip(b0, b1)) if a != b]))
    print("ids con bloque de texto distinto: %d -> %s"
          % (len(tocados), [t[0] for t in tocados]))
    for tid, det in tocados:
        print("  id %d: slots cambiados (slot, len_old, len_new) = %s" % (tid, det))

    # registros: 6 int32 por registro (count registros = 0..count-1)
    reg_tocados = []
    for r in range(spec.count):
        off = spec.header + spec.stride * r
        v0 = struct.unpack_from("<6i", orig, off)
        v1 = struct.unpack_from("<6i", apl, off)
        if v0 != v1:
            reg_tocados.append((r, tuple(b - a for a, b in zip(v0, v1)), v0, v1))
    print("registros con int32 distintos: %d de %d" % (len(reg_tocados), spec.count))
    # resumen por deltas
    from collections import Counter
    deltas = Counter(d for _, d, _, _ in reg_tocados)
    print("deltas distintos por registro: %d" % len(deltas))
    for d, n in sorted(deltas.items(), key=lambda kv: (-kv[1], kv[0]))[:10]:
        print("  delta %s: %d registros" % (list(d), n))
    print("primeros 12 registros tocados:")
    for r, d, v0, v1 in reg_tocados[:12]:
        print("  r=%d delta=%s  antes=%s  despues=%s" % (r, list(d), list(v0), list(v1)))
    # ids declarados: 2965, 2966, 2282 -> registros (id 2282 = borde de su bloque)
    for tid in (2282, 2965, 2966, 2967, 2968):
        off = spec.header + spec.stride * tid
        v0 = struct.unpack_from("<6i", orig, off)
        v1 = struct.unpack_from("<6i", apl, off)
        print("  registro r=%d: delta=%s" % (tid, [b - a for a, b in zip(v0, v1)]))

    # ¿Cuadra el delta de cada registro con el delta de bytes del pool delante
    # del final de cada uno de sus seis slots?
    k0 = [0]
    for s in slots0:
        k0.append(k0[-1] + len(s) + 1)
    k1 = [0]
    for s in slots1:
        k1.append(k1[-1] + len(s) + 1)
    desvio = []
    for r in range(tables.TEXT_FIRST_ID, spec.count):
        off = spec.header + spec.stride * r
        v0 = struct.unpack_from("<6i", orig, off)
        v1 = struct.unpack_from("<6i", apl, off)
        esperado = []
        for j in range(6):
            ordinal = 6 * (r - tables.TEXT_FIRST_ID) + j
            if ordinal + 1 >= len(k0):
                esperado.append(None)
                continue
            esperado.append(k1[ordinal + 1] - k0[ordinal + 1])
        for j in range(6):
            if esperado[j] is None:
                continue
            if v1[j] - v0[j] != esperado[j]:
                desvio.append((r, j, v1[j] - v0[j], esperado[j]))
    print("pares (registro, campo) cuyo delta no cuadra con el delta del pool "
          "hasta el fin de su slot: %d" % len(desvio))
    for x in desvio[:12]:
        print("   r=%d j=%d medido=%d esperado=%d" % x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
