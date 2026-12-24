"""Lote C · `config.json` del jugador e `i18n` del pack (CP 2.9.0 sobre Pokopia).

Fuentes leídas para este modulo: `CP-fuentes/config.md` (ConfigSchema,
AllowValues/AllowBlank/AllowMultiple/Default, `config.json` generado por el
jugador) y `CP-fuentes/translations.md` (carpeta `i18n`, token `{{i18n:clave}}`,
fallback automático a `default.json`). La diferencia con Stardew es el destino:
los textos se escriben en las tablas medidas `#4645`–`#4653` (nombres) y
`#4636`–`#4644` (descripciones), con `id` numérico —nunca un nombre de objeto
como identificador (D-043, NO REPLICABLE)—.

Reglas propias decididas en esta tarjeta (propuestas, no ratificadas por Edu):

* el esquema se declara en el manifiesto como `ConfigSchema` (nombre de CP;
  `config` se acepta como alias legado). `config.json` es un fichero **del
  pack**, opcional: si falta se usan los `Default` declarados;
* los tokens admitidos son `{{config:clave}}` y `{{i18n:clave}}`, con el
  argumento opcional `|default=texto` para `i18n` (CP lo documenta en
  `translations.md`). No hay UI en el juego: no se implementan las claves
  `config.<name>.name/description` de la guía de CP;
* resolución de `i18n`: fichero del idioma → `i18n/default.json` → `|default=`
  → **no escribir** (el slot conserva el texto original del juego). Eso es lo
  que aquí significa «cae al original»; en un id nuevo el slot queda vacío,
  como manda F19 §3.5 para idiomas no declarados;
* los idiomas son los nueve medidos en `tables.NAMES_LANGS` y ya mapeados en
  el vault (`wiki/pokopia/habitats.md` y `confort.md`): no se redescubren.
"""

from __future__ import annotations

import json
import os
import re
import zipfile
from dataclasses import dataclass, field

from .. import tables
from .errors import Report

#: Devuelto por `resolve` cuando no hay traducción: el llamador NO escribe.
MISSING = object()

CONFIG_CODES = ("config", "i18n")
CAMPO = {
    "default": "default",
    "allowvalues": "allow_values",
    "allowmultiple": "allow_multiple",
    "allowblank": "allow_blank",
    "description": "description",
    "section": "section",
}
CLAVE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,63}$")
TOKEN_RE = re.compile(
    r"\{\{\s*(config|i18n)\s*:\s*([^{}|]+?)\s*(?:\|\s*([^{}]*))?\}\}", re.I)
ARG_RE = re.compile(r"([A-Za-z][A-Za-z0-9]*)\s*=\s*([^|]*?)\s*(?:\||$)")
BOOLEANOS = {"true": True, "false": False}
#: Archivos de traducción admitidos: el genérico de CP y los nueve del dump.
IDIOMAS = ("default",) + tuple(lang.lower() for lang in tables.NAMES_LANGS)


@dataclass
class ConfigOption:
    """Una opción declarada en `ConfigSchema`."""

    name: str
    default: str = ""
    allow_values: tuple[str, ...] = ()
    allow_multiple: bool = False
    allow_blank: bool = False
    description: str = ""
    section: str = ""

    def acepta(self, valor: str) -> str | None:
        """Valor canónico si está permitido; `None` si no lo está."""
        if not self.allow_values:
            return valor
        buscado = valor.strip().lower()
        for permitido in self.allow_values:
            if permitido.lower() == buscado:
                return permitido
        return None


