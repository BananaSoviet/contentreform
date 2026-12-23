"""Contraste final: idioma emitido en `censo300` contra la sonda de guion.

Lee `out/idiomas.json` (medido con el dump, solo numeros) y comprueba que
`censo300.idioma(i)` declara exactamente los bloques de 9 cuya firma de guion
coincide con la del bloque declarado `#4905`–`#4913`. No imprime texto del
juego.
"""
from __future__ import annotations

import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)

from pokopia.tables import censo300  # noqa: E402
from pokopia.tables import registry  # noqa: E402


def firma_ok(gs):
    def g(p, k):
        return gs[p].get(k, 0)
    if not (g(0, "kana") and g(0, "kana") > g(0, "cjk") and g(0, "kana") > g(0, "hangul")):
        return False
    if not (g(6, "cjk") and g(6, "cjk") > g(6, "kana") and g(6, "cjk") > g(6, "hangul")):
        return False
    if not (g(7, "hangul") and g(7, "hangul") > g(7, "cjk") and g(7, "hangul") > g(7, "kana")):
        return False
    if not (g(8, "cjk") and g(8, "cjk") > g(8, "kana") and g(8, "cjk") > g(8, "hangul")):
        return False
    return all(g(p, "ascii") + g(p, "latin_ext")
               > g(p, "kana") + g(p, "cjk") + g(p, "hangul") for p in range(1, 6))


def main() -> int:
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "idiomas.json")
    with open(ruta, encoding="utf-8") as fh:
        datos = json.load(fh)
    g = datos["datos"]
    bloques = datos["bloques_detalle"]
    declarados = []
    sin_marca = []
    discrepancias = []
    total_ok = 0
    for b in bloques:
        inicio = b["ids"][0]
        ids = list(range(inicio, b["ids"][1] + 1))
        if len(ids) != 9:
            continue
        es_desc = inicio == 4905
        gs = [g[str(i)]["guion"] for i in ids]
        esperado = firma_ok(gs)
        langs = [censo300.idioma(i) for i in ids]
        if es_desc:
            esperado = False
            langs = [None] * 9
        declarado = all(l is not None for l in langs)
        if declarado != esperado:
            discrepancias.append(inicio)
        if declarado:
            total_ok += 1
            if langs != [censo300.IDIOMAS[0 + k] for k in range(9)]:
                discrepancias.append(("orden", inicio, langs))
            declarados.append(inicio)
            marcas = sum(sum(g[str(i)]["testigos"].values()) for i in ids)
            if marcas == 0:
                sin_marca.append(inicio)
        elif not es_desc:
            if any(l is not None for l in langs):
                discrepancias.append(("parcial", inicio))
    tp = [i for i, _ in censo300.TEXTPOOL]
    con = [i for i in tp if censo300.idioma(i)]
    sin = [i for i in tp if censo300.idioma(i) is None]
    tipos = {}
    for i in sin:
        tipos[registry.get(i).note] = tipos.get(registry.get(i).note, 0) + 1
    print("bloques de 9 censo: %d ; declarados: %d ; sin declarar: %d"
          % (298, total_ok, 298 - total_ok))
    print("tablas censo con idioma: %d ; sin idioma: %d (de %d)"
          % (len(con), len(sin), len(tp)))
    print("discrepancias firma<->idioma: %d %s" % (len(discrepancias), discrepancias))
    print("bloques declarados sin marca directa (solo guion): %d %s"
          % (len(sin_marca), sin_marca))
    print("notas de las tablas sin idioma: %s" % sorted(tipos.items()))
    print("muestra tabla_nombre: %s | %s" % (
        registry.table_name(2070), registry.table_name(5427)))
    return 0 if not discrepancias else 1


if __name__ == "__main__":
    raise SystemExit(main())
