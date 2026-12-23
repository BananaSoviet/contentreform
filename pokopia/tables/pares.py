"""Tablas de pares `(u32 a, u32 b)` del contenedor (esquema `pares_01000000`).

Geometria medida sobre el dump 3.0.0 (`docs/CENSO-3.0.0.md` §6.5) y 2.0.1a:

    +0    u32   cabecera = 1            (17/17 en 3.0.0; 13/13 en 2.0.1a)
    +4    u32   N                       numero de pares
    +8    N x (u32 a, u32 b)            `a` estrictamente creciente

    tamano = 8 + 8 * N                  exacto en 17/17 y 13/13

Entradas medidas (3.0.0): `#12878`–`#12894` — 17 tablas, 161.186.392 B raw.
En 2.0.1a son 13, `#12283`–`#12295`, y las trece coinciden en N, tamano y
rango de `a` con las trece primeras de 3.0.0 (las nuevas son `#12891`–`#12894`).
La huella de cabecera `1` NO es un magic de formato: es el campo que el censo
midio primero y sirve para localizar la familia.

Semantica de `a` y `b`: **no demostrada** ([NP]). Medido y descartado:
`b` no es `name_hash` de `.fdata`, ni `type_ktid`, ni `kt_hash` de los nombres
del catalogo, ni `kt_hash`/crc32/fnv1a/djb2/sdbm de las cadenas de textpool o
de los `exefs`, ni `type_hash`/hash de par/`id`/valores de `kidsobjdb`.
`a` no es un offset de fichero conocido: sus deltas son 1 o 2 en su mayoria
y hay islas periodicas exactas, pero la distribucion de `b` por `a` no cuadra
con ninguna tabla del kit. Este modulo es SOLO LECTOR de geometria: no adivina
semantica ni escribe en el dump.

Segunda pasada de descartes (23-dic-2026, `informes/t_c2b8865b/`): `b` no es
constante en el binario nativo (los aciertos en `pkp.exe`/`exefs` caen en
bytes de instrucciones x86-64, p. ej. `41 c1 ef 1f` = `shr r15d, 31`), no es la
columna de flags de las textpool (87 valores en 0..2964, interseccion 0), no es
`crc32`/`fnv1a`/`fmix32` de `a` ni `K*a + C`, y `kt_hash` se verifico contra los
8.308 pares nombre->hash de `kidstypeinfodb.yml` (LocalName 1.758/2.000,
FullName 241/242). El conjunto de `a` es periodico a escala 8/52/160 y en
bloques de 160 posiciones hay 8.222 con 80 ocupadas y 7.455 con 100; encaja
con un indice de celdas en rejilla fija, sin demostrar. Sigue [NP].

Solo stdlib. Nada de lo que hay aqui escribe en disco.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Iterator

HEADER = 8
PAIR_SIZE = 8
VERSION = 1
MAX_COUNT = 5_000_000

#: Ids medidos en cada base (solo informativo; no se valida contra ellos).
IDS_2_0_1A = tuple(range(12283, 12296))
IDS_3_0_0 = tuple(range(12878, 12895))

__all__ = [
    "HEADER", "PAIR_SIZE", "VERSION", "MAX_COUNT", "IDS_2_0_1A", "IDS_3_0_0",
    "ParesError", "ParesTable", "parse", "es_tabla", "validar", "build",
    "rebuild", "buscar_tablas",
]


class ParesError(ValueError):
    """El payload no sigue el esquema de tabla de pares."""


@dataclass(frozen=True)
class ParesTable:
    """Geometria de una tabla de pares: cabecera y recuento."""

    index: int
    count: int
    version: int = VERSION
    header: int = HEADER
    stride: int = PAIR_SIZE

    @property
    def payload_size(self) -> int:
        """Tamano exacto que exige el esquema: 8 + 8 * N."""
        return self.header + self.count * self.stride

    def iter_pares(self, blob: bytes) -> Iterator[tuple[int, int]]:
        """Pares `(a, b)` en orden de fichero."""
        if len(blob) < self.payload_size:
            raise ParesError(
                "#%d: payload de %d B y la tabla exige %d (8 + 8*%d)"
                % (self.index, len(blob), self.payload_size, self.count))
        for a, b in struct.iter_unpack("<II", blob[self.header:self.payload_size]):
            yield a, b

    def columna_a(self, blob: bytes) -> list[int]:
        """Los `a` en orden (estrictamente creciente si la tabla es valida)."""
        return [a for a, _ in self.iter_pares(blob)]

    def columna_b(self, blob: bytes) -> list[int]:
        """Los `b` en orden."""
        return [b for _, b in self.iter_pares(blob)]

    def como_dict(self, blob: bytes) -> dict[int, int]:
        """Mapa `a -> b` (solo util mientras el significado sea [NP])."""
        return dict(self.iter_pares(blob))


def validar(tabla: ParesTable, blob: bytes) -> list[str]:
    """Problemas estructurales del payload; lista vacia = geometria valida."""
    problemas: list[str] = []
    if len(blob) < HEADER:
        return ["payload de %d B, no llega a la cabecera de %d B"
                % (len(blob), HEADER)]
    cabecera, n = struct.unpack_from("<II", blob, 0)
    if cabecera != tabla.version:
        problemas.append("cabecera %d != %d" % (cabecera, tabla.version))
    if n != tabla.count:
        problemas.append("count del header %d != %d" % (n, tabla.count))
    esperado = HEADER + PAIR_SIZE * n
    if len(blob) != esperado:
        problemas.append("tamano %d != 8 + 8*%d = %d"
                         % (len(blob), n, esperado))
        return problemas
    anterior = -1
    malos = 0
    for k, (a, _b) in enumerate(struct.iter_unpack("<II", blob[HEADER:esperado])):
        if a <= anterior:
            malos += 1
            if len(problemas) < 40:
                problemas.append("par %d: a=%d no es > %d" % (k, a, anterior))
        anterior = a
    if malos > 40:
        problemas.append("... y %d pares mas con a no creciente" % (malos - 40))
    return problemas


def parse(blob: bytes, index: int = -1) -> ParesTable:
    """Lee la cabecera y valida el payload entero; lanza `ParesError` si no cuadra."""
    if len(blob) < HEADER:
        raise ParesError("#%d: payload de %d B, no llega a la cabecera"
                         % (index, len(blob)))
    cabecera, n = struct.unpack_from("<II", blob, 0)
    if cabecera != VERSION:
        raise ParesError("#%d: cabecera %d, esperada %d" % (index, cabecera, VERSION))
    if not 1 <= n <= MAX_COUNT:
        raise ParesError("#%d: count %d fuera de rango" % (index, n))
    esperado = HEADER + PAIR_SIZE * n
    if len(blob) != esperado:
        raise ParesError("#%d: tamano %d != 8 + 8*%d = %d"
                         % (index, len(blob), n, esperado))
    tabla = ParesTable(index=index, count=n, version=cabecera)
    problemas = validar(tabla, blob)
    if problemas:
        raise ParesError("#%d: %s" % (index, "; ".join(problemas[:4])))
    return tabla


def es_tabla(blob: bytes, index: int = -1) -> ParesTable | None:
    """Devuelve la geometria solo si el payload cuadra **entero** con el esquema.

    Criterio todo-o-nada: cabecera == 1, N >= 1, tamano exacto 8 + 8*N y `a`
    estrictamente creciente en los N pares. Como en `textpool.es_tabla`, un
    payload que no cae en el esquema devuelve `None` en vez de una tabla a medias.
    """
    if len(blob) < HEADER + PAIR_SIZE:
        return None
    cabecera, n = struct.unpack_from("<II", blob, 0)
    if cabecera != VERSION or not 1 <= n <= MAX_COUNT:
        return None
    if len(blob) != HEADER + PAIR_SIZE * n:
        return None
    anterior = -1
    for a, _b in struct.iter_unpack("<II", blob[HEADER:]):
        if a <= anterior:
            return None
        anterior = a
    return ParesTable(index=index, count=n, version=cabecera)


def build(pares: list[tuple[int, int]] | Iterator[tuple[int, int]],
          version: int = VERSION) -> bytes:
    """Serializa una lista de pares al esquema (para `rebuild()` y pruebas)."""
    if not isinstance(pares, (list, tuple)):
        pares = list(pares)
    buf = bytearray(struct.pack("<II", version, len(pares)))
    for a, b in pares:
        buf += struct.pack("<II", a, b)
    return bytes(buf)


def rebuild(tabla: ParesTable, blob: bytes) -> bytes:
    """Reconstruye el payload desde los campos; identico byte a byte si es valida."""
    problemas = validar(tabla, blob)
    if problemas:
        raise ParesError("#%d: no se puede reconstruir un payload con %d problemas"
                         % (tabla.index, len(problemas)))
    cabecera = struct.unpack_from("<I", blob, 0)[0]
    buf = bytearray(struct.pack("<II", cabecera, tabla.count))
    for a, b in tabla.iter_pares(blob):
        buf += struct.pack("<II", a, b)
    return bytes(buf)


def buscar_tablas(idx_path: str, bin_path: str) -> list[tuple[int, ParesTable]]:
    """Barre TODO el contenedor y devuelve `(id, tabla)` de cada payload que cae en el esquema.

    Es la misma condicion todo-o-nada de `es_tabla`: solo lee `IDX` + `BIN`
    (solo lectura) y no asume la lista de ids medidas.
    """
    from ..container import ktgl

    indices = ktgl.read_index(idx_path)
    datos = ktgl.read_file(bin_path)
    hallazgos: list[tuple[int, ParesTable]] = []
    for i, entrada in enumerate(indices):
        if entrada.raw_size < HEADER + PAIR_SIZE:
            continue
        try:
            blob = ktgl.unpack_entry(datos, entrada, i)
        except Exception:
            continue
        tabla = es_tabla(blob, i)
        if tabla is not None:
            hallazgos.append((i, tabla))
    return hallazgos
