#!/usr/bin/env python3
"""Sonda 0 (3.0.0, solo lectura): localizar tablas de zona/habitat y cuentas de textpool.

Salida por stdout; no escribe en el dump. Uso:
    python informes/t_43d3305e/sondas/s0_explora.py
"""
import os
import struct
import sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import textpool

ROMFS = os.environ.get("PKP_ROMFS", r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
IDX = os.path.join(ROMFS, "LI_C0_R.IDX")
BIN = os.path.join(ROMFS, "LD_C0_R.BIN")


def main():
    entries = ktgl.read_index(IDX)
    bin_data = ktgl.read_file(BIN)
    print("entradas", len(entries))

    # 1) candidatos directos
    for i in (5360, 4806, 4807, 4823, 5091, 4537, 4554):
        if i >= len(entries):
            continue
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        tp = textpool.es_tabla(blob, i) if blob and len(blob) <= 4_000_000 else None
        hdr = struct.unpack_from("<II", blob, 0) if len(blob) >= 8 else None
        ne = sum(1 for s in tp.slots(blob) if s) if tp else None
        print("id %d raw=%d len=%d hdr=%s textpool=%s"
              % (i, e.raw_size, len(blob), hdr, (tp.count, ne) if tp else None))

    # 2) censo de counts de textpool en todo el contenedor
    counts = Counter()
    ids_by_count = defaultdict(list)
    rows = []
    for i, e in enumerate(entries):
        if e.raw_size == 0 or e.raw_size > 4_000_000:
            continue
        blob = ktgl.unpack_entry(bin_data, e, i)
        tp = textpool.es_tabla(blob, i)
        if tp is None:
            continue
        ne = sum(1 for s in tp.slots(blob) if s)
        counts[tp.count] += 1
        ids_by_count[tp.count].append((i, ne, len(blob)))
        rows.append((i, tp.count, ne, len(blob)))
    print("tablas textpool:", len(rows))
    print("counts mas frecuentes:", counts.most_common(15))
    for c, n in counts.most_common(60):
        if c >= 30:
            print("  count=%d tablas=%d ejemplos=%s" % (c, n, ids_by_count[c][:14]))


if __name__ == "__main__":
    main()
