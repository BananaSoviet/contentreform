"""F21 C2 + §2 · `validate` con posición real y salida estructurada.

Añade encima del validador que ya tenía el kit (`manifest.validate`), no lo
reescribe. Dos piezas:

* `LineMap`: traduce el `where` semántico de los informes (`edits[0]`, `id`,
  ...) a `fichero:línea` leyendo el texto del manifiesto. No inventa líneas:
  si no encuentra el sitio devuelve `line=None`.
* `validate_contract`: los ocho chequeos de `docs/SPEC-F21-HERRAMIENTAS-AUTOR.md`
  §2, en ese orden, con un error como máximo por tipo y acumulando entre tipos.

Solo biblioteca estándar (`tomllib`, `os`, `re`). El dump no se toca: la
geometría se compara contra el registro del kit (`pokopia.tables`), no contra
los ficheros del jugador.
"""

from __future__ import annotations

import hashlib
import os
import re
import tomllib
import zipfile

from .. import bases, paths, tables
from . import fields
from . import types as mt
from .errors import ModError, Report
from .manifest import ContainerView
from .overlay import Origen

#: F19-C5 / SPEC F19 §3: única versión del contrato que conoce el kit.
CONTRACT = "1"
#: Cadena que el backend de Recompia pasa a Modtopia. Banco U1 (21-nov): con
#: `2.0.1a` el mod sale `off`; con `2.0.1` carga. Ver RECOMPIA-GAME-VERSION.md.
GAME_VERSION = "2.0.1"
#: 3.0.0 es la base nueva (Recompia 0.25.5, dump `nup_dump/base/romfs`): se
#: acepta ademas del contrato historico `2.0.1`, que Recompia seguia leyendo.
KNOWN_BUILDS = (GAME_VERSION, "3.0.0")
#: Un mod declarativo NO trae el contenedor (F19-C1); un paquete compilado con
#: `compiled_payload = true` sí: es el resultado de aplicar los edits a una
#: copia, no una declaración que se compone al instalar (contrato de salida).
COMPILED_KEY = "compiled_payload"
CONTAINER_FILES = ("LD_C0_R.BIN", "LI_C0_R.IDX")
CONTAINER_IN_PAYLOAD = tuple("payload/" + n for n in CONTAINER_FILES)
#: SPEC F19 §3: los tipos admitidos en `set` (sin `bytes`, sin `f64`).
SET_TYPES = ("u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64", "f32")
ARRAY_SECTIONS = ("edits", "text", "text_ops", "add", "set", "copy", "romfs",
                  "files", "dependencies", "merged_from")
_HEADER_RE = re.compile(r"^\s*\[\[([A-Za-z0-9_.-]+)\]\]")
_KEY_RE = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*=")
_JSON_KEY_RE = re.compile(r'^\s*"([A-Za-z0-9_.-]+)"\s*:')
_ITEM_RE = re.compile(r"^([A-Za-z0-9_]+)\[(\d+)\](?:\.([A-Za-z0-9_]+)\[(\d+)\])?$")

#: Código del informe -> campo del manifiesto donde suele estar el fallo.
_FIELD_FOR_CODE = {
    "schema.id": "id",
    "schema.name": "name",
    "schema.mod_format": "mod_format",
    "schema.version": "version",
    "schema.authors": "authors",
    "schema.game": "game",
    "schema.game.container_md5": "container_md5",
    "mod.container_md5": "container_md5",
    "schema.type": "type",
    "schema.value": "value",
    "schema.expect": "expect",
    "schema.text.expect": "expect",
    "schema.text.expect_sha256": "expect_sha256",
    "schema.text.value": "value",
    "schema.text_ops": "operation",
    "schema.text_ops.operation": "operation",
    "schema.text_ops.target": "target",
    "schema.text_ops.table": "target",
    "schema.text_ops.value": "value",
    "schema.text_ops.search": "search",
    "schema.text_ops.delimiter": "delimiter",
    "schema.text_ops.replace_mode": "replace_mode",
    "mod.text_ops.table": "target",
    "mod.text_ops.range": "target",
    "mod.text_ops.utf8": "target",
    "mod.text_ops.expect": "expect_sha256",
    "mod.text_ops.idempotencia": "value",
    "mod.text_ops.schema": "operation",
    "schema.why": "why",
    "mod.expect": "expect",
    "mod.range": "offset",
    "schema.requires": "requires",
    "schema.edits": "edits",
    "schema.text": "text",
    "schema.add": "add",
}

