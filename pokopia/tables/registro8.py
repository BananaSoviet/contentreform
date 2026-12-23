"""Registro fijo de 8 B `(u32, u16, u16)`: 254 filas con firma en la primera.

Esquema medido en el contenedor 3.0.0 (build 655360), familia `hex:21000000`
del bucket `otro` (`docs/CENSO-3.0.0.md` §6.6): **839 entradas de 2.032 B**,
ids `#10583`-`#11951` en 47 tramos, todas con la misma primera fila
`210000000c000102` = `(33, 12, 513)`.

    +0      254 registros de 8 B:
              +0  u32  a   (113 valores distintos en las 213.106 filas)
              +4  u16  b   (120 valores distintos)
              +6  u16  c   (11 valores distintos: 0, 29, 263, 513-519, 2047)
    total   254 * 8 = 2.032 B

Las otras 2 entradas de la familia (`#11321` 29.912 B, `#11643` 66.180 B) empiezan
por `21000000` pero no cuadran con esta geometria y quedan fuera.

Los campos NO se nombran por su tipo: no hay consumidor en el binario ni traza
de ejecucion que diga que significan `a`, `b` o `c`. Lo que este modulo afirma:
forma exacta (tamano y firma), troceo en filas y recomposicion byte a byte.
Solo stdlib. Referencia: `informes/t_f243f319/probe_lectores.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

FILA = struct.Struct("<IHH")   # 8 B: u32, u16, u16
FILAS = 254
TAMANO = FILAS * FILA.size     # 2.032 B
FIRMA = (33, 12, 513)          # bytes 210000000c000102 en +0

__all__ = [
    "FILA", "FILAS", "TAMANO", "FIRMA",
    "Registro8Error", "Registro8", "parse", "es_registro8", "reconstruir",
]


class Registro8Error(ValueError):
    """El payload no sigue la forma de 254 filas de 8 B con la firma medida."""


@dataclass(frozen=True)
class Registro8:
    """Las 254 filas `(a, b, c)` de un fichero de la familia."""

    filas: tuple[tuple[int, int, int], ...]


def parse(blob: bytes) -> Registro8:
    """Valida tamano exacto y firma de la primera fila, y trocea las 254 filas."""
    n = len(blob)
    if n != TAMANO:
        raise Registro8Error("payload de %d B, se esperaban %d" % (n, TAMANO))
    filas = tuple(FILA.unpack_from(blob, FILA.size * k) for k in range(FILAS))
    if filas[0] != FIRMA:
        raise Registro8Error("firma %s, se esperaba %s"
                             % (bytes(blob[:8]).hex(), "210000000c000102"))
    return Registro8(filas=filas)


def es_registro8(blob: bytes) -> Registro8 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Registro8Error:
        return None


def reconstruir(filas: tuple[tuple[int, int, int], ...] | list[tuple[int, int, int]]) -> bytes:
    """Arma el payload: 254 filas (a, b, c) en 8 B cada una; exige la forma exacta."""
    if len(filas) != FILAS:
        raise Registro8Error("%d filas, se esperaban %d" % (len(filas), FILAS))
    out = bytearray()
    for k, fila in enumerate(filas):
        try:
            a, b, c = fila
        except (TypeError, ValueError):
            raise Registro8Error("fila %d no es un triplete (a, b, c)" % k) from None
        if not (0 <= a <= 0xFFFFFFFF and 0 <= b <= 0xFFFF and 0 <= c <= 0xFFFF):
            raise Registro8Error("fila %d fuera de rango: %r" % (k, (a, b, c)))
        out += FILA.pack(a, b, c)
    return bytes(out)
