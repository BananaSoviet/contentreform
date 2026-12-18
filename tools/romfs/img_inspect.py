#!/usr/bin/env python3
"""Lee la tabla de un RomFS.img del runtime nativo (formato DMROMFS1) sin extraer nada.

Uso:
    python img_inspect.py <RomFS.img> [--head N] [--list PREFIJO] [--extract RUTA DESTINO]
                                    [--info] [--dump-offset OFF LEN]

Formato (cabecera de 32 bytes, little-endian):
    0  "DMROMFS1"
    8  u64 ioff   offset del indice dentro del fichero
    16 u64 isz    tamano del indice en bytes
    24 u64 n      numero de entradas
Indice: n x 24 bytes + pozo de nombres.
    entrada: u64 a | u64 b | u32 name | u16 nlen | u8 type | u8 pad
        directorio: a = indice del primer hijo, b = numero de hijos
        fichero   : a = offset de los datos, b = tamano
Los hijos van en anchura (BFS) y ordenados por nombre dentro de cada directorio.

Fuente del formato: src/nxrt/hle/romfs_image.h del proyecto pokopia-native (MIT, (c) seedds).
"""

from __future__ import annotations

import argparse
import struct
import sys

MAGIC = b"DMROMFS1"
ENT = 24


class Img:
    def __init__(self, path: str):
        self.path = path
        self.fh = open(path, "rb")
        head = self.fh.read(32)
        if len(head) < 32 or head[:8] != MAGIC:
            raise SystemExit("%s: no empieza por DMROMFS1" % path)
        self.ioff, self.isz, self.n = struct.unpack_from("<QQQ", head, 8)
        self.size = self.fh.seek(0, 2)
        if self.ioff < 32 or self.ioff > self.size or self.isz != self.size - self.ioff:
            raise SystemExit("%s: indices incoherentes (ioff=%d isz=%d size=%d)"
                             % (path, self.ioff, self.isz, self.size))
        self.fh.seek(self.ioff)
        blk = self.fh.read(self.isz)
        self.ent = [struct.unpack_from("<QQIHBB", blk, k * ENT) for k in range(self.n)]
        self.names = blk[self.n * ENT :]

    def name(self, k: int) -> str:
        _, _, off, nlen, _, _ = self.ent[k]
        return self.names[off : off + nlen].decode("utf-8", "replace")

    def children(self, k: int) -> list[int]:
        a, b, _, _, typ, _ = self.ent[k]
        return [] if typ else list(range(a, a + b))

    def walk(self, k: int = 0, prefix: str = ""):
        """(ruta, indice) de todos los descendientes, en orden del árbol."""
        for c in self.children(k):
            ruta = prefix + "/" + self.name(c)
            yield ruta, c
            if self.ent[c][4] == 0:
                yield from self.walk(c, ruta)

    def read(self, k: int) -> bytes:
        a, b, _, _, typ, _ = self.ent[k]
        if typ == 0:
            raise ValueError("no es un fichero")
        self.fh.seek(a)
        return self.fh.read(b)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("img")
    ap.add_argument("--head", type=int, default=20, help="cuantas entradas imprimir (0 = todas)")
    ap.add_argument("--list", default=None, help="solo las rutas que contienen este texto (sin distinguir mayusculas)")
    ap.add_argument("--extract", nargs=2, metavar=("RUTA", "DESTINO"), help="vuelca un fichero del img a DESTINO")
    ap.add_argument("--info", action="store_true", help="cabecera e inventario, sin tabla")
    args = ap.parse_args(argv)

    im = Img(args.img)
    print("%s: %d bytes | cabecera DMROMFS1 | indice en %d (%d bytes) | %d entradas"
          % (args.img.split("\\")[-1], im.size, im.ioff, im.isz, im.n))

    if args.extract:
        ruta, destino = args.extract
        ruta = "/" + ruta.strip("/")
        for r, k in im.walk():
            if r == ruta:
                if im.ent[k][4] == 0:
                    raise SystemExit("%s es un directorio" % ruta)
                datos = im.read(k)
                with open(destino, "wb") as fh:
                    fh.write(datos)
                print("extraido %s -> %s (%d bytes)" % (ruta, destino, len(datos)))
                return 0
        raise SystemExit("%s: no esta en el img" % ruta)

    if args.info:
        ficheros = dirs = 0
        tipos: dict[str, int] = {}
        for _, k in im.walk():
            if im.ent[k][4] == 0:
                dirs += 1
            else:
                ficheros += 1
                ext = im.name(k).rsplit(".", 1)[-1].lower() if "." in im.name(k) else "(sin extension)"
                tipos[ext] = tipos.get(ext, 0) + 1
        print("  %d directorios, %d ficheros" % (dirs, ficheros))
        for ext, c in sorted(tipos.items(), key=lambda kv: -kv[1])[:20]:
            print("    %-6s %5d" % (ext, c))
        return 0

    filas = 0
    for r, k in im.walk():
        a, b, _, _, typ, _ = im.ent[k]
        if args.list and args.list.lower() not in r.lower():
            continue
        if typ == 0:
            print("%-8s %12s %10s  %s" % ("dir", "-", "-", r))
        else:
            print("%-8s %12d %10d  %s" % ("file", a, b, r))
        filas += 1
        if args.head and filas >= args.head:
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
