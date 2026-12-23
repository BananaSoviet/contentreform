"""Cabecera de 64 B + filas fijas de 296 B = 74 u32 sin interpretar.

Esquema medido en el contenedor 3.0.0 (build 655360): **1 entrada / 296.360 B**
(#1147, familia `hex:e9030000`) del residuo sin lector.

    +0      u32 count = 1001
    +4      u32 version = 3
    +8..64  ceros
    +64     count filas de 296 B = 74 u32 little endian (ningun campo se nombra)

`n = 64 + count * 296`; barrido de las 10.479 no vacias sin spec: 1 entrada,
la del residuo, 0 fuera. Medido sobre 74.074 u32: 45.122 ceros (60,9 %),
2.824 valores distintos; leidos como f32 dan 167 celdas no finitas, asi que
el modulo NO afirma que las filas sean flotantes: son 74 palabras u32.

La semantica de las filas es **[NP]**: no hay consumidor en el binario ni traza
de ejecucion. Lo unico que afirma este modulo: cabecera, tamano exacto, troceo
y recomposicion byte a byte. Solo stdlib. Referencia:
`informes/t_ae341b70/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

CABECERA = 64
STRIDE = 296
CAMPOS = STRIDE // 4            # 74 u32 por fila
VERSIONES = (0, 1, 2, 3)
MAX_COUNT = 100_000

__all__ = [
    "CABECERA", "STRIDE", "CAMPOS", "VERSIONES", "MAX_COUNT",
    "Registro296Error", "Registro296", "parse", "es_registro296", "reconstruir",
]


class Registro296Error(ValueError):
    """El payload no sigue la forma 64 B de cabecera + count filas de 74 u32."""


@dataclass(frozen=True)
class Registro296:
    """Count, version y las count filas de 74 u32."""

    version: int
    filas: tuple[tuple[int, ...], ...]

    @property
    def count(self) -> int:
        return len(self.filas)


def parse(blob: bytes) -> Registro296:
    """Valida cabecera y tamano exacto, y trocea las filas en u32."""
    tam = len(blob)
    if tam < CABECERA + STRIDE:
        raise Registro296Error("payload de %d B, minimo %d" % (tam, CABECERA + STRIDE))
    count, version = struct.unpack_from("<II", blob, 0)
    if version not in VERSIONES:
        raise Registro296Error("version %d no admitida" % version)
    if any(blob[8:CABECERA]):
        raise Registro296Error("bytes +8..+64 no nulos")
    if not 1 <= count <= MAX_COUNT:
        raise Registro296Error("count=%d fuera de 1..%d" % (count, MAX_COUNT))
    if tam != CABECERA + count * STRIDE:
        raise Registro296Error("payload de %d B con count=%d, se esperaban %d"
                               % (tam, count, CABECERA + count * STRIDE))
    fmt = "<%dI" % CAMPOS
    filas = tuple(struct.unpack_from(fmt, blob, CABECERA + STRIDE * k) for k in range(count))
    return Registro296(version=version, filas=filas)


def es_registro296(blob: bytes) -> Registro296 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Registro296Error:
        return None


def reconstruir(version: int, filas: tuple[tuple[int, ...], ...] | list) -> bytes:
    """Arma el payload: cabecera de 64 B + filas de 74 u32; exige forma exacta."""
    if version not in VERSIONES:
        raise Registro296Error("version %d no admitida" % version)
    count = len(filas)
    if not 1 <= count <= MAX_COUNT:
        raise Registro296Error("count=%d fuera de 1..%d" % (count, MAX_COUNT))
    out = bytearray(struct.pack("<II", count, version) + bytes(CABECERA - 8))
    for k, fila in enumerate(filas):
        try:
            v = tuple(fila)
        except TypeError:
            raise Registro296Error("fila %d no es una secuencia" % k) from None
        if len(v) != CAMPOS:
            raise Registro296Error("fila %d con %d valores, se esperaban %d" % (k, len(v), CAMPOS))
        if any(not (0 <= x <= 0xFFFFFFFF) for x in v):
            raise Registro296Error("fila %d con valor fuera de u32: %r" % (k, v))
        out += struct.pack("<%dI" % CAMPOS, *v)
    return bytes(out)
