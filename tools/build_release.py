#!/usr/bin/env python3
"""build_release.py - construye la release publicable, y la verifica antes de existir.

Que hace, en este orden:

  1. Lista blanca **explicita** (WHITELIST). No hay lista negra: lo que no esta
     escrito aqui no viaja, aunque este versionado.
  2. Extrae del **commit** con `git archive`, nunca del arbol de trabajo: un
     fichero sucio o sin versionar no puede colarse en la release.
  3. Comprueba la estructura: ni `fixtures/`, ni `tools/`, ni `informes/`, ni
     `local-no-abrir/`, ni `build/`, ni `.worktrees/`, ni `.md` que no este en la
     lista, ni `.bin`/`.idx`.
  4. Pasa el guardian (`tools/check_repo.py`) sobre la release.
  5. Comprueba que no viaja ninguna cadena del juego (hallazgo T10): la lista
     versionada de `tools/check_contenido_juego.py` se aplica al artefacto.
  6. Ejecuta la suite **dentro** de la release, sin `PKP_ROMFS`, sin `PYTHONPATH`
     y sin dejar `__pycache__` ni `.pytest_cache` en el artefacto.
  7. Solo si 3, 4, 5 y 6 pasan, la release aparece en `build/release/<version>/`.
     Si algo falla, el directorio temporal se borra y el comando sale con 1: no
     hay release a medias.

Version: sale de `pokopia.__version__` (la version del paquete). `pyproject.toml`
declara la misma desde la 0.1.0; si algun dia discrepan se avisa y manda
`pokopia.__version__`. No se inventa ninguna cifra.

Interprete: se ejecuta con el que declara `pyproject.toml` (`requires-python`),
porque la suite de dentro de la release se niega a firmar con otro. Con el
interprete equivocado esto no construye nada y sale con 2.

Uso:
    python tools/build_release.py --list   # la lista blanca, sin escribir nada
    python tools/build_release.py          # construye y verifica
"""

from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

#: Lo unico que viaja. Carpetas (sin barra final) incluyen todo su contenido
#: versionado; ficheros, uno a uno. Cualquier entrada que no exista en el commit
#: es un error, no un aviso: una release sin LICENSE no se publica.
#:
#: `docs/MOD-FORMAT.md` viaja en ingles y es el contrato que cita la CLI; la
#: version de trabajo en espanol (`docs/MOD-FORMAT.es.md`) **no** viaja.
WHITELIST = [
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
    # La CI viaja con el artefacto: es la prueba publica de que la suite corre
    # sin dump. No se edita el workflow, solo se hace visible (D-022).
    ".github/workflows/tests.yml",
    "PROCEDENCIA.md",
    "docs/QUICKSTART.md",
    "docs/COMMANDS.md",
    "docs/guide/install-mods.md",
    "docs/GLOSSARY.md",
    "docs/MOD-FORMAT.md",
    "docs/MAKE-A-MOD.md",
    "docs/INSTALL-AND-DIAGNOSE.md",
    "docs/MOD-OVERLAY.md",
    "docs/SPEC-CONTAINER.md",
    "docs/SPEC-NAMES.md",
    # Alcance de la 1.0: documento publico en ingles, enlazado desde README.
    "docs/ALCANCE-1.0.md",
    "patches",
    "pokopia",
    "schemas",
    "ejemplos",
    "tests",
    "pkp",
    "pkp.cmd",
    "pkp.py",
    "pkp_pack.py",
    "run-tests.py",
    "pyproject.toml",
]

#: Los unicos `.md` que pueden aparecer en la release (C5: ningun documento
#: interno en espanol). `PROCEDENCIA.md` lleva el nombre en espanol y el texto en
#: ingles a proposito: lo dice su primera linea. `patches/README.md` viaja por la
#: misma razon que `docs/MOD-FORMAT.md`: las reglas de lo que se publica tienen
#: que poder leerlas quien recibe el parche.
#:
#: Los `LEEME.md` de `ejemplos/` se declaran uno a uno: son las instrucciones
#: del ejemplo y viajan con el, no documentos internos. `ejemplos` ya es entrada
#: de la WHITELIST, pero la comprobacion de `.md` es una compuerta aparte: sin
#: estas lineas el builder rechaza la release (medido 19-nov).
#:
#: `docs/COMMANDS.md` viaja porque README lo anuncia como referencia publica.
#: `docs/guide/install-mods.md` viaja porque es la guia corta de dos paginas que
#: README anuncia; la referencia detallada sigue en `INSTALL-AND-DIAGNOSE.md`.
#: `docs/AÑADIR-FILAS.md` NO viaja: es una nota de trabajo en espanol y lleva
#: una ruta absoluta de la maquina del autor (linea 140).
MD_PERMITIDOS = {
    "README.md",
    "CHANGELOG.md",
    "PROCEDENCIA.md",
    "docs/QUICKSTART.md",
    "docs/COMMANDS.md",
    "docs/guide/install-mods.md",
    "docs/GLOSSARY.md",
    "docs/MOD-FORMAT.md",
    "docs/MAKE-A-MOD.md",
    "docs/INSTALL-AND-DIAGNOSE.md",
    "docs/MOD-OVERLAY.md",
    "docs/SPEC-CONTAINER.md",
    "docs/SPEC-NAMES.md",
    "docs/ALCANCE-1.0.md",
    "patches/README.md",
    "ejemplos/a1-texto-hueco0/LEEME.md",
    "ejemplos/a2-nameindex-hueco0/LEEME.md",
    "ejemplos/a7-cantidad-hueco0/LEEME.md",
    "ejemplos/b3-texto-nuevo/LEEME.md",
    "ejemplos/compuesto-merge-3-0-0/LEEME.md",
    "ejemplos/m3-add-copy/LEEME.md",
    "ejemplos/objeto-nuevo-3-0-0/LEEME.md",
    "ejemplos/texturas-3-0-0/LEEME.md",
    "ejemplos/update-zona-3-0-0/LEEME.md",
}