_FIELD_GEOMETRY = ("header", "count", "stride", "version")


class LineMap:
    """Índice ligero de líneas del manifiesto, para `fichero:línea`.

    `tomllib` no da posiciones y no vamos a añadir un parser de TOML propio:
    basta con reconocer cabeceras `[[sección]]` y claves `clave =` (o su
    equivalente JSON) para decir en qué línea está la entrada culpada.
    """

    def __init__(self, text: str, path: str):
        self.file = os.path.basename(path)
        self.text = text
        self.lines = text.splitlines()
        self.es_toml = path.lower().endswith(".toml")
        self.headers: dict[str, list[int]] = {}
        self.keys: dict[str, int] = {}
        for number, raw in enumerate(self.lines, 1):
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            head = _HEADER_RE.match(raw)
            if head:
                self.headers.setdefault(head.group(1), []).append(number)
                continue
            key = (_KEY_RE if self.es_toml else _JSON_KEY_RE).match(raw)
            if key:
                self.keys.setdefault(key.group(1), number)

    def _item_line(self, section: str, index: int) -> int | None:
        if self.es_toml:
            found = self.headers.get(section, [])
            return found[index] if 0 <= index < len(found) else (found[0] if found else None)
        # JSON escrito con indentación: la clave de la sección y las llaves
        # de sus objetos. Aproximación deliberada: el legado solo avisa.
        start = self.keys.get(section)
        if start is None:
            return None
        seen = 0
        for number in range(start, len(self.lines) + 1):
            if "{" in self.lines[number - 1]:
                if seen == index:
                    return number
                seen += 1
        return start

    def _field_line(self, start: int, field: str) -> int:
        """Línea de `field` dentro de la entrada que empieza en `start`."""
        patron = (re.compile(r"^\s*%s\s*=" % re.escape(field)) if self.es_toml
                  else re.compile(r'^\s*"%s"\s*:' % re.escape(field)))
        for number in range(start + 1, len(self.lines) + 1):
            raw = self.lines[number - 1]
            if self.es_toml and re.match(r"^\s*\[\[?", raw):
                break
            if not self.es_toml and raw.strip() in ("}", "],", "]"):
                break
            if patron.match(raw):
                return number
        return start

    def place(self, where: str = "", field: str | None = None) -> tuple[str, int | None]:
        """`(fichero, línea)` de `where`; línea `None` si no se sabe."""
        where = (where or "").strip().strip("'\"")
        item = _ITEM_RE.match(where)
        if item:
            section, index, sub, subindex = item.groups()
            start = self._item_line(section, int(index))
            if start is None:
                return self.file, None
            if sub:
                nested = self._item_line("%s.%s" % (section, sub), int(subindex))
                if nested is not None:
                    start = nested
            if field:
                return self.file, self._field_line(start, field)
            return self.file, start
        if where in self.keys:
            line = self.keys[where]
            if field and field != where:
                line = self._field_line(line, field)
            return self.file, line
        if where in self.headers and self.headers[where]:
            return self.file, self.headers[where][0]
        return self.file, None


def annotate(report: Report, line_map: LineMap) -> Report:
    """Pone `file`/`line` a los avisos del validador que ya tenía el kit."""
    for issue in report.issues:
        if issue.file:
            continue
        field = _FIELD_FOR_CODE.get(issue.code)
        if issue.code in ("schema.range", "mod.range") and "fila" in issue.message:
            field = "row"
        file, line = line_map.place(issue.where, field)
        if line is not None:             # sin línea fiable, no fingimos posición
            issue.file, issue.line = file, line
    return report


