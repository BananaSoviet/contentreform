#!/usr/bin/env python3
"""check_contenido_juego.py - ninguna cadena del juego en el artefacto publicable.

Compuerta del hallazgo T10 (docs/RESPUESTA-AUDITORIA-CLAUDE-2026-11-19.md):
`tools/check_repo.py` revisa estructura, pero no contenido, y la lista que vivia
en `local-no-abrir/palabras-no-permitidas.txt` es local y viaja vacia. Esta
compuerta es la contrapartida versionada: su lista esta aqui, en `tools/`, y
`tools/build_release.py` la ejecuta antes de escribir la release.

La lista se siembra con las cadenas medidas en la auditoria T10 y en su ronda 2:
los labels de `docs/SPEC-NAMES.md` (§6.3, §7, §8 y §12.3) y el nombre del mod de
pruebas. Ampliarla es una decision explicita: anadir la cadena nueva aqui y volver
a construir.

No lee `local-no-abrir/` ni el dump. Escanea los ficheros de texto del
directorio que se le pase (la release temporal, dentro del builder), con
comparacion insensible a mayusculas, e ignora los que no sean UTF-8 (binarios).

Uso:
    python tools/check_contenido_juego.py build/release/0.6.1.dev0
"""

from __future__ import annotations

import sys
from pathlib import Path

#: Cadenas del juego detectadas en la auditoria T10 y prohibidas en la release.
CADENAS_PROHIBIDAS = (
    "baya atania",
    "regalo-dipplin",
    "haba",
    "amuleto puro",
    "lodo negro",
    "restos",
    "huevo suerte",
    "mesa natural",
    "escudo habilidad",
    "regalo de",
    "sofá chic",
    "chic sofa",
    "alfombra redonda pequeña",
    "small round rug",
    "cama de camarote",
    "guest-room bed",
    "cama antigua",
    "antique bed",
)


def escanear(raiz: Path) -> tuple[list[str], int]:
    """Devuelve (hallazgos `ruta:linea: cadena`, numero de ficheros leidos)."""
    hallazgos: list[str] = []
    leidos = 0
    for camino in sorted(raiz.rglob("*")):
        if not camino.is_file() or camino.is_symlink():
            continue
        try:
            texto = camino.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue                      # binario o no legible: no es una cadena
        leidos += 1
        rel = camino.relative_to(raiz).as_posix()
        for numero, linea in enumerate(texto.splitlines(), 1):
            minusculas = linea.lower()
            for cadena in CADENAS_PROHIBIDAS:
                if cadena in minusculas:
                    hallazgos.append("%s:%d: %r" % (rel, numero, cadena))
    return hallazgos, leidos


def comprobar(raiz: Path) -> tuple[int, str]:
    """(0, resumen OK) o (1, resumen FAIL con todos los hallazgos)."""
    if not raiz.is_dir():
        return 2, "ERROR: no es un directorio: %s" % raiz
    hallazgos, leidos = escanear(raiz)
    if hallazgos:
        return 1, "FAIL - %d cadena(s) del juego en %d fichero(s):\n%s" % (
            len(hallazgos), leidos, "\n".join("  " + h for h in hallazgos))
    return 0, "OK - %d fichero(s) escaneado(s), 0 cadenas del juego" % leidos


def main(argv: list[str] | None = None) -> int:
    argumentos = sys.argv[1:] if argv is None else argv
    if len(argumentos) != 1:
        print("uso: python tools/check_contenido_juego.py <directorio>",
              file=sys.stderr)
        return 2
    codigo, salida = comprobar(Path(argumentos[0]))
    print(salida)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