@dataclass
class PackSettings:
    """Estado resuelto de un pack: esquema, valores y traducciones."""

    path: str = ""
    schema: dict[str, ConfigOption] = field(default_factory=dict)
    values: dict[str, str] = field(default_factory=dict)
    translations: dict[str, dict[str, str]] = field(default_factory=dict)
    language: str = "default"
    files: list[str] = field(default_factory=list)

    def value(self, name: str) -> str:
        clave = name.strip().lower()
        if clave in self.values:
            return self.values[clave]
        opcion = self.schema.get(clave)
        return opcion.default if opcion is not None else ""

    def translate(self, key: str, lang: str | None = None) -> str | object:
        """Traducción del idioma, o la de `default.json`, o `MISSING`."""
        buscado = key.strip().lower()
        actual = (lang or self.language or "default").lower()
        found = self.translations.get(actual, {}).get(buscado)
        if found is None:
            found = self.translations.get("default", {}).get(buscado)
        return found if found is not None else MISSING

    def resolve(self, texto: str, lang: str | None = None,
                _depth: int = 0) -> str | object:
        """Sustituye los tokens de `texto`; `MISSING` si falta una traducción.

        `MISSING` no se convierte en texto: es la señal para que el llamador
        deje el slot intacto (caída al original). Con `|default=` se usa ese
        texto, que a su vez puede contener tokens (CP lo admite).
        """
        if not isinstance(texto, str) or "{{" not in texto:
            return texto
        if _depth > 4:
            return MISSING

        def turno(match: re.Match) -> str:
            kind = match.group(1).lower()
            clave = match.group(2).strip()
            args = dict(ARG_RE.findall(match.group(3) or ""))
            if kind == "config":
                if clave.lower() not in self.schema:
                    return match.group(0)
                return self.value(clave)
            valor = self.translate(clave, lang)
            if valor is not MISSING:
                return str(valor)
            if "default" in args:
                alternativa = self.resolve(args["default"], lang, _depth + 1)
                if alternativa is not MISSING:
                    return str(alternativa)
            return match.group(0)

        resultado = TOKEN_RE.sub(turno, texto)
        # Si queda algún token sin resolver, la traducción no existe: se cae
        # al original en vez de escribir la sintaxis del token en el juego.
        if TOKEN_RE.search(resultado):
            return MISSING
        return resultado


def _nombre_campo(raw: object) -> str | None:
    if not isinstance(raw, str):
        return None
    return CAMPO.get(re.sub(r"[-_]", "", raw.strip().lower()))


def _booleano(valor: object, *, por_defecto: bool = False) -> bool | None:
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, str):
        texto = valor.strip().lower()
        if texto in BOOLEANOS:
            return BOOLEANOS[texto]
    return None


