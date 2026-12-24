"""Aplicacion de un mod a una COPIA del contenedor.

Reglas duras (docs/MOD-FORMAT.md, docs/ARQUITECTURA-KIT.md §5):

* nunca se escribe en el dump original ni en el arbol del emulador;
* `--dry-run` es el modo por defecto: no toca ni un byte en disco;
* con `--yes` se escribe en un directorio temporal y **solo** se sustituye el
  contenedor cuando la relectura con el lector del kit lo confirma;
* con `--keep-backup` (por defecto) se guarda una copia de los dos ficheros y se
  imprime el comando exacto para deshacer.
"""

from __future__ import annotations

import datetime
import hashlib
import os
import shutil
import struct
from dataclasses import dataclass, field

from .. import fdata, g1t, paths, tables, textures
from ..container import (
    FormatError,
    IndexEntry,
    compare_payloads,
    entry_block_size,
    pack_entry,
    read_container,
    unpack_entry,
    verify,
    write_container,
)
from . import textops
from . import types as mt
from . import when as when_mod
from . import area_edit
from .addcopy import apply_sets, new_text_payload
from .config_i18n import MISSING
from .errors import GuardError, ModError, Report
from .load import resolve_loads
from .manifest import (ContainerView, Edit, HighLevelText, Mod, TextEdit,
                       high_text_slots, text_expect_mismatch, validate)

BACKUP_DIR = ".pkp-backup"
TMP_TAG = ".pkp-tmp"
MAX_DIFF_LINES = 500


@dataclass
class Write:
    """Una escritura ya resuelta contra el payload original."""

    kind: str                       # "bytes" | "text"
    table: int
    old: bytes
    new: bytes
    edit: object                    # Edit | TextEdit
    abs_offset: int | None = None   # bytes: offset absoluto en el payload
    slot: int | None = None         # text: ordinal del slot


@dataclass
class FdataChange:
    """Un g1t de un `.fdata` del romfs que cambia (solo `edit_image`)."""

    rel: str                        # ruta relativa al romfs del .fdata
    entry: object                   # fdata.Entry del g1t
    old_payload: bytes
    new_payload: bytes
    patch: object                   # ultimo ImagePatch que lo toca


@dataclass
class Plan:
    mod: Mod
    container: paths.Container
    original: dict[int, bytes] = field(default_factory=dict)
    updated: dict[int, bytes] = field(default_factory=dict)
    writes: list[Write] = field(default_factory=list)
    text_slots: dict[int, tuple[list[bytes], list[bytes], bool]] = field(default_factory=dict)
    # C3: cuantas filas crecio cada tabla, y el contenido exacto de cada fila nueva
    growth: dict[int, int] = field(default_factory=dict)
    expected_rows: dict[int, dict[int, bytes]] = field(default_factory=dict)
    text_copy_slots: dict[int, set[int]] = field(default_factory=dict)
    # M4: slots anadidos al pool por un id nuevo de `[[text]]` de alto nivel.
    # El pool del dump puede estar truncado (18.003 slots para 18.006 huecos),
    # asi que el crecimiento no siempre es 6 por fila: se mide aqui.
    text_slot_growth: dict[int, int] = field(default_factory=dict)
    text_new_slots: dict[int, set[int]] = field(default_factory=dict)
    # Lote M: resolucion de `[[load]]` por entrada, con traza del ganador.
    loads: list = field(default_factory=list)
    # `edit_image` sobre g1t de `.fdata` del romfs (uno por entrada tocada).
    fdata_changes: list = field(default_factory=list)


# --------------------------------------------------------------------------
# M4 · texto de alto nivel (F19 §3)
# --------------------------------------------------------------------------

