"""Verificador mecanico de informes. Sin modelo, sin coste, sin red.

Convierte en codigo la propuesta de la Regla 2: antes de entregar un informe, se
comprueba sin modelo lo que se puede comprobar sin criterio.

Que comprueba:

  ERROR   - aparece un termino de la lista externa de palabras prohibidas;
          - una tabla de «afirmaciones» no tiene columna de como se tumba (Regla 3).

  NOTA    - el mismo recuento aparece con cifras distintas (Regla 1/4): puede ser
            legitimo (historico, correccion, subconjunto) pero hay que mirarlo.

  AVISO   - cifra sin marca de procedencia `[MEDIDO]/[GITHUB]/[FUENTE]/[INFERENCIA]/
            [DECISION]` ni columna de evidencia, cuando su seccion no declara
            procedencia en ninguna parte;
          - absoluto sospechoso («todos», «nadie», «cero fallos», «100 %») sin dato
            que lo respalde (Regla 4).

Que NO comprueba, y hay que decirlo:

  - si una cifra es correcta (solo que lleve procedencia);
  - si el comando produce esa salida (eso se re-ejecuta a mano);
  - el contenido del juego si la lista externa no existe o esta vacia: eso ya no
    es un fallo, sino «sin restricciones declaradas» (Edu termino el juego el
    20-nov-2026). Se imprime el sello y el `exit` depende solo de los errores.

La lista de palabras prohibidas vive FUERA del repo, en
`local-no-abrir/palabras-no-permitidas.txt`, porque este fichero no debe contener
ese vocabulario ni en un comentario.

Uso:
    python tools/verificar_informe.py docs/INFORME-COMPLETO-2026-11-04.md
    python tools/verificar_informe.py --todo docs/*.md
    python tools/verificar_informe.py --autotest
"""

from __future__ import annotations

import pathlib
import re
import sys
import tempfile

PROCEDENCIA = re.compile(
    r"\[(MEDIDO|GITHUB|FUENTE|INFERENCIA|DECISI[ÓO]N|EXTERNO)", re.IGNORECASE)
COL_EVIDENCIA = re.compile(
    r"c[óo]mo|evidencia|fuente|m[ée]todo|procedencia|comprobaci[óo]n|refut", re.IGNORECASE)

ABSOLUTOS = [
    r"\btodos\b", r"\btodas\b", r"\bninguno\b", r"\bninguna\b", r"\bnadie\b",
    r"\bsiempre\b", r"\bnunca\b", r"\bcero\b", r"\bimposible\b",
    r"100\s*%", r"todo en verde", r"sin fallos", r"0 fallos", r"cero fallos",
]
RECUENTOS = [
    "tests", "commits", "ficheros", "tarjetas", "campos", "filas", "entradas",
    "checks", "comprobaciones", "blobs", "objetos",
]

NUMERO = re.compile(r"(?<![\w./§-])\d{2,}(?![\w./-])|\d+\s*%|\d+[.,]\d+")
SALIDA = re.compile(r"^\s*\$|^\s*>\s*\$|^\s*(git|python|gh|md5sum|pytest|ls|cat)\b")
METADATO = re.compile(r"^\*\*(Fecha|Alcance|Autor|Para|Regla de lectura)", re.IGNORECASE)
CITA = re.compile(r"«[^»]*»|\"[^\"]{3,}\"|‘[^’]*’")
FECHA_U_HORA = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}:\d{2}\b|\bv\d+\.\d+")

#: Sello para lista ausente o vacia: no es un fallo de comprobacion, es la
#: situacion declarada por Edu el 20-nov-2026 (juego terminado, sin spoilers).
SELLO_SIN_RESTRICCIONES = (
    "denylist vacía: sin restricciones declaradas; Edu terminó el juego el 20-nov-2026"
)


def cifra_de_verdad(texto: str) -> bool:
    return bool(NUMERO.search(FECHA_U_HORA.sub(" ", texto)))


def sin_codigo_inline(texto: str) -> str:
    return re.sub(r"`[^`]*`", " ", texto)