def parse_schema(raw: object, rep: Report, where: str = "ConfigSchema"
                 ) -> dict[str, ConfigOption]:
    """`ConfigSchema` del manifiesto -> opciones validadas."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        rep.error("config.schema", "'ConfigSchema' debe ser un objeto", where)
        return {}
    opciones: dict[str, ConfigOption] = {}
    for nombre, item in raw.items():
        aqui = "%s.%s" % (where, nombre)
        if not isinstance(nombre, str) or not CLAVE_RE.match(nombre):
            rep.error("config.schema", "nombre de opcion no valido: %r" % nombre, aqui)
            continue
        clave = nombre.lower()
        if clave in opciones:
            rep.error("config.schema", "opcion duplicada: %r" % nombre, aqui)
            continue
        if not isinstance(item, dict):
            rep.error("config.schema", "la opcion %r debe ser un objeto" % nombre, aqui)
            continue
        campos: dict[str, object] = {}
        for key, value in item.items():
            canonico = _nombre_campo(key)
            if canonico is None:
                rep.error("config.schema", "campo desconocido %r en %r (validos: %s)"
                          % (key, nombre, ", ".join(sorted(CAMPO.values()))), aqui)
                continue
            if canonico in campos:
                rep.error("config.schema", "campo duplicado %r en %r" % (key, nombre), aqui)
            campos[canonico] = value

        permitidos: tuple[str, ...] = ()
        raw_values = campos.get("allow_values")
        if raw_values is not None:
            if isinstance(raw_values, str):
                permitidos = tuple(x.strip() for x in raw_values.split(",")
                                   if x.strip())
            elif isinstance(raw_values, (list, tuple)) and all(
                    isinstance(x, str) for x in raw_values):
                permitidos = tuple(x.strip() for x in raw_values if x.strip())
            else:
                rep.error("config.allow_values",
                          "AllowValues debe ser una cadena o lista de cadenas", aqui)
        multiple, blank = False, False
        for campo, valor in (("allow_multiple", campos.get("allow_multiple")),
                             ("allow_blank", campos.get("allow_blank"))):
            if valor is None:
                continue
            parsed = _booleano(valor)
            if parsed is None:
                rep.error("config.%s" % campo, "%s debe ser booleano" % campo, aqui)
            elif campo == "allow_multiple":
                multiple = parsed
            else:
                blank = parsed
        default = campos.get("default", "")
        if default is None:
            default = ""
        if not isinstance(default, str):
            if isinstance(default, bool):
                default = "true" if default else "false"
            elif isinstance(default, (int, float)):
                default = str(default)
            else:
                rep.error("config.default", "Default debe ser cadena", aqui)
                default = ""
        if not default.strip() and not blank:
            rep.error("config.default",
                      "la opcion %r necesita Default (AllowBlank no esta activo)"
                      % nombre, aqui)
        if permitidos and default and default not in permitidos:
            canonico = next((p for p in permitidos
                             if p.lower() == default.lower()), None)
            if canonico is None:
                rep.error("config.default",
                          "Default %r no esta en AllowValues" % default, aqui)
            else:
                default = canonico
        for campo in ("description", "section"):
            valor = campos.get(campo, "")
            if valor is not None and not isinstance(valor, str):
                rep.error("config.%s" % campo, "%s debe ser cadena" % campo, aqui)
        opciones[clave] = ConfigOption(
            name=nombre, default=default, allow_values=permitidos,
            allow_multiple=multiple, allow_blank=blank,
            description=str(campos.get("description") or ""),
            section=str(campos.get("section") or ""))
    return opciones


def _leer_json(ruta: str, rep: Report) -> dict | None:
    try:
        with open(ruta, "r", encoding="utf-8") as fh:
            return _json_desde_texto(fh.read(), ruta, rep)
    except OSError as exc:
        rep.error("config.io", "no se pudo leer %s: %s" % (ruta, exc), ruta)
        return None


def _json_desde_texto(texto: str, ruta: str, rep: Report) -> dict | None:
    try:
        doc = json.loads(texto)
    except (UnicodeError, json.JSONDecodeError) as exc:
        rep.error("config.json", "JSON invalido en %s: %s" % (ruta, exc), ruta)
        return None
    if not isinstance(doc, dict):
        rep.error("config.json", "%s: la raiz debe ser un objeto" % ruta, ruta)
        return None
    return doc


def _aplicar_config(settings: PackSettings, rep: Report,
                    schema: dict[str, ConfigOption], doc: dict) -> None:
    settings.files.append("config.json")
    for clave, valor in doc.items():
        where = "config.json"
        if not isinstance(clave, str) or clave.lower() not in schema:
            rep.error("config.unknown",
                      "opcion desconocida en config.json: %r (declaradas: %s)"
                      % (clave, ", ".join(sorted(schema)) or "ninguna"), where)
            continue
        opcion = schema[clave.lower()]
        if isinstance(valor, bool):
            texto = "true" if valor else "false"
        elif isinstance(valor, (int, float)):
            texto = str(valor)
        elif isinstance(valor, str):
            texto = valor.strip()
        else:
            rep.error("config.value", "%r debe ser cadena, booleano o numero"
                      % clave, where)
            continue
        if not texto and not opcion.allow_blank:
            rep.warning("config.blank",
                        "%r vacio: se usa Default %r" % (clave, opcion.default),
                        where)
            texto = opcion.default
        if texto and "," in texto and not opcion.allow_multiple:
            rep.error("config.allow_multiple",
                      "%r no admite varios valores (AllowMultiple=false)"
                      % clave, where)
            continue
        canonico = opcion.acepta(texto)
        if canonico is None:
            rep.error("config.allow_values",
                      "%r=%r no esta en AllowValues (%s)"
                      % (clave, texto, ", ".join(opcion.allow_values)), where)
            continue
        settings.values[clave.lower()] = canonico


def _aplicar_idioma(settings: PackSettings, rep: Report, nombre: str,
                    ruta: str, doc: dict) -> None:
    lang = nombre[:-5].lower()
    if lang not in IDIOMAS:
        rep.warning("i18n.language",
                    "idioma no reconocido en i18n/%s (hay: %s)"
                    % (nombre, ", ".join(IDIOMAS)), ruta)
        return
    tabla: dict[str, str] = {}
    for key, value in doc.items():
        if not isinstance(key, str) or not isinstance(value, str):
            rep.error("i18n.formato",
                      "las claves y los valores de %s deben ser cadenas" % nombre,
                      ruta)
            continue
        normal = key.strip().lower()
        if normal in tabla:
            rep.warning("i18n.duplicate",
                        "clave duplicada (sin distincion de mayusculas): %r"
                        % key, ruta)
        tabla[normal] = value
    settings.translations[lang] = tabla
    settings.files.append("i18n/" + nombre)


def _elegir_idioma(settings: PackSettings, rep: Report,
                   schema: dict[str, ConfigOption]) -> PackSettings:
    language = settings.value("language") if "language" in schema else "default"
    if language.lower() in IDIOMAS:
        settings.language = language.lower()
    else:
        rep.error("config.language",
                  "idioma %r no reconocido (hay: %s)"
                  % (language, ", ".join(IDIOMAS)), "config.json")
        settings.language = "default"
    return settings


def load_settings(path: str, rep: Report,
                  schema: dict[str, ConfigOption]) -> PackSettings:
    """Lee `config.json` e `i18n/*.json` del pack (carpeta o `.pkmod`).

    Nunca escribe en la carpeta: CP crea `config.json` al arrancar el juego,
    pero aquí el autor lo crea y el jugador lo edita a mano. Un `.pkmod`
    trae esos mismos ficheros en el ZIP (Lote C: un paquete cargado sin
    descomprimir debe resolver `{{config:...}}` y `{{i18n:...}}` igual).
    """
    settings = PackSettings(path=path, schema=schema)
    if not path:
        return settings
    if os.path.isfile(path) and zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            nombres = zf.namelist()
            if "config.json" in nombres:
                doc = _json_desde_texto(
                    zf.read("config.json").decode("utf-8", "replace"),
                    path + "!config.json", rep)
                if doc is not None:
                    _aplicar_config(settings, rep, schema, doc)
            for nombre in sorted(nombres):
                if not nombre.startswith("i18n/") or not nombre.endswith(".json") \
                        or nombre.count("/") != 1:
                    continue
                doc = _json_desde_texto(
                    zf.read(nombre).decode("utf-8", "replace"),
                    path + "!" + nombre, rep)
                if doc is not None:
                    _aplicar_idioma(settings, rep, nombre[5:], path + "!" + nombre, doc)
        return _elegir_idioma(settings, rep, schema)
    if not os.path.isdir(path):
        return settings
    config_path = os.path.join(path, "config.json")
    if os.path.isfile(config_path):
        doc = _leer_json(config_path, rep)
        if doc is not None:
            _aplicar_config(settings, rep, schema, doc)
    i18n_dir = os.path.join(path, "i18n")
    if os.path.isdir(i18n_dir):
        for nombre in sorted(os.listdir(i18n_dir)):
            if not nombre.endswith(".json"):
                continue
            ruta = os.path.join(i18n_dir, nombre)
            doc = _leer_json(ruta, rep)
            if doc is not None:
                _aplicar_idioma(settings, rep, nombre, ruta, doc)
    return _elegir_idioma(settings, rep, schema)


def _token_keys(args: str) -> dict[str, str]:
    return dict(ARG_RE.findall(args or ""))


def check_tokens(mod, rep: Report) -> None:
    """Comprueba los tokens declarados antes de aplicar nada."""
    textos: list[tuple[str, str]] = []
    for text in getattr(mod, "texts", []):
        textos.append((text.value, text.where()))
    for high in getattr(mod, "high_texts", []):
        textos.append((high.singular, high.where()))
        textos.append((high.plural, high.where()))
    settings = getattr(mod, "settings", None)
    if settings is None:
        return
    for texto, where in textos:
        if not isinstance(texto, str):
            continue
        for match in TOKEN_RE.finditer(texto):
            kind, clave = match.group(1).lower(), match.group(2).strip()
            args = _token_keys(match.group(3) or "")
            if kind == "config":
                if clave.lower() not in settings.schema:
                    rep.error("config.token",
                              "token {{config:%s}} sin opcion declarada en ConfigSchema"
                              % clave, where)
            elif settings.translate(clave, "default") is MISSING and "default" not in args:
                rep.warning("i18n.missing_key",
                            "clave %r sin traduccion en i18n/: se conserva el original"
                            % clave, where)
