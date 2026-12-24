"""Carga y validacion del manifiesto (contrato: docs/MOD-FORMAT.md).

El formato **adoptado** es `mod.toml`, el de Modtopia (`D-025`; puente `D-028`,
camino b): el kit lo lee y lo escribe. `mod.json` se sigue leyendo como
**legado** y los mods que ya existen cargan igual que antes; quien quiera ver
que un paquete no esta en el formato adoptado lo ve en `pkp mod validate`, que
avisa (spec F21 §3, codigo `mod.legacy_manifest`). El mapeo entre los dos vive
en `pokopia/mod/toml_manifest.py`, una sola vez, y no hay ningun campo que
solo exista en uno de los dos.

El contrato es el de `docs/ARQUITECTURA-KIT.md` §4:

    mod_format, name, version, authors, game{title, version, container_md5},
    requires[], edits[{table,row,offset,type,expect,value,why}],
    text[{table,id,slot,expect_sha256|expect,value,why}], files[{path,sha256}],
    romfs[{path,file,why,size,sha256,original_sha256}]

`romfs[]` es la seccion que hace instalable un mod: cada entrada dice que fichero
del romfs sustituye (`path`), con que fichero del mod (`file`) y cual era el
original (`original_sha256`, para poder demostrar que al desinstalar vuelve). Ver
docs/MOD-OVERLAY.es.md §3 y docs/MOD-FORMAT.md §11.

`expect` y `why` son obligatorios en toda edicion de bytes. En las ediciones de
texto el `expect` es **o** `expect_sha256` **o** `expect` (texto en claro), nunca
los dos: el sha256 del bloque es la forma publicable, porque identifica el bloque
sin escribir su contenido (docs/MOD-FORMAT.md §3.1). Aqui no se aplica nada:
solo se lee, se comprueba la forma y —si se pasa el contenedor— los rangos, el
`container_md5` y el `expect` contra los bytes reales.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import struct
from dataclasses import dataclass, field

from .. import paths, tables
from ..container import read_container, unpack_entry
from . import fields
from . import types as mt
from .addcopy import Add, Copy, parse_adds, parse_copies, validate_adds, validate_copies
from .aoc import AocMap, parse_aoc
from . import area_edit
from .area_edit import ImagePatch, MapPatch, parse_image_patches, parse_map_patches
from .editmap_save import GridPatch, parse_grid_patches, validate_grid_patches
from .config_i18n import PackSettings, check_tokens, load_settings, parse_schema
from .errors import ModError, Report
from .include import Include, expand_includes, validar_when
from . import textops
from .load import Load, parse_loads, resolve_loads, validar_loads
from .migrate_ids import Migration, parse_migrate_ids
from .when import (Token, parse_aliases, parse_context, parse_tokens,
                   parse_update, parse_when)

MOD_FORMAT = 1
#: SPDX unico del kit (PEP 639, `pyproject.toml`; texto en LICENSE). Es lo que
#: escriben `pkp mod new` y `pkp mod example` en `license` del mod.toml: Modtopia
#: lo lee en `mt_manifest.c:140` y el hub de Recompia lo exige.
LICENSE_SPDX = "GPL-3.0-or-later"
#: Manifiesto adoptado (`D-025`) y manifiesto legado (`D-028`, camino b).
#: Se lee el que haya en la carpeta, con preferencia por el adoptado; se
#: **escribe** siempre el adoptado.
MANIFEST = "mod.toml"
LEGACY_MANIFEST = "mod.json"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
HEX32_RE = re.compile(r"^[0-9a-f]{32}$")
#: sha256 del bloque de texto: 64 hex en minusculas, sin prefijo ni espacios.
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
CONFIDENCES = ("verified", "inference", "guess")
REQUIRED_MD5_KEYS = (paths.BIN_NAME, paths.IDX_NAME)


# --------------------------------------------------------------------------
# Estructuras
# --------------------------------------------------------------------------

@dataclass
class Edit:
    """Una escritura de bytes declarada: `table[row + offset] = value`."""

    table: int
    row: int
    offset: int
    type: str
    expect: str
    value: str
    why: str
    confidence: str = "verified"
    note: str = ""
    index: int = 0
    #: `set` del contrato F19 se normaliza a `Edit` para reutilizar plan,
    #: validación y composición; se conserva la procedencia en los mensajes.
    origin: str = "edits"
    #: F19 `[[set]]` no exige `expect`: el byte original se toma del
    #: contenedor al aplicar, igual que hace `[[text]]` de alto nivel.
    auto_expect: bool = False
    #: Lote B: condiciones declarativas sobre celdas medidas del contenedor.
    when: dict[str, list[str]] = field(default_factory=dict)
    #: Lote I: velocidad de reevaluación (CP `Update`).
    update: tuple[str, ...] = ("OnDayStart",)

    @property
    def size(self) -> int | None:
        return mt.type_size(self.type)

    def where(self) -> str:
        return "%s[%d] #%d fila %d +%d %s" % (self.origin, self.index, self.table,
                                               self.row, self.offset, self.type)

    def as_dict(self) -> dict:
        out = {"table": self.table, "row": self.row, "offset": self.offset,
               "type": self.type, "expect": self.expect, "value": self.value,
               "why": self.why}
        if self.confidence != "verified":
            out["confidence"] = self.confidence
        if self.note:
            out["note"] = self.note
        if self.when:
            out["when"] = {k: list(v) for k, v in self.when.items()}
        if self.update != ("OnDayStart",):
            out["update"] = ", ".join(self.update)
        return out


@dataclass
class TextEdit:
    """Una escritura de texto declarada: `table[id, slot] = value`.

    `expect_sha256` y `expect` son excluyentes y uno de los dos es obligatorio.
    El hash es el del **bloque de 6 slots** del id, no el del slot suelto
    (criterio fijado en docs/MOD-FORMAT.md §3.1): un solo hash cubre el bloque
    entero y se calcula sin escribir ni una letra del juego.
    """

    table: int
    id: int
    value: str
    why: str
    expect: str = ""
    expect_sha256: str = ""
    slot: int = tables.SINGULAR_SLOT
    confidence: str = "verified"
    note: str = ""
    index: int = 0
    when: dict[str, list[str]] = field(default_factory=dict)
    update: tuple[str, ...] = ("OnDayStart",)

    @property
    def uses_hash(self) -> bool:
        """El `expect` de esta edicion es un sha256 de bloque (no texto)."""
        return bool(self.expect_sha256)

    def where(self) -> str:
        return "text[%d] #%d id %d slot %d" % (self.index, self.table, self.id,
                                               self.slot)

    def as_dict(self) -> dict:
        out: dict[str, object] = {"table": self.table, "id": self.id, "slot": self.slot}
        if self.uses_hash:
            out["expect_sha256"] = self.expect_sha256
        else:
            out["expect"] = self.expect
        out["value"] = self.value
        out["why"] = self.why
        if self.confidence != "verified":
            out["confidence"] = self.confidence
        if self.note:
            out["note"] = self.note
        if self.when:
            out["when"] = {k: list(v) for k, v in self.when.items()}
        if self.update != ("OnDayStart",):
            out["update"] = ", ".join(self.update)
        return out


@dataclass
class HighLevelText:
    """`[[text]]` declarativo de F19 §3: `id`, `langs`, `singular`, `plural`.

    A diferencia de `TextEdit`, no nombra tabla, slot ni `expect`: el id se
    resuelve contra las tablas de nombres (`nombres.TEXT_TABLES`) y los slots
    son los de la spec (`+0` singular, `+2` plural). Si el id ya existe se
    reescribe solo en los idiomas declarados (F19-C6); si es el siguiente
    libre, crece el `count` de las nueve tablas y se dejan vacios los idiomas
    no declarados (F19 §3.5).
    """

    id: int
    langs: list[str]
    singular: str
    plural: str
    why: str
    index: int = 0

    def where(self) -> str:
        return "text[%d] id %d (alto nivel)" % (self.index, self.id)

    def as_dict(self) -> dict:
        return {"id": self.id, "langs": list(self.langs),
                "singular": self.singular, "plural": self.plural,
                "why": self.why}


def high_text_slots(text: HighLevelText) -> list[tuple[int, str]]:
    """Slots que esta declaracion escribe realmente: `(ordinal, valor)`.

    Una cadena vacia significa «no escribir este slot»: en japones, por
    ejemplo, no hay plural y borrarlo seria inventar contenido.
    """
    out: list[tuple[int, str]] = []
    if text.singular:
        out.append((tables.SINGULAR_SLOT, text.singular))
    if text.plural:
        out.append((tables.PLURAL_SLOT, text.plural))
    return out


@dataclass
class RomfsFile:
    """Un fichero que el mod pone en el overlay: sustituye `path` del romfs.

    `path` y `file` son rutas relativas con `/`. `size`/`sha256` los rellena
    `pkp mod pack` (si vienen, se comprueban antes de instalar) y
    `original_sha256` es el hash de lo que el `RomFS.img` sirve hoy en `path`:
    sin el no se puede demostrar que al desinstalar vuelve el original.
    """

    path: str
    file: str
    why: str
    size: int | None = None
    sha256: str = ""
    original_sha256: str | None = None

    def where(self) -> str:
        return "romfs[%s]" % self.path

    def as_dict(self) -> dict:
        out: dict[str, object] = {"path": self.path, "file": self.file, "why": self.why}
        if self.size is not None:
            out["size"] = self.size
        if self.sha256:
            out["sha256"] = self.sha256
        if self.original_sha256:
            out["original_sha256"] = self.original_sha256
        return out


@dataclass
class Mod:
    path: str                      # carpeta del mod
    manifest: str                  # ruta del manifiesto (mod.toml o mod.json legado)
    doc: dict
    mod_format: int = 0            # version del formato declarada (0 = ausente/ilegible)
    name: str = ""
    display_name: str = ""         # `name` de Modtopia si difiere del `id`
    version: str = ""
    authors: list[str] = field(default_factory=list)
    description: str = ""
    license: str = ""
    title: str = ""
    game_version: str = ""
    container_md5: dict[str, str] = field(default_factory=dict)
    requires: list = field(default_factory=list)
    edits: list[Edit] = field(default_factory=list)
    texts: list[TextEdit] = field(default_factory=list)
    text_ops: list[textops.TextOp] = field(default_factory=list)
    high_texts: list[HighLevelText] = field(default_factory=list)
    files: list[dict] = field(default_factory=list)
    romfs: list[RomfsFile] = field(default_factory=list)
    aoc: list[AocMap] = field(default_factory=list)  # Lote Q: mapas nuevos vía [[aoc]]
    adds: list[Add] = field(default_factory=list)
    copies: list[Copy] = field(default_factory=list)
    tokens: list[Token] = field(default_factory=list)  # Lote B: When sobre campos medidos
    includes: list[Include] = field(default_factory=list)  # Lote G: [[include]]
    token_context: list = field(default_factory=list)  # Lote I: categorías CP declaradas
    aliases: dict[str, str] = field(default_factory=dict)  # Lote I: AliasTokenNames
    images: list[ImagePatch] = field(default_factory=list)  # Lote K: EditImage
    maps: list[MapPatch] = field(default_factory=list)      # Lote K: EditMap
    #: Lote P: `[[edit_map]]` con `Target = "STGDATnn"` (rejilla del save).
    grid_maps: list[GridPatch] = field(default_factory=list)
    loads: list[Load] = field(default_factory=list)         # Lote M: [[load]]
    #: Lector del mod (carpeta o .pkmod) para los PNG de `[[edit_image]]`.
    leer: object = field(default=None, repr=False, compare=False)
    config_schema: dict = field(default_factory=dict)  # Lote C: ConfigSchema
    migrate_ids: list[Migration] = field(default_factory=list)  # Lote J: Items del save
    settings: PackSettings = field(default_factory=PackSettings)  # config.json + i18n
    report: Report = field(default_factory=Report)

    @property
    def label(self) -> str:
        return "%s@%s" % (self.name or os.path.basename(self.path), self.version or "?")


# --------------------------------------------------------------------------
# Carga
# --------------------------------------------------------------------------

def find_manifest(path: str) -> str:
    """Manifiesto de `path`: en una carpeta manda el adoptado, luego el legado."""
    target = os.path.abspath(os.path.expanduser(path))
    if os.path.isdir(target):
        for name in (MANIFEST, LEGACY_MANIFEST):
            candidate = os.path.join(target, name)
            if os.path.isfile(candidate):
                return candidate
        raise ModError("no hay %s ni %s en %s" % (MANIFEST, LEGACY_MANIFEST, target),
                       code="io", where=path)
    if os.path.isfile(target):
        return target
    raise ModError("no existe %s" % target, code="io", where=path)


def _str_field(doc: dict, key: str, report: Report, *, required=True,
               default="") -> str:
    if key not in doc:
        if required:
            report.error("schema.%s" % key, "campo obligatorio que falta: %r" % key)
        return default
    value = doc[key]
    if not isinstance(value, str):
        report.error("schema.%s" % key, "%r debe ser cadena, es %s"
                     % (key, type(value).__name__))
        return default
    if required and not value.strip():
        report.error("schema.%s" % key, "%r no puede estar vacio" % key)
    return value


def _int_field(doc: dict, key: str, report: Report, where: str) -> int:
    if key not in doc:
        report.error("schema.missing", "falta %r" % key, where)
        return 0
    value = doc[key]
    if isinstance(value, bool) or not isinstance(value, int):
        report.error("schema.type", "%s: %r debe ser entero, es %r"
                     % (where, key, value), where)
        return 0
    if value < 0:
        report.error("schema.range", "%s: %r no puede ser negativo (%d)"
                     % (where, key, value), where)
        return 0
    return value


def load_mod(path: str) -> Mod:
    """Lee un mod (carpeta, `mod.toml` o `mod.json` legado) con su informe.

    En una carpeta manda `mod.toml`; si no hay, se lee `mod.json`, que sigue
    cargando igual que antes del puente `D-028`.
    """
    manifest = find_manifest(path)
    try:
        with open(manifest, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        raise ModError("no se pudo leer %s: %s" % (manifest, exc),
                       code="io", where=path) from None
    if manifest.lower().endswith(".toml"):
        from .toml_manifest import loads
        doc = loads(text, manifest)
    else:
        try:
            doc = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ModError("JSON invalido en %s: %s (linea %d, columna %d)"
                           % (manifest, exc.msg, exc.lineno, exc.colno),
                           code="json", where=path) from None
        if not isinstance(doc, dict):
            raise ModError("%s: la raiz debe ser un objeto JSON, es %s"
                           % (manifest, type(doc).__name__), code="json", where=path)
    return parse_mod(doc, manifest)


def parse_mod(doc: dict, manifest: str, *, leer=None,
              settings_path: str | None = None) -> Mod:
    """Documento en crudo (TOML o JSON ya leido) -> `Mod` con `report`.

    `leer` es el lector de esquemas `tables/<id>.toml` para los `[[set]]` por
    `field`: una carpeta lo da `load_mod` y un `.pkmod` lo da `Origen`.
    """
    from .toml_manifest import from_toml, id_problema

    mod = Mod(path=os.path.dirname(os.path.abspath(manifest)), manifest=manifest, doc=doc)
    rep = mod.report
    es_toml = manifest.lower().endswith(".toml")
    if es_toml:
        doc = from_toml(doc)
        mod.doc = doc

    # Union de las dos ramas: M0 aporta `display_name` (el `name` de Modtopia
    # cuando difiere del `id`), M3 aporta las operaciones `add`/`copy`.
    known_keys = {"mod_format", "name", "display_name", "version", "authors",
                  "description", "license", "game", "requires", "edits", "text",
                  "files", "romfs", "merged_from", "add", "copy", "data",
                  "contract", "set", "tokens", "token_context", "aoc",
                  "alias_token_names", "config", "ConfigSchema",
                  "migrate_ids", "include", "text_ops",
                  "compiled_payload", "edit_image", "edit_map", "load"}
    for key in doc:
        if key not in known_keys:
            rep.warning("schema.unknown_key", "clave desconocida ignorada: %r" % key)

    fmt = doc.get("mod_format")
    mod.mod_format = fmt if isinstance(fmt, int) and not isinstance(fmt, bool) else 0
    if fmt is None:
        rep.error("schema.mod_format", "falta 'mod_format' (debe ser %d)" % MOD_FORMAT)
    elif fmt != MOD_FORMAT:
        rep.error("schema.mod_format", "'mod_format' es %r y esta version del kit "
                                      "solo entiende %d" % (fmt, MOD_FORMAT))

    if es_toml and not (isinstance(doc.get("name"), str) and doc["name"].strip()):
        # En `mod.toml` el identificador se escribe `id`: decirle al autor
        # "falta 'name'" le haria corregir el campo equivocado.
        rep.error("schema.id", "falta 'id' (o esta vacio): en mod.toml el "
                               "identificador es `id` y Modtopia lo exige con "
                               "2-64 caracteres (mt_manifest.c:149-156)", "id")
        mod.name = ""
    else:
        mod.name = _str_field(doc, "name", rep)
    mod.display_name = _str_field(doc, "display_name", rep, required=False)
    if mod.name and not NAME_RE.match(mod.name):
        rep.error("schema.name", "'name' debe cumplir %s (minusculas, digitos, . _ -)"
                  % NAME_RE.pattern)
    elif es_toml and mod.name:
        # Regla de Modtopia, aparte de la del kit: un `id` que su loader rechace
        # hace que el paquete no le sirva a nadie, aunque a nosotros nos cargue.
        motivo = id_problema(mod.name)
        if motivo:
            rep.error("schema.id", motivo, "id")
    mod.version = _str_field(doc, "version", rep)
    if mod.version and not re.match(r"^\d+\.\d+\.\d+", mod.version):
        rep.warning("schema.version", "'version' %r no parece semver (x.y.z)"
                    % mod.version)
    mod.description = _str_field(doc, "description", rep, required=False)
    mod.license = _str_field(doc, "license", rep, required=False)

    authors = doc.get("authors")
    if authors is None:
        rep.error("schema.authors", "falta 'authors' (lista, aunque sea vacia)")
    elif not isinstance(authors, list) or not all(isinstance(a, str) for a in authors):
        rep.error("schema.authors", "'authors' debe ser una lista de cadenas")
    else:
        mod.authors = list(authors)
        if not authors:
            rep.warning("schema.authors", "'authors' esta vacio")

    _parse_game(mod, doc, rep)
    _parse_requires(mod, doc, rep)
    lector = leer or fields.desde_carpeta(mod.path)
    # Lote G: los `[[include]]` se expanden sobre una COPIA del documento.
    # `mod.doc` sigue siendo el manifiesto declarado, para que `pack` no
    # duplique los parches al reescribirlo en el .pkmod.
    mod.includes, ampliado = expand_includes(doc, rep, lector)
    # Lote B: los tokens se parsean primero para que `when` pueda comprobar
    # que nombra una celda declarada, no un nombre inventado. Los tokens
    # incluidos cuentan también (action-include.md: se comportan como pegados).
    mod.tokens = parse_tokens(ampliado, rep)
    nombres_tokens = {t.name.casefold() for t in mod.tokens}
    # Lote I: el contexto declara tokens con categoría CP y cita de origen;
    # los alias amplían los nombres admitidos en `when`. Se lee el documento
    # ampliado para que los `[[include]]` también aporten contexto y alias.
    mod.token_context = parse_context(ampliado, rep, nombres_tokens)
    nombres_tokens |= {t.name.casefold() for t in mod.token_context}
    cfg_doc = (ampliado.get("ConfigSchema") if "ConfigSchema" in ampliado
               else ampliado.get("config"))
    cfg_keys = cfg_doc.keys() if isinstance(cfg_doc, dict) else ()
    mod.aliases = parse_aliases(ampliado, rep, cfg_keys)
    nombres_tokens |= set(mod.aliases)
    # Lote G: `when` de un include solo puede nombrar tokens declarados; los
    # alias del lote I cuentan como nombres declarados.
    validar_when(mod.includes, rep, nombres_tokens)
    # Lote A: `[[set]]` se normaliza a `Edit`; Lote B: `when` se valida contra
    # los tokens ya declarados.
    _parse_edits(mod, ampliado, rep, nombres_tokens)
    mod.leer = lector
    _parse_sets(mod, ampliado, rep, leer=mod.leer)
    mod.images = parse_image_patches(ampliado, rep)
    mod.maps = parse_map_patches(ampliado, rep)
    mod.grid_maps = parse_grid_patches(ampliado, rep)
    _parse_texts(mod, ampliado, rep, nombres_tokens)
    _parse_textops(mod, ampliado, rep)
    _parse_files(mod, ampliado, rep)
    _parse_romfs(mod, ampliado, rep)
    mod.aoc = parse_aoc(ampliado, rep)
    mod.adds = parse_adds(ampliado, rep)
    mod.copies = parse_copies(ampliado, rep)
    # Lote J: solo `Items` tiene anclaje medido; los otros tipos se rechazan aqui.
    # Los `[[include]]` también pueden aportar migraciones.
    mod.migrate_ids = parse_migrate_ids(ampliado.get("migrate_ids"), rep)
    # Lote M: `Load` se parsea sobre el manifiesto ampliado; su `When` se valida
    # con los mismos nombres de token que el resto de parches declarativos.
    mod.loads = parse_loads(ampliado, rep)
    validar_loads(mod.loads, rep, nombres_tokens)

    # Lote C: el esquema vive en el manifiesto (nombre de CP `ConfigSchema`,
    # alias `config` del formato JSON), pero los valores del jugador y las
    # traducciones viven en ficheros del pack, no en el manifiesto.
    if "ConfigSchema" in doc and "config" in doc:
        rep.error("config.schema", "declara ConfigSchema y config a la vez: usa uno")
    mod.config_schema = parse_schema(
        doc.get("ConfigSchema") if "ConfigSchema" in doc else doc.get("config"), rep)
    mod.settings = load_settings(settings_path or mod.path, rep, mod.config_schema)
    check_tokens(mod, rep)

    if not mod.edits and not mod.texts and not mod.text_ops \
            and not mod.high_texts and not mod.adds and not mod.copies \
            and not mod.romfs and not mod.aoc and not mod.migrate_ids \
            and not mod.images and not mod.maps and not mod.loads \
            and not getattr(mod, "grid_maps", []):
        rep.warning("mod.empty", "el mod no declara ninguna edicion: no hace nada")
    return mod


def _parse_game(mod: Mod, doc: dict, rep: Report) -> None:
    game = doc.get("game")
    if game is None:
        rep.error("schema.game", "falta 'game' con title, version y container_md5")
        return
    if not isinstance(game, dict):
        rep.error("schema.game", "'game' debe ser un objeto")
        return
    mod.title = _str_field(game, "title", rep)
    mod.game_version = _str_field(game, "version", rep)
    md5s = game.get("container_md5")
    if md5s is None:
        rep.error("schema.game.container_md5",
                  "falta 'game.container_md5' (no se aplica un mod sin el md5 del "
                  "contenedor para el que se escribio)")
        return
    if not isinstance(md5s, dict):
        rep.error("schema.game.container_md5", "'container_md5' debe ser un objeto")
        return
    for key in REQUIRED_MD5_KEYS:
        value = md5s.get(key)
        if value is None:
            rep.error("schema.game.container_md5", "falta el md5 de %s" % key)
            continue
        if not isinstance(value, str) or not HEX32_RE.match(value.lower()):
            rep.error("schema.game.container_md5",
                      "md5 de %s debe ser 32 caracteres hex, es %r" % (key, value))
            continue
        mod.container_md5[key] = value.lower()
    extra = set(md5s) - set(REQUIRED_MD5_KEYS)
    if extra:
        rep.warning("schema.game.container_md5",
                    "claves de md5 desconocidas: %s" % ", ".join(sorted(extra)))


def _parse_requires(mod: Mod, doc: dict, rep: Report) -> None:
    requires = doc.get("requires", [])
    if not isinstance(requires, list):
        rep.error("schema.requires", "'requires' debe ser una lista")
        return
    for i, item in enumerate(requires):
        if not isinstance(item, (str, dict)):
            rep.error("schema.requires", "requires[%d] debe ser cadena u objeto" % i)
    mod.requires = list(requires)


def _parse_common(mod: Mod, raw: dict, rep: Report, where: str) -> tuple[str, str, str]:
    why = _str_field(raw, "why", rep)
    if not why.strip():
        rep.error("schema.why", "'why' es obligatorio y no puede estar vacio "
                                "(que campo crees que tocas)", where)
    confidence = raw.get("confidence", "verified")
    if confidence not in CONFIDENCES:
        rep.error("schema.confidence", "'confidence' debe ser uno de %s, es %r"
                  % (", ".join(CONFIDENCES), confidence), where)
        confidence = "guess"
    if confidence == "guess":
        rep.warning("mod.confidence_guess",
                    "confidence=guess — campo sin esquema que lo respalde", where)
    note = raw.get("note", "")
    if note and not isinstance(note, str):
        rep.error("schema.note", "'note' debe ser cadena", where)
        note = ""
    return why, confidence, note


def _parse_edits(mod: Mod, doc: dict, rep: Report,
                 nombres_tokens: set[str] | None = None) -> None:
    edits = doc.get("edits", [])
    if not isinstance(edits, list):
        rep.error("schema.edits", "'edits' debe ser una lista")
        return
    for i, raw in enumerate(edits):
        where = "edits[%d]" % i
        if not isinstance(raw, dict):
            rep.error("schema.edits", "debe ser un objeto", where)
            continue
        table = _int_field(raw, "table", rep, where)
        row = _int_field(raw, "row", rep, where)
        offset = _int_field(raw, "offset", rep, where)
        typ = raw.get("type")
        if not isinstance(typ, str) or typ not in mt.TYPES:
            rep.error("schema.type", "'type' debe ser uno de %s, es %r"
                      % (", ".join(mt.TYPES), typ), where)
            continue
        expect = raw.get("expect")
        if expect is None:
            rep.error("schema.expect", "'expect' es obligatorio (que habia antes)", where)
            continue
        if "value" not in raw:
            rep.error("schema.value", "falta 'value'", where)
            continue
        why, confidence, note = _parse_common(mod, raw, rep, where)
        try:
            mt.encode(typ, expect)
            mt.encode(typ, raw["value"])
        except mt.TypeError_ as exc:
            rep.error("schema.value", str(exc), where)
            continue
        edit = Edit(table=table, row=row, offset=offset, type=typ,
                    expect=expect if isinstance(expect, str) else str(expect),
                    value=raw["value"] if isinstance(raw["value"], str) else str(raw["value"]),
                    why=why, confidence=confidence, note=note, index=i,
                    when=parse_when(raw.get("when"), rep, where,
                                    nombres_tokens or set()),
                    update=parse_update(raw.get("update"), rep, where))
        spec = tables.get(table)
        if spec is None:
            rep.warning("mod.unknown_table",
                        "la tabla #%d no tiene geometria declarada; solo se "
                        "comprobara offset+len contra el tamano del payload" % table,
                        where)
        elif spec.kind in ("text", "textpool"):
            rep.warning("mod.edit_in_text_table",
                        "la tabla #%d es de texto; una edicion de bytes en su zona "
                        "de registros no tiene esquema" % table, where)
        else:
            size = mt.type_size(typ)
            if size is not None and offset + size > spec.stride:
                rep.error("schema.range",
                          "offset %d + %d B se sale del stride de %d B de la tabla #%d"
                          % (offset, size, spec.stride, table), where)
                continue
            if row >= spec.count:
                rep.error("schema.range", "fila %d fuera de rango (0..%d) de #%d"
                          % (row, spec.count - 1, table), where)
                continue
        mod.edits.append(edit)


def _parse_sets(mod: Mod, doc: dict, rep: Report, *, leer) -> None:
    """Normaliza `[[set]]` del contrato F19 a `Edit` del kit.

    No hay un segundo plan de escritura: las celdas F19 viajan por el mismo
    `apply`, `validate`, `merge` y `doctor` que `edits[]`. La dirección puede
    venir de `offset` o de `field` + `tables/<id>.toml` (SPEC F19 §3).
    """
    sets = doc.get("set", [])
    if not isinstance(sets, list):
        rep.error("schema.set", "'set' debe ser una lista")
        return
    for i, raw in enumerate(sets):
        where = "set[%d]" % i
        if not isinstance(raw, dict):
            rep.error("schema.set", "debe ser un objeto", where)
            continue
        table = _int_field(raw, "table", rep, where)
        row = _int_field(raw, "row", rep, where)
        campo = raw.get("field")
        typ = raw.get("type")
        nota = raw.get("note", "") if isinstance(raw.get("note", ""), str) else ""
        if campo is not None:
            if not isinstance(campo, str) or not campo.strip():
                rep.error("schema.set.field", "'field' debe ser un nombre", where)
                continue
            try:
                esquema = fields.resolver(leer, table, campo)
            except ModError as exc:
                rep.error("schema.set.field", str(exc), where)
                continue
            offset = esquema.get("offset")
            if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
                rep.error("schema.set.field",
                          "tables/%d.toml: el campo %r no declara un 'offset' entero"
                          % (table, campo), where)
                continue
            typ = esquema.get("type", typ)
            nota = nota or ("campo %s" % campo)
        else:
            offset = _int_field(raw, "offset", rep, where)
        if not isinstance(typ, str) or typ not in mt.TYPES:
            rep.error("schema.type", "'type' debe ser uno de %s, es %r"
                      % (", ".join(mt.TYPES), typ), where)
            continue
        if "value" not in raw:
            rep.error("schema.value", "falta 'value'", where)
            continue
        expect = raw.get("expect")
        auto_expect = expect is None
        try:
            mt.encode(typ, raw["value"])
            if not auto_expect:
                mt.encode(typ, expect)
        except mt.TypeError_ as exc:
            rep.error("schema.value", str(exc), where)
            continue
        why = raw.get("why")
        if not isinstance(why, str) or not why.strip():
            why = "edición declarativa F19-C3"
        confidence = raw.get("confidence", "verified")
        if confidence not in CONFIDENCES:
            rep.error("schema.confidence", "confidence %r no es uno de %s"
                      % (confidence, ", ".join(CONFIDENCES)), where)
            continue
        edit = Edit(table=table, row=row, offset=offset, type=typ,
                    expect="" if auto_expect else (
                        expect if isinstance(expect, str) else str(expect)),
                    value=raw["value"] if isinstance(raw["value"], str)
                    else str(raw["value"]),
                    why=why, confidence=confidence, note=nota, index=i,
                    origin="set", auto_expect=auto_expect)
        # La geometría la comprueba `f21_validate` (con fichero:línea) cuando
        # hay `contract`, y `apply` contra el payload real. No se emite aquí
        # un segundo error ni se descarta la celda: `doctor` necesita verla.
        spec = tables.get(table)
        if spec is None:
            rep.warning("mod.unknown_table",
                        "la tabla #%d no tiene geometria declarada; solo se "
                        "comprobara offset+len contra el tamano del payload" % table,
                        where)
        elif spec.kind in ("text", "textpool"):
            rep.warning("mod.edit_in_text_table",
                        "la tabla #%d es de texto; una edicion de bytes en su zona "
                        "de registros no tiene esquema" % table, where)
        mod.edits.append(edit)


def _es_texto_alto_nivel(raw: dict) -> bool:
    """`[[text]]` de F19 §3 (`langs`/`singular`/`plural`), frente al explicito.

    La forma explicita (`table`/`expect_sha256`/`value`) no lleva ninguna de
    estas tres claves; si aparecen mezcladas se reporta el error una sola vez,
    en `_parse_high_text`, en vez de adivinar cual de las dos se quiso.
    """
    return any(key in raw for key in ("langs", "singular", "plural"))


def _parse_high_text(raw: dict, mod: Mod, rep: Report, where: str, index: int) -> None:
    """Parsea `id/langs/singular/plural` sin tocar la forma explicita."""
    mezcla = [key for key in ("table", "slot", "value", "expect", "expect_sha256")
              if key in raw]
    if mezcla:
        rep.error("schema.text.form",
                  "forma de texto mixta: la declaracion de alto nivel no admite %s; "
                  "usa id/langs/singular/plural O table/slot/expect/value"
                  % ", ".join(mezcla), where)
        return
    text_id = _int_field(raw, "id", rep, where)
    if text_id < tables.TEXT_FIRST_ID:
        rep.error("schema.text.id",
                  "'id' de texto debe ser >= %d (docs/SPEC-NAMES.md §6)"
                  % tables.TEXT_FIRST_ID, where)
        return
    langs = raw.get("langs")
    if (not isinstance(langs, (list, tuple)) or not langs
            or not all(isinstance(x, str) and x for x in langs)):
        rep.error("schema.text.langs", "'langs' debe ser una lista de idiomas", where)
        return
    langs = list(langs)
    for lang in langs:
        if lang not in tables.NAMES_LANGS:
            rep.error("schema.text.langs",
                      "el idioma %r no tiene tabla de nombres declarada (hay: %s)"
                      % (lang, ", ".join(tables.NAMES_LANGS)), where)
    singular = raw.get("singular", "")
    plural = raw.get("plural", "")
    for key, value in (("singular", singular), ("plural", plural)):
        if not isinstance(value, str) or "\x00" in value:
            rep.error("schema.text.%s" % key,
                      "'%s' debe ser cadena sin NUL" % key, where)
            return
    if not singular and not plural:
        rep.error("schema.text.value",
                  "'singular' o 'plural' deben traer texto (los dos vacios no "
                  "declaran ninguna escritura)", where)
        return
    if "why" in raw:
        why, _confidence, _note = _parse_common(mod, raw, rep, where)
    else:
        why = "texto declarativo F19-C3"
    if any(prev.id == text_id for prev in mod.high_texts):
        rep.error("mod.text.duplicate",
                  "dos declaraciones de alto nivel para el id %d: declara una sola"
                  % text_id, where)
        return
    mod.high_texts.append(HighLevelText(id=text_id, langs=langs,
                                        singular=singular, plural=plural,
                                        why=why, index=index))


def _parse_texts(mod: Mod, doc: dict, rep: Report,
                 nombres_tokens: set[str] | None = None) -> None:
    texts = doc.get("text", [])
    if not isinstance(texts, list):
        rep.error("schema.text", "'text' debe ser una lista")
        return
    seen: dict[tuple[int, int, int], int] = {}
    seen_when: dict[tuple[int, int, int], bool] = {}
    for i, raw in enumerate(texts):
        where = "text[%d]" % i
        if not isinstance(raw, dict):
            rep.error("schema.text", "debe ser un objeto", where)
            continue
        if _es_texto_alto_nivel(raw):
            _parse_high_text(raw, mod, rep, where, i)
            continue
        table = _int_field(raw, "table", rep, where)
        text_id = _int_field(raw, "id", rep, where)
        slot = raw.get("slot", tables.SINGULAR_SLOT)
        if isinstance(slot, bool) or not isinstance(slot, int) or not 0 <= slot < 6:
            rep.error("schema.text.slot", "'slot' debe ser entero 0..5, es %r" % slot,
                      where)
            continue
        expect, expect_sha256 = _parse_text_expect(raw, rep, where)
        if expect is None:
            continue
        value = raw.get("value")
        if not isinstance(value, str):
            rep.error("schema.text.value", "'value' debe ser cadena", where)
            continue
        if "\x00" in value:
            rep.error("schema.text.value", "'value' no puede contener NUL", where)
            continue
        why, confidence, note = _parse_common(mod, raw, rep, where)
        spec = tables.get(table)
        if spec is None:
            rep.error("schema.text.table",
                      "la tabla #%d no tiene geometria declarada" % table, where)
            continue
        if spec.kind not in ("text", "textpool"):
            rep.error("schema.text.table", "la tabla #%d no es de texto" % table, where)
            continue
        try:
            tables.slot_ordinal(spec, text_id, slot)
        except tables.TableError as exc:
            rep.error("schema.range", str(exc), where)
            continue
        key = (table, text_id, slot)
        when_hoy = parse_when(raw.get("when"), rep, where, nombres_tokens or set())
        # Fila 14 (`Update`): el mismo slot admite variantes por estado si
        # TODAS llevan `when` (dos valores para el mismo hueco segun la
        # condicion, como Content Patcher). Sin `when` en las dos, la segunda
        # es una escritura duplicada y no hay orden que la defina. Si al
        # evaluar un estado quedan dos activas, `apply` para con
        # `mod.text.duplicate` (apply.py).
        if key in seen and not (seen_when.get(key) and when_hoy):
            rep.error("mod.text.duplicate",
                      "dos ediciones del mismo slot de texto (text[%d] y %s): declara "
                      "una sola, o las dos con `when` si son variantes por estado; "
                      "para el mismo bloque usa slots distintos"
                      % (seen[key], where), where)
            continue
        seen.setdefault(key, i)
        seen_when[key] = bool(when_hoy)
        mod.texts.append(TextEdit(table=table, id=text_id, value=value, expect=expect,
                                  expect_sha256=expect_sha256 or "", why=why,
                                  slot=slot, confidence=confidence,
                                  note=note, index=i,
                                  when=when_hoy,
                                  update=parse_update(raw.get("update"), rep,
                                                      where)))


def _parse_textops(mod: Mod, doc: dict, rep: Report) -> None:
    """Lote H · `[[text_ops]]`: operaciones relativas sobre slots medidos.

    `Target` nombra la celda (`tabla.id.campo`), no una direccion de bytes; la
    geometria se comprueba contra el registro del kit y el `expect` se valida
    mas tarde contra el payload (mismo criterio que `[[text]]`, §3.1).
    """
    ops = doc.get("text_ops", [])
    if not isinstance(ops, list):
        rep.error("schema.text_ops", "'text_ops' debe ser una lista")
        return
    for i, raw in enumerate(ops):
        where = "text_ops[%d]" % i
        if not isinstance(raw, dict):
            rep.error("schema.text_ops", "debe ser un objeto", where)
            continue
        try:
            operation = textops.canonical_operation(raw.get("operation"))
        except ValueError as exc:
            rep.error("schema.text_ops.operation", str(exc), where)
            continue
        try:
            table, text_id, slot = textops.parse_target(raw.get("target"))
        except ValueError as exc:
            rep.error("schema.text_ops.target", str(exc), where)
            continue
        spec = tables.get(table)
        if spec is None or spec.kind not in ("text", "textpool") or spec.pool_start is None:
            rep.error("schema.text_ops.table",
                      "la tabla #%d no tiene geometria de texto declarada" % table,
                      where)
            continue
        try:
            tables.slot_ordinal(spec, text_id, slot)
        except tables.TableError as exc:
            rep.error("schema.range", str(exc), where)
            continue
        value = raw.get("value", "")
        search = raw.get("search", "")
        delimiter = raw.get("delimiter", textops.DEFAULT_DELIMITER)
        for clave, valor in (("value", value), ("search", search),
                             ("delimiter", delimiter)):
            if not isinstance(valor, str) or "\x00" in valor:
                rep.error("schema.text_ops.%s" % clave,
                          "'%s' debe ser una cadena sin NUL" % clave, where)
                break
        else:
            try:
                mode = textops.canonical_mode(raw.get("replace_mode", "All"))
            except ValueError as exc:
                rep.error("schema.text_ops.replace_mode", str(exc), where)
                continue
            expect, expect_sha256 = _parse_text_expect(raw, rep, where)
            if expect is None:
                continue
            why, confidence, note = _parse_common(mod, raw, rep, where)
            op = textops.TextOp(
                table=table, id=text_id, slot=slot, operation=operation,
                value=value, search=search, delimiter=delimiter,
                replace_mode=mode, expect=expect, expect_sha256=expect_sha256 or "",
                why=why, confidence=confidence, note=note, index=i)
            try:
                textops.check_schema(op)
            except ValueError as exc:
                rep.error("schema.text_ops", str(exc), where)
                continue
            mod.text_ops.append(op)

    # La misma celda no puede declararse dos veces: `[[text]]` la escribe
    # por valor y `[[text_ops]]` la calcula de forma relativa.
    explicitas = {(t.table, t.id, t.slot) for t in mod.texts}
    for op in mod.text_ops:
        if op.key in explicitas:
            rep.error("mod.text.duplicate",
                      "la celda #%d id %d slot %d tambien la declara [[text]]: "
                      "usa una sola forma"
                      % op.key, op.where())


def _parse_text_expect(raw: dict, rep: Report, where: str) -> tuple[str | None, str | None]:
    """`expect` (texto en claro) o `expect_sha256` (bloque), excluyentes.

    Devuelve `(expect, expect_sha256)`; `expect` es `None` si hay error y la
    edicion no se puede construir.
    """
    has_text = "expect" in raw
    has_hash = "expect_sha256" in raw
    if has_text and has_hash:
        rep.error("schema.text.expect",
                  "'expect' y 'expect_sha256' son mutuamente excluyentes: declara solo "
                  "uno (el sha256 del bloque, si no quieres escribir el texto en claro)",
                  where)
        return None, None
    if not has_text and not has_hash:
        rep.error("schema.text.expect",
                  "falta 'expect_sha256' (sha256 del bloque de 6 slots; criterio en "
                  "docs/MOD-FORMAT.md §3.1). 'expect' con el texto en claro se acepta, "
                  "pero no se publica", where)
        return None, None
    if has_hash:
        sha = raw["expect_sha256"]
        if not isinstance(sha, str):
            rep.error("schema.text.expect_sha256",
                      "'expect_sha256' debe ser cadena, es %s" % type(sha).__name__,
                      where)
            return None, None
        if not SHA256_RE.match(sha):
            rep.error("schema.text.expect_sha256",
                      "'expect_sha256' debe ser sha256 hexadecimal en minusculas de 64 "
                      "caracteres (es %d caracteres: %r)"
                      % (len(sha), sha[:16] + ("..." if len(sha) > 16 else "")),
                      where)
            return None, None
        return "", sha
    expect = raw["expect"]
    if not isinstance(expect, str):
        rep.error("schema.text.expect", "'expect' debe ser cadena", where)
        return None, None
    return expect, None


def _parse_files(mod: Mod, doc: dict, rep: Report) -> None:
    files = doc.get("files", [])
    if not isinstance(files, list):
        rep.error("schema.files", "'files' debe ser una lista")
        return
    for i, raw in enumerate(files):
        if not isinstance(raw, dict) or "path" not in raw:
            rep.error("schema.files", "files[%d] debe ser un objeto con 'path'" % i)
            continue
        mod.files.append(raw)


#: Ruta relativa dentro del romfs: sin raiz, sin unidad, sin `..`, con `/`.
ROMFS_PATH_RE = re.compile(r"^[A-Za-z0-9._][A-Za-z0-9._/ -]*$")


def romfs_path_problem(text: object) -> str | None:
    """Motivo por el que `text` no vale como ruta interna del romfs (o `None`).

    Una ruta del manifiesto acaba siendo un `os.path.join` en el overlay: si
    admite `..`, `C:` o una raiz absoluta, el mod puede escribir fuera de su
    carpeta. Se rechaza aqui, una vez, en vez de en cada llamador.
    """
    if not isinstance(text, str) or not text.strip():
        return "no puede estar vacia"
    if "\\" in text:
        return "usa '/' como separador, no '\\': %r" % text
    if text.startswith("/"):
        return "no puede empezar por '/': %r" % text
    if ":" in text:
        return "no puede llevar unidad ni ':' (el runtime trocea el overlay por ':'): %r" % text
    if ".." in text.split("/"):
        return "no puede llevar '..': %r" % text
    if any(part in ("", ".") for part in text.split("/")):
        return "tiene un tramo vacio o '.': %r" % text
    if not ROMFS_PATH_RE.match(text):
        return "solo admite letras, digitos, '.', '_', '-', ' ' y '/': %r" % text
    return None


def _parse_romfs(mod: Mod, doc: dict, rep: Report) -> None:
    romfs = doc.get("romfs", [])
    if not isinstance(romfs, list):
        rep.error("schema.romfs", "'romfs' debe ser una lista")
        return
    vistos: dict[str, int] = {}
    for i, raw in enumerate(romfs):
        where = "romfs[%d]" % i
        if not isinstance(raw, dict):
            rep.error("schema.romfs", "debe ser un objeto", where)
            continue
        path = raw.get("path")
        malo = romfs_path_problem(path)
        if malo is not None or not isinstance(path, str):
            rep.error("schema.romfs.path", "romfs[%d].path %s" % (i, malo), where)
            continue
        if path in vistos:
            rep.error("schema.romfs.path",
                      "romfs[%d] y romfs[%d] sustituyen la misma ruta %r: declara una sola"
                      % (vistos[path], i, path), where)
            continue
        vistos[path] = i
        file = raw.get("file")
        malo = romfs_path_problem(file)
        if malo is not None or not isinstance(file, str):
            rep.error("schema.romfs.file", "romfs[%d].file %s" % (i, malo), where)
            continue
        why = _str_field(raw, "why", rep)
        if not why.strip():
            rep.error("schema.why", "'why' es obligatorio y no puede estar vacio "
                                    "(que fichero del romfs sustituyes)", where)
        size = raw.get("size")
        if size is not None and (isinstance(size, bool) or not isinstance(size, int) or size < 0):
            rep.error("schema.romfs.size", "'size' debe ser entero >= 0, es %r" % (size,),
                      where)
            size = None
        sha = raw.get("sha256", "")
        if sha and (not isinstance(sha, str) or not SHA256_RE.match(sha)):
            rep.error("schema.romfs.sha256",
                      "'sha256' debe ser sha256 hexadecimal en minusculas de 64 caracteres",
                      where)
            sha = ""
        original = raw.get("original_sha256")
        if original is not None and (not isinstance(original, str)
                                     or not SHA256_RE.match(original)):
            rep.error("schema.romfs.original_sha256",
                      "'original_sha256' debe ser sha256 hexadecimal en minusculas de 64 "
                      "caracteres (lo calcula `pkp mod pack --img`)", where)
            original = None
        mod.romfs.append(RomfsFile(path=path, file=file, why=why, size=size,
                                   sha256=sha or "", original_sha256=original))


# --------------------------------------------------------------------------
# Validacion contra el contenedor
# --------------------------------------------------------------------------

class ContainerView:
    """Contenedor leido una vez; payloads descomprimidos bajo demanda y cacheados."""

    def __init__(self, container: paths.Container):
        from .. import bases, tables
        encontrada = bases.identify(container.idx, container.bin)
        if encontrada is not None:
            tables.activate(encontrada.name, identificado=True)
        self.container = container
        self.entries, self.bin_data = read_container(container.idx, container.bin)
        self._cache: dict[int, bytes] = {}

    def payload(self, table: int) -> bytes:
        if table not in self._cache:
            if not 0 <= table < len(self.entries):
                raise ModError("tabla #%d fuera de rango (0..%d)"
                               % (table, len(self.entries) - 1), code="table")
            self._cache[table] = unpack_entry(self.bin_data, self.entries[table],
                                              index=table)
        return self._cache[table]


def check_container_identity(mod: Mod, container: paths.Container, rep: Report) -> None:
    """`game.container_md5` contra los md5 reales del contenedor."""
    actual = paths.container_md5(container)
    for key, expected in mod.container_md5.items():
        found = actual.get(key)
        if found != expected:
            rep.error("mod.container_md5",
                      "%s: esperaba %s (%s) y encontre %s — este mod se escribio para "
                      "otro contenedor" % (key, expected, mod.game_version or "?",
                                           found))


def validate(mod: Mod, container: paths.Container | None = None,
             check_expect: bool = True, view: "ContainerView | None" = None,
             romfs_dir: str | None = None) -> Report:
    """Informe completo: esquema (ya hecho al cargar) + contenedor."""
    rep = mod.report
    if container is None:
        if mod.container_md5 and check_expect:
            rep.warning("validate.sin_contenedor",
                        "sin contenedor: no se ha comprobado container_md5 ni expect")
        return rep
    check_container_identity(mod, container, rep)
    if not rep.ok:
        # md5 distinto o esquema roto: los `expect` no significan nada aqui
        return rep
    if not check_expect:
        return rep
    view = view or ContainerView(container)
    romfs_dir = romfs_dir or container.dir

    by_table: dict[int, list[Edit]] = {}
    for edit in mod.edits:
        by_table.setdefault(edit.table, []).append(edit)
    for table, edits in sorted(by_table.items()):
        try:
            blob = view.payload(table)
        except ModError as exc:
            rep.error("mod.table", str(exc))
            continue
        spec = tables.get(table)
        for edit in edits:
            _check_edit(edit, blob, spec, rep)

    for text in mod.texts:
        spec = tables.get(text.table)
        if spec is None:
            rep.error("mod.table", "la tabla #%d no tiene geometria declarada"
                      % text.table, text.where())
            continue
        try:
            blob = view.payload(text.table)
        except ModError as exc:
            rep.error("mod.table", str(exc))
            continue
        _check_text(text, blob, spec, rep)
    textops.validate_text_ops(mod, view, rep)
    if getattr(mod, "high_texts", None):
        _validate_high_texts(mod.high_texts, mod.texts, view, rep)
    adds, copies = getattr(mod, "adds", []), getattr(mod, "copies", [])
    if adds or copies:
        # importe diferido: `pokopia.nombres` importa ContainerView de aqui
        from .. import nombres
        validate_adds(adds, view, rep)
        validate_copies(copies, adds, view, rep, nombres.TEXT_TABLES)
    for patch in getattr(mod, "images", []):
        if patch.target is not None:
            try:
                view.payload(patch.target)
            except ModError as exc:
                rep.error("mod.table", str(exc), patch.where())
                continue
        else:
            # destino en un `.fdata` del romfs: el fichero, la entrada g1t y el
            # formato de la textura tienen que existir y ser editables aqui.
            try:
                area_edit.leer_g1t_fdata(romfs_dir, patch)
            except (area_edit.TextureEditError, OSError) as exc:
                rep.error("mod.image", str(exc), patch.where())
                continue
        leer = getattr(mod, "leer", None)
        if leer is None:
            continue
        try:
            datos = leer(patch.from_file)
        except (KeyError, OSError, ModError) as exc:
            rep.error("mod.asset", "no se puede leer %s: %s"
                      % (patch.from_file, exc), patch.where())
    for patch in getattr(mod, "maps", []):
        try:
            view.payload(patch.target)
        except ModError as exc:
            rep.error("mod.table", str(exc), patch.where())
    # Lote P: bloques y variaciones de `[[edit_map]]` Target STGDATnn contra
    # las tablas de la base del contenedor. Lo que depende del contenido del
    # save (ExpectGridMd5, Expect por celda, chunks) se comprueba al abrir la
    # zona con `pkp save edit-map`.
    if getattr(mod, "grid_maps", []):
        validate_grid_patches(mod.grid_maps, container=container, view=view, rep=rep)
    # Lote M: `Target` debe caer en el indice medido del contenedor; la familia
    # localizada y la precedencia se comprueban con la misma resolucion que
    # luego usa `apply`, para que validate y apply no discrepen.
    for load in getattr(mod, "loads", []):
        if not 0 <= load.target < len(view.entries):
            rep.error("load.target.rango",
                      "#%d fuera del indice medido (0..%d)"
                      % (load.target, len(view.entries) - 1), load.where())
    if getattr(mod, "loads", None):
        resolve_loads(mod.loads, rep=rep)
    return rep


def _check_edit(edit: Edit, blob: bytes, spec: tables.TableSpec | None,
                rep: Report) -> None:
    size = mt.type_size(edit.type)
    if size is None:
        size = len(mt.encode(edit.type, edit.value))
    if spec is not None:
        start = spec.row_offset(edit.row) + edit.offset
    else:
        start = edit.offset
        rep.warning("mod.unknown_table",
                    "sin stride declarado, no se comprueba offset+len <= stride",
                    edit.where())
    if start + size > len(blob):
        rep.error("mod.range", "bytes %d..%d fuera del payload de %d B"
                  % (start, start + size, len(blob)), edit.where())
        return
    found = blob[start:start + size]
    if edit.auto_expect:
        # `[[set]]` F19 no trae `expect`: el byte original es el que hay en el
        # contenedor que se está parcheando (misma regla que `[[text]]`).
        return
    try:
        expected = mt.encode(edit.type, edit.expect)
    except mt.TypeError_ as exc:
        rep.error("mod.expect", "expect invalido: %s" % exc, edit.where())
        return
    if found != expected:
        rep.error("mod.expect",
                  "esperaba %s y encontre %s"
                  % (mt.describe(edit.type, expected),
                     mt.describe(edit.type, found)), edit.where())


def text_expect_mismatch(text: TextEdit, spec: tables.TableSpec,
                         slots: list[bytes]) -> str | None:
    """Mensaje de fallo del `expect` de un texto, o `None` si cuadra.

    Regla dura (docs/MOD-FORMAT.md §3, privacidad del texto): el mensaje **nunca**
    imprime el texto del juego. Ni el encontrado ni el esperado: solo longitudes
    y sha256. El esperado tambien se calla cuando el mod traia texto en claro,
    porque ese texto vino del juego cuando el autor lo copio del dump.
    """
    if text.uses_hash:
        block = tables.block_slots(spec, slots, text.id)
        found = tables.block_sha256(spec, slots, text.id)
        if found == text.expect_sha256:
            return None
        return ("esperaba el bloque con sha256 %s y encontre otro (%d B en %d slots, "
                "sha256 %s)" % (text.expect_sha256, len(b"".join(block)),
                                len(block), found[:12]))
    expected = text.expect.encode("utf-8")
    ordinal = tables.slot_ordinal(spec, text.id, text.slot)
    found_slot = slots[ordinal]
    if found_slot == expected:
        return None
    return ("esperaba un texto de %d B y encontre otro de %d B (sha256 %s)"
            % (len(expected), len(found_slot),
               hashlib.sha256(found_slot).hexdigest()[:12]))


def _check_text(text: TextEdit, blob: bytes, spec: tables.TableSpec, rep: Report) -> None:
    try:
        slots, _ = tables.parse_pool(spec, blob)
        ordinal = tables.slot_ordinal(spec, text.id, text.slot)
    except tables.TableError as exc:
        rep.error("mod.text.geometry", str(exc), text.where())
        return
    if ordinal >= len(slots):
        rep.error("mod.text.range", "el slot %d no existe (la tabla tiene %d slots)"
                  % (ordinal, len(slots)), text.where())
        return
    try:
        message = text_expect_mismatch(text, spec, slots)
    except tables.TableError as exc:
        rep.error("mod.text.geometry", str(exc), text.where())
        return
    if message:
        rep.error("mod.text.expect", message, text.where())


def _validate_high_texts(highs: list[HighLevelText], explicit: list[TextEdit],
                         view: ContainerView, rep: Report) -> None:
    """Comprueba el `[[text]]` de F19 §3 contra las nueve tablas de nombres.

    Un id puede ser uno ya existente (renombrar: no crece ningun `count`) o el
    siguiente libre (crecen las nueve tablas, aunque solo se escriba un
    idioma). Un id con huecos por delante se rechaza: inventar filas
    intermedias no esta en la spec.
    """
    from .. import nombres

    text_tables = nombres.TEXT_TABLES
    grown: dict[int, int] = {}
    ocupados = {(t.table, t.id, t.slot) for t in explicit}
    for text in highs:
        for lang, idx in sorted(text_tables.items()):
            spec = tables.get(idx)
            if spec is None or spec.kind != "text" or spec.pool_start is None:
                rep.error("mod.table", "la tabla de nombres #%d no tiene geometria "
                                       "de texto" % idx, text.where())
                continue
            try:
                blob = view.payload(idx)
            except ModError as exc:
                rep.error("mod.table", str(exc), text.where())
                continue
            try:
                count0, _ = tables.check_header(spec, blob, modificado=True)
            except tables.TableError as exc:
                rep.error("mod.text.geometry", str(exc), text.where())
                continue
            count = count0 + grown.get(idx, 0)
            if text.id > count + 4:
                rep.error("mod.text.range",
                          "id %d no es el siguiente libre de #%d (%s): el ultimo es "
                          "%d; no se inventan huecos"
                          % (text.id, idx, lang, count + 3), text.where())
                continue
            es_nuevo = text.id == count + 4
            if lang in text.langs:
                uso = tables.con_conteo(spec, count + 1 if es_nuevo else count)
                for slot, _valor in high_text_slots(text):
                    if (idx, text.id, slot) in ocupados:
                        rep.error("mod.text.duplicate",
                                  "el id %d slot %d de #%d (%s) tambien lo declara "
                                  "una edicion explicita: declara una sola"
                                  % (text.id, slot, idx, lang), text.where())
                    try:
                        ordinal = tables.slot_ordinal(uso, text.id, slot)
                    except tables.TableError as exc:
                        rep.error("mod.text.geometry", str(exc), text.where())
                        continue
                    if not es_nuevo:
                        slots, _ = tables.parse_pool(uso, blob)
                        if ordinal >= len(slots):
                            rep.error("mod.text.range",
                                      "el slot %d del id %d no esta en el pool de #%d "
                                      "(%s)" % (ordinal, text.id, idx, lang),
                                      text.where())
            if es_nuevo:
                grown[idx] = grown.get(idx, 0) + 1