def _apply_high_texts(plan: Plan, buffers: dict[int, bytearray]) -> None:
    """Resuelve `id/langs/singular/plural` sobre los buffers ya leidos.

    Dos casos, sin adivinar nada:

    * id existente: reescribe `+0` (singular) y `+2` (plural) **solo** en las
      tablas de los idiomas declarados; los demas ocho quedan byte a byte
      iguales (F19-C6).
    * id siguiente libre: crece el `count` de las **nueve** tablas, clona la
      ultima fila de registros y deja vacios los bloques de los idiomas no
      declarados (F19 §3.5). El pool se reancla en el nuevo final de
      registros y se rellena hasta el bloque nuevo: en el dump faltan 3 slots
      del ultimo bloque, y no se pueden inventar ediciones sobre ellos.
    """
    from .. import nombres

    text_tables = nombres.TEXT_TABLES
    idioma_de = {idx: lang for lang, idx in text_tables.items()}
    settings = getattr(plan.mod, "settings", None)
    for text in plan.mod.high_texts:
        for idx in sorted(set(text_tables.values())):
            spec = tables.get(idx)
            if spec is None or spec.kind != "text" or spec.pool_start is None:
                raise ModError("la tabla de nombres #%d no tiene geometria de texto"
                               % idx, code="mod.table", where=text.where())
            pool_base: int = spec.pool_start
            buf = buffers[idx]
            count, _ = tables.check_header(spec, bytes(buf), modificado=True)
            lang = idioma_de.get(idx, "default")
            declarados: list[tuple[int, str]] = []
            for slot, valor in high_text_slots(text):
                if settings is not None:
                    valor = settings.resolve(valor, lang)
                    if valor is MISSING:
                        # Sin traduccion en este idioma ni en default.json:
                        # se conserva el slot original; no se inventa texto.
                        continue
                declarados.append((slot, valor))
            if text.id > count + 4:
                raise ModError("id %d no es el siguiente libre de #%d (ultimo %d)"
                               % (text.id, idx, count + 3),
                               code="mod.text.range", where=text.where())
            nuevo = text.id == count + 4
            actual = tables.con_conteo(spec, count)
            # El pool se lee con la geometria ACTUAL del buffer. La geometria
            # con count+1 solo sirve para calcular el ordinal del bloque nuevo:
            # usarla aqui desplazaria el inicio del pool 32 B y corromperia
            # todos los slots leidos.
            slots, terminado = tables.parse_pool(actual, bytes(buf))
            escritos: list[tuple[int, bytes, bytes]] = []

            if nuevo:
                slots_antes = list(slots)
                primero = tables.slot_ordinal(
                    tables.con_conteo(spec, count + 1), text.id,
                    tables.SINGULAR_SLOT)
                necesario = primero + tables.SLOTS_PER_BLOCK
                if len(slots) < necesario:
                    relleno = necesario - len(slots)
                    slots.extend([b""] * relleno)
                    plan.text_slot_growth[idx] = \
                        plan.text_slot_growth.get(idx, 0) + relleno
                    plan.text_new_slots.setdefault(idx, set()).update(
                        range(necesario - relleno, necesario))
                if idioma_de.get(idx) in text.langs:
                    for slot, valor in declarados:
                        at = primero + slot
                        viejo = slots[at]
                        nuevo_valor = valor.encode("utf-8")
                        slots[at] = nuevo_valor
                        escritos.append((at, viejo, nuevo_valor))
                fin_antiguo = spec.header + count * spec.stride
                inicio_pool = pool_base + spec.stride * (count - spec.count)
                ultima = bytes(buf[fin_antiguo - spec.stride:fin_antiguo])
                separador = bytes(buf[fin_antiguo:inicio_pool])
                pool_nuevo = tables.build_pool(slots, terminado)
                salida = bytearray(bytes(buf[:fin_antiguo]) + ultima
                                   + separador + pool_nuevo)
                struct.pack_into("<I", salida, spec.count_field, count + 1)
                # `con_conteo` desplaza el pool `stride` B por cada fila nueva;
                # `derivada.pool_start` es opcional en el tipo, asi que se calcula
                # sobre el `actual` ya comprobado.
                if len(salida) != (pool_base + spec.stride * (count + 1 - spec.count)
                                   + len(pool_nuevo)):
                    raise ModError("#%d: el pool del id nuevo no cuadra (%d B)"
                                   % (idx, len(salida)), code="mod.text.geometry",
                                   where=text.where())
                # La fila nueva adelanta el pool 32 B: los punteros de los
                # registros (relativos a su campo) se reapuntan desde la base
                # vieja (`actual.pool_start`) a la nueva.
                if spec.kind == "text" and spec.stride == 32:
                    salida = bytearray(tables.shift_text_records(
                        tables.con_conteo(spec, count + 1), bytes(salida),
                        slots_antes, slots, count=count + 1,
                        old_pool_start=actual.pool_start))
                    # La fila nueva es clon byte a byte de la ultima: conserva
                    # sus mismos punteros ya traducidos (no se reinterpreta un
                    # registro sintetico a cero como inicio de chunk).
                    fin = spec.header + (count + 1) * spec.stride
                    salida[fin - spec.stride:fin] = \
                        salida[fin - 2 * spec.stride:fin - spec.stride]
                plan.growth[idx] = plan.growth.get(idx, 0) + 1
                plan.expected_rows.setdefault(idx, {})[count] = \
                    bytes(salida[spec.header + count * spec.stride:
                                   spec.header + (count + 1) * spec.stride])
                buffers[idx] = salida
            elif idioma_de.get(idx) in text.langs:
                slots_antes = list(slots)
                for slot, valor in declarados:
                    ordinal = tables.slot_ordinal(actual, text.id, slot)
                    if ordinal >= len(slots):
                        raise ModError("el slot %d del id %d no esta en el pool de #%d"
                                       % (ordinal, text.id, idx),
                                       code="mod.text.range", where=text.where())
                    viejo = slots[ordinal]
                    nuevo_valor = valor.encode("utf-8")
                    slots[ordinal] = nuevo_valor
                    escritos.append((ordinal, viejo, nuevo_valor))
                # Solo se reapuntan las filas originales: las filas que
                # anadio un `[[add]]`/`[[copy]]` antes que este texto son
                # clones byte a byte de la ultima y no se reinterpretan (si
                # se pasaran por `shift_text_records`, `campo + int32` cae 32 B
                # dentro del pool y puede coincidir con el inicio de otro
                # chunk: la fila clon acababa apuntando 3 B mas alla).
                filas_propias = count - plan.growth.get(idx, 0)
                con_registros = tables.shift_text_records(
                    actual, bytes(buf), slots_antes, slots, count=filas_propias)
                salida = bytearray(bytes(con_registros[:actual.pool_start])
                                   + tables.build_pool(slots, terminado))
                # Las filas anadidas por `[[add]]`/`[[copy]]` siguen siendo
                # clones byte a byte de la ultima original (sus punteros ya
                # traducidos al pool nuevo).
                for r in range(filas_propias, count):
                    a = spec.header + r * spec.stride
                    salida[a:a + spec.stride] = salida[a - spec.stride:a]
                buffers[idx] = salida
            else:
                continue

            for at, viejo, nuevo_valor in escritos:
                plan.writes.append(Write("text", idx, viejo, nuevo_valor, text,
                                         slot=at))


# --------------------------------------------------------------------------
# Plan
# --------------------------------------------------------------------------

def resolve_text_ops(ops, view: ContainerView) -> list[TextEdit]:
    """Resuelve `[[text_ops]]` a escrituras de texto ya calculadas.

    Cada celda se lee del payload **pristino** (el que vio el autor al medir el
    hash). Las operaciones de una misma celda se encadenan en orden y solo
    generan una escritura con el resultado final; por tanto no puede haber dos
    escrituras sobre el mismo slot. Si la composicion no es idempotente, se
    rechaza aqui mismo, antes de tocar ningun buffer.
    """
    out: list[TextEdit] = []
    for key, grupo in textops.grupos(list(ops)):
        tabla, id_texto, slot = key
        base = grupo[0]
        spec = tables.get(tabla)
        if spec is None or spec.kind not in ("text", "textpool") or spec.pool_start is None:
            raise ModError("la tabla #%d no tiene geometria de texto" % tabla,
                           code="mod.table", where=base.where())
        blob = view.payload(tabla)
        count0, _ = tables.check_header(spec, blob, modificado=True)
        slots, _terminado = tables.parse_pool(tables.con_conteo(spec, count0), blob)
        ordinal = tables.slot_ordinal(spec, id_texto, slot)
        if ordinal >= len(slots):
            raise ModError("el slot %d no existe en #%d (%d slots)"
                           % (ordinal, tabla, len(slots)),
                           code="mod.text.range", where=base.where())
        try:
            actual = slots[ordinal].decode("utf-8")
        except UnicodeDecodeError:
            raise ModError("slot %d de #%d: %d B no son UTF-8 valido"
                           % (ordinal, tabla, len(slots[ordinal])),
                           code="mod.text_ops.utf8", where=base.where()) from None
        resultado = textops.resolver_grupo(grupo, actual, spec, slots)
        if resultado.code:
            raise ModError(resultado.message, code=resultado.code,
                           where=base.where())
        if resultado.estado != "changed":
            continue
        nombres = ", ".join(op.canonical for op in grupo)
        out.append(TextEdit(
            tabla, id_texto, resultado.final,
            "text_ops: %s sobre #%d id %d slot %d" % (nombres, tabla, id_texto, slot),
            expect=base.expect, expect_sha256=base.expect_sha256,
            slot=slot, confidence=base.confidence, note=base.note,
            index=base.index))
    return out


