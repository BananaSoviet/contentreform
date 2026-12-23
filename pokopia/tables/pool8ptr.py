"""Tabla 1001 x 44 B: 8 punteros relativos desde +4 y pool UTF-8 NUL.

Esquema medido en el contenedor 3.0.0 (build 655360): **1 entrada / 65.728 B**
(#1323, familia `hex:e9030000`) del residuo sin lector.

    +0      u32 count = 1001
    +4      u32 version = 0
    +8..64  ceros
    +64     count filas de 44 B = 11 u32:
              +0      u32 sin nombrar (0 en 951 filas; 50 valores distintos)
              +4..+32 8 u32: offset relativo al propio campo (destino = pos + v)
              +36     u32 sin nombrar (0 en 951 filas)
              +40     u32 sin nombrar (0 en 969 filas; potencias de 2)
    pool    desde 64 + 44*count: las count x 8 cadenas UTF-8 terminadas en NUL,
            contiguas y en orden de fila/ranura (una ranura vacia = un NUL)
    cola    6 B de ceros (medido)

Medido: 8.008 cadenas (7.288 vacias, 650 distintas, largura max 57 B), pool
21.614 B. Las cadenas no se copian al repo.

La semantica de las cadenas y de los tres u32 sin nombrar es **[NP]**: no hay
consumidor en el binario ni traza de ejecucion. Lo unico que afirma este
modulo: forma, troceo y recomposicion byte a byte. Solo stdlib. Referencia:
`informes/t_ae341b70/probe_final.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

CABECERA = 64
STRIDE = 44
NPTRS = 8
PTR0_OFF = 4
POST0_OFF = 36
POST1_OFF = 40
VERSIONES = (0,)
MAX_COUNT = 100_000

__all__ = [
    "CABECERA", "STRIDE", "NPTRS", "PTR0_OFF", "POST0_OFF", "POST1_OFF",
    "VERSIONES", "MAX_COUNT",
    "Pool8PtrError", "Pool8Ptr", "parse", "es_pool8ptr", "reconstruir",
]


class Pool8PtrError(ValueError):
    """El payload no sigue la forma 64 B + count filas de 44 B (8 ptr) + pool."""


@dataclass(frozen=True)
class Pool8Ptr:
    """Version, campos u32 por fila y cadenas (bytes sin NUL) por fila."""

    version: int
    pre: tuple[int, ...]
    filas: tuple[tuple[bytes, ...], ...]
    post0: tuple[int, ...]
    post1: tuple[int, ...]
    cola: int

    @property
    def count(self) -> int:
        return len(self.filas)

    def textos(self) -> tuple[str, ...]:
        """Las `count * 8` cadenas en orden de fila y ranura (UTF-8)."""
        return tuple(s.decode("utf-8") for fila in self.filas for s in fila)


def parse(blob: bytes) -> Pool8Ptr:
    """Valida cabecera, ceros, punteros en cadena y UTF-8, y trocea."""
    tam = len(blob)
    if tam < CABECERA + STRIDE:
        raise Pool8PtrError("payload de %d B, minimo %d" % (tam, CABECERA + STRIDE))
    count, version = struct.unpack_from("<II", blob, 0)
    if version not in VERSIONES:
        raise Pool8PtrError("version %d no admitida" % version)
    if any(blob[8:CABECERA]):
        raise Pool8PtrError("bytes +8..+64 no nulos")
    if not 1 <= count <= MAX_COUNT:
        raise Pool8PtrError("count=%d fuera de 1..%d" % (count, MAX_COUNT))
    pool = CABECERA + STRIDE * count
    if pool >= tam:
        raise Pool8PtrError("payload de %d B con count=%d: no cabe el pool" % (tam, count))
    pos = pool
    filas = []
    pre = []
    post0 = []
    post1 = []
    for r in range(count):
        base = CABECERA + STRIDE * r
        pre.append(struct.unpack_from("<I", blob, base)[0])
        cadenas = []
        for j in range(NPTRS):
            fpos = base + PTR0_OFF + 4 * j
            valor = struct.unpack_from("<I", blob, fpos)[0]
            if fpos + valor != pos:
                raise Pool8PtrError("fila %d ranura %d: puntero incoherente" % (r, j))
            fin = blob.find(b"\x00", pos)
            if fin < 0:
                raise Pool8PtrError("fila %d ranura %d: cadena sin NUL" % (r, j))
            try:
                blob[pos:fin].decode("utf-8")
            except UnicodeDecodeError:
                raise Pool8PtrError("fila %d ranura %d: UTF-8 invalido" % (r, j)) from None
            cadenas.append(bytes(blob[pos:fin]))
            pos = fin + 1
        filas.append(tuple(cadenas))
        post0.append(struct.unpack_from("<I", blob, base + POST0_OFF)[0])
        post1.append(struct.unpack_from("<I", blob, base + POST1_OFF)[0])
    if any(blob[pos:]):
        raise Pool8PtrError("cola de %d B no toda a cero" % (tam - pos))
    return Pool8Ptr(version=version, pre=tuple(pre), filas=tuple(filas),
                    post0=tuple(post0), post1=tuple(post1), cola=tam - pos)


def es_pool8ptr(blob: bytes) -> Pool8Ptr | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except Pool8PtrError:
        return None


def reconstruir(tabla: Pool8Ptr,
                filas: tuple[tuple[bytes, ...], ...] | None = None) -> bytes:
    """Rehace el payload; con `filas` nuevas reescribe pool y punteros."""
    if tabla.version not in VERSIONES:
        raise Pool8PtrError("version %d no admitida" % tabla.version)
    if filas is None:
        filas = tabla.filas
    count = len(filas)
    if not (count == len(tabla.pre) == len(tabla.post0) == len(tabla.post1)):
        raise Pool8PtrError("filas y campos por fila no cuadran")
    if not 1 <= count <= MAX_COUNT:
        raise Pool8PtrError("count=%d fuera de 1..%d" % (count, MAX_COUNT))
    out = bytearray(struct.pack("<II", count, tabla.version) + bytes(CABECERA - 8))
    pool = bytearray()
    for r, fila in enumerate(filas):
        if len(fila) != NPTRS:
            raise Pool8PtrError("fila %d con %d cadenas, se esperaban %d" % (r, len(fila), NPTRS))
        base = CABECERA + STRIDE * r
        out += bytes(STRIDE)
        for campo, off in ((tabla.pre[r], 0), (tabla.post0[r], POST0_OFF),
                           (tabla.post1[r], POST1_OFF)):
            if not (0 <= campo <= 0xFFFFFFFF):
                raise Pool8PtrError("campo de fila %d fuera de u32: %r" % (r, campo))
            struct.pack_into("<I", out, base + off, campo)
        for j, s in enumerate(fila):
            try:
                texto = bytes(s).decode("utf-8")
            except (UnicodeDecodeError, TypeError):
                raise Pool8PtrError("fila %d ranura %d no es texto UTF-8" % (r, j)) from None
            fpos = base + PTR0_OFF + 4 * j
            destino = CABECERA + STRIDE * count + len(pool)
            struct.pack_into("<I", out, fpos, (destino - fpos) & 0xFFFFFFFF)
            pool += texto.encode("utf-8") + b"\x00"
    out += pool + bytes(tabla.cola)
    return bytes(out)
