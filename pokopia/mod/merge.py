"""Composicion de dos mods (`pkp mod merge`).

Reglas (docs/ARQUITECTURA-KIT.md §4.4 y docs/MOD-FORMAT.md):

* se compone por `(table, row, offset)`, nunca por fichero;
* **solape exacto** — misma tabla, fila y offset — es **conflicto**, aunque el
  valor coincida: dos mods que declaran lo mismo no se ordenan;
* **solape parcial** de rangos en la misma fila con valores distintos es
  **conflicto**; con los mismos bytes tambien, porque el orden sigue sin estar
  definido;
* **misma fila, offsets distintos** (rangos disjuntos) se permite, con aviso;
* filas o tablas distintas conviven sin ruido.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from .. import paths, tables
from . import types as mt
from .errors import ModError, Report
from .manifest import Edit, Mod, TextEdit, load_mod
from .manifest import MANIFEST
from .toml_manifest import dumps, id_problema


@dataclass
class MergeResult:
    doc: dict | None
    report: Report = field(default_factory=Report)
    written: str | None = None

    @property
    def ok(self) -> bool:
        return self.report.ok and self.doc is not None


def _byte_range(edit: Edit) -> tuple[int, int]:
    size = mt.type_size(edit.type)
    if size is None:
        size = len(mt.encode(edit.type, edit.value))
    return edit.offset, edit.offset + size


def _slot_ordinal(edit: TextEdit) -> int:
    spec = tables.get(edit.table)
    return tables.slot_ordinal(spec, edit.id, edit.slot) if spec else -1


def check_pair(a: Mod, b: Mod, rep: Report) -> None:
    """Conflictos y avisos entre dos mods ya validados en forma."""
    for ea in a.edits:
        for eb in b.edits:
            if ea.table != eb.table or ea.row != eb.row:
                continue
            sa, sb = _byte_range(ea), _byte_range(eb)
            same_start = ea.offset == eb.offset
            overlap = sa[0] < sb[1] and sb[0] < sa[1]
            if same_start and sa == sb:
                rep.error("merge.conflict",
                          "solape exacto en #%d fila %d +%d: %s@%s y %s@%s"
                          % (ea.table, ea.row, ea.offset, a.label, ea.value,
                             b.label, eb.value))
            elif overlap:
                rep.error("merge.conflict",
                          "solape parcial en #%d fila %d: [%d,%d) de %s y [%d,%d) de %s"
                          % (ea.table, ea.row, sa[0], sa[1], a.label, sb[0], sb[1],
                             b.label))
            else:
                rep.warning("merge.same_row",
                            "misma fila #%d fila %d con offsets distintos (+%d y +%d): "
                            "se permite, revisa que no se pisen al aplicarse"
                            % (ea.table, ea.row, ea.offset, eb.offset))
    for ta in a.texts:
        for tb in b.texts:
            if ta.table != tb.table or ta.id != tb.id:
                continue
            if ta.slot == tb.slot:
                rep.error("merge.conflict",
                          "solape exacto de texto en #%d id %d slot %d: %s@%r y %s@%r"
                          % (ta.table, ta.id, ta.slot, a.label, ta.value, b.label,
                             tb.value))
            else:
                rep.warning("merge.same_row",
                            "mismo bloque de texto #%d id %d con slots distintos (%d y %d)"
                            % (ta.table, ta.id, ta.slot, tb.slot))


def _default_name(a: Mod, b: Mod) -> str:
    """Nombre del mod compuesto.

    Sale de los de entrada, pero **tiene que valer tambien como `id` de
    Modtopia**: si empieza por cifra, mide uno o lleva `.`, el `mod.toml`
    resultante se lo rechaza su loader. Por eso el punto pasa a guion y, si
    sigue sin valer, se le antepone `m-`.
    """
    base = "%s--%s" % (a.name, b.name)
    slug = re.sub(r"[^a-z0-9._-]+", "-", base.lower())
    slug = slug.strip("-.").replace(".", "-").strip("-.")[:64].strip("-.")
    if id_problema(slug):
        slug = ("m-" + slug).strip("-.")[:64].strip("-.")
    return slug if not id_problema(slug) else "merge"


#: Secciones que `compose()` no copia al manifiesto compuesto (hallazgo C del
#: informe t_b5319072 §2.7). Si cualquiera de los dos mods declara una, `merge`
#: para con `merge.<seccion>`: componerlas de verdad pide detectar solapes
#: propios de cada una (mismo `target` en `text_ops`, precedencia de `load`,
#: tokens/alias/esquema de config) y eso es M8; descartarlas en silencio con
#: `ok=True` es peor que negarse. `romfs` (merge.romfs), `add`/`copy`
#: (merge.c3) y las celdas de F19 (merge.f19) ya paran antes, con su codigo.
#: Cada entrada lleva las claves de `mod.doc` que ya cubre, para que la guarda
#: por claves de mas abajo no duplique el mismo error.
SECCIONES_NO_COMPONIBLES = (
    ("text_ops", lambda m: bool(getattr(m, "text_ops", [])), ("text_ops",)),
    ("high_texts", lambda m: bool(getattr(m, "high_texts", [])), ()),
    ("images", lambda m: bool(getattr(m, "images", [])), ("edit_image",)),
    ("maps", lambda m: bool(getattr(m, "maps", [])), ("edit_map",)),
    ("loads", lambda m: bool(getattr(m, "loads", [])), ("load",)),
    ("includes", lambda m: bool(getattr(m, "includes", [])), ("include",)),
    ("aoc", lambda m: bool(getattr(m, "aoc", [])), ("aoc",)),
    ("migrate_ids", lambda m: bool(getattr(m, "migrate_ids", [])), ("migrate_ids",)),
    ("config_schema", lambda m: bool(getattr(m, "config_schema", {})),
     ("ConfigSchema", "config")),
    ("tokens", lambda m: bool(getattr(m, "tokens", [])), ("tokens",)),
    ("token_context", lambda m: bool(getattr(m, "token_context", [])),
     ("token_context",)),
    ("aliases", lambda m: bool(getattr(m, "aliases", {})), ("alias_token_names",)),
    ("settings", lambda m: bool(getattr(getattr(m, "settings", None), "files", [])),
     ()),
)

#: Claves de `mod.doc` que `compose()` escribe en el manifiesto compuesto.
#: Cualquier otra clave presente en `a.doc` o `b.doc` (incluidas las que el kit
#: no conoce, que viajan segun docs/MOD-FORMAT.md §1 regla 6: `data`,
#: `compiled_payload`, `settings`, `hooks`...) se perderia al componer, asi que
#: `merge` para con `merge.<clave>`.
CLAVES_COMPUESTAS = frozenset((
    "mod_format", "name", "display_name", "version", "authors", "description",
    "license", "game", "requires", "edits", "text", "files", "merged_from",
))


def compose(a: Mod, b: Mod, *, name: str | None = None, version: str = "0.1.0") -> dict:
    """Documento del mod compuesto (sin escribir), en el esquema del kit."""
    authors: list[str] = []
    for mod in (a, b):
        for author in mod.authors:
            if author not in authors:
                authors.append(author)
    requires = list(a.requires)
    for item in b.requires:
        if item not in requires:
            requires.append(item)
    doc = {
        "mod_format": 1,
        "name": name or _default_name(a, b),
        "display_name": a.display_name or b.display_name,
        "version": version,
        "authors": authors or ["pkp merge"],
        "description": "composicion de %s y %s" % (a.label, b.label),
        "game": {
            "title": a.title or b.title,
            "version": a.game_version or b.game_version,
            "container_md5": dict(a.container_md5 or b.container_md5),
        },
        "requires": requires,
        "edits": [e.as_dict() for e in a.edits] + [e.as_dict() for e in b.edits],
        "text": [t.as_dict() for t in a.texts] + [t.as_dict() for t in b.texts],
        "files": list(a.files) + list(b.files),
        "merged_from": [{"name": a.name, "version": a.version},
                        {"name": b.name, "version": b.version}],
    }
    licencia = a.license or b.license
    if licencia:
        doc["license"] = licencia
    return doc


def merge_mods(path_a: str, path_b: str, out_dir: str | None = None, *,
               name: str | None = None, version: str = "0.1.0",
               container_dir: str | None = None,
               check_container: bool = True) -> MergeResult:
    """Compone dos mods. Si `out_dir` se da y no hay conflictos, escribe `mod.toml`."""
    a = load_mod(path_a)
    b = load_mod(path_b)
    rep = Report()
    rep.extend(a.report)
    rep.extend(b.report)
    if not rep.ok:
        return MergeResult(None, rep)

    # Los ficheros de overlay no se componen: `merge` produce un unico manifiesto
    # (`mod.toml`) y cada mod trae sus propios ficheros. Instalarlos por separado
    # deja el mismo resultado y `pkp mod status` avisa si dos de ellos pisan la
    # misma ruta.
    con_romfs = [mod.label for mod in (a, b) if mod.romfs]
    if con_romfs:
        rep.error("merge.romfs",
                  "%s declara ficheros en `romfs[]`: los ficheros de overlay no se "
                  "combinan, instala los dos mods en el almacen y deja que el orden de "
                  "`DM_ROMFS_OVERLAY` decida" % " y ".join(con_romfs))
        return MergeResult(None, rep)

    # F19-C3 decide como se crece una tabla, no como se componen dos crecimientos.
    # Callar y descartar las claves seria peor que parar: M8 las compondra.
    if any(getattr(mod, "adds", []) or getattr(mod, "copies", []) for mod in (a, b)):
        rep.error("merge.c3",
                  "uno de los mods declara `add`/`copy`: la composicion de filas "
                  "nuevas no esta definida en F19-C3 (hito M8); no se descartan "
                  "silenciosamente")
        return MergeResult(None, rep)

    # M0: la seccion de celdas de F19 (`contract`, `[[set]]`, `[[add]]`) viaja en
    # el mismo manifiesto, pero componerla entre dos mods es M8 (`PLAN-1.0.md`):
    # aqui se escribirian solo las de un lado. Se para en vez de perderlas.
    # `add` ya lo cubre `merge.c3` arriba (M3 lo parsea); queda para el resto.
    con_celdas = [mod.label for mod in (a, b)
                  if "contract" in mod.doc or "set" in mod.doc or "add" in mod.doc]
    if con_celdas:
        rep.error("merge.f19",
                  "%s declara celdas (F19): componerlas entre mods es M8, por "
                  "ahora merge no puede escribirlas sin dejar unas fuera"
                  % " y ".join(con_celdas))
        return MergeResult(None, rep)

    # Hallazgo C (t_b5319072 §2.7): `compose()` solo escribe `edits`, `text` y
    # `files`. Cualquier otra seccion se perdia en silencio con `ok=True`; se
    # para aqui, despues de las guardas de arriba para que los mods actuales
    # sigan recibiendo su codigo (merge.romfs / merge.c3 / merge.f19).
    por_clave: dict[str, list[str]] = {}
    claves_cubiertas: set[str] = set()
    for clave, tiene, claves_doc in SECCIONES_NO_COMPONIBLES:
        quien = [mod.label for mod in (a, b) if tiene(mod)]
        if quien:
            por_clave[clave] = quien
            claves_cubiertas.update(claves_doc)
    # Guarda por claves del documento: `load_mod` avisa (o calla) de claves que
    # no parsea, pero `compose()` construye el doc desde cero y las borraria
    # con `ok=True`. `data`, `compiled_payload`, `hooks`, `settings` y cualquier
    # clave desconocida paran aqui con `merge.<clave>`.
    for mod in (a, b):
        for clave, valor in mod.doc.items():
            if clave in CLAVES_COMPUESTAS or clave in claves_cubiertas:
                continue
            if valor is None or valor == [] or valor == {} or valor == "":
                continue
            quien = por_clave.setdefault(clave, [])
            if mod.label not in quien:
                quien.append(mod.label)
    for clave, quien in por_clave.items():
        rep.error("merge.%s" % clave,
                  "%s declara `%s`: merge no compone esa seccion y no la "
                  "descarta en silencio (componerla es M8)"
                  % (" y ".join(quien), clave))
    if por_clave:
        return MergeResult(None, rep)

    if a.license and b.license and a.license != b.license:
        rep.error("merge.license",
                  "los dos mods declaran licencias distintas (%s y %s): el "
                  "compuesto no puede llevar las dos" % (a.license, b.license))
        return MergeResult(None, rep)

    if a.container_md5 and b.container_md5 and a.container_md5 != b.container_md5:
        rep.error("merge.container_md5",
                  "los dos mods declaran contenedores distintos: %s y %s"
                  % (a.container_md5, b.container_md5))
        return MergeResult(None, rep)

    if check_container:
        container = paths.resolve_container(container_dir, must_exist=False)
        if os.path.isfile(container.idx):
            from .manifest import check_container_identity
            check_container_identity(a, container, rep)
            check_container_identity(b, container, rep)
            if not rep.ok:
                return MergeResult(None, rep)

    check_pair(a, b, rep)
    if not rep.ok:
        return MergeResult(None, rep)

    doc = compose(a, b, name=name, version=version)
    result = MergeResult(doc, rep)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        target = os.path.join(out_dir, MANIFEST)
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(dumps(doc))
        result.written = target
    return result
