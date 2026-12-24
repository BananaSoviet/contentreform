#!/usr/bin/env python3
"""Sonda 4 (solo lectura, 3.0.0): barrido del contenedor buscando el campo "grupo".

El campo `grupo de contenido` medido en #1097 (+42 u8) y #1654 (+8 u8) toma los
valores {0 (vacia), 1 (base), 9 (evento Jirachi), 10 (DLC 1), 11 (DLC 2)}.
Esta sonda recorre TODAS las entradas del contenedor y busca, en cualquier tabla
de registros, una columna u8/u16 cuyo conjunto de valores sea un subconjunto de
{0,1,9,10,11} con al menos un 9/10/11 y >= 10 filas. Salida: tabla, geometria,
columna y reparto. Tambien cuenta textpool y records64 para el total.

Uso: python p4_sweep_grupo.py [--todo]   (--todo: imprime tambien fichas sin grupo)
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


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def geometrias(blob):
    """Candidatas (header, count, stride, version, cola) para un payload."""
    n = len(blob)
    out = []
    if n < 68:
        return out
    c = u32(blob, 0)
    v = u32(blob, 4)
    if 1 <= c <= 20000:
        for h in (64, 0):
            resto = n - h
            if resto < c:
                continue
            s, cola = divmod(resto, c)
            if 1 <= s <= 512 and cola <= 16:
                out.append((h, c, s, v, cola))
    return out


def escanear(blob, h, c, s):
    """Columnas (u8 y u16) con firma de grupo. Devuelve [(tipo, off, Counter)]."""
    hits = []
    filas = [blob[h + i * s:h + (i + 1) * s] for i in range(c)]
    for off in range(s):
        cnt = Counter(f[off] for f in filas)
        if set(cnt) <= FIRMA and (9 in cnt or 10 in cnt or 11 in cnt):
            if sum(v for k, v in cnt.items() if k in (9, 10, 11)) >= 10:
                hits.append(("u8", off, cnt))
    for off in range(0, s - 1):
        vals = Counter(struct.unpack_from("<H", f, off)[0] for f in filas)
        if set(vals) <= FIRMA and (9 in vals or 10 in vals or 11 in vals):
            if sum(v for k, v in vals.items() if k in (9, 10, 11)) >= 10:
                hits.append(("u16", off, vals))
    return hits


def main():
    todo = "--todo" in sys.argv
    registry.activate("3.0.0")
    ents = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    con_grupo = []
    records = 0
    tps = 0
    saltadas = 0
    for i, e in enumerate(ents):
        if e.raw_size == 0 or e.raw_size > MAX_BYTES:
            saltadas += 1
            continue
        blob = ktgl.unpack_entry(bin_data, e, i)
        if textpool.es_tabla(blob, i) is not None:
            tps += 1
            continue
        geos = geometrias(blob)
        if not geos:
            continue
        # preferir la geometria con version en {0,2,3} y header 64
        geos.sort(key=lambda x: (0 if x[3] in (0, 2, 3) and x[0] == 64 else 1, x[4], x[0]))
        h, c, s, v, cola = geos[0]
        records += 1
        hits = escanear(blob, h, c, s)
        if hits:
            con_grupo.append((i, h, c, s, v, cola, hits))
    print("entradas: %d; saltadas (vacias o >%d B): %d; textpool: %d; tablas de registros medidas: %d"
          % (len(ents), MAX_BYTES, saltadas, tps, records))
    print("tablas con columna de grupo: %d" % len(con_grupo))
    for i, h, c, s, v, cola, hits in con_grupo:
        spec = registry.get(i, "3.0.0")
        nom = ("conocida #%d (%s)" % (i, spec.note[:60])) if spec else "sin spec"
        for tipo, off, cnt in hits:
            print("#%-5d h=%3d count=%5d stride=%3d ver=%d cola=%d  %s +%-3d  %s   [%s]"
                  % (i, h, c, s, v, cola, tipo, off, dict(sorted(cnt.items())), nom))
    if todo:
        print("-- fin --")


if __name__ == "__main__":
    main()
