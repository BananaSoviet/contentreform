"""Cabecera `u32 51` + 510 `u32` + pool de cadenas UTF-8 tras NUL.

Esquema medido en el contenedor 3.0.0 (build 655360): **437 entradas /
1.392.024 B** de la familia `hex:33000000` del bucket `otro`
(`docs/CENSO-3.0.0.md` §6.6); la 438.ª sin lector de la familia es `#11434`
(2.442 B, en realidad forma `indice6`: asi que la familia entera queda leida).

    +0      64 B:  u32 51 y 60 bytes a cero (fijo en las 437)
    +64     510 u32 (2.040 B): valores medidos entre 1.072 y 2.080; el primero
            es 2.040 = 4 * 510 en 437 de 437 y el ultimo coincide con el tamano
            del pool en 329 de 437 (en el resto difiere en <= 5). Su
            significado es [NP]: se guardan tal cual.
    +2104   cadenas UTF-8 terminadas en NUL, contiguas hasta el final exacto
            del payload (0 bytes de holgura en 437/437)
    n = 2104 + pool;  2104 = 64 + 4 * 510

Medido sobre las 437: 223.865 cadenas (38 distintas; 218.083 son el mismo
literal de 1 caracter, 4.370 no ASCII de 2 caracteres CJK, 995 vacias y el
resto nombres cortos), 510..517 cadenas por fichero. Los 510 u32 NO se
nombran; tampoco las cadenas se interpretan (no hay consumidor ni traza de
ejecucion).

Solo stdlib. Referencia: `informes/t_540631d4/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

CABECERA = 64
N_VALORES = 510
PRIMERO = 51                        # u32 en +0
POOL = CABECERA + 4 * N_VALORES     # 2.104
_VALORES = struct.Struct("<%dI" % N_VALORES)

__all__ = [
    "CABECERA", "N_VALORES", "PRIMERO", "POOL",
    "Tabla33Error", "Tabla33", "parse", "es_tabla33", "reconstruir",
]


class Tabla33Error(ValueError):
    """El payload no sigue la forma 64 B + 510 u32 + cadenas UTF-8 tras NUL."""


@dataclass(frozen=True)
class Tabla33:
    """Valores de la tabla y cadenas del pool, en orden de fichero."""

    valores: tuple[int, ...]
    cadenas: tuple[str, ...]

    @property
    def pool_bytes(self) -> int:
        return sum(len(s.encode("utf-8")) + 1 for s in self.cadenas)


def parse(blob: bytes) -> Tabla33:
    """Valida cabecera, cuenta y pool exacto (UTF-8 estricto) y trocea."""
    n = len(blob)
    if n < POOL + 1:
        raise Tabla33Error("payload de %d B, minimo %d" % (n, POOL + 1))
    if struct.unpack_from("<I", blob, 0)[0] != PRIMERO:
        raise Tabla33Error("u32 de cabecera %d, se esperaba %d"
                           % (struct.unpack_from("<I", blob, 0)[0], PRIMERO))
    if any(blob[4:CABECERA]):
        raise Tabla33Error("bytes 4..64 no nulos")
    valores = _VALORES.unpack_from(blob, CABECERA)
    cadenas = []
    o = POOL
    while o < n:
        fin = blob.find(b"\x00", o)
        if fin < 0:
            raise Tabla33Error("cadena sin NUL en +%d" % o)
        try:
            cadenas.append(blob[o:fin].decode("utf-8"))
        except UnicodeDecodeError as exc:
            raise Tabla33Error("cadena no UTF-8 en +%d: %s" % (o, exc)) from None
        o = fin + 1
    if not cadenas:
        raise Tabla33Error("pool vacio")
    return Tabla33(valores=valores, cadenas=tuple(cadenas))


def es_tabla33(blob: bytes) -> Tabla33 | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Tabla33Error:
        return None


def reconstruir(valores: tuple[int, ...] | list[int],
                cadenas: tuple[str, ...] | list[str]) -> bytes:
    """Arma el payload: cabecera fija + 510 u32 + cadenas con su NUL."""
    if len(valores) != N_VALORES:
        raise Tabla33Error("%d valores, se esperaban %d" % (len(valores), N_VALORES))
    if not cadenas:
        raise Tabla33Error("pool vacio")
    out = bytearray(struct.pack("<I", PRIMERO) + b"\x00" * (CABECERA - 4))
    for k, v in enumerate(valores):
        if not (0 <= v <= 0xFFFFFFFF):
            raise Tabla33Error("valor %d fuera de u32: %r" % (k, v))
        out += struct.pack("<I", v)
    for k, s in enumerate(cadenas):
        if not isinstance(s, str):
            raise Tabla33Error("cadena %d no es str: %r" % (k, s))
        b = s.encode("utf-8")
        if b"\x00" in b:
            raise Tabla33Error("cadena %d contiene NUL" % k)
        out += b + b"\x00"
    return bytes(out)
