"""Rejilla de 16.384 celdas de 25 B tras una cabecera de 2 B (`80 80`).

Esquema medido en el contenedor 3.0.0 (build 655360), familia `hex:80800100`
del bucket `otro` (`docs/CENSO-3.0.0.md` §6.6): **12 entradas / 4.915.224 B**,
ids `#12603`-`#12607`, `#12614`, `#12619`, `#12637`-`#12641`, las 12 de
exactamente 409.602 B y 12 md5 distintos.

    +0    2 B   cabecera `80 80` en las 12 (medido)
    +2    16.384 celdas de 25 B en fila (16.384 = 128 x 128; el contenido no
          se interpreta)
    total 2 + 16.384 * 25 = 409.602 B

Medido sobre las 12 x 16.384 = 196.608 celdas: 1.020 celdas distintas, entre 8
y 174 por fichero, 12,8 % de bytes no nulos en conjunto; los 14 ultimos bytes
de cada celda (posiciones 11..24) son 0 en las 196.608 celdas, y las
posiciones 0..10 varian de fichero a fichero (`01 00 00 04 04` + 20 ceros es la
celda mas frecuente, 173.229 de las 196.608). Los campos de la celda NO se nombran: no hay
consumidor en el binario ni traza de ejecucion.

Lo que este modulo NO afirma: que son la cabecera ni las celdas. Solo valida la
forma (cabecera y tamano exactos), trocea y recompone byte a byte. Solo stdlib.
Referencia: `informes/t_f243f319/probe_lectores.py`.
"""

from __future__ import annotations

from dataclasses import dataclass

CABECERA = b"\x80\x80"
CELDA = 25
CELDAS = 16_384
TAMANO = len(CABECERA) + CELDAS * CELDA

__all__ = [
    "CABECERA", "CELDA", "CELDAS", "TAMANO",
    "RejillaError", "Rejilla", "parse", "es_rejilla", "reconstruir",
]


class RejillaError(ValueError):
    """El payload no sigue la forma de rejilla `80 80` + 16.384 x 25 B."""


@dataclass(frozen=True)
class Rejilla:
    """Cabecera y celdas de la rejilla, en orden de fichero."""

    cabecera: bytes
    celdas: tuple[bytes, ...]

    @property
    def celdas_distintas(self) -> int:
        return len(set(self.celdas))


def parse(blob: bytes) -> Rejilla:
    """Valida forma exacta (2 B `80 80` + 16.384 celdas de 25 B) y trocea."""
    n = len(blob)
    if n != TAMANO:
        raise RejillaError("payload de %d B, la rejilla mide %d B" % (n, TAMANO))
    if blob[:len(CABECERA)] != CABECERA:
        raise RejillaError("cabecera %s, se esperaba %s"
                           % (blob[:len(CABECERA)].hex(), CABECERA.hex()))
    base = len(CABECERA)
    celdas = tuple(bytes(blob[base + CELDA * k:base + CELDA * (k + 1)])
                   for k in range(CELDAS))
    return Rejilla(cabecera=bytes(CABECERA), celdas=celdas)


def es_rejilla(blob: bytes) -> Rejilla | None:
    """La rejilla si el payload cuadra entera; None si no."""
    try:
        return parse(blob)
    except RejillaError:
        return None


def reconstruir(cabecera: bytes, celdas: tuple[bytes, ...] | list[bytes]) -> bytes:
    """Arma el payload: cabecera + celdas concatenadas; exige la forma exacta."""
    if len(cabecera) != len(CABECERA):
        raise RejillaError("cabecera de %d B, se esperaban %d"
                           % (len(cabecera), len(CABECERA)))
    if len(celdas) != CELDAS:
        raise RejillaError("%d celdas, se esperaban %d" % (len(celdas), CELDAS))
    for k, celda in enumerate(celdas):
        if len(celda) != CELDA:
            raise RejillaError("celda %d de %d B, se esperaban %d"
                               % (k, len(celda), CELDA))
    return bytes(cabecera) + b"".join(bytes(c) for c in celdas)
