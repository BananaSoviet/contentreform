"""Lote J · `MigrateIds` de Content Patcher, bajado al unico anclaje medido.

La guia oficial (`CP-fuentes/trigger-actions.md`; codigo upstream
`ContentPatcher/Framework/TriggerActions/MigrateIdsAction.cs`) define ocho tipos:
`Buildings`, `CookingRecipes`, `CraftingRecipes`, `Events`, `FarmAnimals`,
`Items`, `Mail` y `Songs`, y exige ejecutar la accion con `DayStarted` + `HostOnly`.

En el kit **solo `Items` tiene una region medida**: `pokopia/save/layout.py`
declara `inventory` (130 registros de 5 B) y `pokopia/save/items.py` fija
`id = u32 & 0x1FFF`, con los bits altos reservados a variante/colocacion. Los
demas tipos se rechazan en el esquema: no hay recetas, eventos ni correo en el
layout medido, y migrarlos seria inventar un anclaje.

La region `inventory` esta medida en los dos layouts: 2.0.1a (`0x46ECEA`) y 3.0.0
(`0x479AA2`); la migracion se pide por papel (`ROLE`), nunca por offset.

No hay motor de triggers en el kit. La accion se declara en `mod.toml` y se
ejecuta de forma explicita con `pkp save migrate-ids` sobre una copia; no se
dispara sola al iniciar el juego.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

from ..save import ITEM_ID_MASK
from .errors import Report

#: Tipos que la documentacion oficial de CP admite (para diagnosticos).
CP_TYPES = ("Buildings", "CookingRecipes", "CraftingRecipes", "Events",
            "FarmAnimals", "Items", "Mail", "Songs")
#: Unico tipo con region medida en `pokopia/save/layout.py`.
SUPPORTED_TYPES = ("Items",)
#: Papel de la region que se migra; se pide por papel, no por nombre.
ROLE = "inventory"


@dataclass(frozen=True)
class Migration:
    """Un par viejo -> nuevo ya validado."""

    type: str
    old: int
    new: int
    where: str = ""

    def as_dict(self) -> dict:
        return {"type": self.type, "old": self.old, "new": self.new,
                "where": self.where}


@dataclass(frozen=True)
class MigratedPayload:
    """Resultado en memoria: nunca escribe ficheros."""

    payload: bytes
    changes: list[dict]

    @property
    def changed_slots(self) -> int:
        return len(self.changes)

    def as_dict(self) -> dict:
        return {"changed_slots": self.changed_slots, "changes": self.changes}


def parse_migrate_ids(raw, rep: Report) -> list[Migration]:
    """`[[migrate_ids]]` -> lista de pares validados; anota fallos en `rep`."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        rep.error("migrate_ids.list",
                  "'migrate_ids' debe ser una lista de bloques [[migrate_ids]], es %s"
                  % type(raw).__name__)
        return []

    out: list[Migration] = []
    vistos: dict[int, Migration] = {}
    for i, bloque in enumerate(raw):
        donde = "migrate_ids[%d]" % i
        if not isinstance(bloque, dict):
            rep.error("migrate_ids.item", "%s debe ser una tabla" % donde)
            continue

        declarado = bloque.get("type")
        if not isinstance(declarado, str):
            rep.error("migrate_ids.type",
                      "%s: falta 'type' o no es cadena (debe ser 'Items')" % donde)
            continue
        canonico = next((t for t in CP_TYPES
                         if t.casefold() == declarado.casefold()), None)
        if canonico is None:
            rep.error("migrate_ids.type",
                      "%s: tipo %r desconocido; CP define %s"
                      % (donde, declarado, ", ".join(CP_TYPES)))
            continue
        if canonico not in SUPPORTED_TYPES:
            rep.error("migrate_ids.type",
                      "%s: '%s' no tiene anclaje medido en el save del kit "
                      "(solo se puede migrar Items: region inventory de los "
                      "layouts 2.0.1a/3.0.0); no se implementa a ciegas" % (donde, canonico))
            continue

        pares = bloque.get("pairs")
        if not isinstance(pares, list) or not pares:
            rep.error("migrate_ids.pairs",
                      "%s: 'pairs' debe ser una lista no vacia de pares "
                      "[id_viejo, id_nuevo]" % donde)
            continue
        for j, par in enumerate(pares):
            donde_par = "%s.pairs[%d]" % (donde, j)
            if not isinstance(par, (list, tuple)) or len(par) != 2:
                rep.error("migrate_ids.pairs",
                          "%s: se esperaba [id_viejo, id_nuevo], se leyo %r"
                          % (donde_par, par))
                continue
            old, new = par
            if (isinstance(old, bool) or isinstance(new, bool)
                    or not isinstance(old, int) or not isinstance(new, int)):
                rep.error("migrate_ids.range",
                          "%s: ambos ids deben ser enteros" % donde_par)
                continue
            if (not 1 <= old <= ITEM_ID_MASK or not 1 <= new <= ITEM_ID_MASK
                    or old == new):
                rep.error("migrate_ids.range",
                          "%s: %d -> %d fuera de rango (1..%d) o iguales"
                          % (donde_par, old, new, ITEM_ID_MASK))
                continue
            if old in vistos:
                rep.error("migrate_ids.duplicate",
                          "%s: id viejo %d ya se migra en %s"
                          % (donde_par, old, vistos[old].where))
                continue
            migracion = Migration(canonico, old, new, donde_par)
            out.append(migracion)
            vistos[old] = migracion
    return out


def migrate_payload(page, migrations: list[Migration]) -> MigratedPayload:
    """Aplica todos los pares sobre el payload en memoria.

    Se lee el id original de cada hueco y se escribe una sola vez: una cadena
    `A -> B`, `B -> C` en el mismo bloque no encadena (B no se vuelve a migrar).
    La cantidad y los bits de variante/colocacion quedan intactos.
    """
    if not migrations:
        return MigratedPayload(page.payload, [])
    reg = page.layout.region_by_role(ROLE)
    mapa = {m.old: m.new for m in migrations if m.type == "Items"}
    buf = bytearray(page.payload)
    cambios: list[dict] = []
    for slot in range(reg.count):
        start, end = reg.record(slot)
        word = struct.unpack_from("<I", buf, start)[0]
        viejo = word & ITEM_ID_MASK
        nuevo = mapa.get(viejo)
        if nuevo is None or nuevo == viejo:
            continue
        struct.pack_into("<I", buf, start, (word & ~ITEM_ID_MASK) | nuevo)
        cambios.append({"slot": slot, "old": viejo, "new": nuevo,
                        "count": buf[end - 1],
                        "variant": word & ~ITEM_ID_MASK})
    return MigratedPayload(bytes(buf), cambios)
