#!/usr/bin/env python3
"""Genera `pokopia/tables/censo300.py`: geometria de las textpool y records64 de 3.0.0.

Solo lectura del dump. Criterio identico al de la auditoria
`informes/t_3b6193d7/audit.py::classify` (todo-o-nada por payload):

  textpool    `textpool.es_tabla` acepta el payload entero: count 1..20000,
              version 2 en +4, bytes 8..64 a cero, `count` filas de 8 B
              (u32 a, u32 b), pool contiguo de cadenas UTF-8 NUL-delimitadas
              desde 64+8*count, cola <= 16 B.
  records64   payload >= 64 B, bytes 8..64 a cero, count@+0 en 1..20000,
              version@+4 en {0,2,3}, y un unico stride 1..256 tal que
              len = 64 + count*stride (cola 0) o 64 + count*stride + 4 (cola 4).

Cuando `count` divide a 4 (count en {1,2,4}) el tamano admite dos formas
`(stride, cola)` a la vez. Medido en las 487 no ambiguas con cola: los 4 B de
cola son cero en 486 (probe_cola.py). Regla aplicada en las 659 ambiguas:
si los 4 ultimos bytes son cero se declara la forma con cola (stride menor);
si no lo son, la forma sin cola (stride mayor = +4).

Uso:  python tools/gen_censo300_specs.py            # regenera el modulo
      python tools/gen_censo300_specs.py --check    # solo compara (no escribe)
"""
from __future__ import annotations

import argparse
import os
import struct
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from pokopia import bases  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS") or r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
DESTINO = os.path.join(RAIZ, "pokopia", "tables", "censo300.py")
STRIDES = range(1, 257)

CABECERA = '''"""Geometria medida de las 2.684 `textpool` y las 2.450 `records64` de 3.0.0.

**Generado** por `tools/gen_censo300_specs.py` desde el contenedor 3.0.0
(`LD_C0_R.BIN` md5 13b92e73cb22de116762d9a838a7e4a3). No se edita a mano: se
regenera y se compara. Solo geometria (tamano, cabecera, filas, version);
ni un texto del juego ni nombre de campo.

  textpool   `count` filas de 8 B (u32 a, u32 b) y pool contiguo; version 2;
             64 B de cabecera; pool en 64 + 8*count. Los campos NO se nombran:
             el destino de cada tabla es [NP] (`informes/t_75439fa6`). El
             idioma se declara solo en los bloques alineados de 9 cuya firma
             de guion coincide con la del bloque declarado `#4905`–`#4913`
             (`BLOQUES_IDIOMA`, 283 de 298; `informes/t_a7defe12`).
             Geometria validada con `textpool.validar` (0 problemas).
  records64  cabecera de 64 B (bytes 8..64 a cero), `count`@+0, `version`@+4
             en {0,2,3}, `count` filas de `stride` B y, en algunas, 4 B de
             cola a cero (`tail` = 4). Los campos NO se nombran: no hay
             consumidor ni traza que diga que significan.

Codificacion compacta (un token por entrada, separados por espacios):

  TEXTPOOL   "indice:count"
  RECORDS64  "indice:count:stride:version:tail"

`tail` es 0 o 4. En las entradas con `count` en {1, 2, 4} el tamano admite dos
descomposiciones; la regla medida esta en el generador (y en el informe).
"""

from __future__ import annotations

__all__ = ["TEXTPOOL", "RECORDS64", "generado"]

'''

PLANTILLA = '''TEXTPOOL: tuple[tuple[int, int], ...] = tuple(
    (int(a), int(b)) for a, b in (t.split(":") for t in _TEXTPOOL.split())
)

RECORDS64: tuple[tuple[int, int, int, int, int], ...] = tuple(
    tuple(int(x) for x in t.split(":")) for t in _RECORDS64.split()
)

#: Orden de idiomas de los bloques alineados de 9 (igual que `registry.NAMES_LANGS`).
IDIOMAS: tuple[str, ...] = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")

#: Primer indice de cada bloque de 9 con idioma declarado (283 de 298).
BLOQUES_IDIOMA: tuple[int, ...] = tuple(
    int(x) for x in _BLOQUES_IDIOMA.split()
)

_LANG_POR_ID = {inicio + k: lang for inicio in BLOQUES_IDIOMA
                for k, lang in enumerate(IDIOMAS)}


def idioma(index: int) -> str | None:
    """Idioma del textpool `index` si su bloque de 9 tiene evidencia; si no None."""
    return _LANG_POR_ID.get(index)


def generado() -> dict[str, int]:
    """Cifras de control del propio modulo (para tests y para el informe)."""
    return {
        "textpool": len(TEXTPOOL),
        "records64": len(RECORDS64),
        "records64_tail": sum(1 for *_, tail in RECORDS64 if tail),
        "bloques_idioma": len(BLOQUES_IDIOMA),
    }
'''


