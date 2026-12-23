"""`_DVS1000` + `u32 n` + `u32 0` + `n` registros de 20 B `(4 f32, u32)`.

Esquema medido en el contenedor 3.0.0 (build 655360): **1 entrada / 181.636 B**,
`#6213`, en el bloque de assets `#6179`-`#6293` del bucket `otro`
(`docs/CENSO-3.0.0.md` §6.6), con magic ASCII `_DVS1000` y 0,2 % de ceros.

    +0    8 B   magic `_DVS1000`
    +8    u32   n = 9.081
    +12   u32   0
    +16   n registros de 20 B:
              +0   f32 f0   medido en [-0,9999, 0,9999]
              +4   f32 f1   medido en [-0,9998, 0,9999]
              +8   f32 f2   medido en [-0,9999, 0,9997]
              +12  f32 f3   medido en [3,1, 10,8]  (3,1 en 4.864 de 9.081)
              +16  u32 t   6.154 valores distintos; byte alto 0xff en los mas
                           frecuentes (`ff e6 e6 02`, `ff ff 80 09`, ...)
    total  16 + 20 * 9.081 = 181.636 B exacto

Comprobado: 9.081 registros, 0 NaN/Inf, 9.076 cuaternas (f0,f1,f2,f3) distintas
de 9.081. Los campos NO se nombran: no hay consumidor en el binario ni traza de
ejecucion; lo que este modulo afirma es forma, troceo y recomposicion byte a
byte. Solo stdlib. Referencia: `informes/t_540631d4/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

MAGIC = b"_DVS1000"
CABECERA = struct.Struct("<8sII")   # 16 B: magic, n, 0
REGISTRO = struct.Struct("<ffffI")  # 20 B: 4 f32 + u32

__all__ = [
    "MAGIC", "CABECERA", "REGISTRO",
    "Dvs1000Error", "Dvs1000", "parse", "es_dvs1000", "reconstruir",
]


class Dvs1000Error(ValueError):
    """El payload no sigue la forma `_DVS1000` + n + 0 + n x 20 B."""


@dataclass(frozen=True)
class Dvs1000:
    """Los n registros `(f0, f1, f2, f3, t)` de un fichero de la familia."""

    registros: tuple[tuple[float, float, float, float, int], ...]

    @property
    def n(self) -> int:
        return len(self.registros)


def parse(blob: bytes) -> Dvs1000:
    """Valida magic, contador y tamano exacto, y trocea los n registros de 20 B."""
    n = len(blob)
    if n < CABECERA.size:
        raise Dvs1000Error("payload de %d B, minimo %d" % (n, CABECERA.size))
    magic, cnt, reservado = CABECERA.unpack_from(blob, 0)
    if magic != MAGIC:
        raise Dvs1000Error("magic %r, se esperaba %r" % (magic, MAGIC))
    if reservado != 0:
        raise Dvs1000Error("u32 de +12 = %d, se esperaba 0" % reservado)
    if n != CABECERA.size + REGISTRO.size * cnt:
        raise Dvs1000Error("payload de %d B con n=%d, se esperaban %d"
                           % (n, cnt, CABECERA.size + REGISTRO.size * cnt))
    regs = []
    for j in range(cnt):
        f0, f1, f2, f3, t = REGISTRO.unpack_from(blob, CABECERA.size + REGISTRO.size * j)
        for x in (f0, f1, f2, f3):
            if x != x or x in (float("inf"), float("-inf")):
                raise Dvs1000Error("registro %d con f32 no finito" % j)
        regs.append((f0, f1, f2, f3, t))
    return Dvs1000(registros=tuple(regs))


def es_dvs1000(blob: bytes) -> Dvs1000 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Dvs1000Error:
        return None


def reconstruir(registros: tuple[tuple[float, float, float, float, int], ...] | list) -> bytes:
    """Arma el payload: magic + n + 0 + n registros de 20 B."""
    out = bytearray(CABECERA.pack(MAGIC, len(registros), 0))
    for j, reg in enumerate(registros):
        try:
            f0, f1, f2, f3, t = reg
        except (TypeError, ValueError):
            raise Dvs1000Error("registro %d no es (f0, f1, f2, f3, t)" % j) from None
        if not (0 <= t <= 0xFFFFFFFF):
            raise Dvs1000Error("registro %d con t fuera de u32: %r" % (j, t))
        for x in (f0, f1, f2, f3):
            if x != x:
                raise Dvs1000Error("registro %d con f32 NaN" % j)
        out += REGISTRO.pack(f0, f1, f2, f3, t)
    return bytes(out)