#: Prefijos que no pueden aparecer en la release pase lo que pase. La lista
#: blanca ya los excluye; esto es el cinturon ademas de los tirantes.
PREFIJOS_PROHIBIDOS = (
    "fixtures/", "tools/", "informes/", "local-no-abrir/", "build/", ".worktrees/",
)
SUFIJOS_PROHIBIDOS = (".bin", ".idx")


# ---------------------------------------------------------------------------
# Configuracion del repo
# ---------------------------------------------------------------------------


def _rango(expresion: str) -> tuple[tuple[int, int], tuple[int, int]]:
    """Convierte '>=3.11,<3.12' en ((3,11),(3,12)). Mismo criterio que run-tests.py."""
    partes = re.findall(r"(>=|<)\s*(\d+)\.(\d+)", expresion)
    if len(partes) != 2:
        raise SystemExit("requires-python no interpretable: %r" % expresion)
    return tuple((int(a), int(b)) for _, a, b in partes)  # type: ignore[return-value]


def config(raiz: Path) -> dict:
    return tomllib.loads((raiz / "pyproject.toml").read_text(encoding="utf-8"))


def version(raiz: Path) -> tuple[str, list[str]]:
    """Version del paquete y avisos. Manda `pokopia.__version__`."""
    avisos: list[str] = []
    fuente = (raiz / "pokopia" / "__init__.py").read_text(encoding="utf-8")
    encontrado = re.search(r'^__version__\s*=\s*"([^"]+)"', fuente, re.M)
    if not encontrado:
        raise SystemExit("pokopia/__init__.py no declara __version__")
    del_paquete = encontrado.group(1)

    declara = config(raiz).get("project", {}).get("version")
    if declara and declara != del_paquete:
        avisos.append(
            "pyproject.toml declara version %r y pokopia.__version__ es %r: "
            "se usa %s" % (declara, del_paquete, del_paquete)
        )
    return del_paquete, avisos


# ---------------------------------------------------------------------------
# git
# ---------------------------------------------------------------------------


def git(raiz: Path, *args: str, binario: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(raiz),
        capture_output=True,
        text=not binario,
        check=False,
    )


def versionados(raiz: Path, rev: str) -> set[str]:
    """Ficheros versionados en `rev`. Error claro si no es un repo git."""
    resultado = git(raiz, "ls-tree", "-r", "--name-only", rev)
    if resultado.returncode != 0:
        raise SystemExit(
            "no se puede leer el commit %s: %s" % (rev, resultado.stderr.strip())
        )
    return {linea for linea in resultado.stdout.splitlines() if linea}


def expandir(versionados_en_rev: set[str]) -> tuple[list[str], list[str]]:
    """Entradas de la lista blanca que existen en el commit y las que no."""
    ficheros: list[str] = []
    faltan: list[str] = []
    for entrada in WHITELIST:
        if entrada in versionados_en_rev:
            ficheros.append(entrada)
            continue
        dentro = sorted(
            f for f in versionados_en_rev if f.startswith(entrada.rstrip("/") + "/")
        )
        if dentro:
            ficheros.extend(dentro)
        else:
            faltan.append(entrada)
    return ficheros, faltan


# ---------------------------------------------------------------------------
# Comprobaciones sobre lo construido
# ---------------------------------------------------------------------------


def ficheros_de(release: Path) -> set[str]:
    return {
        camino.relative_to(release).as_posix()
        for camino in release.rglob("*")
        if camino.is_file()
    }