def _error(report: Report, line_map: LineMap, code: str, message: str,
           where: str = "", field: str | None = None,
           file: str | None = None, line: int | None = None) -> None:
    if file is None:
        file, line = line_map.place(where, field)
    report.error(code, message, where, file=file, line=line)


def _entero(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _tiene_contrato_f19(doc: dict) -> bool:
    """¿El paquete usa la capa declarativa de F19?

    Los paquetes kit-nativos (`edits`, sin `contract`) siguen bajo el validador
    de siempre y por eso no se les exige la clave nueva: `test_mod_toml.py` y
    los ejemplos del repo son de ese tipo y deben seguir dando exit 0.
    """
    if "contract" in doc or "set" in doc:
        return True
    text = doc.get("text", [])
    return (isinstance(text, list) and any(isinstance(item, dict) and "langs" in item
                                           for item in text))


def _check_set(item: object, line_map: LineMap, index: int, report: Report,
               package_dir: str = "") -> bool:
    """Un `[[set]]`. Devuelve True si puso un error (y el tipo se detiene)."""
    where = "set[%d]" % index
    if not isinstance(item, dict):
        _error(report, line_map, "f21.set", "debe ser un objeto", where)
        return True
    table = _entero(item.get("table"))
    row = _entero(item.get("row"))
    typ = item.get("type")
    if table is None:
        _error(report, line_map, "f21.set.table", "falta 'table' (entero >= 0)",
               where, field="table")
        return True
    spec = tables.get(table)
    if spec is None:
        _error(report, line_map, "f21.set.table",
               "la tabla #%d no está en el índice del kit" % table, where, field="table")
        return True
    if "field" in item:
        # Un `set` por nombre necesita esquema declarado (F19 §3, regla 2).
        # MISMO resolver que el loader: lo validado es lo que se aplica.
        campo = item["field"]
        rel = "tables/%d.toml" % table
        try:
            esquema = fields.resolver(fields.desde_carpeta(package_dir), table, campo)
        except ModError as exc:
            _error(report, line_map, "f21.set.field", str(exc),
                   where, field="field", file=rel)
            return True
        offset = _entero(esquema.get("offset"))
        typ = esquema.get("type")
        if offset is None:
            _error(report, line_map, "f21.set.field",
                   "%s: el campo %r no declara un 'offset' entero" % (rel, campo),
                   where, field="field", file=rel)
            return True
        if "type" in item and item["type"] != typ:
            _error(report, line_map, "f21.set.type",
                   "el esquema declara %r y el set dice %r: usa uno solo"
                   % (typ, item["type"]), where, field="type")
            return True
    else:
        offset = _entero(item.get("offset"))
    if row is None or row >= spec.count:
        _error(report, line_map, "f21.set.row",
               "fila %r fuera de rango (0..%d) de la tabla #%d" % (row, spec.count - 1, table),
               where, field="row")
        return True
    if not isinstance(typ, str) or typ not in SET_TYPES:
        _error(report, line_map, "f21.set.type",
               "tipo %r no admitido: %s" % (typ, ", ".join(SET_TYPES)), where, field="type")
        return True
    size = mt.type_size(typ) or 0
    if offset is None:
        _error(report, line_map, "f21.set.offset", "falta 'offset' (entero >= 0)",
               where, field="offset")
        return True
    if offset + size > spec.stride:
        _error(report, line_map, "f21.set.stride",
               "offset %d + %d B (%s) cruza el stride de %d B de la tabla #%d (fila %d)"
               % (offset, size, typ, spec.stride, table, row), where, field="offset")
        return True
    if "value" not in item:
        _error(report, line_map, "f21.set.value", "falta 'value'", where, field="value")
        return True
    try:
        mt.encode(typ, item["value"])
    except mt.TypeError_ as exc:
        _error(report, line_map, "f21.set.value", str(exc), where, field="value")
        return True
    return False


def _check_add(item: object, line_map: LineMap, index: int, report: Report) -> bool:
    where = "add[%d]" % index
    if not isinstance(item, dict):
        _error(report, line_map, "f21.add", "debe ser un objeto", where)
        return True
    table = _entero(item.get("table"))
    if table is None:
        _error(report, line_map, "f21.add.table", "falta 'table' (entero >= 0)",
               where, field="table")
        return True
    spec = tables.get(table)
    if spec is None:
        _error(report, line_map, "f21.add.table",
               "la tabla #%d no está en el índice del kit" % table, where, field="table")
        return True
    copy_from = item.get("copy_from")
    if copy_from is not None:
        origin = _entero(copy_from)
        if origin is None or origin >= spec.count:
            _error(report, line_map, "f21.add.copy_from",
                   "copy_from %r fuera de rango (0..%d) de #%d" % (copy_from, spec.count - 1, table),
                   where, field="copy_from")
            return True
    sets = item.get("set", [])
    if not isinstance(sets, list):
        _error(report, line_map, "f21.add.set", "'set' debe ser una lista", where)
        return True
    for j, cell in enumerate(sets):
        if not isinstance(cell, dict):
            _error(report, line_map, "f21.add.set", "debe ser un objeto",
                   "%s.set[%d]" % (where, j))
            return True
        typ = cell.get("type")
        offset = _entero(cell.get("offset"))
        if not isinstance(typ, str) or typ not in SET_TYPES:
            _error(report, line_map, "f21.add.set.type",
                   "tipo %r no admitido: %s" % (typ, ", ".join(SET_TYPES)),
                   "%s.set[%d]" % (where, j), field="type")
            return True
        size = mt.type_size(typ) or 0
        if offset is None or offset + size > spec.stride:
            _error(report, line_map, "f21.add.set.stride",
                   "offset %r + %d B cruza el stride de %d B de #%d"
                   % (offset, size, spec.stride, table),
                   "%s.set[%d]" % (where, j), field="offset")
            return True
    return False


def _check_text(item: object, line_map: LineMap, index: int, report: Report) -> bool:
    where = "text[%d]" % index
    if not isinstance(item, dict) or "langs" not in item:
        return False                     # texto del kit: ya lo valida parse_mod
    text_id = _entero(item.get("id"))
    if text_id is None:
        _error(report, line_map, "f21.text.id", "falta 'id' (entero >= 0)",
               where, field="id")
        return True
    counts = []
    inicio = bases.current().text_names_start
    for i in range(len(tables.NAMES_LANGS)):
        spec = tables.get(inicio + i)     # tablas de nombres, SPEC-NAMES §3.1
        if spec is not None:
            counts.append(spec.count)
    tope = max(counts) + 3 if counts else 3
    primero = getattr(tables, "TEXT_FIRST_ID", 4)
    if not primero <= text_id <= tope:
        _error(report, line_map, "f21.text.id",
               "id %d fuera de rango (%d..%d)" % (text_id, primero, tope), where, field="id")
        return True
    langs = item["langs"]
    if not isinstance(langs, list):
        _error(report, line_map, "f21.text.langs", "'langs' debe ser una lista",
               where, field="langs")
        return True
    desconocidos = [lang for lang in langs
                    if not isinstance(lang, str) or lang not in tables.NAMES_LANGS]
    if desconocidos:
        _error(report, line_map, "f21.text.langs",
               "idiomas no declarados: %s (válidos: %s)"
               % (", ".join(map(str, desconocidos)), ", ".join(tables.NAMES_LANGS)),
               where, field="langs")
        return True
    return False


def _nombres_paquete(package_dir: str) -> list[str]:
    """Ficheros del paquete, tanto si es carpeta como `.pkmod` (ZIP)."""
    if os.path.isdir(package_dir):
        nombres: list[str] = []
        for root, dirs, files in os.walk(package_dir):
            dirs[:] = [d for d in dirs if d != ".git"]
            for name in files:
                rel = os.path.relpath(os.path.join(root, name), package_dir)
                nombres.append(rel.replace("\\", "/"))
        return sorted(nombres)
    if os.path.isfile(package_dir) and zipfile.is_zipfile(package_dir):
        with zipfile.ZipFile(package_dir) as zf:
            return sorted(n for n in zf.namelist() if not n.endswith("/"))
    return []


def _leer_paquete(package_dir: str, rel: str) -> bytes:
    """Lee un fichero del paquete (carpeta o ZIP) sin extraerlo a disco."""
    if os.path.isfile(package_dir) and zipfile.is_zipfile(package_dir):
        with zipfile.ZipFile(package_dir) as zf:
            return zf.read(rel)
    with open(os.path.join(package_dir, rel.replace("/", os.sep)), "rb") as fh:
        return fh.read()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_contenedor(package_dir: str, report: Report, doc: dict | None = None) -> None:
    """F19-C1 para mods declarativos; contrato de salida para los compilados."""
    nombres = _nombres_paquete(package_dir)
    presentes = [n for n in nombres if os.path.basename(n) in CONTAINER_FILES]
    if not (doc or {}).get(COMPILED_KEY):
        if presentes:
            report.error("f21.container_en_paquete",
                         "el paquete trae %s: F19-C1 prohíbe empaquetar el contenedor "
                         "en un mod declarativo" % presentes[0], file=presentes[0])
        return

    # Paquete compilado: los dos ficheros deben estar en payload/ y cuadrar
    # con lo declarado en romfs[]. No se abre el contenedor del jugador.
    declarados = {item.get("path"): item
                  for item in ((doc or {}).get("romfs") or [])
                  if isinstance(item, dict)}
    for nombre, esperado in zip(CONTAINER_FILES, CONTAINER_IN_PAYLOAD):
        if esperado not in nombres:
            if nombre in nombres:
                report.error("f21.compiled_payload",
                             "%s debe viajar en payload/ (no en la raíz del paquete)"
                             % nombre, file=nombre)
            else:
                report.error("f21.compiled_payload",
                             "falta %s: el paquete dice ser compilado" % esperado,
                             file=esperado)
            continue
        item = declarados.get(nombre)
        if not isinstance(item, dict) or item.get("file") != esperado:
            report.error("f21.compiled_payload",
                         "%s no está declarado en romfs[] con file=%s"
                         % (nombre, esperado), file="mod.toml")
            continue
        sha = item.get("sha256")
        datos: bytes | None = None
        if sha or item.get("size") is not None:
            datos = _leer_paquete(package_dir, esperado)
        if sha:
            encontrado = _sha256_bytes(datos or b"")
            if sha.lower() != encontrado:
                report.error("f21.compiled_payload",
                             "%s: sha256 declarado %s… y el fichero da %s…"
                             % (esperado, sha[:12], encontrado[:12]), file=esperado)
        tam = item.get("size")
        if tam is not None and tam != len(datos or b""):
            report.error("f21.compiled_payload",
                         "%s: size declarado %s y el fichero mide %d B"
                         % (esperado, tam, len(datos or b"")), file=esperado)


def _check_geometria(package_dir: str, report: Report) -> None:
    carpeta = os.path.join(package_dir, "tables")
    if os.path.isdir(package_dir) and not os.path.isdir(carpeta):
        return
    nombres = [n for n in _nombres_paquete(package_dir)
               if n.startswith("tables/") and n.endswith(".toml")]
    if not nombres:
        return
    for rel in nombres:
        name = rel[len("tables/"):]
        try:
            doc = tomllib.loads(_leer_paquete(package_dir, rel).decode("utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
            report.error("f21.tables.toml", "%s: %s" % (rel, exc), file=rel)
            return
        ident = doc.get("id", name[:-5])
        try:
            ident = int(ident)
        except (TypeError, ValueError):
            report.error("f21.tables.id", "%s: 'id' no es un entero" % rel, file=rel)
            return
        spec = tables.get(ident)
        if spec is None:
            report.error("f21.tables.id", "%s: la tabla #%d no está en el registro del kit"
                         % (rel, ident), file=rel)
            return
        for campo in _FIELD_GEOMETRY:
            if campo in doc and doc[campo] != getattr(spec, campo):
                report.error("f21.tables.geometria",
                             "%s: %s=%r no cuadra con el registro del kit (%s=%r)"
                             % (rel, campo, doc[campo], campo, getattr(spec, campo)),
                             file=rel)
                return                   # un error por tipo


def validate_contract(mod, line_map: LineMap, package_dir: str) -> Report:
    """Los ocho chequeos de F21 §2, en orden; para en el primero de cada tipo."""
    rep = Report()
    doc = mod.doc
    f19 = _tiene_contrato_f19(doc)

    # 1 · parseo: `load_mod` ya lo hizo; un TOML roto no llega hasta aquí.
    # 2 · contract
    if "contract" in doc:
        if str(doc["contract"]) != CONTRACT:
            _error(rep, line_map, "f21.contract",
                   "contrato %r desconocido: esta versión del kit solo entiende %r"
                   % (doc["contract"], CONTRACT), "contract", field="contract")
    elif f19:
        _error(rep, line_map, "f21.contract", "falta 'contract = \"%s\"'" % CONTRACT,
               "contract")

    # 3 · game / build. Aplica a TODO mod (incluidos los de [[edits]]): el
    # backend de Recompia pasa `2.0.1` a Modtopia y con `2.0.1a` el mod se
    # queda `off` (banco U1), así que aquí se detecta antes de arrancar.
    juego = doc.get("game")
    build = juego.get("version") if isinstance(juego, dict) else None
    if build is not None and build not in KNOWN_BUILDS:
        _error(rep, line_map, "f21.game",
               "build %r no reconocido; Recompia acepta %s"
               % (build, ", ".join(KNOWN_BUILDS)), "game", field="game")

    # 4 · set
    sets = doc.get("set", [])
    if isinstance(sets, list):
        for i, item in enumerate(sets):
            if _check_set(item, line_map, i, rep, package_dir):
                break

    # 5 · add
    adds = doc.get("add", [])
    if isinstance(adds, list):
        for i, item in enumerate(adds):
            if _check_add(item, line_map, i, rep):
                break

    # 6 · text
    textos = doc.get("text", [])
    if isinstance(textos, list):
        for i, item in enumerate(textos):
            if _check_text(item, line_map, i, rep):
                break

    # 7 · el paquete no trae el contenedor
    _check_contenedor(package_dir, rep, doc)

    # 8 · geometría declarada en tables/<id>.toml
    _check_geometria(package_dir, rep)
    return rep


# --------------------------------------------------------------------------
# F21 C4 · `doctor` de paquetes: nombre de mod y de tabla
# --------------------------------------------------------------------------

def _celda_str(table, row, offset, typ: str = "") -> str:
    """La dirección de una celda, en el formato que cita SPEC F21 §2."""
    texto = "#%s fila %s +%s" % (table, row, offset)
    return texto + (" %s" % typ if typ else "")


def _entero_valido(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _celdas_de(mod) -> list[dict]:
    """Celdas declaradas, tanto del contrato F19 como del formato anterior.

    No hay lector nuevo: `Origen.leer_manifest()` ya devolvió el `Mod` y aquí
    solo se normalizan sus dos vocabularios (`[[set]]` y `edits[]`) para poder
    compararlos entre mods.
    """
    celdas: list[dict] = []
    doc = mod.doc
    override_mod = bool(doc.get("override"))
    sets = doc.get("set") or []
    # `Origen.leer_manifest` ya normalizó `[[set]]` a `Edit` (con `field`
    # resuelto). Una sola vuelta evita contar dos veces la misma celda.
    for edit in getattr(mod, "edits", []) or []:
        override_celda = False
        if getattr(edit, "origin", "edits") == "set" and edit.index < len(sets):
            item = sets[edit.index]
            override_celda = bool(item.get("override")) if isinstance(item, dict) else False
        celdas.append({
            "table": edit.table, "row": edit.row, "offset": edit.offset,
            "type": edit.type, "value": edit.value, "where": edit.where(),
            "override": override_mod or override_celda or bool(getattr(edit, "override", False)),
        })
    return celdas


def doctor_paquetes(paquetes: list[str], dump: str | None = None) -> dict:
    """F21 C4: diagnostica paquetes contra el dump real, nombrando mod y tabla.

    Reutiliza `Origen` (carpeta o `.pkmod`), `ContainerView` (que lee el
    contenedor con `pokopia.container`) y `pokopia.tables.registry` para la
    geometría. Nada escribe: el dump se abre solo en lectura. La forma de cada
    comprobación es la misma de `overlay.doctor()` para que la CLI imprima las
    dos sin ramas distintas.
    """
    chequeos: list[dict] = []

    def apunta(nombre: str, ok: bool, detalle: str, grave: bool = True) -> None:
        chequeos.append({"check": nombre, "ok": bool(ok), "detail": detalle,
                         "fatal": grave})

    view = None
    if dump:
        try:
            cont = paths.resolve_container(dump, must_exist=False)
        except (OSError, ValueError) as exc:
            cont = None
            apunta("doctor.dump", False, "no se pudo resolver %s: %s" % (dump, exc),
                   grave=False)
        if cont is not None and os.path.isfile(cont.idx) and os.path.isfile(cont.bin):
            try:
                view = ContainerView(cont)
                apunta("doctor.dump", True, cont.dir)
            except (OSError, ValueError) as exc:
                apunta("doctor.dump", False,
                       "no se pudo leer el contenedor de %s: %s" % (cont.dir, exc),
                       grave=False)
        elif cont is not None:
            apunta("doctor.dump", False,
                   "sin contenedor en %s: la geometría solo se compara con el registro "
                   "del kit (pasa --dump <carpeta>)" % cont.dir, grave=False)
    else:
        apunta("doctor.dump", False,
               "sin --dump: la geometría solo se compara con el registro del kit",
               grave=False)

    por_celda: dict[tuple, dict[str, bool]] = {}
    nombres: list[str] = []
    # Largo del payload leido del dump, por tabla: la celda tambien tiene
    # que caber en el (mismo limite que `apply` contra el buffer).
    lon_payload: dict[int, int] = {}

    for ruta in paquetes:
        try:
            mod = Origen(ruta).leer_manifest()
        except (OSError, ValueError, ModError) as exc:
            apunta("doctor.paquete.%s" % os.path.basename(ruta), False, str(exc))
            continue
        nombre = mod.name or os.path.basename(ruta)
        nombres.append(nombre)
        apunta("doctor.paquete.%s" % nombre, True, ruta)

        celdas = _celdas_de(mod)
        tablas = sorted({c["table"] for c in celdas if _entero_valido(c["table"])})
        for tabla in tablas:
            spec = tables.get(tabla)
            if spec is None:
                apunta("tabla.#%d" % tabla, False,
                       "mod '%s' escribe en la tabla #%d, que no está en el registro "
                       "del kit" % (nombre, tabla))
                continue
            if view is None:
                apunta("tabla.#%d" % tabla, True,
                       "mod '%s': tabla #%d según el registro del kit (sin dump)"
                       % (nombre, tabla))
                continue
            try:
                blob = view.payload(tabla)
                lon_payload[tabla] = len(blob)
                count, version = tables.check_header(spec, blob)
                ok = spec.records_end <= len(blob)
                detalle = ("mod '%s': tabla #%d count %d, version %d, stride %d B, "
                           "payload %d B" % (nombre, tabla, count, version,
                                             spec.stride, len(blob)))
                apunta("tabla.#%d" % tabla, ok, detalle)
            except (OSError, ValueError, ModError) as exc:
                apunta("tabla.#%d" % tabla, False,
                       "mod '%s': la tabla #%d no cuadra con el dump: %s"
                       % (nombre, tabla, exc))

        for celda in celdas:
            tabla, fila, offset = celda["table"], celda["row"], celda["offset"]
            direccion = _celda_str(tabla, fila, offset, celda["type"] or "")
            etiqueta = "celda.%s.%s" % (nombre, celda["where"])
            if not all(_entero_valido(x) for x in (tabla, fila, offset)):
                apunta(etiqueta, False,
                       "mod '%s': %s tiene table/row/offset no enteros o negativos"
                       % (nombre, direccion))
                continue
            spec = tables.get(tabla)
            if spec is None:             # ya se dijo en el chequeo de tabla
                continue
            if fila >= spec.count:
                apunta(etiqueta, False,
                       "mod '%s': %s fuera de rango (0..%d) de la tabla #%d"
                       % (nombre, direccion, spec.count - 1, tabla))
                continue
            typ = celda["type"] if isinstance(celda["type"], str) else None
            if typ == "bytes":
                # `types.type_size("bytes")` es None a proposito: el largo lo
                # declara el `value` (hex). Se mide con el mismo decodificador
                # que `apply` para que doctor y aplicacion cuenten igual.
                try:
                    size = len(mt.parse_hex(celda.get("value")))
                except mt.TypeError_ as exc:
                    apunta(etiqueta, False,
                           "mod '%s': %s tiene un value que no es hex valido para bytes: %s"
                           % (nombre, direccion, exc))
                    continue
            else:
                try:
                    size = mt.type_size(typ) if typ is not None else None
                except mt.TypeError_:
                    size = None
            if size is None:
                apunta(etiqueta, False,
                       "mod '%s': %s tiene un tipo no admitido"
                       % (nombre, direccion))
                continue
            if offset + size > spec.stride:
                apunta(etiqueta, False,
                       "mod '%s': %s cruza el stride de %d B de la tabla #%d"
                       % (nombre, direccion, spec.stride, tabla))
                continue
            if tabla in lon_payload and spec.row_offset(fila) + offset + size > lon_payload[tabla]:
                apunta(etiqueta, False,
                       "mod '%s': %s queda fuera del payload de %d B de la tabla #%d"
                       % (nombre, direccion, lon_payload[tabla], tabla))
                continue
            clave = (tabla, fila, offset)
            por_mod = por_celda.setdefault(clave, {})
            por_mod[nombre] = celda["override"] or por_mod.get(nombre, False)

        if len(celdas) > 1000:
            apunta("mod.%s.celdas" % nombre, False,
                   "mod '%s' cambia %d celdas en %d tabla(s): recuento obligatorio "
                   "de F19-C6 a partir de 1000" % (nombre, len(celdas), len(tablas)),
                   grave=False)

        for i, item in enumerate(mod.doc.get("text") or []):
            if not isinstance(item, dict) or "langs" not in item:
                continue
            langs = item.get("langs")
            if not isinstance(langs, list):
                continue
            faltan = [lang for lang in tables.NAMES_LANGS if lang not in langs]
            if faltan:
                apunta("mod.%s.texto.%s" % (nombre, item.get("id", i)), False,
                       "mod '%s': el texto id %s deja idiomas sin rellenar: %s"
                       % (nombre, item.get("id", i), ", ".join(faltan)), grave=False)

    for (tabla, fila, offset), mods in sorted(por_celda.items()):
        if len(mods) < 2 or any(mods.values()):
            continue
        apunta("conflicto.#%d.fila.%d" % (tabla, fila), False,
               "los mods %s escriben la misma celda %s sin override"
               % (" y ".join("'%s'" % nombre for nombre in sorted(mods)),
                  _celda_str(tabla, fila, offset)))

    return {"ok": all(c["ok"] for c in chequeos if c["fatal"]),
            "paquetes": nombres, "checks": chequeos,
            "fallos": sum(1 for c in chequeos if not c["ok"] and c["fatal"]),
            "avisos": sum(1 for c in chequeos if not c["ok"] and not c["fatal"])}
