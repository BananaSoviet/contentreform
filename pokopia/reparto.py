"""Reparto de discos en tesoros (#69 y #1227) — medido en la base 3.0.0.

Fuente: `informes/t_c4abc095/INFORME.md` (rev. 2, 20-dic-2026; tarjeta
`t_c4abc095`) y la implementación H3 (`t_3226fea5`). La **geometría** vive en
`pokopia.tables.registry` (#69 y #1227, `confidence="inference"`); aquí están
las formas de fila, la lista de discos estáticos derivada de #1227 y la lectura
de casillas/filas libres. La **semántica de motor** es la del informe:

  * #1227 (154.064 B = 64 + 28·5500): 14 u16 por fila = count[4], weight[4],
    item[4], flags u16 (bit 0 = rolls independientes), reservado u16 (0).
    `Drops::Roll`
    (`main+0x823b38`) lee esta tabla **[H] fuerte**; ids válidos 1..5498
    (fuera de ahí la función descarta). 1.037 filas con item, 70 sets de disco
    (peso 10000, un solo item) = los 58 discos de #1097. **[P]**
  * #69 (6.208 B = 64 + 12·512): item u16 (fila de #1097), a,b,c u16, d,e u8,
    grupo u16. 288 celdas con item = los 58 discos en 8 grupos; 223 casillas
    vacías con la forma `CELDA_VACIA` + fila 0 con grupo 0. Quien la lee y el
    significado de `grupo`/`d` están **NO LOCALIZADOS**: «grupo = zona», «d=10
    = peso» y «item=0 se ignora» son **[H]**. La única marca especial medida:
    las 6 filas de 3764 (a=12, b=3764). **[P]**
  * Estáticos: los 10 discos con set dedicado de un solo disco al 100 % fuera
    de los bloques de familia (sets 2171..2458 + 4003) = filas de #1097
    {3751, 3755, 3756, 3757, 3760, 3762, 3763, 3764, 3765, 3774}. **[P]** y
    coincide con la lista externa **[F]**
    (`docs/INVESTIGACION-CD-ESTATICOS-2026-11-22.md`). En #1097 no hay campo
    que los marque. No existe tabla de exclusión (NO LOCALIZADA).

Las formas de fila nueva (`celda_disco`, `fila_set_disco`) son las medidas de
las celdas/sets vanilla equivalentes; que el motor las consuma solo se puede
confirmar en partida (§6 del informe H3, plan A/B).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

from .tables import registry

GRUPOS = 69
REPARTO = 1227
BASE = "3.0.0"

FORMA_CELDA = "<HHHHBBH"      # item, a, b, c, d, e, grupo
FORMA_SET = "<4H4H4HHH"       # count[4], weight[4], item[4], flags(u16), reservado(u16)

CELDA_VACIA_GRUPO = 0x0A00
CELDA_VACIA = struct.pack(FORMA_CELDA, 0, 0, 0xFFFF, 0xFFFF, 0, 0, CELDA_VACIA_GRUPO)
SET_VACIO = bytes(28)

#: sets de estáticos medidos en #1227 (bloque 2171..2458 + 4003; 3774 en 2374 y 4003)
ESTATICOS_SETS = (2171, 2172, 2173, 2291, 2292, 2374, 2375, 2376, 2457, 2458, 4003)
#: filas de #1097 de los 10 discos estáticos (derivadas de ESTATICOS_SETS)
ESTATICOS_FILAS = (3751, 3755, 3756, 3757, 3760, 3762, 3763, 3764, 3765, 3774)

ID_MIN, ID_MAX = 1, 0x157A    # 1..5498: rango que acepta Drops::Roll (medido)


@dataclass(frozen=True)
class Celda:
    """Fila de #69 (12 B)."""
    row: int
    item: int
    a: int
    b: int
    c: int
    d: int
    e: int
    grupo: int

    def pack(self) -> bytes:
        return struct.pack(FORMA_CELDA, self.item, self.a, self.b, self.c,
                           self.d, self.e, self.grupo)


@dataclass(frozen=True)
class SetReward:
    """Fila de #1227 (28 B)."""
    row: int
    counts: tuple[int, ...]
    weights: tuple[int, ...]
    items: tuple[int, ...]
    flags: int
    pad: int

    @property
    def vacia(self) -> bool:
        return (not any(self.counts) and not any(self.weights)
                and not any(self.items) and self.flags == 0 and self.pad == 0)

    def pack(self) -> bytes:
        return struct.pack(FORMA_SET, *self.counts, *self.weights, *self.items,
                           self.flags, self.pad)


def _spec(indice: int, base: str = BASE):
    spec = registry.get(indice, base)
    if spec is None or spec.kind != "records":
        raise ValueError("la tabla #%d no tiene geometria de registros en %s"
                         % (indice, base))
    return spec