def comprobar_exactitud(release: Path, esperado: set[str]) -> list[str]:
    """La release tiene que ser exactamente la lista blanca expandida, ni uno mas."""
    presentes = ficheros_de(release)
    problemas = ["sobra en la release: " + rel for rel in sorted(presentes - esperado)]
    problemas += ["falta en la release: " + rel for rel in sorted(esperado - presentes)]
    return problemas


def comprobar_estructura(release: Path) -> list[str]:
    problemas: list[str] = []
    for camino in sorted(release.rglob("*")):
        if camino.is_dir():
            continue
        rel = camino.relative_to(release).as_posix()
        if any(rel.startswith(p) for p in PREFIJOS_PROHIBIDOS):
            problemas.append("ruta prohibida en la release: " + rel)
        if camino.suffix.lower() in SUFIJOS_PROHIBIDOS:
            problemas.append("bytes del contenedor en la release: " + rel)
        if camino.suffix.lower() == ".md" and rel not in MD_PERMITIDOS:
            problemas.append("markdown no declarado en la release: " + rel)
    return problemas


def correr_guardian(raiz: Path, release: Path) -> tuple[int, str]:
    resultado = subprocess.run(
        [sys.executable, str(raiz / "tools" / "check_repo.py"), str(release)],
        capture_output=True,
        text=True,
        check=False,
    )
    return resultado.returncode, (resultado.stdout + resultado.stderr).strip()


def correr_guardian_contenido(raiz: Path, release: Path) -> tuple[int, str]:
    """Compuerta T10: ninguna cadena del juego viaja en el artefacto."""
    resultado = subprocess.run(
        [sys.executable, str(raiz / "tools" / "check_contenido_juego.py"),
         str(release)],
        capture_output=True,
        text=True,
        check=False,
    )
    return resultado.returncode, (resultado.stdout + resultado.stderr).strip()


def correr_suite(release: Path, backup_dir: Path) -> tuple[int, str]:
    entorno = os.environ.copy()
    # Sin dump, sin herencia de rutas y sin dejar basura en el artefacto.
    for clave in ("PKP_ROMFS", "PKP_FULL", "PYTHONPATH"):
        entorno.pop(clave, None)
    entorno["PYTHONDONTWRITEBYTECODE"] = "1"
    # La suite del save escribe una copia de seguridad de un save **de fixture**
    # en `build/backups` (el destino por defecto del kit, relativo al cwd). Dentro
    # de la release eso seria un fichero de mas en el artefacto: se manda fuera.
    entorno["PKP_BACKUP_DIR"] = str(backup_dir)
    resultado = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
        cwd=str(release),
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    return resultado.returncode, (resultado.stdout + resultado.stderr).strip()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def listar(raiz: Path) -> int:
    del_paquete, avisos = version(raiz)
    print("Lista blanca de la release (%d entradas):" % len(WHITELIST))
    try:
        en_commit = versionados(raiz, "HEAD")
        ficheros, faltan = expandir(en_commit)
        por_entrada: dict[str, int] = {}
        for f in ficheros:
            for entrada in WHITELIST:
                if f == entrada or f.startswith(entrada.rstrip("/") + "/"):
                    por_entrada[entrada] = por_entrada.get(entrada, 0) + 1
                    break
        for entrada in WHITELIST:
            cuenta = por_entrada.get(entrada, 0)
            estado = "%d fichero(s)" % cuenta if cuenta else "NO VERSIONADO"
            print("  %-24s %s" % (entrada, estado))
        print("total versionado en HEAD: %d fichero(s)" % len(ficheros))
        if faltan:
            print("AVISO: entradas de la lista blanca que no estan en HEAD: %s"
                  % ", ".join(faltan))
    except SystemExit as exc:
        print("  (sin recuento: %s)" % exc)
    print("version: %s (pokopia.__version__)" % del_paquete)
    for aviso in avisos:
        print("AVISO: " + aviso)
    return 0


