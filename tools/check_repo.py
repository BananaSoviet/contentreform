#!/usr/bin/env python3
"""check_repo.py - guardian ejecutable de publicacion del repo pokopia-tools.

Convierte `docs/NORMA-CONTENIDO-Y-PUBLICACION.md` en algo que falla solo. Cinco
comprobaciones que fallan, cada una con el fallo real que la motivo:

  1. sufijo o nombre prohibido  -> bytes del juego, claves, saves, certificados;
  2. fichero por encima de 5 MB -> un "ejemplo" de 200 MB es una carga, no un ejemplo;
  3. cadena con forma de secreto -> un token en un .md es un token filtrado;
  4. ruta local absoluta        -> el repo cuenta de que maquina salio y de donde;
  5. enlace relativo y ancla    -> un documento que enlaza a una seccion que no
                                   existe esta roto aunque el fichero exista;
     y todo documento empieza por titulo.

Y dos comprobaciones mas, que son la excepcion de D-020 y su cierre:

  6. `text[].expect` con texto en claro en un `mod.json` -> el formato acepta el
     texto del juego pegado tal cual, pero en el repo viaja `expect_sha256`
     (`docs/MOD-FORMAT.md` §3.1). El kit lo acepta, asi que el guardian avisa y
     el autor decide; publicarlo no.
  7. parches de codigo -> **una sola casa y con reglas** (`patches/`, D-020).
     Fuera de `patches/` un `.ips` o un `.pchtxt` es un fallo, como antes. Dentro
     de `patches/` solo se acepta el formato verificado: `patch.json` con
     `sha256` del original, version y build id, `expect`/`value` por offset,
     `revert` escrito, y un `patch.pchtxt` que coincida byte a byte con el
     manifiesto. Un `.ips` (binario opaco) no entra **ni dentro** de `patches/`.

No es un corrector de prosa: la longitud de una linea es gusto, publicar una clave
no. Exit 0 limpio, 1 con hallazgos.

Uso:
    python tools/check_repo.py              # el arbol del repo: solo lo publicable
    python tools/check_repo.py --todo       # el arbol entero, material interno incluido
    python tools/check_repo.py <directorio> # p. ej. la release construida
    python tools/check_repo.py --quiet      # solo el veredicto, sin la lista

Ambito y omisiones deliberadas (esto no es un olvido, es una decision):

  * **El guardian audita el artefacto, no el cuaderno de trabajo.** Sobre la raiz
    del repo, el barrido por defecto revisa **lo que viaja**: la lista blanca de
    `tools/build_release.py`, leida de ese fichero (una sola fuente de verdad, no
    dos listas que se desincronizan). El material interno —`informes/`,
    `tools/`, los `docs/` con fecha y los informes sueltos de la raiz— lleva
    rutas absolutas de la maquina del autor a proposito: son cuadernos de
    medicion, no documentacion publicable. Se cuenta y se informa de cuantos
    quedan fuera, para que la omision no sea silenciosa.
  * `--todo` barre el arbol entero, material interno incluido. Sirve para
    auditar el cuaderno; hoy da cientos de hallazgos y es el resultado esperado,
    no una averia. Con un directorio explicito nunca se aplica la lista blanca.
  * Se omiten `.git`, `build/`, `.worktrees/`, caches de Python y `local-no-abrir/`.
    `build/` y `.worktrees/` son artefactos regenerables; `local-no-abrir/` es el
    volcado legible del juego, ignorado por git y fuera del arbol versionado:
    revisarlo seria revisar el dump, que es justo lo que no se toca.
  * No se revisan enlaces de ficheros que no son `.md`, ni enlaces absolutos
    (`http`, `https`, `mailto`), ni anclas de ficheros que no son markdown.

Los patrones de ruta son de **una sola barra o contrabarra**. Para que una ruta
escapada para shell (la misma ruta con las barras invertidas duplicadas, dentro
de un bloque de codigo) no se cuele, el texto se normaliza antes de buscar:
cualquier racero de barras invertidas se reduce a una. Un marcador de posicion
documentado (la primera carpeta es literalmente `path`, `ruta`, `to`, `your`,
`tu`, `...` o `<...>`) se ignora a proposito: la ruta de ejemplo que la guia le
dice al lector que sustituya no es la maquina del autor.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import tomllib
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

#: Tope por fichero. Un texto tecnico de este repo no pasa de unos cientos de KB.
MAX_BYTES = 5 * 1024 * 1024

#: En minusculas: se compara contra `suffix.lower()` / `name.lower()`.
FORBIDDEN_SUFFIXES = {
    ".bin", ".idx", ".sav", ".keys", ".pem", ".p12", ".pfx", ".key", ".crt",
    ".nsp", ".xci", ".nca", ".ncz", ".nro", ".nso", ".npdm", ".kip", ".tik",
    ".ips",
}
FORBIDDEN_NAMES = {
    "prod.keys", "title.keys", "cmndat.bin", "ld_c0_r.bin", "li_c0_r.idx",
}

#: La casa de los parches de codigo (D-020). Es una excepcion **acotada**: un
#: fichero solo se acepta aqui si es texto y si cumple el formato verificado.
#: Fuera de esta carpeta no hay excepcion de ningun tipo.
PATCH_DIR = "patches"
PATCH_MANIFEST = "patch.json"
PATCH_TEXT = "patch.pchtxt"
PATCH_README = "README.md"
PATCH_FILES = {PATCH_README, PATCH_MANIFEST, PATCH_TEXT}
PATCH_FORMAT = 1
PATCH_STATUS = {"tested", "in-testing"}
PATCH_KEYS = {"patch_format", "name", "status", "target", "edits", "revert"}
TARGET_KEYS = {"file", "version", "build_id", "sha256"}
EDIT_KEYS = {"offset", "expect", "value", "why"}
#: Tope por fichero y por bytes declarados (esperados + nuevos). Un parche de
#: codigo son decenas de bytes; 4 KB es cien veces el margen y sigue sin ser un
#: sitio donde esconder codigo o datos del juego.
MAX_PATCH_FILE = 8 * 1024
MAX_PATCH_BYTES = 4096
PATCH_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
HEX_RE = re.compile(r"^[0-9a-fA-F]+$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
BUILD_ID_RE = re.compile(r"^[0-9a-f]{40,64}$")

#: Deliberadamente estrechos: un falso positivo cuesta tiempo de mantenedor, un
#: falso negativo publica un secreto.
SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "bloque de clave privada"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "token de GitHub"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b"), "token fino de GitHub"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "access key id de AWS"),
    (re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b"), "token de GitLab"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "token de Slack"),
]

#: Prefijos que no identifican a nadie y no son una fuga: la documentacion usa
#: marcadores de posicion para la carpeta del dump del lector (`path`, `ruta`,
#: `to`...), y el codigo puede nombrar carpetas estandar del sistema que existen
#: igual en cualquier PC (`Program Files`). Una ruta con un nombre de usuario, de
#: proyecto o de maquina si es una fuga, y esa no se perdona.
PLACEHOLDERS = {
    "path", "ruta", "to", "your", "tu", "<", "...",
    "program files", "program files (x86)",
}

#: Ruta con letra de unidad. El lookbehind evita que `https://` cuente: en
#: `https:` la letra va precedida de otra letra y no de un separador.
DRIVE_RE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]:[\\/])")
USERS_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]Users[\\/]", re.I)
#: Corta el resto de la linea en lo que ya no puede ser parte de la ruta.
FIN_RUTA_RE = re.compile(r"[\"'`<>\n\r|]")

#: Rutas que no llevan letra de unidad.
LOCAL_PATH_PATTERNS = [
    (re.compile(r"(?<![\w/])/home/[A-Za-z0-9_.-]+/"), "ruta de usuario POSIX"),
    # Partido en dos trozos a proposito: escrito de una pieza, el guardian
    # marcaria su propio codigo fuente como fuga (se ha visto: 1 hallazgo en
    # tools/check_repo.py antes de partirlo).
    (re.compile(r"(?<![\w/])/c/" + "Users/", re.I), "ruta MSYS de usuario"),
]

#: Ruta UNC de red: contrabarra doblada + nombre de maquina + contrabarra. Se
#: busca en el texto **sin** normalizar, porque la normalizacion de barras
#: dobles borraria justo la marca que la identifica. El lookbehind exige
#: principio de token para no confundirla con una ruta escapada para shell (en
#: la que las barras dobladas van pegadas a la letra de unidad).
#: Se compone con `chr(92)` para no contar barras a ojo ni marcar este fichero.
UNC_RE = re.compile(
    r"(?<![^\s\"'`(\[=,;])"
    + re.escape(chr(92) * 2)
    + r"[A-Za-z0-9_.$-]+"
    + re.escape(chr(92))
)

#: Directorios que no se recorren (ver la explicacion del docstring).
SKIP_DIRS = {
    ".git", ".worktrees", "build", "__pycache__", ".pytest_cache",
    "node_modules", ".venv", "venv", ".cache", "local-no-abrir",
}

TEXT_SUFFIXES = {
    ".md", ".txt", ".yml", ".yaml", ".json", ".py", ".sh", ".toml", ".cfg",
    ".ini", ".cmd", ".pchtxt", "", ".gitignore",
}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")


# ---------------------------------------------------------------------------
# Recorrido
# ---------------------------------------------------------------------------


def iter_files(raiz: Path) -> list[Path]:
    """Todos los ficheros bajo `raiz` menos los directorios de `SKIP_DIRS`.

    Tambien se salta un `.git` que sea **fichero**: en un worktree `.git` es un
    puntero de texto con la ruta absoluta del repo principal, y marcarlo seria
    marcar el propio mecanismo de git, no una fuga del autor.
    """
    salida: list[Path] = []
    for camino in raiz.rglob("*"):
        if not camino.is_file():
            continue
        if camino.name in SKIP_DIRS:
            continue
        relativas = camino.relative_to(raiz).parts[:-1]
        if any(parte in SKIP_DIRS for parte in relativas):
            continue
        salida.append(camino)
    return sorted(salida)


def _rel(path: Path, raiz: Path) -> str:
    return path.relative_to(raiz).as_posix()


def lista_blanca_publicable() -> list[str] | None:
    """La `WHITELIST` de `tools/build_release.py`, leida sin ejecutar nada.

    Se parsea el fichero con `ast` en vez de importarlo: importar el constructor
    de la release para saber que audita el guardian lo convertiria en una
    dependencia de ejecucion y arrastraria `tarfile`/`tomllib`. Devuelve `None`
    si no se puede leer, y entonces el guardian no omite nada (falla de mas en
    vez de callar de menos, que es el sentido del error).
    """
    ruta = RAIZ / "tools" / "build_release.py"
    try:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return None
    for nodo in arbol.body:
        if not isinstance(nodo, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "WHITELIST" for t in nodo.targets):
            continue
        try:
            valor = ast.literal_eval(nodo.value)
        except ValueError:
            return None
        if isinstance(valor, list) and all(isinstance(v, str) for v in valor):
            return valor
        return None
    return None


def ficheros_publicables(raiz: Path, entradas: list[str]) -> set[Path]:
    """Ficheros del arbol que cubre la lista blanca (carpetas expandidas)."""
    permitidos: set[Path] = set()
    for entrada in entradas:
        objetivo = raiz / entrada
        if objetivo.is_dir():
            permitidos.update(iter_files(objetivo))
        elif objetivo.is_file():
            permitidos.add(objetivo)
    return permitidos


def resumen_omitidos(omitidos: list[Path], raiz: Path) -> str:
    """Desglose `carpeta/ n` de lo que queda fuera, de mayor a menor."""
    cuenta: Counter[str] = Counter()
    for path in omitidos:
        partes = path.relative_to(raiz).parts
        cuenta[partes[0] + "/" if len(partes) > 1 else "(raiz)"] += 1
    return ", ".join("%s %d" % (clave, n) for clave, n in cuenta.most_common())


def _leer(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _normalizar_barras(texto: str) -> str:
    """Reduce cualquier racero de contrabarras a una sola.

    Una ruta con las barras invertidas duplicadas (la forma en que se escribe una
    ruta dentro de un bloque de codigo de shell) tiene que contar igual que la
    misma ruta con barras simples. No se insertan ni se quitan saltos de linea,
    asi que los numeros de linea siguen siendo validos.
    """
    while "\\\\" in texto:
        texto = texto.replace("\\\\", "\\")
    return texto


# ---------------------------------------------------------------------------
# 1 y 2: material prohibido y tamano
# ---------------------------------------------------------------------------


def check_forbidden(ficheros: list[Path], raiz: Path, errores: list[str]) -> None:
    for path in ficheros:
        rel = _rel(path, raiz)
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            errores.append(f"sufijo prohibido ({path.suffix.lower()}): {rel}")
        elif path.name.lower() in FORBIDDEN_NAMES:
            errores.append(f"nombre prohibido: {rel}")


def check_size(ficheros: list[Path], raiz: Path, errores: list[str]) -> None:
    for path in ficheros:
        try:
            tam = path.stat().st_size
        except OSError:
            continue
        if tam > MAX_BYTES:
            errores.append(
                "fichero de %.1f MB > 5 MB: %s" % (tam / 1024 / 1024, _rel(path, raiz))
            )


# ---------------------------------------------------------------------------
# 3 y 4: secretos y rutas locales
# ---------------------------------------------------------------------------


def _primera_carpeta(normalizado: str, desde: int) -> str:
    """Primera carpeta de la ruta que empieza en `desde` (`""` si es la raiz)."""
    resto = FIN_RUTA_RE.split(normalizado[desde:], 1)[0]
    return resto.replace("/", "\\").split("\\")[0].strip()


def rutas_locales(normalizado: str):
    """Cede (linea, etiqueta) por cada ruta absoluta del texto ya normalizado.

    La primera carpeta decide: si es un marcador de posicion documentado o una
    carpeta estandar del sistema, la ruta no dice nada de esta maquina y no es
    una fuga. Cualquier otra cosa (un usuario, un proyecto, un volcado) si lo es.
    """
    for match in DRIVE_RE.finditer(normalizado):
        linea = normalizado.count("\n", 0, match.start()) + 1
        if USERS_RE.match(normalizado[match.start():]):
            yield linea, "ruta absoluta de usuario de Windows"
            continue
        primera = _primera_carpeta(normalizado, match.end())
        if not primera or primera.lower() in PLACEHOLDERS:
            continue
        yield linea, "ruta absoluta con letra de unidad"

    for patron, etiqueta in LOCAL_PATH_PATTERNS:
        for match in patron.finditer(normalizado):
            yield normalizado.count("\n", 0, match.start()) + 1, etiqueta


def check_text_rules(ficheros: list[Path], raiz: Path, errores: list[str]) -> None:
    for path in ficheros:
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {
            ".gitignore", ".gitattributes",
        }:
            continue
        texto = _leer(path)
        if not texto:
            continue
        rel = _rel(path, raiz)
        ya_visto: set[tuple[str, int]] = set()

        hallazgos = [
            (texto.count("\n", 0, m.start()) + 1, etiqueta)
            for patron, etiqueta in SECRET_PATTERNS
            for m in patron.finditer(texto)
        ]
        hallazgos += list(rutas_locales(_normalizar_barras(texto)))
        hallazgos += [
            (texto.count("\n", 0, m.start()) + 1, "ruta UNC de red")
            for m in UNC_RE.finditer(texto)
        ]

        for linea, etiqueta in hallazgos:
            if (etiqueta, linea) in ya_visto:
                continue
            ya_visto.add((etiqueta, linea))
            errores.append(f"{etiqueta} en {rel}:{linea}")


# ---------------------------------------------------------------------------
# 5: titulo, enlaces relativos y anclas
# ---------------------------------------------------------------------------


def slug(titulo: str) -> str:
    """Ancla que GitHub genera para un titulo ATX."""
    texto = re.sub(r"<[^>]+>", "", titulo)          # html inline fuera
    texto = texto.strip().lower().rstrip("#").strip()
    texto = texto.replace("`", "").replace("*", "").replace("~", "")
    texto = "".join(c for c in texto if c.isalnum() or c in " -_")
    return texto.replace(" ", "-")


def anclas_de(path: Path) -> set[str]:
    """Anclas del documento, con el sufijo -1, -2 de los titulos repetidos."""
    vistas: Counter[str] = Counter()
    anclas: set[str] = set()
    en_bloque = False
    for linea in _leer(path).splitlines():
        if FENCE_RE.match(linea):
            en_bloque = not en_bloque
            continue
        if en_bloque:
            continue
        match = HEAD_RE.match(linea)
        if not match:
            continue
        base = slug(match.group(2))
        if base in vistas:
            vistas[base] += 1
            anclas.add("%s-%d" % (base, vistas[base]))
        vistas.setdefault(base, 0)
        anclas.add(base)
    return anclas


def check_links(ficheros: list[Path], raiz: Path, errores: list[str]) -> None:
    cache: dict[Path, set[str]] = {}
    for path in ficheros:
        if path.suffix.lower() != ".md":
            continue
        rel = _rel(path, raiz)
        texto = _leer(path)
        if not texto.lstrip().startswith("#"):
            errores.append(f"documento sin titulo inicial: {rel}")

        destinos: list[tuple[int, str]] = []
        en_bloque = False
        for numero, linea in enumerate(texto.splitlines(), 1):
            if FENCE_RE.match(linea):
                en_bloque = not en_bloque
                continue
            if en_bloque:
                continue
            for destino in LINK_RE.findall(INLINE_CODE_RE.sub("", linea)):
                destinos.append((numero, destino))

        for numero, destino in destinos:
            if re.match(r"^[a-z][a-z0-9+.-]*:", destino, re.I) or destino.startswith("mailto:"):
                continue
            fichero, _, ancla = destino.partition("#")
            fichero = fichero.split("?")[0]
            objetivo = (path.parent / fichero).resolve() if fichero else path
            if not objetivo.exists():
                errores.append(f"enlace relativo roto en {rel}:{numero} -> {destino}")
                continue
            if not ancla:
                continue
            if objetivo.suffix.lower() != ".md":
                errores.append(
                    f"ancla sobre un fichero que no es markdown en {rel}:{numero} -> {destino}"
                )
                continue
            if objetivo not in cache:
                cache[objetivo] = anclas_de(objetivo)
            if ancla not in cache[objetivo]:
                errores.append(f"ancla inexistente en {rel}:{numero} -> {destino}")


# ---------------------------------------------------------------------------
# 6: aviso de texto del juego en claro en un mod
# ---------------------------------------------------------------------------

#: Nombres de manifiesto de un mod (`pokopia.mod.manifest.MANIFEST` y su
#: legado `LEGACY_MANIFEST`): el guardian mira los dos, porque el formato
#: adoptado es `mod.toml` (D-028) y un mod legado sigue publicable.
MOD_MANIFESTS = ("mod.toml", "mod.json")


def avisos_de_texto_en_claro(ficheros: list[Path], raiz: Path) -> list[str]:
    """Avisos: `text[].expect` no vacio en un manifiesto de mod.

    El formato admite las dos formas y el kit las acepta a las dos
    (`docs/MOD-FORMAT.md` §3.1), pero un `expect` con texto es el texto del juego
    pegado tal cual desde el dump: en el repo viaja el sha256 del bloque. Por eso
    esto es un **aviso** y no un fallo: el guardian no puede distinguir un texto
    inventado de uno copiado, y no le toca adivinarlo; le toca no callarselo.

    Un manifiesto que no parsea no genera aviso: no es asunto de este guardian
    (el cargador del kit ya lo rechaza con su propio mensaje).
    """
    avisos: list[str] = []
    for path in ficheros:
        if path.name not in MOD_MANIFESTS:
            continue
        try:
            if path.name.endswith(".toml"):
                doc = tomllib.loads(_leer(path))
            else:
                doc = json.loads(_leer(path))
        except ValueError:
            continue
        textos = doc.get("text") if isinstance(doc, dict) else None
        if not isinstance(textos, list):
            continue
        rel = _rel(path, raiz)
        for i, raw in enumerate(textos):
            if not isinstance(raw, dict) or "expect_sha256" in raw:
                continue
            expect = raw.get("expect")
            if isinstance(expect, str) and expect.strip():
                avisos.append(
                    "%s: text[%d].expect no esta vacio (texto en claro; el repo "
                    "publica expect_sha256, docs/MOD-FORMAT.md §3.1)" % (rel, i)
                )
    return avisos


# ---------------------------------------------------------------------------
# 7: parches de codigo (patches/, D-020)
# ---------------------------------------------------------------------------

#: Un parche son dos ficheros de texto y nada mas. El manifiesto es el contrato
#: (identidad del original + offsets + bytes esperados + nuevos + reversion) y
#: el `.pchtxt` es ese mismo contrato en el formato que lee el cargador. El
#: guardian comprueba que los dos dicen exactamente lo mismo: un manifiesto que
#: promete una cosa y un parche que escribe otra es peor que no tener parche.


def _es_parche(rel: str) -> bool:
    return rel.split("/")[0] == PATCH_DIR


def _hex_bytes(valor, campo: str, rel: str, errores: list[str]) -> bytes | None:
    """Valida un campo de bytes en hex continuo (sin espacios) y lo devuelve."""
    if not isinstance(valor, str) or not valor:
        errores.append("%s: %s tiene que ser texto hex no vacio" % (rel, campo))
        return None
    if len(valor) % 2:
        errores.append("%s: %s tiene un numero impar de digitos hex" % (rel, campo))
        return None
    if not HEX_RE.match(valor):
        errores.append("%s: %s no es hex continuo (sin espacios)" % (rel, campo))
        return None
    return bytes.fromhex(valor)


def _leer_manifiesto(path: Path, rel: str, errores: list[str]):
    """Valida `patch.json`. Devuelve (build_id, [(offset, expect, value)])."""
    try:
        doc = json.loads(_leer(path))
    except ValueError as exc:
        errores.append("%s: no es JSON legible (%s)" % (rel, exc))
        return None
    if not isinstance(doc, dict):
        errores.append("%s: la raiz tiene que ser un objeto" % rel)
        return None

    sobran = sorted(set(doc) - PATCH_KEYS)
    if sobran:
        errores.append("%s: claves no declaradas: %s" % (rel, ", ".join(sobran)))
    if doc.get("patch_format") != PATCH_FORMAT:
        errores.append("%s: patch_format tiene que ser %d" % (rel, PATCH_FORMAT))
    nombre = doc.get("name")
    if not isinstance(nombre, str) or not PATCH_NAME_RE.match(nombre):
        errores.append("%s: 'name' no cumple ^[a-z0-9][a-z0-9._-]{0,63}$" % rel)
    elif nombre != path.parent.name:
        errores.append(
            "%s: 'name' (%s) no es el nombre de la carpeta (%s)"
            % (rel, nombre, path.parent.name)
        )
    if doc.get("status") not in PATCH_STATUS:
        errores.append("%s: 'status' tiene que ser tested o in-testing" % rel)

    target = doc.get("target")
    if not isinstance(target, dict):
        errores.append("%s: falta 'target'" % rel)
        return None
    sobran = sorted(set(target) - TARGET_KEYS)
    if sobran:
        errores.append("%s: claves no declaradas en target: %s" % (rel, ", ".join(sobran)))
    fichero = target.get("file")
    if not isinstance(fichero, str) or not fichero.strip() or "/" in fichero or "\\" in fichero:
        errores.append("%s: target.file tiene que ser un nombre de fichero sin ruta" % rel)
    if not isinstance(target.get("version"), str) or not target.get("version", "").strip():
        errores.append("%s: falta target.version" % rel)
    build_id = target.get("build_id")
    if not isinstance(build_id, str) or not BUILD_ID_RE.match(build_id):
        errores.append(
            "%s: target.build_id tiene que ser 40-64 caracteres hex en minusculas" % rel
        )
        build_id = ""
    sha = target.get("sha256")
    if not isinstance(sha, str) or not SHA256_RE.match(sha):
        errores.append("%s: falta target.sha256 (64 hex en minusculas)" % rel)

    revertir = doc.get("revert")
    if not isinstance(revertir, str) or not revertir.strip():
        errores.append("%s: falta 'revert' (como se revierte, en una linea)" % rel)

    edits = doc.get("edits")
    if not isinstance(edits, list) or not edits:
        errores.append("%s: 'edits' tiene que ser una lista con al menos una edicion" % rel)
        return None

    salida: list[tuple[int, str, str]] = []
    total = 0
    for i, raw in enumerate(edits):
        campo = "edits[%d]" % i
        if not isinstance(raw, dict):
            errores.append("%s: %s no es un objeto" % (rel, campo))
            continue
        sobran = sorted(set(raw) - EDIT_KEYS)
        if sobran:
            errores.append("%s: claves no declaradas en %s: %s" % (rel, campo, ", ".join(sobran)))
        offset = raw.get("offset")
        if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
            errores.append("%s: %s.offset tiene que ser un entero >= 0" % (rel, campo))
            continue
        esperado = _hex_bytes(raw.get("expect"), campo + ".expect", rel, errores)
        nuevo = _hex_bytes(raw.get("value"), campo + ".value", rel, errores)
        porque = raw.get("why")
        if not isinstance(porque, str) or not porque.strip() or len(porque) > 200:
            errores.append("%s: %s.why tiene que ser texto de 1 a 200 caracteres" % (rel, campo))
        if esperado is None or nuevo is None:
            continue
        if len(esperado) != len(nuevo):
            errores.append(
                "%s: %s.expect y %s.value tienen longitudes distintas (%d y %d)"
                % (rel, campo, campo, len(esperado), len(nuevo))
            )
            continue
        if esperado == nuevo:
            errores.append("%s: %s no cambia nada (expect == value)" % (rel, campo))
        total += len(esperado) + len(nuevo)
        salida.append((offset, esperado.hex(), nuevo.hex()))

    if total > MAX_PATCH_BYTES:
        errores.append(
            "%s: %d bytes declarados (expect + value) > %d: eso ya no es un parche de codigo"
            % (rel, total, MAX_PATCH_BYTES)
        )
    return build_id, salida


def _leer_pchtxt(path: Path, rel: str, errores: list[str]):
    """Valida `patch.pchtxt`. Devuelve (build_id, [(offset, bytes)])."""
    build_id: str | None = None
    pares: list[tuple[int, str]] = []
    for numero, linea in enumerate(_leer(path).splitlines(), 1):
        limpia = linea
        for marca in ("#", "//"):
            corte = limpia.find(marca)
            if corte >= 0:
                limpia = limpia[:corte]
        limpia = limpia.strip()
        if not limpia:
            continue
        donde = "%s:%d" % (rel, numero)
        if limpia.startswith("@"):
            if not limpia.lower().startswith("@nsobid-"):
                errores.append("%s: directiva no permitida (%s)" % (donde, limpia))
                continue
            valor = limpia[len("@nsobid-"):].strip().lower()
            if not BUILD_ID_RE.match(valor):
                errores.append("%s: @nsobid no es 40-64 caracteres hex" % donde)
            elif build_id is not None:
                errores.append("%s: dos directivas @nsobid" % donde)
            else:
                build_id = valor
            continue
        if '"' in limpia or "'" in limpia:
            errores.append("%s: escritura de cadena; el texto del juego no va en un parche" % donde)
            continue
        partes = limpia.split()
        if len(partes) != 2:
            errores.append("%s: se esperaba '<offset> <bytes>'" % donde)
            continue
        offset_txt, bytes_txt = partes
        cuerpo_offset = offset_txt[2:] if offset_txt.lower().startswith("0x") else offset_txt
        if not HEX_RE.match(cuerpo_offset):
            errores.append("%s: el offset no es hex" % donde)
            continue
        if len(bytes_txt) % 2 or not HEX_RE.match(bytes_txt):
            errores.append("%s: los bytes no son hex continuo y par" % donde)
            continue
        pares.append((int(cuerpo_offset, 16), bytes_txt.lower()))
    if build_id is None:
        errores.append("%s: falta la directiva @nsobid-<build id>" % rel)
    return build_id, pares


def _validar_parche(carpeta: Path, ficheros: list[Path], raiz: Path, errores: list[str]) -> None:
    rel_base = _rel(carpeta, raiz) + "/"
    manifiesto = carpeta / PATCH_MANIFEST
    texto = carpeta / PATCH_TEXT
    if not manifiesto.is_file():
        errores.append("%s sin %s: un parche sin sha256 ni reversion no se publica" % (rel_base, PATCH_MANIFEST))
        return
    if not texto.is_file():
        errores.append("%s sin %s: el manifiesto no es el parche" % (rel_base, PATCH_TEXT))
        return
    for path in ficheros:
        try:
            tam = path.stat().st_size
        except OSError:
            continue
        if tam > MAX_PATCH_FILE:
            errores.append(
                "%s: %.1f KB > %d KB de tope por fichero de parche"
                % (_rel(path, raiz), tam / 1024, MAX_PATCH_FILE // 1024)
            )

    leido = _leer_manifiesto(manifiesto, _rel(manifiesto, raiz), errores)
    escrito = _leer_pchtxt(texto, _rel(texto, raiz), errores)
    if leido is None or escrito is None:
        return
    build_manifiesto, ediciones = leido
    build_parche, pares = escrito

    if build_manifiesto and build_parche and build_parche[:40] != build_manifiesto[:40]:
        errores.append(
            "%s: el @nsobid del .pchtxt (%s) no es el build_id del manifiesto (%s)"
            % (rel_base, build_parche, build_manifiesto)
        )
    if sorted((offset, nuevo) for offset, _, nuevo in ediciones) != sorted(pares):
        errores.append(
            "%s: el .pchtxt no coincide con 'edits' del manifiesto (offsets o bytes distintos)"
            % rel_base
        )


def check_patches(ficheros: list[Path], raiz: Path, errores: list[str]) -> None:
    """La excepcion de D-020, acotada a `patches/` y a un formato verificable."""
    carpetas: dict[Path, list[Path]] = {}
    hay = False
    for path in ficheros:
        rel = _rel(path, raiz)
        if path.suffix.lower() == ".pchtxt" and not _es_parche(rel):
            errores.append(
                "parche de texto fuera de %s/: %s (D-020: solo tiene casa con manifiesto)"
                % (PATCH_DIR, rel)
            )
        if not _es_parche(rel):
            continue
        hay = True
        if path.suffix.lower() == ".ips":
            continue  # ya lo caza FORBIDDEN_SUFFIXES, y aqui no hay excepcion
        partes = rel.split("/")
        if len(partes) == 2:
            if path.name != PATCH_README:
                errores.append(
                    "fichero no permitido en %s/: %s (solo README.md y carpetas de parche)"
                    % (PATCH_DIR, rel)
                )
        elif len(partes) == 3:
            if path.name not in PATCH_FILES:
                errores.append(
                    "fichero no permitido en un parche: %s (solo %s y %s)"
                    % (rel, PATCH_MANIFEST, PATCH_TEXT)
                )
            else:
                carpetas.setdefault(path.parent, []).append(path)
        else:
            errores.append("parche anidado en mas de una carpeta: %s" % rel)

    if hay and not (raiz / PATCH_DIR / PATCH_README).is_file():
        errores.append(
            "%s/ sin README.md: la carpeta explica sus reglas, o no es publicable" % PATCH_DIR
        )
    for carpeta, dentro in sorted(carpetas.items()):
        _validar_parche(carpeta, dentro, raiz, errores)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    argumentos = list(sys.argv[1:] if argv is None else argv)
    quiet = False
    if "--quiet" in argumentos:
        quiet = True
        argumentos.remove("--quiet")
    todo = False
    if "--todo" in argumentos:
        todo = True
        argumentos.remove("--todo")
    if "-h" in argumentos or "--help" in argumentos:
        print(__doc__)
        return 0
    if len(argumentos) > 1:
        print("uso: python tools/check_repo.py [directorio] [--todo] [--quiet]", file=sys.stderr)
        return 2

    raiz = Path(argumentos[0]).resolve() if argumentos else RAIZ
    if not raiz.is_dir():
        print(f"ERROR: no es un directorio: {raiz}", file=sys.stderr)
        return 2

    ficheros = iter_files(raiz)

    # Barrido por defecto de la raiz del repo: solo lo que viaja en la release.
    # Con un directorio explicito se revisa entero (asi se audita la release).
    omitidos: list[Path] = []
    if not argumentos and not todo:
        entradas = lista_blanca_publicable()
        if entradas is not None:
            publicables = ficheros_publicables(raiz, entradas)
            omitidos = [path for path in ficheros if path not in publicables]
            ficheros = [path for path in ficheros if path in publicables]

    errores: list[str] = []
    check_forbidden(ficheros, raiz, errores)
    check_size(ficheros, raiz, errores)
    check_text_rules(ficheros, raiz, errores)
    check_links(ficheros, raiz, errores)
    check_patches(ficheros, raiz, errores)
    avisos = avisos_de_texto_en_claro(ficheros, raiz)

    nota = ""
    if omitidos:
        nota = (
            "\n     %d fichero(s) internos fuera de alcance (no viajan en la release): %s"
            "\n     para auditar tambien el cuaderno de trabajo: --todo\n"
            % (len(omitidos), resumen_omitidos(omitidos, raiz))
        )

    bloque_avisos = ""
    if avisos:
        bloque_avisos = "\n     AVISO - %d aviso(s) que no fallan el guardian:\n" % len(avisos)
        bloque_avisos += "".join(
            "       - %s\n" % aviso if not quiet else "" for aviso in avisos
        )
        if quiet:
            bloque_avisos += "       (usa sin --quiet para ver la lista)\n"

    if errores:
        print(f"FAIL - {len(errores)} problema(s):\n")
        if not quiet:
            for error in errores:
                print(f"  - {error}")
        else:
            print("  (usa sin --quiet para ver la lista)")
        print(bloque_avisos, end="")
        print(nota, end="")
        return 1

    print(
        f"OK - {len(ficheros)} ficheros revisados: sin material prohibido, "
        "sin ficheros de mas de 5 MB, sin secretos, sin rutas locales, "
        "enlaces y anclas resuelven."
    )
    print(bloque_avisos, end="")
    print(nota, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