def _tokens(items: list[str], por_linea: int = 8) -> str:
    lineas = []
    for k in range(0, len(items), por_linea):
        lineas.append(" ".join(items[k:k + por_linea]))
    return "\n".join(lineas)


def _guion(textos: list[str]) -> dict[str, int]:
    """Recuento por clase de guion (sin guardar ni imprimir texto del juego)."""
    c = {"kana": 0, "cjk": 0, "hangul": 0, "latin_ext": 0, "ascii": 0, "otro": 0}
    for s in textos:
        for ch in s:
            o = ord(ch)
            if 0x3040 <= o <= 0x30FF:
                c["kana"] += 1
            elif 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF:
                c["cjk"] += 1
            elif 0xAC00 <= o <= 0xD7A3:
                c["hangul"] += 1
            elif 0x00C0 <= o <= 0x024F:
                c["latin_ext"] += 1
            elif o < 128:
                c["ascii"] += 1
            else:
                c["otro"] += 1
    return c


def _es_bloque_idioma(gs: list[dict[str, int]]) -> bool:
    """Firma de guion canonica jp, Latin x5, zh-TW, kr, zh-CN por posicion.

    Solo se declara idioma cuando el guion dominante de las nueve posiciones
    coincide con el del bloque declarado `#4905`–`#4913`: kana en 0, cjk en 6
    y 8, hangul en 7 y latin (ascii + latin_ext) dominando en 1..5. Los
    bloques con contenido identico en las nueve posiciones, solo ASCII o de
    texto minimo no pasan y quedan con `language=None`.
    """
    def g(p, k):
        return gs[p].get(k, 0)

    if not (g(0, "kana") and g(0, "kana") > g(0, "cjk")
            and g(0, "kana") > g(0, "hangul")):
        return False
    if not (g(6, "cjk") and g(6, "cjk") > g(6, "kana")
            and g(6, "cjk") > g(6, "hangul")):
        return False
    if not (g(7, "hangul") and g(7, "hangul") > g(7, "cjk")
            and g(7, "hangul") > g(7, "kana")):
        return False
    if not (g(8, "cjk") and g(8, "cjk") > g(8, "kana")
            and g(8, "cjk") > g(8, "hangul")):
        return False
    for p in range(1, 6):
        latin = g(p, "ascii") + g(p, "latin_ext")
        if latin <= g(p, "kana") + g(p, "cjk") + g(p, "hangul"):
            return False
    return True


def _bloques_idioma(tp: dict[int, int], guion: dict[int, dict[str, int]],
                    desc_start: int) -> tuple[int, ...]:
    """Primeres ids de los bloques alineados de 9 con idioma demostrado.

    Los tramos son corridas de ids consecutivos de textpool (censo + las 9
    descripciones `#4905`–`#4913`); dentro de cada tramo los bloques empiezan
    al inicio y avanzan de 9 en 9. Solo cuentan bloques cuyos 9 miembros son
    textpool del censo y pasan `_es_bloque_idioma`.
    """
    todos = sorted(set(tp) | set(range(desc_start, desc_start + 9)))
    tramos = []
    ini = prev = todos[0]
    for i in todos[1:]:
        if i == prev + 1:
            prev = i
            continue
        tramos.append((ini, prev))
        ini = prev = i
    tramos.append((ini, prev))
    bloques = []
    for a, b in tramos:
        k = a
        while k + 8 <= b:
            g = list(range(k, k + 9))
            if all(i in tp for i in g) and _es_bloque_idioma([guion[i] for i in g]):
                bloques.append(k)
            k += 9
    return tuple(bloques)