def leer_celdas(blob: bytes, *, base: str = BASE) -> list[Celda]:
    """Las 512 filas de #69, validando la geometria declarada."""
    spec = _spec(GRUPOS, base)
    n, _ = registry.check_header(spec, blob)
    if spec.stride != struct.calcsize(FORMA_CELDA):
        raise ValueError("#%d: stride %d no es una celda de %d B"
                         % (GRUPOS, spec.stride, struct.calcsize(FORMA_CELDA)))
    out = []
    for r in range(n):
        o = spec.row_offset(r)
        item, a, b, c, d, e, grupo = struct.unpack_from(FORMA_CELDA, blob, o)
        out.append(Celda(r, item, a, b, c, d, e, grupo))
    return out


def leer_sets(blob: bytes, *, base: str = BASE) -> list[SetReward]:
    """Las 5.500 filas de #1227, validando la geometria declarada."""
    spec = _spec(REPARTO, base)
    n, _ = registry.check_header(spec, blob)
    if spec.stride != struct.calcsize(FORMA_SET):
        raise ValueError("#%d: stride %d no es un reward set de %d B"
                         % (REPARTO, spec.stride, struct.calcsize(FORMA_SET)))
    out = []
    for r in range(n):
        o = spec.row_offset(r)
        counts = struct.unpack_from("<4H", blob, o)
        weights = struct.unpack_from("<4H", blob, o + 8)
        items = struct.unpack_from("<4H", blob, o + 16)
        flags, pad = struct.unpack_from("<HH", blob, o + 24)
        out.append(SetReward(r, counts, weights, items, flags, pad))
    return out


# --- consultas sobre #69 ----------------------------------------------------

def celdas_con_item(celdas: list[Celda]) -> list[Celda]:
    return [c for c in celdas if c.item]


def celdas_vacias(celdas: list[Celda]) -> list[int]:
    """Filas con la casilla vacía medida (no incluye la fila 0, grupo 0)."""
    return [c.row for c in celdas if c.pack() == CELDA_VACIA]


def grupos_no_vacios(celdas: list[Celda]) -> list[int]:
    return sorted({c.grupo for c in celdas if c.item})


def grupos_por_item(celdas: list[Celda]) -> dict[int, list[int]]:
    m: dict[int, set[int]] = {}
    for c in celdas:
        if c.item:
            m.setdefault(c.item, set()).add(c.grupo)
    return {k: sorted(v) for k, v in sorted(m.items())}


def celdas_de_item(celdas: list[Celda], item: int) -> list[Celda]:
    return [c for c in celdas if c.item == item]


# --- consultas sobre #1227 --------------------------------------------------

def sets_de_disco(sets: list[SetReward], item: int) -> list[tuple[int, int, int]]:
    """[(fila, slot, peso)] de todos los slots cuyo item es `item`."""
    return [(s.row, j, s.weights[j]) for s in sets
            for j in range(4) if s.items[j] == item]


def filas_libres_reparto(sets: list[SetReward], *, maximo: int = ID_MAX) -> list[int]:
    """Filas vacías de #1227 en ids válidos, de la más alta a la más baja."""
    return [s.row for s in sorted(sets, key=lambda x: -x.row)
            if ID_MIN <= s.row <= maximo and s.vacia]


def estaticos_desde_reparto(sets: list[SetReward]) -> tuple[int, ...]:
    """Filas de #1097 de los 10 estáticos, derivadas de sus sets en #1227."""
    por_fila = {s.row: s for s in sets}
    filas: set[int] = set()
    for sid in ESTATICOS_SETS:
        s = por_fila.get(sid)
        if s is None:
            raise ValueError("falta el set estático %d en #%d" % (sid, REPARTO))
        if not (s.counts[0] == 1 and s.weights[0] == 10000 and s.items[0]
                and not any(s.counts[1:]) and not any(s.weights[1:])
                and not any(s.items[1:]) and s.flags == 0 and s.pad == 0):
            raise ValueError("el set %d de #%d no tiene la forma medida de set estático"
                             % (sid, REPARTO))
        filas.add(s.items[0])
    return tuple(sorted(filas))


# --- formas nuevas ----------------------------------------------------------

def celda_disco(item: int, grupo: int) -> bytes:
    """Celda de #69 para un disco nuevo: forma medida de las 288 celdas con disco."""
    return struct.pack(FORMA_CELDA, item, 1, 0xFFFF, 0xFFFF, 10, 0, grupo)


def fila_set_disco(item: int, *, count: int = 1, weight: int = 10000) -> bytes:
    """Reward set de #1227 (flags=0, un solo slot) para el disco `item`."""
    return struct.pack(FORMA_SET, count, 0, 0, 0, weight, 0, 0, 0,
                       item, 0, 0, 0, 0, 0)


def es_celda_vacia(fila: bytes) -> bool:
    return fila == CELDA_VACIA


def es_set_vacio(fila: bytes) -> bool:
    return fila == SET_VACIO