def make_plan(mod: Mod, container: paths.Container,
              view: ContainerView | None = None,
              romfs_dir: str | None = None) -> Plan:
    """Resuelve las ediciones sobre los payloads originales (sin escribir nada)."""
    view = view or ContainerView(container)
    romfs_dir = romfs_dir or container.dir
    plan = Plan(mod=mod, container=container)

    for table in sorted({e.table for e in mod.edits}):
        plan.original[table] = view.payload(table)
    text_ops = getattr(mod, "text_ops", [])
    texts = list(mod.texts)
    if text_ops:
        texts.extend(resolve_text_ops(text_ops, view))
    for table in sorted({t.table for t in texts}):
        plan.original[table] = view.payload(table)
    adds = getattr(mod, "adds", [])
    copies = getattr(mod, "copies", [])
    highs = getattr(mod, "high_texts", [])
    if adds or copies or highs:
        from .. import nombres
        for table in sorted({a.table for a in adds} | {c.table for c in copies}):
            plan.original.setdefault(table, view.payload(table))
        # M4: el texto declarativo apunta a las nueve tablas de nombres, aunque
        # `langs` solo nombre una. Se leen todas para poder subir su `count`.
        for idx in sorted(set(nombres.TEXT_TABLES.values())):
            plan.original.setdefault(idx, view.payload(idx))

    images = getattr(mod, "images", [])
    maps = getattr(mod, "maps", [])
    if images or maps:
        for idx in sorted({p.target for p in images if p.target is not None}
                          | {p.target for p in maps}):
            plan.original.setdefault(idx, view.payload(idx))

    # Lote M: un `Load` gana la precedencia CP y sustituye la entrada entera.
    # No se combina con otras ediciones sobre la misma entrada: sus `expect`
    # estan escritos contra el payload original, no contra el sustituido, y
    # mezclarlos daria una verificacion mentida (limite documentado).
    tocados = set(plan.original)
    resoluciones = resolve_loads(getattr(mod, "loads", [])) \
        if getattr(mod, "loads", None) else []
    plan.loads = resoluciones
    for decision in resoluciones:
        if decision.winner is None:
            continue
        if decision.target in tocados:
            raise ModError("#%d: Load y otras ediciones sobre la misma entrada; "
                           "no se combinan en el kit" % decision.target,
                           code="load.conflict", where=decision.winner.where())
        plan.original[decision.target] = view.payload(decision.target)

    buffers = {t: bytearray(b) for t, b in plan.original.items()}
    for decision in resoluciones:
        if decision.winner is None:
            continue
        leer = getattr(mod, "leer", None)
        if not callable(leer):
            raise ModError("sin lector del paquete: no se puede leer FromFile",
                           code="load.io", where=decision.winner.where())
        try:
            datos = leer(decision.winner.from_file)
        except (KeyError, OSError, ModError) as exc:
            raise ModError("no se puede leer %s: %s"
                           % (decision.winner.from_file, exc),
                           code="load.io", where=decision.winner.where()) from exc
        buffers[decision.target] = bytearray(datos)
        plan.writes.append(Write("load", decision.target,
                                 plan.original[decision.target], datos,
                                 decision.winner))

    for edit in mod.edits:
        spec = tables.get(edit.table)
        size = mt.type_size(edit.type)
        if size is None:
            size = len(mt.encode(edit.type, edit.value))
        start = (spec.row_offset(edit.row) + edit.offset) if spec else edit.offset
        buf = buffers[edit.table]
        if start + size > len(buf):
            raise ModError("bytes %d..%d fuera del payload de %d B"
                           % (start, start + size, len(buf)),
                           code="mod.range", where=edit.where())
        found = bytes(buf[start:start + size])
        if not edit.auto_expect:
            expected = mt.encode(edit.type, edit.expect)
            if found != expected:
                raise ModError("esperaba %s y encontre %s"
                               % (mt.describe(edit.type, expected),
                                  mt.describe(edit.type, found)),
                               code="mod.expect", where=edit.where())
        new = mt.encode(edit.type, edit.value)
        buf[start:start + size] = new
        plan.writes.append(Write("bytes", edit.table, found, new, edit,
                                 abs_offset=start))

    # --- C3: filas nuevas (`add`) y texto propio (`copy`) -------------------
    # Se construyen sobre los buffers ya leidos. La fila se añade al final y el
    # header se reescribe con count+1; las tablas de texto crecen igual y el pool
    # se reancla en el nuevo final de registros (docs/AÑADIR-FILAS.md §2-3).
    for add in adds:
        spec = tables.get(add.table)
        if spec is None or spec.kind != "records":
            raise ModError("la tabla #%d no es de registros" % add.table,
                           code="mod.table", where=add.where())
        buf = buffers[add.table]
        pos = spec.header + spec.count * spec.stride
        if add.copy_from is None:
            src = b"\x00" * spec.stride
        else:
            src = bytes(buf[spec.row_offset(add.copy_from):
                            spec.row_offset(add.copy_from) + spec.stride])
            if len(src) != spec.stride:
                raise ModError("la fila origen %d no cabe en #%d"
                               % (add.copy_from, add.table),
                               code="mod.range", where=add.where())
        row, cambios = apply_sets(src, add.set)
        if len(buf) != pos:
            raise ModError("#%d: %d B antes de anadir; esperaba %d B"
                           % (add.table, len(buf), pos),
                           code="mod.geometry", where=add.where())
        buf.extend(row)
        struct.pack_into("<I", buf, 0, spec.count + 1)
        plan.growth[add.table] = plan.growth.get(add.table, 0) + 1
        plan.expected_rows.setdefault(add.table, {})[spec.count] = row
        for off, old, new in cambios:
            plan.writes.append(Write("bytes", add.table, old, new, add,
                                     abs_offset=pos + off))

    for copy in copies:
        from .. import nombres
        spec = tables.get(copy.table)
        if spec is None or spec.kind != "records":
            raise ModError("la tabla #%d no es de registros" % copy.table,
                           code="mod.table", where=copy.where())
        pos = spec.header + copy.row * spec.stride  # la fila nueva está fuera del count declarado
        size = mt.type_size(copy.type) or 2
        new_field = mt.encode(copy.type, copy.new_id - 3)
        buf = buffers[copy.table]
        if pos + copy.offset + size > len(buf):
            raise ModError("nameIndex de la fila nueva fuera del payload de #%d"
                           % copy.table, code="mod.range", where=copy.where())
        old_field = bytes(buf[pos + copy.offset:pos + copy.offset + size])
        buf[pos + copy.offset:pos + copy.offset + size] = new_field
        plan.writes.append(Write("bytes", copy.table, old_field, new_field, copy,
                                 abs_offset=pos + copy.offset))
        plan.expected_rows.setdefault(copy.table, {})[copy.row] = \
            bytes(buf[pos:pos + spec.stride])
        for lang, idx in nombres.TEXT_TABLES.items():
            tspec = tables.get(idx)
            if tspec is None or tspec.kind != "text":
                raise ModError("la tabla de nombres #%d no tiene geometria de texto" % idx,
                               code="mod.table", where=copy.where())
            blob, tocados = new_text_payload(
                tspec, bytes(buffers[idx]), copy.source_id, copy.new_id,
                declared=lang in copy.langs,
                singular=copy.singular if lang in copy.langs else "",
                plural=copy.plural if lang in copy.langs else "")
            buffers[idx] = bytearray(blob)
            plan.growth[idx] = plan.growth.get(idx, 0) + 1
            plan.text_copy_slots.setdefault(idx, set()).update(tocados)

    # --- texto: se VERIFICA contra el payload original y se CONSTRUYE sobre el buffer
    #
    # `expect_sha256` hashea el bloque entero (docs/MOD-FORMAT.md §3.1), y su
    # referencia es el bloque **tal como esta en el contenedor antes del mod** —
    # el que el autor tenia delante al escribir el hash. Compararlo contra el
    # buffer en curso haria que la segunda edicion de un mismo bloque fallara por
    # lo que hizo la primera (y que `validate`, que mira el payload pristino,
    # diera otro veredicto para el mismo mod). Por eso se trocea el pool original
    # una vez y se compara contra esa copia; solo la copia de trabajo se muta.
    pristine: dict[int, tuple[list[bytes], bool]] = {}
    work: dict[int, list[bytes]] = {}
    seen: dict[tuple[int, int, int], TextEdit] = {}
    for text in texts:
        spec = tables.get(text.table)
        if spec is None or spec.kind not in ("text", "textpool"):
            raise ModError("la tabla #%d no es de texto" % text.table, code="mod.table",
                           where=text.where())
        key = (text.table, text.id, text.slot)
        if key in seen:
            prev = seen[key]
            raise ModError("dos ediciones del mismo slot de texto (%s y %s): declara "
                           "una sola" % (prev.where(), text.where()),
                           code="mod.text.duplicate", where=text.where())
        seen[key] = text
        if text.table not in pristine:
            count0, _ = tables.check_header(spec, plan.original[text.table], modificado=True)
            spec0 = tables.con_conteo(spec, count0)
            slots, terminated = tables.parse_pool(spec0, plan.original[text.table])
            pristine[text.table] = (slots, terminated)
            count_now, _ = tables.check_header(
                spec, bytes(buffers[text.table]), modificado=True)
            spec_now = tables.con_conteo(spec, count_now)
            # el buffer ya puede traer el `copy`: se parte de el para no borrarlo
            work[text.table] = tables.parse_pool(
                spec_now, bytes(buffers[text.table]))[0]
        slots, terminated = pristine[text.table]
        count0, _ = tables.check_header(spec, plan.original[text.table], modificado=True)
        spec0 = tables.con_conteo(spec, count0)
        ordinal = tables.slot_ordinal(spec0, text.id, text.slot)
        if ordinal >= len(slots):
            raise ModError("el slot %d no existe (%d slots)"
                           % (ordinal, len(slots)), code="mod.text.range",
                           where=text.where())
        old = work[text.table][ordinal]      # lo que se sustituye ahora
        message = text_expect_mismatch(text, spec0, slots)   # contra el original
        if message:
            raise ModError(message, code="mod.text.expect", where=text.where())
        new = text.value
        settings = getattr(mod, "settings", None)
        if settings is not None:
            new = settings.resolve(new, settings.language)
            if new is MISSING:
                # No hay traduccion en el idioma del pack ni en default.json:
                # no se escribe nada y el slot conserva el texto original.
                continue
        new = new.encode("utf-8")
        slots_antes = list(work[text.table])
        work[text.table][ordinal] = new
        current_count, _ = tables.check_header(
            spec, bytes(buffers[text.table]), modificado=True)
        spec_now = tables.con_conteo(spec, current_count)
        if spec.kind == "textpool":
            # Textpool: los registros (a, b) dependen del largo de cada cadena,
            # asi que se reconstruye todo el payload (registros + pool + cola).
            buffers[text.table] = bytearray(tables.rebuild_textpool(
                spec_now, bytes(buffers[text.table]), work[text.table],
                changed=[ordinal]))
        else:
            # Nombres: los seis int32 del registro de cada id apuntan a la zona
            # de texto; si el slot cambia de largo, se desplazan con el pool
            # (regla de canon 18 §2, banco H0 ronda 5). Sin esto, el resto de
            # ids se lee en offsets viejos (banco H0 ronda 3).
            new_pool = tables.build_pool(work[text.table], terminated)
            pool_start = spec_now.pool_start
            # Las filas que anadio antes un `[[add]]`/`[[copy]]` son clones de
            # la ultima original y no se pasan por el reapuntado (ver
            # `_apply_high_texts`: `campo + int32` caeria 32 B dentro del pool
            # y puede coincidir con el inicio de otro chunk).
            g = plan.growth.get(text.table, 0)
            propias = current_count - g
            con_registros = tables.shift_text_records(
                spec_now, bytes(buffers[text.table]), slots_antes,
                work[text.table], count=propias)
            salida = bytearray(con_registros[:pool_start] + new_pool)
            for r in range(propias, current_count):
                a = spec_now.header + r * spec_now.stride
                salida[a:a + spec_now.stride] = salida[a - spec_now.stride:a]
            buffers[text.table] = salida
        plan.writes.append(Write("text", text.table, old, new, text, slot=ordinal))

    if highs:
        _apply_high_texts(plan, buffers)

    # --- Lote K: propiedades de tablas medidas y areas de imagen -------------
    for patch in maps:
        blob = bytes(buffers[patch.target])
        try:
            nuevo = area_edit.apply_map_patch(blob, patch)
        except (area_edit.TextureEditError, ValueError) as exc:
            raise ModError(str(exc), code="mod.map", where=patch.where()) from exc
        for prop in patch.properties:
            at = area_edit.property_offset(patch.target, prop.row, prop.offset)
            size = mt.type_size(prop.type)
            if size is None:
                raise ModError("el tipo %r no tiene tamaño fijo" % prop.type,
                               code="mod.map", where=prop.where())
            encoded = mt.encode(prop.type, prop.value)
            buffers[patch.target][at:at + size] = encoded
            plan.writes.append(Write("bytes", patch.target, blob[at:at + size],
                                     encoded, patch, abs_offset=at))
        # `apply_map_patch` ya valido todo; el buffer queda exactamente como el
        # blob devuelto (una sola copia de trabajo, sin escribir a disco).
        buffers[patch.target] = bytearray(nuevo)

    leer = getattr(mod, "leer", None)
    for patch in images:
        if patch.target is None:
            continue
        if leer is None:
            raise ModError("el mod no trae lector para %s" % patch.from_file,
                           code="mod.image", where=patch.where())
        try:
            fuente = leer(patch.from_file)
        except (KeyError, OSError) as exc:
            raise ModError("no se puede leer %s: %s" % (patch.from_file, exc),
                           code="mod.image", where=patch.where()) from exc
        try:
            nuevo = area_edit.apply_image_patch(
                bytes(buffers[patch.target]), patch.texture, fuente,
                patch.from_area, patch.to_area, patch.patch_mode)
        except (area_edit.TextureEditError, ValueError, KeyError,
                textures.TextureBackendMissing, textures.TextureFormatError) as exc:
            raise ModError(str(exc), code="mod.image", where=patch.where()) from exc
        buffers[patch.target] = bytearray(nuevo)
        plan.writes.append(Write("image", patch.target,
                                 plan.original[patch.target], nuevo, patch))

    # `edit_image` sobre un g1t dentro de un `.fdata` del romfs: se lee del romfs
    # (solo lectura), se aplica en memoria y se comprueba que el g1t nuevo cabe
    # en la ranura descomprimida del `.fdata` (misma condicion que la escritura).
    fdata_trabajo: dict[tuple[str, int], list] = {}
    for patch in images:
        if patch.target is not None:
            continue
        if leer is None:
            raise ModError("el mod no trae lector para %s" % patch.from_file,
                           code="mod.image", where=patch.where())
        try:
            fuente = leer(patch.from_file)
        except (KeyError, OSError) as exc:
            raise ModError("no se puede leer %s: %s" % (patch.from_file, exc),
                           code="mod.image", where=patch.where()) from exc
        clave = (patch.fdata, patch.entry or 0)
        if clave not in fdata_trabajo:
            try:
                ruta, entry = area_edit.resolver_entrada_fdata(romfs_dir, patch)
                original = area_edit.leer_g1t_fdata(romfs_dir, patch)
            except (area_edit.TextureEditError, fdata.FdataError, OSError) as exc:
                raise ModError(str(exc), code="mod.image", where=patch.where()) from exc
            fdata_trabajo[clave] = [patch.fdata, entry, original, original, patch]
        estado = fdata_trabajo[clave]
        try:
            nuevo = area_edit.apply_image_patch(
                estado[3], patch.texture, fuente,
                patch.from_area, patch.to_area, patch.patch_mode)
        except (area_edit.TextureEditError, ValueError, KeyError,
                textures.TextureBackendMissing, textures.TextureFormatError) as exc:
            raise ModError(str(exc), code="mod.image", where=patch.where()) from exc
        ruta = area_edit.ruta_fdata(romfs_dir, patch.fdata)
        try:
            fdata.slot_entry(ruta, estado[1], nuevo)
        except fdata.FdataError as exc:
            raise ModError("no cabe en la ranura de %s %s: %s"
                           % (patch.fdata, patch.destino(), exc),
                           code="mod.image", where=patch.where()) from exc
        estado[3] = nuevo
        estado[4] = patch
    plan.fdata_changes = [
        FdataChange(rel=e[0], entry=e[1], old_payload=e[2], new_payload=e[3],
                    patch=e[4])
        for e in fdata_trabajo.values() if e[3] != e[2]]

    plan.updated = {t: bytes(b) for t, b in buffers.items()
                    if bytes(b) != plan.original[t]}
    for table in plan.original:
        spec = tables.get(table)
        if spec is not None and spec.kind in ("text", "textpool") and table in plan.updated:
            c0, _ = tables.check_header(spec, plan.original[table], modificado=True)
            c1, _ = tables.check_header(spec, plan.updated[table], modificado=True)
            old_slots, term = tables.parse_pool(tables.con_conteo(spec, c0),
                                                plan.original[table])
            new_slots, _ = tables.parse_pool(tables.con_conteo(spec, c1),
                                             plan.updated[table])
            plan.text_slots[table] = (old_slots, new_slots, term)
    return plan


