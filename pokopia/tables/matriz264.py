"""Cabecera de 64 B + filas de 66 f32 finitos (`n = 64 + 264 * count`).

Esquema medido en el contenedor 3.0.0 (build 655360): **2 entradas / 135.824 B**
(#1360 y #1703, ambas de 67.912 B, familia `hex:01010000`) del residuo sin
lector.

    +0      u32 count = 257
    +4      u32 version = 0
    +8..64  ceros
    +64     count filas de 264 B = 66 f32 little endian, todos finitos

Medido: 257 x 66 = 16.962 f32 por fichero; 2.233 y 2.162 ceros; rango
-0,01..400000,0; 93 y 155 valores distintos; 0 NaN/inf. La fila 0 es toda
ceros en las dos entradas.

Los campos NO se nombran: no hay consumidor en el binario ni traza de ejecucion
que diga que significan las 66 columnas (ni si son f32 o parte son enteros:
el modulo solo exige f32 finitos porque es lo que cuadra en 16.962/16.962
celdas). Lo que este modulo afirma: cabecera, tamano exacto, troceo y
recomposicion byte a byte. Solo stdlib. Referencia:
`informes/t_ae341b70/probe_final.py`.
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass

CABECERA = 64
STRIDE = 264
CAMPOS = STRIDE // 4            # 66 f32 por fila
VERSIONES = (0, 1, 2, 3)
MAX_COUNT = 100_000

__all__ = [
    "CABECERA", "STRIDE", "CAMPOS", "VERSIONES", "MAX_COUNT",
    "Matriz264Error", "Matriz264", "parse", "es_matriz264", "reconstruir",
]


class Matriz264Error(ValueError):
    """El payload no sigue la forma 64 B de cabecera + count filas de 66 f32."""


@dataclass(frozen=True)
class Matriz264:
    """Version y las count filas de 66 f32."""

    version: int
    filas: tuple[tuple[float, ...], ...]

    @property
    def count(self) -> int:
        return len(self.filas)


def parse(blob: bytes) -> Matriz264:
    """Valida cabecera, tamano exacto y que las 66 columnas sean f32 finitos."""
    tam = len(blob)
    if tam < CABECERA + STRIDE:
        raise Matriz264Error("payload de %d B, minimo %d" % (tam, CABECERA + STRIDE))
    count, version = struct.unpack_from("<II", blob, 0)
    if version not in VERSIONES:
        raise Matriz264Error("version %d no admitida" % version)
    if any(blob[8:CABECERA]):
        raise Matriz264Error("bytes +8..+64 no nulos")
    if not 1 <= count <= MAX_COUNT:
        raise Matriz264Error("count=%d fuera de 1..%d" % (count, MAX_COUNT))
    if tam != CABECERA + count * STRIDE:
        raise Matriz264Error("payload de %d B con count=%d, se esperaban %d"
                             % (tam, count, CABECERA + count * STRIDE))
    fmt = "<%df" % CAMPOS
    filas = []
    for k in range(count):
        fila = struct.unpack_from(fmt, blob, CABECERA + STRIDE * k)
        if any(not math.isfinite(x) for x in fila):
            raise Matriz264Error("fila %d con f32 no finito" % k)
        filas.append(fila)
    return Matriz264(version=version, filas=tuple(filas))


def es_matriz264(blob: bytes) -> Matriz264 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Matriz264Error:
        return None


def reconstruir(version: int, filas: tuple[tuple[float, ...], ...] | list) -> bytes:
    """Arma el payload: cabecera de 64 B + filas de 66 f32; exige forma exacta."""
    if version not in VERSIONES:
        raise Matriz264Error("version %d no admitida" % version)
    count = len(filas)
    if not 1 <= count <= MAX_COUNT:
        raise Matriz264Error("count=%d fuera de 1..%d" % (count, MAX_COUNT))
    out = bytearray(struct.pack("<II", count, version) + bytes(CABECERA - 8))
    for k, fila in enumerate(filas):
        try:
            v = tuple(float(x) for x in fila)
        except (TypeError, ValueError):
            raise Matriz264Error("fila %d no es una secuencia de numeros" % k) from None
        if len(v) != CAMPOS:
            raise Matriz264Error("fila %d con %d valores, se esperaban %d" % (k, len(v), CAMPOS))
        if any(not math.isfinite(x) for x in v):
            raise Matriz264Error("fila %d con valor no finito" % k)
        try:
            out += struct.pack("<%df" % CAMPOS, *v)
        except OverflowError:
            raise Matriz264Error("fila %d fuera de rango f32" % k) from None
    return bytes(out)