class Doc:
    def __init__(self, path: pathlib.Path):
        self.path = path
        self.lineas: list[tuple[int, str, bool]] = []  # (n, texto, en_bloque_codigo)
        self.seccion_procede: dict[int, bool] = {}
        self._leer()

    def _leer(self) -> None:
        en_bloque = False
        for i, cruda in enumerate(
                self.path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            t = cruda.rstrip()
            if t.lstrip().startswith("```"):
                en_bloque = not en_bloque
                self.lineas.append((i, t, True))
                continue
            self.lineas.append((i, t, en_bloque))
        # que secciones declaran procedencia en algun sitio
        seccion = 0
        declara: dict[int, bool] = {}
        asignacion: dict[int, int] = {}
        for n, t, cod in self.lineas:
            if not cod and re.match(r"^#{1,3}\s", t):
                seccion += 1
                declara.setdefault(seccion, False)
            asignacion[n] = seccion
            if not cod and PROCEDENCIA.search(t):
                declara[seccion] = True
        self.seccion_procede = {n: declara.get(s, False) for n, s in asignacion.items()}

    def cabeceras_de_tabla(self) -> dict[int, bool]:
        """Numero de linea de la cabecera -> si declara columna de evidencia."""
        salida: dict[int, bool] = {}
        in_tabla = False
        for n, t, cod in self.lineas:
            if cod:
                continue
            if t.lstrip().startswith("|"):
                if not in_tabla:
                    in_tabla = True
                    salida[n] = bool(COL_EVIDENCIA.search(t))
            else:
                in_tabla = False
        return salida


def verificar(doc: Doc, prohibidas: list[str]) -> tuple[list, list, list]:
    errores: list[str] = []
    notas: list[str] = []
    avisos: list[str] = []
    nombre = doc.path.name
    cabeceras = doc.cabeceras_de_tabla()
    filas_con_evidencia: set[int] = set()

    # marca las filas que caen bajo una cabecera con columna de evidencia
    cab_actual_ok = None
    for n, t, cod in doc.lineas:
        if n in cabeceras:
            cab_actual_ok = cabeceras[n]
            continue
        if not cod and not t.lstrip().startswith("|"):
            cab_actual_ok = None
        if cab_actual_ok:
            filas_con_evidencia.add(n)

    for n, t, cod in doc.lineas:
        if cod:
            continue
        limpio = sin_codigo_inline(t)
        if not limpio.strip() or limpio.lstrip().startswith("#") or METADATO.match(limpio):
            continue
        if "http" in limpio or "](" in limpio:
            continue

        # C3: contenido prohibido (se comprueba tambien en codigo: un nombre da igual donde este)
        for palabra in prohibidas:
            if palabra and palabra.lower() in t.lower():
                errores.append(f"{nombre}:{n} CONTENIDO PROHIBIDO segun la lista externa "
                               f"(termino no reproducido)")
        if cod:
            continue

        sin_citas = CITA.sub(" ", limpio)
        tiene_proc = bool(PROCEDENCIA.search(t)) or n in filas_con_evidencia \
            or doc.seccion_procede.get(n, False)

        if not tiene_proc and cifra_de_verdad(sin_citas) and not SALIDA.match(limpio):
            avisos.append(f"{nombre}:{n} cifra sin procedencia: {limpio.strip()[:88]}")

        if not tiene_proc:
            for patron in ABSOLUTOS:
                if re.search(patron, sin_citas, re.IGNORECASE):
                    avisos.append(f"{nombre}:{n} absoluto sin dato "
                                  f"(«{patron.strip(chr(92) + 'b')}»): {limpio.strip()[:88]}")
                    break

    # C2: recuentos con varias cifras
    vistos: dict[str, dict[str, list[int]]] = {}
    for n, t, cod in doc.lineas:
        if cod:
            continue
        limpio = sin_codigo_inline(t)
        for nombre_rec in RECUENTOS:
            for m in re.finditer(r"(\d{1,7})\s+" + nombre_rec + r"\b", limpio):
                vistos.setdefault(nombre_rec, {}).setdefault(m.group(1), []).append(n)
    for nombre_rec, valores in vistos.items():
        if len(valores) > 1:
            detalle = ", ".join(f"{v} (lineas {sorted(set(ls))[:4]})"
                                for v, ls in sorted(valores.items()))
            notas.append(f"{nombre}: RECUENTO CON VARIAS CIFRAS «{nombre_rec}»: {detalle}"
                         f" -> legitimo solo si son contextos distintos")

    # C4: tabla de afirmaciones sin columna de refutacion
    bloque: list[tuple[int, str]] = []
    for n, t, cod in doc.lineas + [(10 ** 9, "", False)]:
        if not cod and t.lstrip().startswith("|"):
            bloque.append((n, t))
            continue
        if bloque:
            cab = bloque[0][1]
            if re.search(r"afirmaci[óo]n", cab, re.IGNORECASE) and not COL_EVIDENCIA.search(cab):
                errores.append(f"{nombre}:{bloque[0][0]} tabla de afirmaciones sin columna "
                               f"de como se tumba (Regla 3)")
            bloque = []

    return errores, notas, avisos


def autotest() -> int:
    texto = (
        "## Seccion\n\n"
        "Nadie lo ha publicado y todo esta en verde.\n\n"
        "| Afirmacion | Valor |\n|---|---|\n| algo | 12 |\n\n"
        "Hay 78 tests y tambien 75 tests.\n"
    )
    fallos = 0
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "malo.md"
        p.write_text(texto, encoding="utf-8")
        e, notas, avisos = verificar(Doc(p), [])
        comprobaciones = [
            ("detecta absolutos", any("absoluto" in a for a in avisos)),
            ("detecta recuento con dos cifras", any("VARIAS CIFRAS" in x for x in notas)),
            ("detecta tabla sin refutacion", any("sin columna" in x for x in e)),
        ]
        for titulo, ok in comprobaciones:
            print(("  OK   " if ok else "  FALLO") + f" {titulo}")
            fallos += 0 if ok else 1
    return 1 if fallos else 0


def ruta_lista(doc: pathlib.Path | None) -> pathlib.Path | None:
    """Busca la lista de palabras prohibidas: env, luego hacia arriba desde el doc,
    luego en la raiz del repo del propio verificador."""
    import os
    env = os.environ.get("INFORME_DENYLIST")
    if env and pathlib.Path(env).exists():
        return pathlib.Path(env)
    if doc is not None:
        for base in [doc.resolve().parent, *doc.resolve().parents]:
            cand = base / "local-no-abrir" / "palabras-no-permitidas.txt"
            if cand.exists():
                return cand
    raiz = pathlib.Path(__file__).resolve().parent.parent
    cand = raiz / "local-no-abrir" / "palabras-no-permitidas.txt"
    return cand if cand.exists() else None


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv == ["--autotest"]:
        return autotest()

    mostrar_todo = "--todo" in argv
    args = [a for a in argv if a != "--todo"]

    lista = ruta_lista(pathlib.Path(args[0]))
    if lista is not None and lista.exists():
        prohibidas = [l.strip() for l in lista.read_text(encoding="utf-8").splitlines()
                      if l.strip() and not l.startswith("#")]
        sin_restricciones = not prohibidas
    else:
        prohibidas = []
        sin_restricciones = True

    tot_e = tot_n = tot_a = 0
    for arg in args:
        path = pathlib.Path(arg)
        if not path.exists():
            print(f"no existe: {path}")
            return 2
        e, notas, avisos = verificar(Doc(path), prohibidas)
        tot_e += len(e)
        tot_n += len(notas)
        tot_a += len(avisos)
        print(f"\n=== {path}   errores:{len(e)}  notas:{len(notas)}  avisos:{len(avisos)}")
        for x in e:
            print("  ERROR ", x)
        for x in notas:
            print("  NOTA  ", x)
        limite = None if mostrar_todo else 8
        for i, x in enumerate(avisos):
            if limite is not None and i >= limite:
                print(f"  aviso  ... y {len(avisos) - limite} avisos mas (--todo para verlos)")
                break
            print("  aviso ", x)

    print(f"\nTOTAL errores:{tot_e} notas:{tot_n} avisos:{tot_a}")
    if sin_restricciones:
        print(f"SELLO: {SELLO_SIN_RESTRICCIONES}")
    return 1 if tot_e else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
