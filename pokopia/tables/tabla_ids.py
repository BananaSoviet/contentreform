"""Tabla con recuento, registros de 8 B, lista de ids creciente y cola de max(id) u32.

Esquema medido en el contenedor 3.0.0 (build 655360): **10 entradas / 37.740 B**
del residuo sin lector, en 6 familias: `hex:01000000` (#11355, #11358),
`hex:00000100` (#12311, #12312), `hex:0d000000` (#12314, #12529),
`hex:11000100` (#12528), `hex:17000000` (#12313) y `hex:00000000` (#11356, #12383).

    +0      u16 recuento (registros de la cabecera)
    +2      u16 bandera: 0 o 1
    +4      recuento x 8 B: 4 u8 + 1 u32
    +4+8c   u32 0
    +8+8c   L x u32: ids crecientes (estrictos), id >= 1
    +8+8c+4L  max(id) x u32: cola (mide exactamente max(id), no L)

Medido sobre las 10 entradas (68 registros de cabecera, 3.196 ids, 6.083 u32 de
cola):
  - `recuento`: 0 (#12311, #12312, #11356, #12383), 1 (#11355, #11358), 13
    (#12314, #12529), 17 (#12528), 23 (#12313);
  - `bandera`: 0 en 7, 1 en 3 (#12311, #12312, #12528);
  - registros: 68 en total; u8[0] 0..62, u8[1] 0..8, u8[2] 0..64, u8[3] 0..3;
    u32 en {2, 50, 90, 122, 123, 342, 596, 1001, 1130, 1461, 2324, 2325};
  - ids: listas estrictamente crecientes de 1 (dos entradas), 30, 54, 90, 196,
    228, 256, 756 y 1.584 ids; max 1..3.116; con huecos (p. ej. #12313: 756 ids
    hasta 1.501);
  - la cola mide exactamente `max(id)` u32 en las 10 (no `L`): el corte es unico
    y consume el payload entero; los huecos de la lista no son cero en la cola
    (no se afirma que la cola se indexe por id);
  - #11356 y #12383 son el mismo payload de 16 B (`u32 0, 0, 1, 1`): recuento 0,
    bandera 0, u32 0, ids [1], cola [1].

  - solapes medidos en el barrido de las 10.479 no vacias sin spec: 854 entradas
    cuadran con esta forma, las 10 de arriba mas 844 que ya lee otro lector
    publicado con otra forma (839 `registro8` de 2.032 B, familia
    `hex:21000000`; 5 `indice6`: `#11357`, `#11359`, `#11360`, `#11361` de
    2.120 B y `#12532` de 1.284 B). El censo las mantiene con su lector y cuenta
    las 10 con `tabla_ids`; 0 coincidencias sin dueno.

Los campos NO se nombran: no hay consumidor en el binario ni traza de ejecucion
que diga que significan `bandera`, los 4 u8, el u32 de cada registro, los ids
ni la cola. Lo que este modulo afirma: forma, corte y recomposicion byte a byte.
Solo stdlib. Referencia: `informes/t_3dbf0a2f/cierre.py`.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

CABECERA = 4
REGISTRO = 8
MINIMO = 16                 # recuento 0 + u32 0 + 1 id + 1 u32 de cola

__all__ = [
    "CABECERA", "REGISTRO", "MINIMO",
    "TablaIdsError", "TablaIds", "parse", "es_tabla_ids", "reconstruir",
]


class TablaIdsError(ValueError):
    """El payload no sigue la forma cabecera + registros + u32 0 + ids + cola max(id)."""


@dataclass(frozen=True)
class TablaIds:
    """`bandera`, registros `(u8 x4, u32)`, ids crecientes y cola de max(id) u32."""

    bandera: int
    registros: tuple[tuple[int, int, int, int, int], ...]
    ids: tuple[int, ...]
    cola: tuple[int, ...]


def _corte(blob: bytes, cnt: int) -> int | None:
    """Posicion de fin de los ids: la unica L en la que la cola mide max(id) u32."""
    n = len(blob)
    inicio = CABECERA + REGISTRO * cnt + 4
    if inicio + 4 > n:
        return None
    candidatos = []
    prev = None
    for L in range(1, (n - inicio) // 4 + 1):
        v = struct.unpack_from("<I", blob, inicio + 4 * (L - 1))[0]
        if prev is not None and v <= prev:
            break
        prev = v
        if v >= 1 and n - (inicio + 4 * L) == 4 * v:
            candidatos.append(L)
    return candidatos[0] if len(candidatos) == 1 else None


def parse(blob: bytes) -> TablaIds:
    """Valida cabecera, u32 0, prefijo creciente de ids, cola de max(id) y consumo exacto."""
    if len(blob) < MINIMO:
        raise TablaIdsError("payload de %d B, minimo %d B" % (len(blob), MINIMO))
    cnt, bandera = struct.unpack_from("<HH", blob, 0)
    if bandera not in (0, 1):
        raise TablaIdsError("bandera %d, se esperaba 0 o 1" % bandera)
    inicio = CABECERA + REGISTRO * cnt
    if inicio + 4 + 4 > len(blob):
        raise TablaIdsError("recuento %d no cabe en %d B" % (cnt, len(blob)))
    if struct.unpack_from("<I", blob, inicio)[0] != 0:
        raise TablaIdsError("el u32 tras los registros no es 0")
    registros = tuple(struct.unpack_from("<4BI", blob, CABECERA + REGISTRO * k)
                      for k in range(cnt))
    corte = _corte(blob, cnt)
    if corte is None:
        raise TablaIdsError("no hay un corte unico de ids + cola max(id)")
    ids = struct.unpack_from("<%dI" % corte, blob, inicio + 4)
    cola = struct.unpack_from("<%dI" % ids[-1], blob, inicio + 4 + 4 * corte)
    return TablaIds(bandera=bandera, registros=registros, ids=tuple(ids), cola=tuple(cola))


def es_tabla_ids(blob: bytes) -> TablaIds | None:
    """La lectura si el payload cuadra entero; None si no."""
    try:
        return parse(blob)
    except TablaIdsError:
        return None


def reconstruir(tabla: TablaIds) -> bytes:
    """Arma el payload: cabecera, registros, u32 0, ids y cola."""
    if tabla.bandera not in (0, 1):
        raise TablaIdsError("bandera %d, se esperaba 0 o 1" % tabla.bandera)
    ids = tuple(tabla.ids)
    if not ids:
        raise TablaIdsError("sin ids")
    for k, v in enumerate(ids):
        if v < 1 or (k and v <= ids[k - 1]):
            raise TablaIdsError("ids no crecientes en la posicion %d" % k)
    if len(tabla.cola) != ids[-1]:
        raise TablaIdsError("cola de %d u32, se esperaba max(id) = %d"
                            % (len(tabla.cola), ids[-1]))
    out = bytearray(struct.pack("<HH", len(tabla.registros), tabla.bandera))
    for reg in tabla.registros:
        a, b, c, d, x = reg
        if not all(0 <= v <= 255 for v in (a, b, c, d)) or not 0 <= x <= 0xFFFFFFFF:
            raise TablaIdsError("registro fuera de rango: %r" % (reg,))
        out += struct.pack("<4BI", a, b, c, d, x)
    out += struct.pack("<I", 0)
    out += struct.pack("<%dI" % len(ids), *ids)
    out += struct.pack("<%dI" % len(tabla.cola), *tabla.cola)
    return bytes(out)
