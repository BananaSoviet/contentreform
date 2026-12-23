"""Tabla 1201 x 40 B: 9 punteros relativos y u32 por fila + pool UTF-8 NUL.

Esquema medido en el contenedor 3.0.0 (build 655360): **1 entrada / 144.240 B**
(#1622, familia `hex:b1040000`) del residuo sin lector. Es el mismo esquema de
`pokopia.tables.poolrel`, pero con **9 punteros por fila** (poolrel admite
como maximo 8) y **40 B de fila** (9 x u32 + 1 u32).

    +0      u32 count = 1201
    +4      u32 version = 0
    +8..64  ceros
    +64     count filas de 40 B:
              +0..+32  9 u32: offset relativo al propio campo (destino = pos + v)
              +36      u32 sin nombrar ({0: 174, 1: 1027} en lo medido)
    pool    desde 64 + 40*count: las count x 9 cadenas UTF-8 terminadas en NUL,
            contiguas y en orden de fila/ranura
    cola    4 B de ceros (medido)

Medido: 10.809 cadenas (1.566 vacias, 6.503 distintas, largura max 18 B; 4.312
con bytes multibyte), pool 96.132 B.

La semantica de las cadenas y del flag es **[NP]**: no hay consumidor en el
binario ni traza de ejecucion. Lo unico que afirma este modulo: forma, troceo
y recomposicion byte a byte. Solo stdlib. Referencia:
`informes/t_ae341b70/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

CABECERA = 64
STRIDE = 40
NPTRS = 9
FLAG_OFF = 36
VERSIONES = (0,)
MAX_COUNT = 100_000

__all__ = [
    "CABECERA", "STRIDE", "NPTRS", "FLAG_OFF", "VERSIONES", "MAX_COUNT",
    "Pool9PtrError", "Pool9Ptr", "parse", "es_pool9ptr", "reconstruir",
]


class Pool9PtrError(ValueError):
    """El payload no sigue la forma 64 B + count filas de 40 B (9 ptr + flag) + pool."""


@dataclass(frozen=True)
class Pool9Ptr:
    """Version, cadenas (bytes sin NUL) por fila y flags u32 por fila."""

    version: int
    filas: tuple[tuple[bytes, ...], ...]
    flags: tuple[int, ...]
    cola: int

    @property
    def count(self) -> int:
        return len(self.filas)

    def textos(self) -> tuple[str, ...]:
        """Las `count * 9` cadenas en orden de fila y ranura (UTF-8)."""
        return tuple(s.decode("utf-8") for fila in self.filas for s in fila)


def parse(blob: bytes) -> Pool9Ptr:
    """Valida cabecera, ceros, punteros en cadena y UTF-8, y trocea."""
    tam = len(blob)
    if tam < CABECERA + STRIDE:
        raise Pool9PtrError("payload de %d B, minimo %d" % (tam, CABECERA + STRIDE))
    count, version = struct.unpack_from("<II", blob, 0)
    if version not in VERSIONES:
        raise Pool9PtrError("version %d no admitida" % version)
    if any(blob[8:CABECERA]):
        raise Pool9PtrError("bytes +8..+64 no nulos")
    if not 1 <= count <= MAX_COUNT:
        raise Pool9PtrError("count=%d fuera de 1..%d" % (count, MAX_COUNT))
    pool = CABECERA + STRIDE * count
    if pool >= tam:
        raise Pool9PtrError("payload de %d B con count=%d: no cabe el pool" % (tam, count))
    pos = pool
    filas = []
    flags = []
    for r in range(count):
        base = CABECERA + STRIDE * r
        cadenas = []
        for j in range(NPTRS):
            fpos = base + 4 * j
            valor = struct.unpack_from("<I", blob, fpos)[0]
            if fpos + valor != pos:
                raise Pool9PtrError("fila %d ranura %d: puntero incoherente" % (r, j))
            fin = blob.find(b"\x00", pos)
            if fin < 0:
                raise Pool9PtrError("fila %d ranura %d: cadena sin NUL" % (r, j))
            try:
                blob[pos:fin].decode("utf-8")
            except UnicodeDecodeError:
                raise Pool9PtrError("fila %d ranura %d: UTF-8 invalido" % (r, j)) from None
            cadenas.append(bytes(blob[pos:fin]))
            pos = fin + 1
        filas.append(tuple(cadenas))
        flags.append(struct.unpack_from("<I", blob, base + FLAG_OFF)[0])
    if any(blob[pos:]):
        raise Pool9PtrError("cola de %d B no toda a cero" % (tam - pos))
    return Pool9Ptr(version=version, filas=tuple(filas), flags=tuple(flags), cola=tam - pos)


def es_pool9ptr(blob: bytes) -> Pool9Ptr | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Pool9PtrError:
        return None


def reconstruir(tabla: Pool9Ptr,
                filas: tuple[tuple[bytes, ...], ...] | None = None) -> bytes:
    """Rehace el payload; con `filas` nuevas reescribe pool y punteros."""
    if tabla.version not in VERSIONES:
        raise Pool9PtrError("version %d no admitida" % tabla.version)
    if filas is None:
        filas = tabla.filas
    count = len(filas)
    if count != len(tabla.flags) or not 1 <= count <= MAX_COUNT:
        raise Pool9PtrError("filas/flags no cuadran con la tabla")
    out = bytearray(struct.pack("<II", count, tabla.version) + bytes(CABECERA - 8))
    pool = bytearray()
    for r, fila in enumerate(filas):
        if len(fila) != NPTRS:
            raise Pool9PtrError("fila %d con %d cadenas, se esperaban %d" % (r, len(fila), NPTRS))
        base = CABECERA + STRIDE * r
        out += bytes(STRIDE)
        flag = tabla.flags[r]
        if not (0 <= flag <= 0xFFFFFFFF):
            raise Pool9PtrError("flag %d fuera de u32: %r" % (r, flag))
        for j, s in enumerate(fila):
            try:
                texto = bytes(s).decode("utf-8")
            except (UnicodeDecodeError, TypeError):
                raise Pool9PtrError("fila %d ranura %d no es texto UTF-8" % (r, j)) from None
            destino = CABECERA + STRIDE * count + len(pool)
            struct.pack_into("<I", out, base + 4 * j, (destino - (base + 4 * j)) & 0xFFFFFFFF)
            pool += texto.encode("utf-8") + b"\x00"
        struct.pack_into("<I", out, base + FLAG_OFF, flag)
    out += pool + bytes(tabla.cola)
    return bytes(out)