def construir(raiz: Path) -> int:
    configuracion = config(raiz)
    requiere = configuracion["project"]["requires-python"]
    minimo, maximo = _rango(requiere)
    if not (minimo <= sys.version_info[:2] < maximo):
        print(
            "ERROR: la suite de dentro de la release esta declarada para %s y este\n"
            "       interprete es %s. Ejecuta el constructor con el declarado, p. ej.:\n"
            "       <interprete>/python.exe tools/build_release.py"
            % (requiere, sys.version.split()[0]),
            file=sys.stderr,
        )
        return 2

    del_paquete, avisos = version(raiz)
    for aviso in avisos:
        print("AVISO: " + aviso)

    en_commit = versionados(raiz, "HEAD")
    ficheros, faltan = expandir(en_commit)
    if faltan:
        print(
            "ERROR: la lista blanca nombra ficheros que no estan en HEAD: %s"
            % ", ".join(faltan),
            file=sys.stderr,
        )
        return 1

    destino = raiz / "build" / "release" / del_paquete
    temporal = raiz / "build" / "release" / (del_paquete + ".tmp")
    if temporal.exists():
        shutil.rmtree(temporal)          # idempotente: una corrida cortada no estorba
    temporal.mkdir(parents=True)

    print("release  : %s" % destino, flush=True)
    print("commit   : %s" % git(raiz, "rev-parse", "HEAD").stdout.strip(), flush=True)
    print("ficheros : %d de %d entradas de la lista blanca"
          % (len(ficheros), len(WHITELIST)), flush=True)

    archivo = git(raiz, "archive", "--format=tar", "HEAD", "--", *ficheros, binario=True)
    if archivo.returncode != 0:
        shutil.rmtree(temporal, ignore_errors=True)
        print("ERROR: git archive fallo: %s" % archivo.stderr.decode("utf-8", "replace"),
              file=sys.stderr)
        return 1
    with tarfile.open(fileobj=io.BytesIO(archivo.stdout)) as tar:
        try:
            tar.extractall(temporal, filter="data")
        except TypeError:                # python < 3.11.4 sin el filtro
            tar.extractall(temporal)

    problemas = comprobar_estructura(temporal) + comprobar_exactitud(temporal, set(ficheros))
    if problemas:
        shutil.rmtree(temporal, ignore_errors=True)
        print("FAIL - %d problema(s) de estructura:" % len(problemas), file=sys.stderr)
        for problema in problemas:
            print("  - " + problema, file=sys.stderr)
        return 1

    codigo_guardian, salida_guardian = correr_guardian(raiz, temporal)
    primera = salida_guardian.splitlines()[0] if salida_guardian else "sin salida"
    print("guardian : " + primera, flush=True)
    if codigo_guardian != 0:
        shutil.rmtree(temporal, ignore_errors=True)
        print(salida_guardian, file=sys.stderr)
        print("FAIL: el guardian rechaza la release; no se escribe.", file=sys.stderr)
        return 1

    codigo_contenido, salida_contenido = correr_guardian_contenido(raiz, temporal)
    primera_contenido = (salida_contenido.splitlines()[0]
                         if salida_contenido else "sin salida")
    print("contenido : " + primera_contenido, flush=True)
    if codigo_contenido != 0:
        shutil.rmtree(temporal, ignore_errors=True)
        print(salida_contenido, file=sys.stderr)
        print("FAIL: cadenas del juego en la release; no se escribe.", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory() as basura:
        codigo_suite, salida_suite = correr_suite(temporal, Path(basura) / "backups")
    lineas = [linea for linea in salida_suite.splitlines() if linea.strip()]
    print("suite    : " + (lineas[-1] if lineas else "sin salida"), flush=True)
    if codigo_suite != 0:
        shutil.rmtree(temporal, ignore_errors=True)
        print(salida_suite, file=sys.stderr)
        print("FAIL: la suite falla dentro de la release; no se escribe.", file=sys.stderr)
        return 1

    # Segundo control, ya con la suite ejecutada: si algo escribio dentro del
    # artefacto, la release no esta limpia. Se borra el residuo conocido y se
    # exige que el contenido sea exactamente la lista blanca.
    residuo = temporal / "build"
    if residuo.exists():
        shutil.rmtree(residuo)
        print("AVISO: la suite dejo residuo en build/ dentro de la release: borrado.")
    problemas = comprobar_estructura(temporal) + comprobar_exactitud(temporal, set(ficheros))
    if problemas:
        shutil.rmtree(temporal, ignore_errors=True)
        print("FAIL - la release no quedo limpia tras la suite:", file=sys.stderr)
        for problema in problemas:
            print("  - " + problema, file=sys.stderr)
        return 1

    # Segundo control de contenido, sobre el artefacto ya ejecutado: la suite
    # no puede colar una cadena del juego en el periodo entre compuertas.
    codigo_contenido, salida_contenido = correr_guardian_contenido(raiz, temporal)
    if codigo_contenido != 0:
        shutil.rmtree(temporal, ignore_errors=True)
        print(salida_contenido, file=sys.stderr)
        print("FAIL: cadenas del juego tras la suite; no se escribe.", file=sys.stderr)
        return 1

    if destino.exists():
        shutil.rmtree(destino)
    temporal.rename(destino)

    total = sum(1 for _ in destino.rglob("*") if _.is_file())
    print("OK - release %s escrita en %s (%d ficheros)" % (del_paquete, destino, total))
    return 0


def main(argv: list[str] | None = None) -> int:
    analizador = argparse.ArgumentParser(
        description="Construye la release publicable con lista blanca y la verifica."
    )
    analizador.add_argument("--list", action="store_true",
                            help="imprime la lista blanca y sale, sin construir nada")
    opciones = analizador.parse_args(argv)
    if opciones.list:
        return listar(RAIZ)
    return construir(RAIZ)


if __name__ == "__main__":
    sys.exit(main())
