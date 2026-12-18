"""Localización y lectura de las tablas de texto con *pool* del contenedor.

Esquema medido en el build 655360 (2.0.1a), del vault `wiki/pokopia/TEXTO-LARGO.md`:

    +0    u32  count
    +4    u32  version = 2
    +8         ceros hasta +64
    +64        count registros de 8 B  (u32 a, u32 b ; b sin semántica)
    pool       desde 64 + 8*count: count cadenas UTF-8 terminadas en NUL, contiguas

    inicio(fila) = a - 8 * (count - fila)     <- `a` NO es un offset directo

Familias medidas aquí: diálogo `#3250`–`#3258` (es = `#3255`), diálogo citado
en el vault (`#2238`, `#2400`, `#4533`, `#5154`, `#5172`, `#5181`, `#5190`,
`#1910`/`#1913`) y nombres de especialidad `#5077`–`#5085` (es = `#5082`).
El criterio estricto es el de `informes/censo-enchufes/probes/t_2097af8d/medir_capas.py`
y el decodificador de referencia es `informes/t_f7dac146/extraer_texto.py`.
Este módulo es la capa de esquema reutilizable (sin CLI, sin textos del juego):
los dos ficheros anteriores son sondas con salida, no librería importable
desde el artefacto publicado.

El heredero de este formato en el repo es `build/release/0.3.0/pokopia/tables/textpool.py`
(MIT, mismo proyecto); se leyó como referencia y se reescribe aquí en modo
**solo lectura**. Ningún código de `berichan/PokoHex` (GPL) se ha copiado.

Solo stdlib. Nada de lo que hay aquí escribe en el dump ni en el save.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass

HEADER = 64
STRIDE = 8
VERSION = 2
MAX_COUNT = 20_000
MAX_COLA = 16

__all__ = [
    "HEADER", "STRIDE", "VERSION", "MAX_COUNT", "MAX_COLA",
    "PoolError", "PoolTable", "parse", "es_tabla", "validar", "contar_macros",
]


class PoolError(ValueError):
    """El payload no sigue el esquema de tabla con pool."""


@dataclass(frozen=True)
class PoolTable:
    """Geometría de una tabla con pool: cabecera, registros y zona de texto."""

    index: int
    count: int
    version: int = VERSION
    header: int = HEADER
    stride: int = STRIDE

    @property
    def pool_start(self) -> int:
        return self.header + self.count * self.stride

    def raw_offsets(self, blob: bytes) -> list[int]:
        """Los `a` tal como están guardados, fila a fila."""
        if len(blob) < self.pool_start:
            raise PoolError("#%d: payload de %d B y el pool empieza en %d"
                            % (self.index, len(blob), self.pool_start))
        return [struct.unpack_from("<I", blob, self.header + r * self.stride)[0]
                for r in range(self.count)]

    def flags(self, blob: bytes) -> list[int]:
        """Los `b` de cada registro (sin semántica demostrada)."""
        if len(blob) < self.pool_start:
            raise PoolError("#%d: payload más corto que los registros" % self.index)
        return [struct.unpack_from("<I", blob, self.header + r * self.stride + 4)[0]
                for r in range(self.count)]

    def starts(self, blob: bytes) -> list[int]:
        """Inicio real de la cadena de cada fila dentro del pool."""
        return [a - self.stride * (self.count - r)
                for r, a in enumerate(self.raw_offsets(blob))]

    def ends(self, blob: bytes) -> list[int]:
        """Offset del NUL que cierra cada cadena dentro del pool."""
        pool = blob[self.pool_start:]
        fines = []
        for ini in self.starts(blob):
            if not 0 <= ini < len(pool):
                fines.append(-1)
                continue
            fin = pool.find(b"\x00", ini)
            fines.append(fin)
        return fines

    def slots(self, blob: bytes) -> list[bytes]:
        """Texto crudo (bytes UTF-8) de cada fila, en orden de fila."""
        pool = blob[self.pool_start:]
        return [pool[i:f] for i, f in zip(self.starts(blob), self.ends(blob))
                if i >= 0 and f >= 0]

    def textos(self, blob: bytes) -> list[str]:
        """Texto decodificado; ValueError si alguna fila no es UTF-8."""
        return [slot.decode("utf-8") for slot in self.slots(blob)]


def parse(index: int, blob: bytes) -> PoolTable:
    """Lee la cabecera y comprueba la geometría básica."""
    if len(blob) < HEADER:
        raise PoolError("#%d: payload de %d B, no llega al header de %d B"
                        % (index, len(blob), HEADER))
    count, version = struct.unpack_from("<II", blob, 0)
    if not 1 <= count <= MAX_COUNT:
        raise PoolError("#%d: count %d fuera de rango" % (index, count))
    if version != VERSION:
        raise PoolError("#%d: versión %d, esperada %d" % (index, version, VERSION))
    tabla = PoolTable(index=index, count=count, version=version)
    if len(blob) < tabla.pool_start:
        raise PoolError("#%d: payload de %d B y los registros terminan en %d"
                        % (index, len(blob), tabla.pool_start))
    return tabla


def es_tabla(blob: bytes, index: int = -1) -> PoolTable | None:
    """Devuelve la geometría solo si el payload cuadra **entero** con el esquema.

    Criterio todo-o-nada: cabecera de ceros, versión 2, pool que empieza
    exactamente en `64 + 8*count`, cada `inicio` detrás de un NUL, contigüidad
    total de las cadenas, UTF-8 estricto, cola ≤ 16 B y al menos una fila no
    vacía. Es el mismo criterio que el censo (`medir_capas.py::mide_texto`), que
    en el dump acepta 2.409 entradas; las tablas de registros de 32 B no lo
    pasan.
    """
    if len(blob) < HEADER + STRIDE:
        return None
    count, version = struct.unpack_from("<II", blob, 0)
    if not 1 <= count <= MAX_COUNT or version != VERSION:
        return None
    if any(blob[8:HEADER]):
        return None
    tabla = PoolTable(index=index, count=count, version=version)
    if tabla.pool_start >= len(blob):
        return None
    pool = blob[tabla.pool_start:]
    anterior_fin = -1
    no_vacias = 0
    for r in range(count):
        a = struct.unpack_from("<I", blob, HEADER + r * STRIDE)[0]
        ini = a - STRIDE * (count - r)
        if not 0 <= ini < len(pool):
            return None
        if ini and pool[ini - 1] != 0:
            return None
        if ini != anterior_fin + 1:
            return None
        fin = pool.find(b"\x00", ini)
        if fin < 0:
            return None
        try:
            pool[ini:fin].decode("utf-8")
        except UnicodeDecodeError:
            return None
        no_vacias += int(fin > ini)
        anterior_fin = fin
    if not no_vacias or len(pool) - (anterior_fin + 1) > MAX_COLA:
        return None
    return tabla


def validar(tabla: PoolTable, blob: bytes) -> list[str]:
    """Problemas estructurales del payload; lista vacía = estructura válida."""
    problemas: list[str] = []
    if len(blob) < HEADER:
        return ["payload de %d B, no llega al header" % len(blob)]
    count, version = struct.unpack_from("<II", blob, 0)
    if count != tabla.count:
        problemas.append("count del header %d != %d" % (count, tabla.count))
    if version != tabla.version:
        problemas.append("versión del header %d != %d" % (version, tabla.version))
    if any(blob[8:HEADER]):
        problemas.append("los bytes 8..64 no son ceros")
    if tabla.pool_start > len(blob):
        problemas.append("pool empieza en %d y el payload mide %d"
                         % (tabla.pool_start, len(blob)))
        return problemas
    pool = blob[tabla.pool_start:]
    inicios = tabla.starts(blob)
    anterior_fin = -1
    for r, ini in enumerate(inicios):
        if not 0 <= ini < len(pool):
            problemas.append("fila %d: inicio %d fuera del pool" % (r, ini))
            continue
        if ini and pool[ini - 1] != 0:
            problemas.append("fila %d: inicio %d no cae detrás de un NUL" % (r, ini))
        if ini != anterior_fin + 1:
            problemas.append("fila %d: inicio %d no es contiguo con %d"
                             % (r, ini, anterior_fin))
        fin = pool.find(b"\x00", ini)
        if fin < 0:
            problemas.append("fila %d: cadena sin NUL de cierre" % r)
            continue
        try:
            pool[ini:fin].decode("utf-8")
        except UnicodeDecodeError:
            problemas.append("fila %d: texto no UTF-8" % r)
        anterior_fin = fin
    if len(problemas) > 40:
        problemas = problemas[:40] + ["... y %d más" % (len(problemas) - 40)]
    return problemas


def contar_macros(tabla: PoolTable, blob: bytes,
                  tokens: tuple[str, ...] | list[str]) -> dict[str, int]:
    """Usos de macros (`$spwname(`, `$hatname(`, ...) en el pool; sin texto.

    Cuenta con regex sobre los bytes crudos del pool, no con una subcadena
    literal: admite tanto `$nombre(` como la variante con sufijo numérico
    `$nombre;N(` medida en el vault (`$cname;0(`, `$cname;2(`, ...). Es el
    mismo criterio que `informes/t_f7dac146/macros.py::RX` y la sonda
    `informes/lote-e/sondas/localizar_dialogo.py` aplican a las filas
    decodificadas; aquí se cuenta sobre el pool, sin decodificar ni devolver
    texto del juego (D-020).

    Las macros están medidas en el vault `wiki/pokopia/`:
    `especialidades.md` y `habitats.md`. Solo se devuelven recuentos;
    las claves del diccionario son los tokens tal como se pasan.
    """
    pool = blob[tabla.pool_start:]
    conteos: dict[str, int] = {}
    for token in tokens:
        nombre = token[1:-1] if token.startswith("$") and token.endswith("(") else token
        patron = re.compile(rb"\$" + re.escape(nombre.encode("utf-8"))
                            + rb"(?:;[0-9]+)?\(")
        conteos[token] = len(patron.findall(pool))
    return conteos
