"""Bloque de 4.200 B = 300 filas de 7 enteros `i16` con signo.

Esquema medido en el contenedor 3.0.0 (build 655360): **437 entradas /
1.835.400 B** de la familia `hex:00000000` del bucket `otro`
(`docs/CENSO-3.0.0.md` §6.6), las 437 de exactamente 4.200 B y 410 md5
distintos. Las 564 restantes de la familia son el literal `00 00 00 00` (4 B)
y no tienen forma que leer.

    +0     300 filas de 14 B = 7 enteros i16 con signo (little endian)
    total  300 * 14 = 4.200 B

Medido sobre las 437 x 300 filas = 131.100 filas (917.700 valores i16):
- 96,3 % de los valores son 0 (883.789 de 917.700); 478 valores distintos;
  rango global -259..569; por columna: col0 0..569 (nunca negativo), col1
  -100..127, col2 -200..460, col3 -92..360, col4 -221..365, col5 -180..270,
  col6 -259..360.
- Parte alta de cada i16 (bytes impares): 0x00 en 908.517, 0xff en 8.903, 0x01
  en 276, 0x02 en 3, 0xfe en 1 (los valores que pasan de 255 son de col0).
- Filas no nulas por fichero: 2..56 (media 31,0 de 300).

Los 7 campos NO se nombran: no hay consumidor en el binario ni traza de
ejecucion que diga que significan. Lo que este modulo afirma: forma exacta
(4.200 B = 300 x 7 i16), troceo y recomposicion byte a byte.
Criterio de reconocimiento: 4.200 B y max|i16| <= 600 (medido 569).
Solo stdlib. Referencia: `informes/t_540631d4/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

FILA = struct.Struct("<7h")    # 14 B: 7 enteros i16 con signo
FILAS = 300
TAMANO = FILA.size * FILAS     # 4.200 B
MAX_ABS = 600                  # medido: max|i16| = 569 en las 437

__all__ = [
    "FILA", "FILAS", "TAMANO", "MAX_ABS",
    "Registro14Error", "Registro14", "parse", "es_registro14", "reconstruir",
]


class Registro14Error(ValueError):
    """El payload no sigue la forma 300 filas de 7 i16 con |v| <= 600."""


@dataclass(frozen=True)
class Registro14:
    """Las 300 filas de 7 enteros con signo de un fichero de la familia."""

    filas: tuple[tuple[int, ...], ...]


def parse(blob: bytes) -> Registro14:
    """Valida tamano exacto y rango de los enteros, y trocea las 300 filas."""
    n = len(blob)
    if n != TAMANO:
        raise Registro14Error("payload de %d B, se esperaban %d" % (n, TAMANO))
    filas = tuple(FILA.unpack_from(blob, FILA.size * k) for k in range(FILAS))
    for k, fila in enumerate(filas):
        if max(abs(v) for v in fila) > MAX_ABS:
            raise Registro14Error("fila %d fuera de rango |v| <= %d: %r" % (k, MAX_ABS, fila))
    return Registro14(filas=filas)


def es_registro14(blob: bytes) -> Registro14 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Registro14Error:
        return None


def reconstruir(filas: tuple[tuple[int, ...], ...] | list) -> bytes:
    """Arma el payload: 300 filas de 7 i16; exige forma y rango exactos."""
    if len(filas) != FILAS:
        raise Registro14Error("%d filas, se esperaban %d" % (len(filas), FILAS))
    out = bytearray()
    for k, fila in enumerate(filas):
        try:
            v = tuple(fila)
        except TypeError:
            raise Registro14Error("fila %d no es una secuencia" % k) from None
        if len(v) != 7:
            raise Registro14Error("fila %d con %d valores, se esperaban 7" % (k, len(v)))
        if any(not (-0x8000 <= x <= 0x7FFF) for x in v):
            raise Registro14Error("fila %d fuera de i16: %r" % (k, v))
        if max(abs(x) for x in v) > MAX_ABS:
            raise Registro14Error("fila %d fuera de rango |v| <= %d: %r" % (k, MAX_ABS, v))
        out += FILA.pack(*v)
    return bytes(out)