# --------------------------------------------------------------------------
# Verificacion
# --------------------------------------------------------------------------

def diff_ranges(old: bytes, new: bytes, limit: int = MAX_DIFF_LINES) -> list[dict]:
    """Tramos contiguos de bytes distintos entre dos payloads del mismo tamano."""
    if len(old) != len(new):
        raise ModError("payload de %d B y %d B: una edicion de bytes no puede cambiar "
                       "el tamano" % (len(old), len(new)), code="mod.verify")
    ranges: list[dict] = []
    start = None
    for i in range(len(old)):
        if old[i] != new[i]:
            if start is None:
                start = i
        elif start is not None:
            ranges.append({"start": start, "end": i, "bytes": i - start})
            start = None
    if start is not None:
        ranges.append({"start": start, "end": len(old), "bytes": len(old) - start})
    out = []
    for r in ranges:
        entries = [{"offset": k, "old": old[k], "new": new[k]}
                   for k in range(r["start"], r["end"])]
        r["detail"] = entries[:limit]
        r["truncated"] = len(entries) > limit
        out.append(r)
    return out


def check_payload_roundtrip(payload: bytes, flag: int, block_size: int) -> bool:
    """Empaqueta y vuelve a descomprimir un payload: el lector recupera lo mismo."""
    packed, _ = pack_entry(payload, flag=flag, block_size=block_size)
    if flag == 0:
        return packed == payload
    header = struct.unpack_from("<III", packed, 0)
    return header[2] == len(payload) and unpack_entry(
        packed, IndexEntry(0, len(payload), len(packed), 1)) == payload


