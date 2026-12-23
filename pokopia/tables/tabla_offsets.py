"""Tabla de `n` registros con indice de `n` u32: `u32 n` + offsets + registros de 4 B x k.

Esquema medido en el contenedor 3.0.0 (build 655360): **1.004 entradas /
339.772 B** de las 1.041 / 3.856.484 B que quedaban sin lector. De ellas 1.002
estaban en el residuo y 2 (#7847, #8012) ya las leia `indice6` (colision
declarada, no doble cuenta).

    +0      u32 n  (0..308 en lo medido)
    +4      n u32 offsets; offsets[0] = 4 + 4*n; no decrecientes; multiplos de 4
    +4+4n   n registros sin cabecera propia, contiguos: longitud (offsets[k+1]
            - offsets[k]) o (tamano - offsets[n-1]) para el ultimo; siempre
            multiplo de 4 (60..1.392 B, 90 longitudes distintas, 2.698 registros)

`n = 0` es el payload literal de 4 B `00 00 00 00` (564 entradas). Con `n > 0`,
el criterio de reconocimiento es exactamente: `n = u32@+0`, `offsets[0] = 4+4n`,
offsets no decrecientes dentro del payload, y cada registro de longitud
positiva y multipla de 4. Barrido de las 10.479 no vacias sin spec: 1.004
entradas, las 1.004 dentro del bucket sin lector (2 de ellas ya contadas en
`indice6`), 0 falsos positivos fuera.

El contenido de cada registro NO se interpreta ni se nombra: no hay consumidor
en el binario ni traza de ejecucion. Lo que este modulo afirma: forma, troceo
y recomposicion byte a byte. Solo stdlib. Referencia:
`informes/t_ae341b70/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

CABECERA = 4
MAX_COUNT = 100_000

__all__ = [
    "CABECERA", "MAX_COUNT",
    "TablaOffsetsError", "TablaOffsets", "parse", "es_tabla_offsets", "reconstruir",
]


class TablaOffsetsError(ValueError):
    """El payload no sigue la forma u32 n + n offsets + n registros de 4 B x k."""


@dataclass(frozen=True)
class TablaOffsets:
    """Offsets (relativos al inicio del payload) y registros en bruto."""

    offsets: tuple[int, ...]
    registros: tuple[bytes, ...]

    @property
    def n(self) -> int:
        return len(self.registros)


def parse(blob: bytes) -> TablaOffsets:
    """Valida cabecera, offsets y registros, y trocea los n registros."""
    tam = len(blob)
    if tam < CABECERA:
        raise TablaOffsetsError("payload de %d B, minimo %d" % (tam, CABECERA))
    n = struct.unpack_from("<I", blob, 0)[0]
    if n == 0:
        if tam != CABECERA:
            raise TablaOffsetsError("n=0 con payload de %d B, se esperaban 4" % tam)
        return TablaOffsets(offsets=(), registros=())
    if n > MAX_COUNT:
        raise TablaOffsetsError("n=%d fuera del maximo %d" % (n, MAX_COUNT))
    if CABECERA + 4 * n > tam:
        raise TablaOffsetsError("n=%d con payload de %d B: cabecera fuera" % (n, tam))
    offsets = struct.unpack_from("<%dI" % n, blob, CABECERA)
    if offsets[0] != CABECERA + 4 * n:
        raise TablaOffsetsError("offsets[0]=%d, se esperaba %d" % (offsets[0], CABECERA + 4 * n))
    registros = []
    for k in range(n):
        ini = offsets[k]
        fin = offsets[k + 1] if k + 1 < n else tam
        if k and ini < offsets[k - 1]:
            raise TablaOffsetsError("offsets[%d]=%d decrece" % (k, ini))
        if fin > tam or fin <= ini:
            raise TablaOffsetsError("registro %d con tramo [%d, %d) fuera del payload" % (k, ini, fin))
        if (fin - ini) % 4:
            raise TablaOffsetsError("registro %d de %d B, no multiplo de 4" % (k, fin - ini))
        registros.append(bytes(blob[ini:fin]))
    return TablaOffsets(offsets=tuple(offsets), registros=tuple(registros))


def es_tabla_offsets(blob: bytes) -> TablaOffsets | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except TablaOffsetsError:
        return None


def reconstruir(registros: tuple[bytes, ...] | list) -> bytes:
    """Arma el payload: u32 n + offsets + registros contiguos de 4 B x k."""
    regs = [bytes(r) for r in registros]
    n = len(regs)
    if n == 0:
        return b"\x00\x00\x00\x00"
    if n > MAX_COUNT:
        raise TablaOffsetsError("n=%d fuera del maximo %d" % (n, MAX_COUNT))
    out = bytearray(struct.pack("<I", n))
    pos = CABECERA + 4 * n
    offsets = []
    for k, r in enumerate(regs):
        if not r or len(r) % 4:
            raise TablaOffsetsError("registro %d de %d B, debe ser positivo y multiplo de 4"
                                    % (k, len(r)))
        offsets.append(pos)
        pos += len(r)
    out += struct.pack("<%dI" % n, *offsets)
    for r in regs:
        out += r
    return bytes(out)
