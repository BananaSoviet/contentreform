"""Tablas de texto con *pool* y punteros relativos al propio campo.

Esquema medido en el contenedor 3.0.0 (build 655360) sobre el bucket del censo
`docs/CENSO-3.0.0.md` §6.6: **293 entradas / 1.193.048 B en 36 familias** que
`pokopia/tables/textpool.py::es_tabla` no reconoce (version 0/3, otra `stride`,
varios punteros por fila, o pool vacio) y que comparten una misma regla:

    +0    u32  count        filas (1 .. 4.000.000)
    +0    u32  version      0, 1, 2 o 3
    +8         ceros hasta +64
    +64        count filas de `stride` B (stride 4..64, multiplo de 4)
               nptrs punteros u32 al principio de la fila (nptrs <= min(stride/4, 8))
    pool       desde 64 + count*stride: las cadenas de las count*nptrs ranuras,
               UTF-8 terminadas en NUL, contiguas y en orden de fila/ranura
    cola       bytes al final no explicados por las cadenas (0..7 B en las 293)

Regla de puntero (la misma de `textpool.py` y de los nombres de 32 B):

    destino(ranura j de la fila r) = (64 + stride*r + 4*j) + valor_u32

i.e. el u32 guarda el offset **relativo a su propio campo**, no al pool. La
variante `stride=8, nptrs=1, version=2` es el esquema de `textpool.py`; aqui
se admite ademas la version 0/1/3, pools vacios y filas de varios punteros.
Funciona sobre TODAS las filas de TODAS las ranuras: cualquier byte que no
cuadre (NUL a mitad, salto en el pool, UTF-8 invalido) rechaza la variante.

Lo que este modulo NO afirma: la semantica de los campos que siguen a los
punteros en la fila (en `stride=8` es el `b` de `textpool.py`) ni el uso en
juego de cada tabla. Solo lee, valida y reconstruye byte a byte.

Referencia cruzada: `docs/CENSO-3.0.0.md` §6.6 y `informes/t_f243f319/`
(probe_texto.py). Sin codigo de terceros copiado; solo stdlib.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

HEADER = 64
VERSIONES = (0, 1, 2, 3)
STRIDES = tuple(range(4, 65, 4))
MAX_PTRS = 8
MAX_COUNT = 4_000_000
MAX_COLA = 16

__all__ = [
    "HEADER", "VERSIONES", "STRIDES", "MAX_PTRS", "MAX_COUNT", "MAX_COLA",
    "PoolRelError", "Forma", "Tabla", "formas_validas", "detectar", "leer",
    "validar", "reconstruir",
]


class PoolRelError(ValueError):
    """El payload no sigue el esquema de tabla de texto con punteros relativos."""


@dataclass(frozen=True)
class Forma:
    """Geometria que cuadra con el payload: filas, punteros y pool."""

    count: int
    version: int
    stride: int
    nptrs: int
    pool_start: int
    cola: int


@dataclass(frozen=True)
class Tabla:
    """Lectura de una tabla: forma, cadenas por fila (bytes sin NUL) y crudo."""

    forma: Forma
    filas: tuple[tuple[bytes, ...], ...]
    crudo: bytes

    def textos(self) -> tuple[str, ...]:
        """Las `count * nptrs` cadenas en orden de fila y ranura (UTF-8)."""
        return tuple(s.decode("utf-8") for fila in self.filas for s in fila)


def _valida_forma(blob: bytes, count: int, version: int, stride: int,
                  nptrs: int) -> Forma | None:
    n = len(blob)
    pool_start = HEADER + count * stride
    if pool_start > n:
        return None
    pool = blob[pool_start:]
    try:
        pos = 0
        for r in range(count):
            base = HEADER + r * stride
            for j in range(nptrs):
                valor = struct.unpack_from("<I", blob, base + 4 * j)[0]
                if base + 4 * j + valor != pool_start + pos:
                    return None
                fin = pool.find(b"\x00", pos)
                if fin < 0:
                    return None
                pool[pos:fin].decode("utf-8")
                pos = fin + 1
    except UnicodeDecodeError:
        return None
    cola = len(pool) - pos
    if cola > MAX_COLA:
        return None
    return Forma(count=count, version=version, stride=stride, nptrs=nptrs,
                 pool_start=pool_start, cola=cola)


def formas_validas(blob: bytes) -> list[Forma]:
    """Todas las geometrias que cuadran con el payload, de menor a mayor stride."""
    n = len(blob)
    if n < HEADER + 4 or any(blob[8:HEADER]):
        return []
    count, version = struct.unpack_from("<II", blob, 0)
    if not 1 <= count <= MAX_COUNT or version not in VERSIONES:
        return []
    res: list[Forma] = []
    for stride in STRIDES:
        if HEADER + count * stride > n:
            break
        for nptrs in range(1, min(stride // 4, MAX_PTRS) + 1):
            forma = _valida_forma(blob, count, version, stride, nptrs)
            if forma is not None:
                res.append(forma)
    return res


def detectar(blob: bytes) -> Forma | None:
    """La geometria de `formas_validas` con menor stride (None si ninguna)."""
    formas = formas_validas(blob)
    return formas[0] if formas else None


def leer(blob: bytes, forma: Forma | None = None) -> Tabla:
    """Lee las cadenas de la tabla; sin `forma`, la deduce del payload."""
    if forma is None:
        forma = detectar(blob)
        if forma is None:
            raise PoolRelError("el payload de %d B no sigue el esquema de pool relativo"
                               % len(blob))
    if _valida_forma(blob, forma.count, forma.version, forma.stride, forma.nptrs) is None:
        raise PoolRelError("la forma declarada no cuadra con el payload")
    pool = blob[forma.pool_start:]
    pos = 0
    filas: list[tuple[bytes, ...]] = []
    for r in range(forma.count):
        base = HEADER + r * forma.stride
        cadenas = []
        for j in range(forma.nptrs):
            valor = struct.unpack_from("<I", blob, base + 4 * j)[0]
            if base + 4 * j + valor != forma.pool_start + pos:
                raise PoolRelError("fila %d ranura %d: puntero incoherente" % (r, j))
            fin = pool.find(b"\x00", pos)
            if fin < 0:
                raise PoolRelError("fila %d ranura %d: cadena sin NUL" % (r, j))
            cadenas.append(bytes(pool[pos:fin]))
            pos = fin + 1
        filas.append(tuple(cadenas))
    return Tabla(forma=forma, filas=tuple(filas), crudo=bytes(blob))


def validar(tabla: Tabla) -> list[str]:
    """Problemas de la lectura; lista vacia = la tabla cierra (ya validada al leer)."""
    problemas: list[str] = []
    forma = tabla.forma
    if len(tabla.filas) != forma.count:
        problemas.append("filas %d != count %d" % (len(tabla.filas), forma.count))
    total = sum(len(s) + 1 for fila in tabla.filas for s in fila)
    if total + forma.cola != len(tabla.crudo) - forma.pool_start:
        problemas.append("pool %d B + cola %d != %d"
                         % (total, forma.cola, len(tabla.crudo) - forma.pool_start))
    return problemas


def reconstruir(tabla: Tabla, filas: tuple[tuple[bytes, ...], ...] | None = None) -> bytes:
    """Rehace el payload desde las cadenas; sin cambios devuelve los bytes originales.

    Mantiene la cabecera de 64 B y, de cada fila, los bytes que no son puntero.
    Con `filas` nuevas reescribe el pool y los punteros; el tamano cambia con el
    pool. Lanza `PoolRelError` si el numero de filas/ranuras no coincide.
    """
    forma = tabla.forma
    if filas is None:
        filas = tabla.filas
    if len(filas) != forma.count or any(len(f) != forma.nptrs for f in filas):
        raise PoolRelError("filas/ranuras no coinciden con la forma")
    out = bytearray(tabla.crudo[:HEADER])
    pool = bytearray()
    destinos: list[list[int]] = []
    for fila in filas:
        fila_dest = []
        for s in fila:
            fila_dest.append(forma.pool_start + len(pool))
            pool += s + b"\x00"
        destinos.append(fila_dest)
    for r in range(forma.count):
        base = HEADER + r * forma.stride
        out += tabla.crudo[base:base + forma.stride]
        for j in range(forma.nptrs):
            valor = (destinos[r][j] - (base + 4 * j)) & 0xFFFFFFFF
            struct.pack_into("<I", out, base + 4 * j, valor)
    out += pool
    if forma.cola:
        out += tabla.crudo[-forma.cola:]
    return bytes(out)