def verify_plan(plan: Plan, view: ContainerView) -> dict:
    """Comprueba en memoria que el resultado contiene solo lo declarado."""
    res = {"tables": {}, "ok": True, "errors": []}
    for table, new_payload in plan.updated.items():
        old_payload = plan.original[table]
        ent = view.entries[table]
        block_size = entry_block_size(view.bin_data, ent)
        info = {"table": table, "old_size": len(old_payload),
                "new_size": len(new_payload), "flag": ent.flag,
                "block_size": block_size}
        growth = plan.growth.get(table, 0)
        comp_old, comp_new = old_payload, new_payload
        comp_diff = comp_new
        spec = tables.get(table)
        if growth:
            if spec is None or spec.stride is None:
                res["ok"] = False
                res["errors"].append("#%d: crecio sin geometria declarada" % table)
                res["tables"][table] = info
                continue
            c0, _ = tables.check_header(spec, old_payload, modificado=True)
            c1, _ = tables.check_header(spec, new_payload, modificado=True)
            info["count_before"], info["count_after"] = c0, c1
            info["growth"] = growth
            if c1 != c0 + growth:
                res["ok"] = False
                res["errors"].append("#%d: count %d -> %d, esperaba +%d"
                                     % (table, c0, c1, growth))
            # Quita las filas insertadas y restaura el count: lo que queda debe
            # cuadrar con el verificador de siempre (solo lo declarado cambia).
            end = spec.header + c0 * spec.stride
            comp_new = new_payload[:end] + new_payload[end + growth * spec.stride:]
            comp_new = old_payload[:4] + comp_new[4:]
            # En tablas de texto el pool puede crecer con el texto nuevo: el
            # verificador byte a byte solo mira cabecera/registros; los slots
            # los comprueba el bloque de abajo.
            comp_diff = comp_new
            if spec.kind == "text" and spec.pool_start is not None:
                comp_diff = comp_new[:spec.pool_start] + comp_old[spec.pool_start:]
            for row, esperada in plan.expected_rows.get(table, {}).items():
                at = spec.header + row * spec.stride
                if new_payload[at:at + spec.stride] != esperada:
                    res["ok"] = False
                    res["errors"].append("#%d: la fila nueva %d no es la declarada"
                                         % (table, row))
        writes = [w for w in plan.writes if w.table == table]
        try:
            info["roundtrip_ok"] = check_payload_roundtrip(
                new_payload, ent.flag, block_size)
        except (FormatError, ValueError) as exc:  # pragma: no cover - defensivo
            info["roundtrip_ok"] = False
            info["roundtrip_error"] = str(exc)

        byte_writes = [w for w in writes if w.kind == "bytes"]
        if byte_writes:
            ranges = diff_ranges(comp_old, comp_diff)
            declared = set()
            for w in byte_writes:
                if w.abs_offset is not None and w.abs_offset < len(comp_old):
                    declared.update(range(w.abs_offset, w.abs_offset + len(w.new)))
            leaked = sorted({k for r in ranges for k in range(r["start"], r["end"])
                             if k not in declared})
            info["diff"] = ranges
            info["diff_bytes"] = sum(r["bytes"] for r in ranges)
            info["outside_declared"] = leaked
            if leaked:
                res["ok"] = False
                res["errors"].append("#%d: %d bytes cambiados fuera de lo declarado "
                                     "(primeros: %s)"
                                     % (table, len(leaked), leaked[:10]))
        image_writes = [w for w in writes if w.kind == "image"]
        if image_writes:
            info["image_patches"] = [w.edit.where() for w in image_writes]
            if len(comp_old) == len(comp_new):
                info["diff"] = diff_ranges(comp_old, comp_new)
                info["diff_bytes"] = sum(r["bytes"] for r in info["diff"])
        text_writes = [w for w in writes if w.kind == "text"]
        copiados = plan.text_copy_slots.get(table, set())
        if text_writes or copiados:
            spec = tables.get(table)
            if spec is None or spec.pool_start is None:
                res["ok"] = False
                res["errors"].append("#%d: edicion de texto sin geometria de texto" % table)
                res["tables"][table] = info
                continue
            slots_old, slots_new, _ = plan.text_slots.get(
                table, (tables.parse_pool(spec, comp_old)[0],
                        tables.parse_pool(spec, comp_new)[0], True))
            if spec.kind == "textpool":
                # En un textpool el area de registros cambia a proposito: los
                # `a` de las filas posteriores se desplazan con el largo nuevo y
                # las filas escritas fijan `b`. Lo invariante es la cabecera y
                # que `b` solo cambie en las filas declaradas.
                prefix_ok = comp_new[:spec.header] == comp_old[:spec.header]
            elif spec.kind == "text":
                # Nombres: los seis int32 de cada registro son punteros
                # relativos a su campo (`campo + int32` = inicio del texto) y
                # deben caer en el inicio del mismo chunk que antes (canon 18
                # §2; modelo de PokoHex verificado en `shift_text_records`).
                c0_texto, _ = tables.check_header(spec, comp_old, modificado=True)
                spec_old = tables.con_conteo(spec, c0_texto)
                if growth:
                    spec_new = tables.con_conteo(spec, c0_texto + growth)
                    esperado = bytearray(tables.shift_text_records(
                        spec_new, comp_old, slots_old, slots_new,
                        count=c0_texto,
                        old_pool_start=spec_old.pool_start))
                    # Las filas nuevas son copias byte a byte de la ultima: sus
                    # punteros (relativos a su campo) salen igual que los de
                    # ella ya traducidos.
                    for r in range(c0_texto, c0_texto + growth):
                        ini = spec_new.header + r * spec_new.stride
                        esperado[ini:ini + spec_new.stride] = \
                            esperado[ini - spec_new.stride:ini]
                    fin_rec = spec_new.header + spec_new.stride * (c0_texto + growth)
                    prefix_ok = (
                        new_payload[4:spec.header] == comp_old[4:spec.header]
                        and new_payload[spec.header:fin_rec]
                        == bytes(esperado[spec.header:fin_rec]))
                else:
                    esperado = tables.shift_text_records(
                        spec_old, comp_old, slots_old, slots_new, count=c0_texto)
                    prefix_ok = (
                        comp_new[:spec.header] == comp_old[:spec.header]
                        and comp_new[:spec_old.pool_start]
                        == esperado[:spec_old.pool_start])
                info["records_offsets_ok"] = prefix_ok
            else:
                prefix_ok = comp_new[:spec.pool_start] == comp_old[:spec.pool_start]
            escritos = {w.slot for w in text_writes}
            # Lo compuesto por `text_ops` parte de la celda del dump: su valor
            # final puede llevar texto del juego, y el informe solo da longitudes,
            # hashes e ids (D-020, misma regla que los clones).
            compuestos = {w.slot for w in text_writes
                          if str(getattr(w.edit, "why", "")).startswith("text_ops:")}
            changed = [{"slot": i, "old_len": len(a), "new_len": len(b),
                        "old_sha256": hashlib.sha256(a).hexdigest()[:12],
                        # los slots clonados pueden contener texto del juego:
                        # nunca se vuelcan a un informe (norma de contenido)
                        "new": ("<clon del id fuente>" if i in copiados
                                and i not in escritos
                                else "<valor compuesto por text_ops>" if i in compuestos
                                else b.decode("utf-8", "replace")[:80])}
                       for i, (a, b) in enumerate(zip(slots_old, slots_new)) if a != b]
            info["pool_prefix_identical"] = prefix_ok
            info["slots_changed"] = changed
            info["slots_total"] = [len(slots_old), len(slots_new)]
            nuevos = plan.text_new_slots.get(table, set())
            expected_slots = {w.slot for w in text_writes} | copiados | nuevos
            unexpected = {c["slot"] for c in changed} - expected_slots
            growth_slots = plan.text_slot_growth.get(table, 0)
            longitud_ok = len(slots_new) == len(slots_old) + growth_slots
            if not prefix_ok or not longitud_ok or unexpected:
                res["ok"] = False
                res["errors"].append(
                    "#%d: la zona de texto no cuadra (prefijo_identico=%s slots "
                    "%d->%d (+%d esperados) inesperados=%s)"
                    % (table, prefix_ok, len(slots_old), len(slots_new),
                       growth_slots, sorted(unexpected)))
            if spec.kind == "textpool":
                # `b` solo puede cambiar en las filas declaradas (la escritura
                # la fija a 1 si el texto queda no vacio).
                flags_old = [struct.unpack_from("<I", comp_old,
                                                spec.header + r * spec.stride + 4)[0]
                             for r in range(spec.count)]
                flags_new = [struct.unpack_from("<I", comp_new,
                                                spec.header + r * spec.stride + 4)[0]
                             for r in range(spec.count)]
                ajenas = [r for r in range(spec.count)
                          if flags_old[r] != flags_new[r] and r not in expected_slots]
                info["textpool_flags_ok"] = not ajenas
                if ajenas:
                    res["ok"] = False
                    res["errors"].append(
                        "#%d: flags b cambiados fuera de lo declarado: %s"
                        % (table, ajenas[:10]))
        if not info.get("roundtrip_ok", False):
            res["ok"] = False
            res["errors"].append("#%d: el payload reempaquetado no se relee igual" % table)
        res["tables"][table] = info
    if plan.fdata_changes:
        res["fdata"] = []
        for ch in plan.fdata_changes:
            info = {"fdata": ch.rel, "entry": "0x%08x" % ch.entry.name_hash,
                    "old_size": len(ch.old_payload),
                    "new_size": len(ch.new_payload),
                    "patch": ch.patch.where(), "ok": True}
            if len(ch.new_payload) != len(ch.old_payload):
                info["ok"] = False
                res["ok"] = False
                res["errors"].append("%s 0x%08x: el g1t cambia de tamano (%d -> %d B)"
                                     % (ch.rel, ch.entry.name_hash,
                                        len(ch.old_payload), len(ch.new_payload)))
            try:
                doc = g1t.parse(ch.new_payload)
                if not doc.textures:
                    raise ValueError("sin texturas")
            except Exception as exc:  # noqa: BLE001 - se informa tal cual
                info["ok"] = False
                res["ok"] = False
                res["errors"].append("%s 0x%08x: el g1t nuevo no se relee: %s"
                                     % (ch.rel, ch.entry.name_hash, exc))
            res["fdata"].append(info)
    return res


