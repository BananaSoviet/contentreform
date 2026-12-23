"""Cabecera `u32` + filas de 10 B + indice `u32` creciente + filas de 6 B.

Esquema medido en el contenedor 3.0.0 (build 655360) sobre las 3.524 entradas
sin lector que dejaron las tarjetas anteriores: **800 entradas / 28.410.202 B**.
Es la forma mayoritaria de la clase `0x0001xxxx` (292 de 313; los 4 primeros
bytes son `(ver << 16) | c1`, no un magic: por eso la misma forma aparece en
`hex:00000000`, `hex:08000000`, `hex:03000000`, ... hasta 367 familias).

    +0      u32 h:   c1 = h & 0xFFFF, ver = h >> 16   (ver 0 en 508, 1 en 292)
    +4      c1 filas de 10 B: (u8 a, u8 b, u16 c, u32 d, u16 e)
    +base   k u32 estrictamente crecientes; el ultimo vale M y los k valores
            trocean las M filas siguientes en k grupos contiguos no vacios
            (prefijos: grupo j = filas [indice[j-1] .. indice[j]-1], con
            indice[-1] = 0; `indice[0] == 0` en 798 de 800)
    ...     M filas de 6 B: (u16 a, u16 b, u16 c)
    base = 4 + 10 * c1;  k y M se resuelven de forma unica a partir de n y c1:
    n = base + 4*k + 6*M, indice[-1] == M e indice estrictamente creciente.

Medido sobre las 800 entradas (367 familias): c1 0..2611 (117.300 filas de
10 B), k 2..10.001 (suma 1.061.930), M 1..75.212 (suma 3.831.047 filas de
6 B), `indice[0] == 0` en 798 de 800 y `ver` 0 en 508 / 1 en 292. En las filas
de 10 B, `e` es 0 en 109.789 de 117.300 (28 valores distintos) y `d` tiene
9.470 valores distintos; en las de 6 B, `a` tiene 111 valores distintos (1 en
1.246.017 filas), `b` 429 y `c` 205. La hipotesis de la tarjeta anterior
(<<registros de 10 B tras un u32>>) queda sustituida por esta forma: las filas
de 10 B son c1 y van seguidas de un indice y de filas de 6 B.

Los campos NO se nombran: no hay consumidor en el binario ni traza de ejecucion
que diga que significan las columnas, `k`, `M` ni la cabecera. Lo que este
modulo afirma: forma exacta, troceo y recomposicion byte a byte.
Solo stdlib. Referencia: `informes/t_540631d4/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

CABECERA = struct.Struct("<I")      # 4 B: (ver << 16) | c1
FILA10 = struct.Struct("<BBHIH")    # 10 B: u8, u8, u16, u32, u16
FILA6 = struct.Struct("<HHH")       # 6 B: u16, u16, u16
MIN_K = 2                           # medido: k minimo 2 (nunca 0 ni 1)
MIN_M = 1                           # medido: M minimo 1

__all__ = [
    "CABECERA", "FILA10", "FILA6", "MIN_K",
    "Indice6Error", "Indice6", "parse", "es_indice6", "reconstruir",
]


class Indice6Error(ValueError):
    """El payload no sigue la forma cabecera + filas10 + indice + filas6."""


@dataclass(frozen=True)
class Indice6:
    """Partes de un payload con la forma medida, en orden de fichero."""

    c1: int
    ver: int
    filas10: tuple[tuple[int, int, int, int, int], ...]
    indice: tuple[int, ...]
    filas6: tuple[tuple[int, int, int], ...]

    @property
    def grupos(self) -> tuple[tuple[int, int], ...]:
        """Tramos `[inicio, fin)` de las M filas de 6 B que fija el indice."""
        out = []
        prev = 0
        for x in self.indice:
            out.append((prev, x))
            prev = x
        return tuple(out)


def _resolver(blob: bytes) -> tuple[int, int, tuple[int, ...]] | None:
    """Devuelve (ver, k, indice) si hay una unica lectura (k, M); None si no."""
    n = len(blob)
    if n < CABECERA.size + 4 * MIN_K + 6:
        return None
    h = CABECERA.unpack_from(blob, 0)[0]
    c1, ver = h & 0xFFFF, h >> 16
    base = CABECERA.size + FILA10.size * c1
    if base + 4 * MIN_K + 6 > n:
        return None
    resto = n - base
    hallado: tuple[int, tuple[int, ...]] | None = None
    for k in range(MIN_K, resto // 4 + 1):
        r = resto - 4 * k
        if r < 6 * MIN_M:
            break
        if r % FILA6.size:
            continue
        m = r // FILA6.size
        if m > 0xFFFFFFFF:
            continue
        if struct.unpack_from("<I", blob, base + 4 * (k - 1))[0] != m:
            continue
        idx = struct.unpack_from("<%dI" % k, blob, base)
        if any(idx[j] >= idx[j + 1] for j in range(k - 1)):
            continue
        if hallado is not None:
            return None          # dos lecturas validas: ambiguo, se descarta
        hallado = (k, idx)
    if hallado is None:
        return None
    k, idx = hallado
    return ver, k, idx


def parse(blob: bytes) -> Indice6:
    """Valida la forma exacta y trocea cabecera, filas de 10 B, indice y filas de 6 B."""
    r = _resolver(blob)
    if r is None:
        raise Indice6Error("payload de %d B sin lectura unica cabecera+filas10+indice+filas6"
                           % len(blob))
    ver, k, idx = r
    h = CABECERA.unpack_from(blob, 0)[0]
    c1 = h & 0xFFFF
    base = CABECERA.size + FILA10.size * c1
    filas10 = tuple(FILA10.unpack_from(blob, CABECERA.size + FILA10.size * j)
                    for j in range(c1))
    fin_idx = base + 4 * k
    m = idx[-1]
    filas6 = tuple(FILA6.unpack_from(blob, fin_idx + FILA6.size * j) for j in range(m))
    return Indice6(c1=c1, ver=ver, filas10=filas10, indice=tuple(idx), filas6=filas6)


def es_indice6(blob: bytes) -> Indice6 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Indice6Error:
        return None


def reconstruir(c1: int, ver: int,
                filas10: tuple[tuple[int, int, int, int, int], ...] | list,
                indice: tuple[int, ...] | list[int],
                filas6: tuple[tuple[int, int, int], ...] | list) -> bytes:
    """Arma el payload: cabecera + filas de 10 B + indice + filas de 6 B."""
    if not (0 <= c1 <= 0xFFFF and 0 <= ver <= 0xFFFF):
        raise Indice6Error("cabecera fuera de rango: c1=%r ver=%r" % (c1, ver))
    if len(filas10) != c1:
        raise Indice6Error("%d filas de 10 B, la cabecera declara %d" % (len(filas10), c1))
    if len(indice) < MIN_K:
        raise Indice6Error("indice de %d valores, se esperaban al menos %d"
                           % (len(indice), MIN_K))
    if len(filas6) != indice[-1]:
        raise Indice6Error("indice termina en %d y hay %d filas de 6 B"
                           % (indice[-1], len(filas6)))
    if any(indice[j] >= indice[j + 1] for j in range(len(indice) - 1)):
        raise Indice6Error("indice no estrictamente creciente")
    out = bytearray(CABECERA.pack((ver << 16) | c1))
    for k, fila in enumerate(filas10):
        a, b, c, d, e = fila
        if not (0 <= a <= 0xFF and 0 <= b <= 0xFF and 0 <= c <= 0xFFFF
                and 0 <= d <= 0xFFFFFFFF and 0 <= e <= 0xFFFF):
            raise Indice6Error("fila10 %d fuera de rango: %r" % (k, tuple(fila)))
        out += FILA10.pack(a, b, c, d, e)
    for x in indice:
        out += struct.pack("<I", x)
    for k, fila in enumerate(filas6):
        a, b, c = fila
        if not (0 <= a <= 0xFFFF and 0 <= b <= 0xFFFF and 0 <= c <= 0xFFFF):
            raise Indice6Error("fila6 %d fuera de rango: %r" % (k, tuple(fila)))
        out += FILA6.pack(a, b, c)
    return bytes(out)
