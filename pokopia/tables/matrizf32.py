"""Matriz de f32 sin cabecera en dos formas cerradas: 320 x 412 y 512 x 92.

Esquema medido en el contenedor 3.0.0 (build 655360), bloque de assets
6179-6293: **2 entradas / 715.776 B** del residuo sin lector.

    forma A   #6214  527.360 B = 320 filas x 412 f32   (familia hex:0000803e)
    forma B   #6215  188.416 B = 512 filas x  92 f32   (familia hex:ae47e13d)

Medido sobre las dos entradas enteras:
  - 131.840 y 47.104 f32; 0 NaN/inf; 983 y 345 valores distintos;
    rango -100.000..3.000.000 y -10.000..100.000;
  - en #6214 la fila de 4 f32 (0,0, 0,0, 0,0, 1,0) cae cada 103 filas de 4
    (133 veces con ese paso; 320 = 32.960 / 103) y hay 68 columnas constantes
    en las 320 filas, 12 de ellas siempre cero (198, 199, 202, 203, 206, 207,
    210, 211, 214, 215, 236, 315); 1.911 filas de 4 distintas y 1.168 iguales
    a (1, 1, 1, 1);
  - en #6215 las filas (1, 1, 1, 1) y (10.000, -10.000, 15.000, 30.000) caen
    cada 23 filas de 4 (339 y 340 veces; 512 = 11.776 / 23): 3 columnas
    constantes en las 512 filas (69, 72, 73); 871 filas de 4 distintas.

Los campos NO se nombran: no hay consumidor en el binario ni traza de ejecucion
que diga que significan las columnas (los valores de las primeras filas
parecen parametros de color/velocidad/tamano, pero eso no se afirma). Lo que
este modulo afirma: forma exacta (tamano), troceo en filas y recomposicion
byte a byte. Solo stdlib. Referencia: `informes/t_3dbf0a2f/probe_final.py`.
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass

FORMAS = {
    320 * 412 * 4: (320, 412),      # 527.360 B  (#6214)
    512 * 92 * 4: (512, 92),        # 188.416 B  (#6215)
}

__all__ = [
    "FORMAS", "MatrizF32Error", "MatrizF32", "parse", "es_matrizf32", "reconstruir",
]


class MatrizF32Error(ValueError):
    """El payload no tiene uno de los dos tamanos ni f32 finitos en todas las celdas."""


@dataclass(frozen=True)
class MatrizF32:
    """Filas de 412 o 92 f32 segun la forma que fije el tamano del payload."""

    filas: tuple[tuple[float, ...], ...]

    @property
    def campos(self) -> int:
        return len(self.filas[0])

    @property
    def forma(self) -> tuple[int, int]:
        return (len(self.filas), self.campos)


def parse(blob: bytes) -> MatrizF32:
    """Valida tamano exacto de una de las dos formas y que todas las celdas sean f32 finitos."""
    forma = FORMAS.get(len(blob))
    if forma is None:
        raise MatrizF32Error("payload de %d B: no es ninguna de las dos formas" % len(blob))
    k, r = forma
    fmt = "<%df" % r
    filas = []
    for i in range(k):
        fila = struct.unpack_from(fmt, blob, 4 * r * i)
        if any(not math.isfinite(x) for x in fila):
            raise MatrizF32Error("fila %d con f32 no finito" % i)
        filas.append(fila)
    return MatrizF32(filas=tuple(filas))


def es_matrizf32(blob: bytes) -> MatrizF32 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except MatrizF32Error:
        return None


def reconstruir(filas: tuple | list) -> bytes:
    """Arma el payload: filas de 412 o 92 f32; exige una de las dos formas exactas."""
    k = len(filas)
    forma = next((f for f in FORMAS.values() if f[0] == k), None)
    if forma is None:
        raise MatrizF32Error("%d filas: no es ninguna de las dos formas" % k)
    _, r = forma
    out = bytearray()
    for i, fila in enumerate(filas):
        try:
            v = tuple(float(x) for x in fila)
        except (TypeError, ValueError):
            raise MatrizF32Error("fila %d no es una secuencia de numeros" % i) from None
        if len(v) != r:
            raise MatrizF32Error("fila %d con %d valores, se esperaban %d" % (i, len(v), r))
        if any(not math.isfinite(x) for x in v):
            raise MatrizF32Error("fila %d con valor no finito" % i)
        try:
            out += struct.pack("<%df" % r, *v)
        except OverflowError:
            raise MatrizF32Error("fila %d fuera de rango f32" % i) from None
    return bytes(out)
