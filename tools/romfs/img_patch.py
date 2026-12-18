#!/usr/bin/env python3
"""Sustituye una entrada de un RomFS.img (formato DMROMFS1) sin reconstruir la imagen.

Uso:
    python img_patch.py <img> <ruta-guest> <fichero-nuevo> [--out <copia.img>] [--dry-run]
    python img_patch.py <img> --restore <ruta-guest> --ioff <n> --isz <n> --a <n> --b <n>

Sin --out escribe EN EL SITIO, y entonces exige que la ruta no este protegida
(`PKP_PROTECTED` / `PKP_ROMFS`, la puerta de pokopia.paths): el dump nunca se toca.

Como funciona (cabecera de 32 B: "DMROMFS1" | u64 ioff | u64 isz | u64 n):
  * el runtime exige `a + b <= ioff`, o sea que el contenido de los ficheros vive ANTES
    del indice: crecer no es "anadir al final" del fichero;
  * por eso este parche escribe el blob nuevo justo en `ioff`, pone el indice detras y
    sube `ioff`/`isz` en la cabecera. Ningun otro offset se mueve y no hace falta
    reconstruir nada;
  * los bytes viejos NO se sobrescriben nunca, asi que `--restore` (con los cuatro
    valores que imprime cada parche) devuelve la imagen al estado anterior;
  * coste: el tamano del fichero parcheado + el indice, no los 6,9 GiB.
"""

from __future__ import annotations

import argparse
import os
import shutil
import struct
import sys

MAGIC = b"DMROMFS1"
ENT = 24


def guardar_si_protegido(destino: str) -> None:
    """Reutiliza la puerta del kit si esta disponible (nunca escribe en el dump)."""
    try:
        sys.path.insert(0, os.getcwd())
        from pokopia.paths import guard_writable  # noqa: PLC0415
    except Exception:
        return
    guard_writable(destino)


class Img:
    def __init__(self, ruta: str, escritura: bool = False):
        self.ruta = ruta
        self.fh = open(ruta, "r+b" if escritura else "rb")
        cab = self.fh.read(32)
        if cab[:8] != MAGIC or len(cab) < 32:
            raise SystemExit("%s: no es un DMROMFS1" % ruta)
        self.ioff, self.isz, self.n = struct.unpack_from("<QQQ", cab, 8)
        self.size = self.fh.seek(0, 2)
        if self.isz != self.size - self.ioff:
            raise SystemExit("%s: indice incoherente (ioff=%d isz=%d size=%d)"
                             % (ruta, self.ioff, self.isz, self.size))
        self.fh.seek(self.ioff)
        self.bloque = self.fh.read(self.isz)
        self.ent = [struct.unpack_from("<QQIHBB", self.bloque, k * ENT) for k in range(self.n)]
        self.nombres = self.bloque[self.n * ENT :]

    def nombre(self, k: int) -> str:
        return self.nombres[self.ent[k][2] : self.ent[k][2] + self.ent[k][3]].decode("utf-8", "replace")

    def buscar(self, ruta: str) -> int:
        objetivo = "/" + ruta.strip("/")

        def walk(k: int, prefijo: str):
            a, b, _, _, typ, _ = self.ent[k]
            if typ:
                return
            for c in range(a, a + b):
                r = prefijo + "/" + self.nombre(c)
                if r == objetivo:
                    raise StopIteration(c)
                walk(c, r)

        try:
            walk(0, "")
        except StopIteration as e:
            return int(e.value)
        raise SystemExit("%s: no esta en el img" % objetivo)

    def parchear(self, k: int, datos: bytes) -> None:
        """Escribe los datos en ioff, el indice detras y sube la cabecera."""
        self.fh.seek(self.ioff)
        self.fh.write(datos)
        indice = bytearray(self.bloque)
        struct.pack_into("<Q", indice, k * ENT, self.ioff)
        struct.pack_into("<Q", indice, k * ENT + 8, len(datos))
        self.fh.write(bytes(indice))
        self.fh.seek(8)
        self.fh.write(struct.pack("<QQ", self.ioff + len(datos), len(indice)))
        self.fh.flush()
        os.fsync(self.fh.fileno())

    def restaurar(self, k: int, ioff: int, isz: int, a: int, b: int) -> None:
        """Devuelve el indice al offset viejo con la entrada vieja y recorta el fichero."""
        indice = bytearray(self.bloque)
        struct.pack_into("<QQ", indice, k * ENT, a, b)
        self.fh.seek(ioff)
        self.fh.write(bytes(indice))
        self.fh.truncate(ioff + isz)
        self.fh.seek(8)
        self.fh.write(struct.pack("<QQ", ioff, isz))
        self.fh.flush()
        os.fsync(self.fh.fileno())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("img")
    ap.add_argument("ruta", nargs="?", help="ruta del fichero dentro del img, p. ej. motor_asset_re/.../system.rdx")
    ap.add_argument("fichero", nargs="?")
    ap.add_argument("--out", default=None, help="escribe en esta copia en vez de en el sitio")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--restore", default=None, metavar="RUTA", help="devuelve la entrada a los valores a/b dados")
    ap.add_argument("--ioff", type=int)
    ap.add_argument("--isz", type=int)
    ap.add_argument("--a", type=int)
    ap.add_argument("--b", type=int)
    args = ap.parse_args(argv)

    if args.restore:
        if None in (args.ioff, args.isz, args.a, args.b):
            raise SystemExit("--restore necesita --ioff --isz --a --b")
        guardar_si_protegido(args.img)
        im = Img(args.img, escritura=True)
        k = im.buscar(args.restore)
        im.restaurar(k, args.ioff, args.isz, args.a, args.b)
        print("restaurado %s en %s: indice de vuelta en %d (%d B), entrada a=%d b=%d"
              % (args.restore, args.img, args.ioff, args.isz, args.a, args.b))
        return 0

    if not args.ruta or not args.fichero:
        raise SystemExit("faltan <ruta> y <fichero>")
    with open(args.fichero, "rb") as fh:
        datos = fh.read()

    destino = args.out or args.img
    if args.out:
        if os.path.exists(args.out):
            raise SystemExit("%s ya existe: usa otra copia (no se sobrescribe a ciegas)" % args.out)
        shutil.copyfile(args.img, args.out)      # la copia se hace ANTES de tocar nada
    else:
        guardar_si_protegido(args.img)

    im = Img(destino, escritura=not args.dry_run)
    k = im.buscar(args.ruta)
    a, b = im.ent[k][0], im.ent[k][1]
    if args.dry_run:
        print("entrada %d (%s): offset %d, %d bytes -> %d bytes; coste %d B + %d B de indice"
              % (k, args.ruta, a, b, len(datos), len(datos), im.isz))
        return 0
    ioff0, isz0, tam0 = im.ioff, im.isz, im.size
    im.parchear(k, datos)
    print("parcheado %s en %s: era offset %d / %d B, ahora offset %d / %d B (img %d -> %d B)"
          % (args.ruta, destino, a, b, ioff0, len(datos), tam0, tam0 + len(datos)))
    print("deshacer: python img_patch.py %s --restore %s --ioff %d --isz %d --a %d --b %d"
          % (destino, args.ruta, ioff0, isz0, a, b))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
