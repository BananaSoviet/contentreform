"""13 — Movimientos 3.0.0: familia de descripciones #5229-#5237, tabla #1453 y
perfil de columnas de #1187.

Solo lectura. Uso: python probe_13_movimientos_extra.py <romfs>
"""
import struct
import sys

from probe_util import Contenedor

FILAS = (1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13)


def main(romfs):
    c = Contenedor(romfs)
    print("== A) familia de descripciones #5229-#5237 (count=61, stride 8)")
    for i in range(5229, 5238):
        tb, blob = c.tb(i)
        tx = tb.textos(blob)
        ne = [r for r, s in enumerate(tx) if s]
        print("  #%d count=%d version=%d nonempty=%d filas=%s fila6=%r"
              % (i, tb.count, tb.version, len(ne), ne, tx[6][:40]))
    tb, blob = c.tb(5234)
    tx = tb.textos(blob)
    print("  ES #5234 filas no vacias:", [r for r, s in enumerate(tx) if s])
    print("  ES #5234[6] =", repr(tx[6][:100]))

    print()
    print("== B) #1453 count=61 stride=16 (8 u16 por fila)")
    b = c.blob(1453)
    cnt, ver = struct.unpack_from("<II", b, 0)
    print("  len=%d count=%d version=%d stride=%d"
          % (len(b), cnt, ver, (len(b) - 64) // max(cnt, 1)))
    cuerpo = []
    for r in range(61):
        row = struct.unpack_from("<8H", b, 64 + 16 * r)
        if row != (0xFFFF, 0xFFEB, 0, 0, 0, 0, 0, 0) and any(row):
            cuerpo.append(r)
            if r in (0, 1, 6, 12, 20, 60):
                print("  fila %2d: %s" % (r, row))
    print("  filas con cuerpo (%d): %s" % (len(cuerpo), cuerpo))

    print()
    print("== C) #1187 perfil de columnas (24 u16/fila) en las filas con cuerpo")
    b = c.blob(1187)
    rows = {r: struct.unpack_from("<24H", b, 64 + 48 * r) for r in FILAS}
    for j in range(24):
        vals = [rows[r][j] for r in FILAS]
        print("  col %2d: %s" % (j, vals))
    print("  max u16 en las filas con nombre:", max(v for row in rows.values() for v in row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