def medir(romfs: str):
    idx = os.path.join(romfs, "LI_C0_R.IDX")
    binp = os.path.join(romfs, "LD_C0_R.BIN")
    base = bases.identify(idx, binp)
    if base is None or base.name != "3.0.0":
        raise SystemExit("este generador solo vale para la base 3.0.0 (vi %s)"
                         % (base.name if base else None))
    entries = ktgl.read_index(idx)
    bin_data = ktgl.read_file(binp)
    # Excluye las 32 specs escritas a mano (y las anteriores del propio censo,
    # para que regenerar sea idempotente); el resto se clasifica otra vez.
    ya = {s.index for s in registry.known("3.0.0")}
    try:
        from pokopia.tables import censo300 as previo
        ya -= {i for i, _ in previo.TEXTPOOL} | {r[0] for r in previo.RECORDS64}
    except ImportError:
        pass
    tp: dict[int, int] = {}
    rec: dict[int, tuple[int, int, int, int]] = {}
    guion: dict[int, dict[str, int]] = {}
    ambiguas = 0
    for i, e in enumerate(entries):
        if e.raw_size == 0 or i in ya:
            continue
        blob = ktgl.unpack_entry(bin_data, e, i)
        n = len(blob)
        if blob[:4] == b"GT1G":
            continue
        if n <= 4_000_000:
            try:
                t = textpool.es_tabla(blob, i)
            except Exception:
                t = None
            if t is not None:
                problemas = textpool.validar(t, blob)
                if problemas:
                    raise SystemExit("#%d: textpool.validar da %d problemas: %s"
                                     % (i, len(problemas), problemas[:3]))
                tp[i] = t.count
                guion[i] = _guion(t.textos(blob))
                continue
        if n < 64:
            continue
        c0, c1 = struct.unpack_from("<II", blob, 0)
        if c0 == 1 and 8 + 8 * c1 == n:
            continue                                  # pares_01000000
        if not (1 <= c0 <= 20000 and c1 in (0, 1, 2, 3) and not any(blob[8:64])):
            continue
        hits = []
        for s in STRIDES:
            if 64 + c0 * s == n:
                hits.append((s, 0))
            if 64 + c0 * s + 4 == n:
                hits.append((s, 4))
        if not hits:
            continue
        if len(hits) == 1:
            s, tail = hits[0]
        else:
            if len(hits) != 2:
                raise SystemExit("#%d: %d descomposiciones: %s" % (i, len(hits), hits))
            ambiguas += 1
            (s_menor, t_menor), (s_mayor, t_mayor) = hits
            if blob[-4:] == b"\x00\x00\x00\x00":
                # consistente con la cola medida (u32 a cero) -> forma con cola
                s, tail = s_menor, t_menor
            else:
                s, tail = s_mayor, t_mayor
        rec[i] = (c0, s, c1, tail)
    bloques = _bloques_idioma(tp, guion, base.text_desc_start)
    return tp, rec, ambiguas, bloques


def construir(tp, rec, bloques) -> str:
    tok_tp = ["%d:%d" % (i, c) for i, c in sorted(tp.items())]
    tok_rec = ["%d:%d:%d:%d:%d" % ((i,) + rec[i]) for i in sorted(rec)]
    tok_bloques = [str(i) for i in bloques]
    partes = [CABECERA,
              '_TEXTPOOL = """\n' + _tokens(tok_tp) + '\n"""\n\n',
              '_RECORDS64 = """\n' + _tokens(tok_rec) + '\n"""\n\n',
              '_BLOQUES_IDIOMA = """\n' + _tokens(tok_bloques, 12) + '\n"""\n\n',
              PLANTILLA]
    return "".join(partes)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="compara con el modulo existente sin escribirlo")
    ap.add_argument("--romfs", default=ROMFS)
    args = ap.parse_args()
    tp, rec, ambiguas, bloques = medir(args.romfs)
    texto = construir(tp, rec, bloques)
    print("textpool %d  records64 %d (ambiguas %d)  bloques con idioma %d"
          "  -> %d B de modulo"
          % (len(tp), len(rec), ambiguas, len(bloques),
             len(texto.encode("utf-8"))))
    if args.check:
        with open(DESTINO, encoding="utf-8") as fh:
            actual = fh.read()
        if actual == texto:
            print("censo300.py al dia")
            return 0
        print("censo300.py DIFIERE del dump")
        return 1
    with open(DESTINO, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)
    print("escrito %s" % DESTINO)
    return 0


if __name__ == "__main__":
    sys.exit(main())
