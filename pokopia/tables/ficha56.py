"""Ficha de 33 registros de 56 B: `u32 (id | clase << 16)` + 13 f32.

Esquema medido en el contenedor 3.0.0 (build 655360): **10 entradas / 18.480 B**
(`#7235`-`#7244`, todas de 1.848 B, familia `hex:00000000`) del residuo sin
lector.

    +0      u32 cabecera: bits 0..15 = id, bits 16..31 = clase
    +4      13 f32 little endian (52 B)
    total   33 x 56 = 1.848 B

Medido sobre las 10 entradas (330 registros, 36 no nulos):
  - el registro 0 es todo ceros en 10/10;
  - los registros no nulos son un prefijo contiguo desde k = 1 (16+1+1+1+1+2+1+
    8+4+1 = 36) y la cola es todo ceros;
  - `clase` toma {1: 2, 2: 31, 9: 3} registros; `id` cae en 1..78 (26 valores
    distintos) y no se repite dentro de un fichero;
  - los 13 f32 son finitos en 36/36: -4,5..350,0, 35 valores distintos,
    404 ceros de 468 celdas (kinds: 1 -> 0..350; 2 -> -0,2..30; 9 -> -4,5..8,5).

Los campos NO se nombran: no hay consumidor en el binario ni traza de ejecucion
que diga que significan `id`, `clase` ni las 13 columnas. Lo que este modulo
afirma: forma exacta, troceo y recomposicion byte a byte. Solo stdlib.
Referencia: `informes/t_3dbf0a2f/probe_final.py`.
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass

REGISTRO = 56
CAMPOS = 13                 # 52 B de f32 tras la cabecera de 4 B
REGISTROS = 33
TAMANO = REGISTRO * REGISTROS       # 1.848 B
CLASES = (1, 2, 9)
ID_MAX = 255
_FILA = struct.Struct("<I13f")

__all__ = [
    "REGISTRO", "CAMPOS", "REGISTROS", "TAMANO", "CLASES", "ID_MAX",
    "Ficha56Error", "Ficha56", "parse", "es_ficha56", "reconstruir",
]


class Ficha56Error(ValueError):
    """El payload no sigue la forma de 33 registros de 56 B con su prefijo y clases."""


@dataclass(frozen=True)
class Ficha56:
    """Los 33 registros `(id, clase, valores)`; el registro 0 vacio es `(0, 0, ceros)`."""

    registros: tuple[tuple[int, int, tuple[float, ...]], ...]

    @property
    def no_nulos(self) -> int:
        return sum(1 for r in self.registros if r[0] or r[1])


def parse(blob: bytes) -> Ficha56:
    """Valida tamano, registro 0 a cero, prefijo de no nulos, clases, ids y f32 finitos."""
    if len(blob) != TAMANO:
        raise Ficha56Error("payload de %d B, la ficha mide %d B" % (len(blob), TAMANO))
    registros = []
    visto_nulo = False
    ids = set()
    for k in range(REGISTROS):
        w, *cols = _FILA.unpack_from(blob, REGISTRO * k)
        idv, clase = w & 0xFFFF, w >> 16
        valores = tuple(cols)
        if any(not math.isfinite(x) for x in valores):
            raise Ficha56Error("registro %d con f32 no finito" % k)
        if k == 0:
            if w or any(valores):
                raise Ficha56Error("el registro 0 no esta a cero")
            registros.append((idv, clase, valores))
            continue
        if w == 0 and not any(valores):
            visto_nulo = True
        else:
            if visto_nulo:
                raise Ficha56Error("registro %d no nulo tras uno nulo" % k)
            if clase not in CLASES:
                raise Ficha56Error("registro %d: clase %d no admitida" % (k, clase))
            if idv > ID_MAX:
                raise Ficha56Error("registro %d: id %d fuera de 0..%d" % (k, idv, ID_MAX))
            if idv in ids:
                raise Ficha56Error("registro %d: id %d repetido" % (k, idv))
            ids.add(idv)
        registros.append((idv, clase, valores))
    ficha = Ficha56(registros=tuple(registros))
    if not ficha.no_nulos:
        raise Ficha56Error("ningun registro no nulo")
    return ficha


def es_ficha56(blob: bytes) -> Ficha56 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Ficha56Error:
        return None


def reconstruir(registros: tuple | list) -> bytes:
    """Arma el payload: 33 registros de `u32 (id | clase << 16)` + 13 f32."""
    if len(registros) != REGISTROS:
        raise Ficha56Error("%d registros, se esperaban %d" % (len(registros), REGISTROS))
    out = bytearray()
    ids = set()
    for k, reg in enumerate(registros):
        try:
            idv, clase, valores = reg
        except (TypeError, ValueError):
            raise Ficha56Error("registro %d no es (id, clase, valores)" % k) from None
        if not isinstance(idv, int) or not isinstance(clase, int):
            raise Ficha56Error("registro %d: id y clase deben ser enteros" % k)
        v = tuple(float(x) for x in valores)
        if len(v) != CAMPOS:
            raise Ficha56Error("registro %d con %d valores, se esperaban %d"
                               % (k, len(v), CAMPOS))
        if any(not math.isfinite(x) for x in v):
            raise Ficha56Error("registro %d con valor no finito" % k)
        if k == 0:
            if idv or clase or any(v):
                raise Ficha56Error("el registro 0 debe estar a cero")
        elif idv or clase or any(v):
            if not 0 <= idv <= ID_MAX:
                raise Ficha56Error("registro %d: id %d fuera de 0..%d" % (k, idv, ID_MAX))
            if clase not in CLASES:
                raise Ficha56Error("registro %d: clase %d no admitida" % (k, clase))
            if idv in ids:
                raise Ficha56Error("registro %d: id %d repetido" % (k, idv))
            ids.add(idv)
        try:
            out += _FILA.pack((idv | (clase << 16)), *v)
        except (OverflowError, struct.error):
            raise Ficha56Error("registro %d fuera de rango" % k) from None
    return bytes(out)
