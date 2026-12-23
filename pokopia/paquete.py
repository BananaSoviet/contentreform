"""Marco de *paquete de secciones*: tabla (offset, tamaño) y secciones contiguas.

Esquema medido en el contenedor 3.0.0 (build 655360), `docs/CENSO-3.0.0.md`
§6.6: **585 entradas / 30.372.440 B en 11 familias** del bucket `otro` tienen
esta misma cabecera. Es la que ya usa `pokopia/g1s.py::parse_package` para los
paquetes de shaders (`_S2G7000`), pero aqui el payload de cada seccion es
cualquiera; `g1s.parse_package` rechaza todo lo que no sea un shader valido, y
por eso esas 579 entradas quedaban sin lector.

    +0    u32  count
    +4    count pares (u32 offset, u32 size), en orden
          offset[0] = 4 + 8*count ; offset[k+1] = offset[k] + size[k]
    fin   offset[count-1] + size[count-1] == len(payload)

Reparto por numero de secciones (medido, `informes/t_f243f319/probe_secciones.py`):

* 436 entradas de 6 secciones (`hex:06000000`, 23.339.612 B), ids **6297-6732
  contiguos**;
* 137 entradas de 1.000 secciones (`hex:e8030000`, 2.953.220 B), ids
  `#12670`-`#12854` con 48 huecos; en ellas la mayoria de las 1.000 ranuras
  tienen tamano 0 (en `#12670`, 973 de 1000: tabla dispersa de 27 secciones);
* 12 mas con N de 1 a 97: los 6 paquetes g1s (`#6207` N=90, `#6209` N=23,
  `#6291` N=13, `#6292` N=3, `#6294` N=2, `#6295` N=1), los 3 g1m anidados
  (`#6204`-`#6206`, N=1: el envoltorio de 12 B), `#6208` N=26, `#6210` N=9 y
  `#7490` N=97 (69.760 B).

Lo que este modulo NO afirma: que son las secciones ni su semantica interna.
Solo trocea, valida la tabla y recompone byte a byte. Solo stdlib.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Sequence

MAX_COUNT = 100_000

__all__ = [
    "MAX_COUNT", "PaqueteError", "Paquete", "parse", "es_paquete",
    "secciones", "seccion", "reconstruir",
]


class PaqueteError(ValueError):
    """El payload no sigue el marco de paquete de secciones."""


@dataclass(frozen=True)
class Paquete:
    """Tabla de secciones de un paquete: `count` parejas (offset, size)."""

    count: int
    offsets: tuple[int, ...]
    sizes: tuple[int, ...]

    @property
    def fin_tabla(self) -> int:
        return 4 + 8 * self.count


def parse(blob: bytes) -> Paquete:
    """Lee la tabla y exige que las secciones sean contiguas y cubran el payload."""
    n = len(blob)
    if n < 12:
        raise PaqueteError("paquete de %d B, minimo 12 B" % n)
    count = struct.unpack_from("<I", blob, 0)[0]
    if count == 0 or count > MAX_COUNT:
        raise PaqueteError("count=%d fuera de rango" % count)
    fin_tabla = 4 + 8 * count
    if fin_tabla > n:
        raise PaqueteError("count=%d no cabe en %d B" % (count, n))
    offsets: list[int] = []
    sizes: list[int] = []
    esperado = fin_tabla
    for k in range(count):
        off, size = struct.unpack_from("<II", blob, 4 + 8 * k)
        if off != esperado:
            raise PaqueteError("seccion %d: offset %d, esperaba contiguo %d"
                               % (k, off, esperado))
        if off + size > n:
            raise PaqueteError("seccion %d: %d + %d > %d" % (k, off, size, n))
        offsets.append(off)
        sizes.append(size)
        esperado = off + size
    if esperado != n:
        raise PaqueteError("las secciones acaban en %d, el payload mide %d" % (esperado, n))
    return Paquete(count=count, offsets=tuple(offsets), sizes=tuple(sizes))


def es_paquete(blob: bytes) -> Paquete | None:
    """El paquete si la tabla cuadra entera; None si no."""
    try:
        return parse(blob)
    except PaqueteError:
        return None


def seccion(blob: bytes, paquete: Paquete, indice: int) -> bytes:
    """Bytes de una seccion."""
    if not 0 <= indice < paquete.count:
        raise PaqueteError("seccion %d fuera de rango (%d)" % (indice, paquete.count))
    off = paquete.offsets[indice]
    return bytes(blob[off:off + paquete.sizes[indice]])


def secciones(blob: bytes, paquete: Paquete | None = None) -> list[bytes]:
    """Todas las secciones, en orden."""
    if paquete is None:
        paquete = parse(blob)
    return [seccion(blob, paquete, k) for k in range(paquete.count)]


def reconstruir(partes: Sequence[bytes]) -> bytes:
    """Arma el paquete: tabla (offset, size) y las secciones contiguas."""
    if not partes or len(partes) > MAX_COUNT:
        raise PaqueteError("numero de secciones fuera de rango: %d" % len(partes))
    out = bytearray(struct.pack("<I", len(partes)))
    pos = 4 + 8 * len(partes)
    for parte in partes:
        out += struct.pack("<II", pos, len(parte))
        pos += len(parte)
    for parte in partes:
        out += parte
    return bytes(out)