# --------------------------------------------------------------------------
# Backup
# --------------------------------------------------------------------------

def make_backup(container: paths.Container, mod: Mod) -> str:
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    root = os.path.join(container.dir, BACKUP_DIR, stamp)
    os.makedirs(root, exist_ok=True)
    for src in (container.bin, container.idx):
        shutil.copy2(src, os.path.join(root, os.path.basename(src)))
    with open(os.path.join(root, "backup.json"), "w", encoding="utf-8") as fh:
        import json
        json.dump({"created": stamp,
                   "mod": mod.name, "mod_version": mod.version,
                   "md5": paths.container_md5(container)}, fh, indent=1)
    return root


def undo_commands(backup: str, container: paths.Container) -> list[str]:
    return ["cp %s %s" % (os.path.join(backup, name),
                          os.path.join(container.dir, name))
            for name in (paths.BIN_NAME, paths.IDX_NAME)]


# --------------------------------------------------------------------------
# Aplicacion
# --------------------------------------------------------------------------

def apply_mod(mod: Mod, container_dir: str | None = None, *, write: bool = False,
              keep_backup: bool = True, state: dict | None = None,
              romfs_dir: str | None = None) -> dict:
    """Aplica `mod`. Sin `write` no toca disco (dry-run). Devuelve el informe.

    La guarda de ruta solo se aplica cuando se va a escribir: un dry-run puede
    leer el dump original (jamás lo abre en escritura). `state` es el estado de
    runtime que consultan los tokens declarados con `source = "save"`; no se
    lee ni se escribe ningún fichero de save. `romfs_dir` es el romfs del que se
    leen los `.fdata` que toca `edit_image` (por defecto el del contenedor);
    los `.fdata` nuevos se escriben dentro de `container.dir`.
    """
    container = paths.resolve_container(container_dir)
    romfs_dir = romfs_dir or container.dir
    protegido = paths.is_protected(container.dir)
    if write:
        try:
            paths.guard_writable(container.dir)
        except PermissionError as exc:
            raise GuardError(str(exc), code="guard", where=container.dir) from None

    result: dict = {
        "mod": mod.name, "mod_version": mod.version, "manifest": mod.manifest,
        "container": container.dir, "dry_run": not write, "written": False,
        "ok": False, "issues": [], "md5_before": {}, "md5_after": {},
        "tables": [], "undo": [], "backup": None, "notes": [],
        "container_protected": protegido,
        "includes": [i.as_dict() for i in getattr(mod, "includes", [])],
    }
    if not write and protegido:
        result["notes"].append("contenedor de solo lectura (dump): ensayo, no se "
                               "escribe nunca aqui")
    md5_before = paths.container_md5(container)
    result["md5_before"] = md5_before
    result["md5_after"] = dict(md5_before)

    view = ContainerView(container)
    # Lote B: `when` se resuelve contra el payload pristino ANTES de validar
    # `expect` y de construir el plan: un parche desactivado no exige que su
    # valor anterior siga intacto (CP solo valida los parches aplicados).
    try:
        veredicto = when_mod.evaluate(mod, view, state)
    except ModError as exc:
        result["issues"] = [{"severity": "error", "code": exc.code,
                             "message": str(exc), "where": exc.where}]
        result["notes"].append("condicion no resoluble: no se escribe nada")
        return result
    effective = when_mod.effective(mod, veredicto)
    result["when"] = veredicto.as_dict()
    if getattr(effective, "grid_maps", []):
        result["notes"].append(
            "edit_map de save: %d bloque(s) con Target STGDATnn no se aplican al "
            "contenedor; se ejecutan sobre una copia del save con "
            "`pkp save edit-map`" % len(effective.grid_maps))
    for check in veredicto.checks:
        result["notes"].append(
            "when: %s -> %s = %s (esperado %s): %s"
            % (check["patch"], check["field"], check["value"],
               "/".join(check["expected"]),
               "cumple" if check["matched"] else "no cumple"))
    for where in veredicto.skipped:
        result["notes"].append("when: %s NO aplica (condicion falsa)" % where)

    rep = validate(effective, container, view=view, romfs_dir=romfs_dir)
    if not rep.ok:
        result["issues"] = [i.as_dict() for i in rep.issues]
        result["notes"].append("mod rechazado: %d error(es)" % len(rep.errors))
        return result

    if not any((effective.edits, effective.texts, effective.high_texts,
                effective.adds, effective.copies,
                getattr(effective, "text_ops", []),
                getattr(effective, "images", []), getattr(effective, "maps", []),
                getattr(effective, "loads", []))):
        result["ok"] = True
        result["notes"].append("ningun parche activo tras evaluar when: no se escribe nada")
        return result

    plan = make_plan(effective, container, view=view, romfs_dir=romfs_dir)
    if getattr(effective, "text_ops", []) and not plan.updated:
        result["ok"] = True
        result["notes"].append(
            "operaciones de texto ya aplicadas: no se escribe nada "
            "(idempotencia)")
        return result
    check = verify_plan(plan, view)
    result["tables"] = [check["tables"][t] for t in sorted(check["tables"])]
    if "fdata" in check:
        result["fdata"] = check["fdata"]
    if not check["ok"]:
        result["issues"] = [{"severity": "error", "code": "mod.verify",
                             "message": m, "where": ""} for m in check["errors"]]
        result["notes"].append("verificacion en memoria fallida: no se escribe nada")
        return result

    if not write:
        result["ok"] = True
        result["notes"].append("dry-run: no se ha escrito nada")
        return result

    # --- escritura: temporal, relectura, y solo entonces sustitucion ---------
    tmp_dir = os.path.join(container.dir, TMP_TAG + "-%d" % os.getpid())
    tmp_fdata = os.path.join(container.dir, TMP_TAG + "-fdata-%d" % os.getpid())
    os.makedirs(tmp_dir, exist_ok=True)
    tmp_idx = os.path.join(tmp_dir, paths.IDX_NAME)
    tmp_bin = os.path.join(tmp_dir, paths.BIN_NAME)
    try:
        # Los `.fdata` tocados se reempaquetan primero en temporal: si una
        # ranura no cabe no se sustituye nada, ni contenedor ni `.fdata`.
        if plan.fdata_changes:
            os.makedirs(tmp_fdata, exist_ok=True)
            for i, ch in enumerate(plan.fdata_changes):
                origen = area_edit.ruta_fdata(romfs_dir, ch.rel)
                try:
                    fdata.inject(origen, os.path.join(tmp_fdata, "%d.fdata" % i),
                                 ch.entry.name_hash, ch.new_payload, route="slot")
                except (fdata.FdataError, OSError) as exc:
                    result["issues"] = [{
                        "severity": "error", "code": "mod.fdata",
                        "message": "no se puede escribir %s 0x%08x: %s"
                                   % (ch.rel, ch.entry.name_hash, exc),
                        "where": ch.patch.where()}]
                    result["notes"].append("no se sustituye el destino")
                    return result
        write_container(container.idx, container.bin, tmp_idx, tmp_bin,
                        replace=plan.updated)
        problems = verify(tmp_idx, tmp_bin, verbose=False)
        if problems["problems"]:
            result["issues"] = [{"severity": "error", "code": "container.verify",
                                 "message": "el contenedor escrito tiene %d problemas: %s"
                                 % (len(problems["problems"]),
                                    problems["problems"][:5]), "where": tmp_dir}]
            result["notes"].append("no se sustituye el destino")
            return result

        comp = compare_payloads(container.idx, container.bin, tmp_idx, tmp_bin)
        edited = sorted(plan.updated)
        unexpected = [i for i in comp["different"] if i not in edited]
        if comp["errors"] or unexpected or comp["different_count"] != len(edited):
            result["issues"] = [{"severity": "error", "code": "mod.verify",
                                 "message": "la relectura no coincide: distintas=%s "
                                            "esperadas=%s inesperadas=%s errores=%s"
                                            % (comp["different"], edited, unexpected,
                                               comp["errors"][:5]), "where": tmp_dir}]
            result["notes"].append("no se sustituye el destino")
            return result

        # comprobacion byte a byte desde disco contra el plan
        new_entries, new_bin = read_container(tmp_idx, tmp_bin)
        disk_ok = True
        for table in edited:
            blob = unpack_entry(new_bin, new_entries[table], index=table)
            if blob != plan.updated[table]:
                disk_ok = False
                result["issues"].append({
                    "severity": "error", "code": "mod.verify",
                    "message": "#%d: el payload leido del contenedor escrito no es el "
                               "planificado" % table, "where": tmp_dir})
        if not disk_ok:
            result["notes"].append("no se sustituye el destino")
            return result

        if keep_backup:
            backup = make_backup(container, mod)
            result["backup"] = backup
            result["undo"] = undo_commands(backup, container)
        for ch in plan.fdata_changes:
            origen = area_edit.ruta_fdata(romfs_dir, ch.rel)
            destino = area_edit.ruta_fdata(container.dir, ch.rel)
            if os.path.abspath(origen) != os.path.abspath(destino):
                result["undo"].append("cp %s %s" % (origen, destino))
            else:
                result["notes"].append(
                    "%s se sustituye en sitio: para deshacer, copia ese .fdata del "
                    "dump original" % ch.rel)
        os.replace(tmp_bin, container.bin)
        os.replace(tmp_idx, container.idx)
        escrito = []
        for i, ch in enumerate(plan.fdata_changes):
            destino = area_edit.ruta_fdata(container.dir, ch.rel)
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            os.replace(os.path.join(tmp_fdata, "%d.fdata" % i), destino)
            escrito.append(ch.rel)
        if escrito:
            result["fdata_written"] = escrito
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        shutil.rmtree(tmp_fdata, ignore_errors=True)

    result["written"] = True
    result["md5_after"] = paths.container_md5(container)
    result["ok"] = True
    result["notes"].append("contenedor sustituido en la copia %s" % container.dir)
    for issue in rep.warnings:
        result["issues"].append(issue.as_dict())
    return result
