#!/usr/bin/env python3
"""Sonda 6 (solo lectura, 3.0.0): censo de tablas con campo "grupo de contenido".

Recorre el contenedor, mide geometria de tablas de registros (cabecera 64 B,
count u32 +0, stride = (len-64)//count con cola <= 16) y marca las que tienen
una columna u8 cuyo juego de valores es un subconjunto de {0,1,9,10,11} y
contiene a la vez 1 y alguno de {10,11} (el grupo de contenido medido en #1097
y #1654: 1 base, 9 extra/evento, 10 DLC 1, 11 DLC 2).

Ruido documentado y excluido: las 117 tablas de count=31, stride=48, version=0
tienen una columna con 0/10 o 0/11 dentro de pares hash+valor (ej. #608:
`7a126fbe 0a000000 ...`), no es un campo de grupo.

Uso: python p6_familias_grupo.py [--romfs DIR] [--todos]
"""
from __future__ import annotations

import os
import struct
import sys
from collections import Counter

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)

from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
FIRMA = {0, 1, 9, 10, 11}
MAX_BYTES = 4_000_000

#: familias cuyo papel ya esta medido en informes previos (se etiquetan)
CONOCIDAS = {
    1097: "items (fila de objeto, 56 B)",
    44: "piezas",
    45: "variaciones",
    46: "dimensiones",
    47: "tabla 43",
    48: "aspecto",
    23: "cues (cue_id, dur, loop, flags)",
    537: "ordinales de disco (tripletas de filas #23)",
    69: "celdas de reparto de discos (item, ..., grupo zona)",
    1227: "sets de reparto (count, peso, item, flags)",
    70: "definiciones de peticion",
    1654: "especies",
    1147: "formas de especie",
}


def main():
    romfs = ROMFS
    if "--romfs" in sys.argv:
        romfs = sys.argv[sys.argv.index("--romfs") + 1]
    registry.activate("2.0.1a" if "2.0.1a" in romfs else "3.0.0")
    ents = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(romfs, "LD_C0_R.BIN"))
    filas = []
    ruido = 0
    records = 0
    for i, e in enumerate(ents):
        if e.raw_size == 0 or e.raw_size > MAX_BYTES:
            continue
        blob = ktgl.unpack_entry(bin_data, e, i)
        if len(blob) < 64:
            continue
        if textpool.es_tabla(blob, i) is not None:
            continue
        c = struct.unpack_from("<I", blob, 0)[0]
        v = struct.unpack_from("<I", blob, 4)[0]
        if not (1 <= c <= 20000):
            continue
        resto = len(blob) - 64
        if resto < c:
            continue
        s, cola = divmod(resto, c)
        if not (1 <= s <= 512 and cola <= 16):
            continue
        records += 1
        rows = [blob[64 + r * s:64 + (r + 1) * s] for r in range(c)]
        for off in range(s):
            cnt = Counter(f[off] for f in rows)
            ks = set(cnt)
            if not (ks <= FIRMA and 1 in ks and (10 in ks or 11 in ks)):
                continue
            if c == 31 and s == 48 and v == 0:
                ruido += 1
                continue
            n10 = sum(r for r, f in enumerate(rows) if f[off] == 10)
            n11 = sum(r for r, f in enumerate(rows) if f[off] == 11)
            runs10 = 0
            prev = False
            for f in rows:
                cur = f[off] == 10
                if cur and not prev:
                    runs10 += 1
                prev = cur
            filas.append((i, c, s, v, cola, off, cnt, runs10))
    print("entradas: %d; tablas de registros medidas: %d; ruido (31x48v0): %d; tablas con grupo: %d"
          % (len(ents), records, ruido, len(filas)))
    print("%-7s %-6s %-6s %-4s %-4s %-4s %-5s %-5s %-4s %s" % ("tabla", "count", "stride", "ver", "cola", "off", "n10", "n11", "runs", "reparto (0/1/9/10/11)   familia"))
    fams = Counter()
    for i, c, s, v, cola, off, cnt, runs10 in filas:
        rep = "/".join(str(cnt.get(k, 0)) for k in (0, 1, 9, 10, 11))
        fam = CONOCIDAS.get(i, "")
        fams[(c, s, rep)] += 1
        print("#%-6d %-6d %-6d %-4d %-4d +%-3d %-5d %-5d %-4d %-25s %s"
              % (i, c, s, v, cola, off, cnt.get(10, 0), cnt.get(11, 0), runs10, rep, fam))
    print("\nfirmas (count, stride, reparto) repetidas:")
    for k, n in sorted(fams.items(), key=lambda kv: (-kv[1], kv[0])):
        if n > 1:
            print("  x%d  count=%d stride=%d reparto(0/1/9/10/11)=%s" % (n, k[0], k[1], k[2]))


if __name__ == "__main__":
    main()
