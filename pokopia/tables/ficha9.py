"""Cabecera de 9 B con contador + `c` filas de 8 B `(4 u8, u32)`.

Esquema medido en el contenedor 3.0.0 (build 655360): **808 entradas / 18.560 B**
del bucket `otro` (790 en familias de <= 272 KB y 18 en la clase `0x0001xxxx`),
de 9 a 369 B; 457 son solo cabecera (`c = 0`).

    +0   9 B de cabecera: bytes +4, +6 y +8 son 0 en 808/808; u16 en +5
         (0..50, 42 valores distintos) y u16 en +7 = c (0..45; el byte +8 es 0)
    +9   c filas de 8 B: (u8 a, u8 b, u8 c, u8 d, u32 e); el valor de la u32
         cae en 0..99 y crece estrictamente dentro de cada fichero en 808/808
    n = 9 + 8 * c

Medido sobre las 808 entradas y 1.411 filas: c = 0 en 457 ficheros, 1 en 174,
2 en 47, 3 en 27, 4 en 19, 5 en 18, 9 en 12, ... max 45; la columna u32 es
estrictamente creciente en los 808; 88 valores distintos (0..99); los cuatro
u8 de la fila toman 84/44/66/4 valores distintos (el cuarto en {0,1,2,3}).

Los campos NO se nombran: no hay consumidor en el binario ni traza de ejecucion
que diga que significan los cuatro bytes de la cabecera ni los campos de la
fila. Lo que este modulo afirma: forma exacta, troceo y recomposicion byte a
byte. Solo stdlib. Referencia: `informes/t_540631d4/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

CABECERA = 9
FILA = struct.Struct("<BBBBI")      # 8 B: cuatro u8 y una u32 (valor 0..99 en el byte +4)

__all__ = [
    "CABECERA", "FILA",
    "Ficha9Error", "Ficha9", "parse", "es_ficha9", "reconstruir",
]


class Ficha9Error(ValueError):
    """El payload no sigue la forma cabecera de 9 B + c filas de 8 B."""


@dataclass(frozen=True)
class Ficha9:
    """Cabecera en bruto (9 B) y filas `(a, b, c, d, e)` de un fichero."""

    cabecera: bytes
    filas: tuple[tuple[int, int, int, int, int], ...]

    @property
    def c(self) -> int:
        return struct.unpack_from("<H", self.cabecera, 7)[0]

    @property
    def campo5(self) -> int:
        return struct.unpack_from("<H", self.cabecera, 5)[0]


def _validar_cabecera(cab: bytes) -> int:
    if len(cab) != CABECERA:
        raise Ficha9Error("cabecera de %d B, se esperaban %d" % (len(cab), CABECERA))
    return cab[7]


def parse(blob: bytes) -> Ficha9:
    """Valida n = 9 + 8*c (c = u16 en +7) y los ceros fijos, y trocea."""
    n = len(blob)
    if n < CABECERA:
        raise Ficha9Error("payload de %d B, minimo %d" % (n, CABECERA))
    cab = bytes(blob[:CABECERA])
    c = _validar_cabecera(cab)
    if cab[4] != 0 or cab[6] != 0 or cab[8] != 0:
        raise Ficha9Error("ceros fijos de cabecera no nulos: %s" % cab.hex())
    if n != CABECERA + FILA.size * c:
        raise Ficha9Error("payload de %d B con c=%d, se esperaban %d"
                          % (n, c, CABECERA + FILA.size * c))
    filas = []
    for j in range(c):
        filas.append(FILA.unpack_from(blob, CABECERA + FILA.size * j))
    return Ficha9(cabecera=cab, filas=tuple(filas))


def es_ficha9(blob: bytes) -> Ficha9 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Ficha9Error:
        return None


def reconstruir(cabecera: bytes, filas: tuple[tuple[int, int, int, int, int], ...] | list) -> bytes:
    """Arma el payload: cabecera de 9 B + filas de 8 B; exige forma exacta."""
    c = _validar_cabecera(bytes(cabecera))
    if cabecera[4] != 0 or cabecera[6] != 0 or cabecera[8] != 0:
        raise Ficha9Error("ceros fijos de cabecera no nulos: %s" % bytes(cabecera).hex())
    if len(filas) != c:
        raise Ficha9Error("%d filas, la cabecera declara %d" % (len(filas), c))
    out = bytearray(bytes(cabecera))
    for j, fila in enumerate(filas):
        try:
            a, b, cc, d, e = fila
        except (TypeError, ValueError):
            raise Ficha9Error("fila %d no es (a, b, c, d, e)" % j) from None
        if not (0 <= a <= 0xFF and 0 <= b <= 0xFF and 0 <= cc <= 0xFF and 0 <= d <= 0xFF):
            raise Ficha9Error("fila %d con u8 fuera de rango: %r" % (j, (a, b, cc, d)))
        if not (0 <= e <= 0xFFFFFFFF):
            raise Ficha9Error("fila %d con e fuera de u32: %r" % (j, e))
        out += FILA.pack(a, b, cc, d, e)
    return bytes(out)
