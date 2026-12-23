#!/usr/bin/env python3
"""textpool 3.0.0: ¿los bloques de 9 son el mismo texto en 9 idiomas?

Solo lectura del dump y sin imprimir texto del juego. Por cada tabla mide:
- geometria (count, filas no vacias, bytes, caracteres);
- recuento por clase de guion Unicode;
- recuento de caracteres testigo por idioma (acentos, signos, ligaduras);
- recuento de hanzi simplificados / tradicionales.
Agrega por bloque de 9 y por posicion 0..8, y contrasta con el bloque
declarado #4905-#4913 (registry: jp,en,fr,it,de,es,zh-TW,kr,zh-CN).
"""
import hashlib
import json
import os
import sys
import unicodedata
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import censo300, textpool  # noqa: E402

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

#: Caracteres testigo. Se cuentan por separado (el informe decide).
TESTIGOS = {
    "es": "ñÑ¿¡",
    "de": "ßäöüÄÖÜ",
    "fr": "çÇœŒæÆêÊâÂîÎôÔûÛëËïÏÿŸ«»",
    "it": "ìÌòÒùÙàÀèÈéÉíÍóÓúÚ",
    "acentos": "áéíóúàèìòùâêîôûäëïöüçñß",
}
#: Hanzi exclusivos de una forma (muestra de alta frecuencia).
SIMP = set("这个们为说国时会发学关与点见样经还进开无长门问间东车马鱼鸟龙风飞头买卖语话讲设"
           "计认识让请谢试该变边过达运远选连迟适遗邮队阳阴际陆陈险随隐难离种积称稳穷")
TRAD = set("這個們為說國時會發學關與點見樣經還進開無長門問間東車馬魚鳥龍風飛頭買賣語話講設"
           "計認識讓請謝試該變邊過達運遠選連遲適遺郵隊陽陰際陸陳險隨隱難離種積稱穩窮")

KANA = lambda o: 0x3040 <= o <= 0x30FF
CJK = lambda o: 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF
HANGUL = lambda o: 0xAC00 <= o <= 0xD7A3 or 0x1100 <= o <= 0x11FF or 0x3130 <= o <= 0x318F


def medir(textos):
    c = Counter()
    hitos = Counter()
    largos = []
    for s in textos:
        largos.append(len(s.encode("utf-8")))
        if not s:
            continue
        for ch in s:
            o = ord(ch)
            if KANA(o):
                c["kana"] += 1
            elif CJK(o):
                c["cjk"] += 1
            elif HANGUL(o):
                c["hangul"] += 1
            elif 0x00C0 <= o <= 0x024F:
                c["latin_ext"] += 1
            elif o < 128:
                c["ascii"] += 1
            else:
                c["otro"] += 1
            if ch in TESTIGOS["es"]:
                hitos["es"] += 1
            if ch in TESTIGOS["de"]:
                hitos["de"] += 1
            if ch in TESTIGOS["fr"]:
                hitos["fr"] += 1
            if ch in TESTIGOS["it"]:
                hitos["it"] += 1
            if ch == "ñ":
                hitos["ñ"] += 1
            if ch in "¿¡":
                hitos["¿¡"] += 1
            if ch == "ß":
                hitos["ß"] += 1
            if ch in "çÇ":
                hitos["ç"] += 1
            if ch in "œŒ":
                hitos["œ"] += 1
            if ch == "ì":
                hitos["ì"] += 1
            if ch == "ò":
                hitos["ò"] += 1
            if ch in SIMP:
                hitos["simplificado"] += 1
            if ch in TRAD:
                hitos["tradicional"] += 1
    return {"guion": dict(c), "testigos": dict(hitos), "largos": largos,
            "chars": sum(1 for s in textos for _ in s),
            "bytes": sum(len(s.encode("utf-8")) for s in textos)}


def es_tramo(ids):
    tramos, ini, prev = [], ids[0], ids[0]
    for i in ids[1:]:
        if i == prev + 1:
            prev = i
            continue
        tramos.append((ini, prev))
        ini = prev = i
    tramos.append((ini, prev))
    return tramos


def main():
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    tp = sorted(i for i, _ in censo300.TEXTPOOL)
    desc = list(range(4905, 4914))
    todos = sorted(set(tp) | set(desc))
    tramos = es_tramo(todos)

    bloques, sueltos = [], []
    for a, b in tramos:
        k = a
        while k + 8 <= b:
            bloques.append(list(range(k, k + 9)))
            k += 9
        sueltos.extend(range(k, b + 1))

    datos = {}
    for i in todos:
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        t = textpool.parse(i, blob)
        textos = t.textos(blob)
        m = medir(textos)
        no_vacias = sum(1 for s in textos if s)
        texto_id = hashlib.sha256("\x00".join(textos).encode("utf-8")).hexdigest()[:16]
        datos[i] = {"count": t.count, "no_vacias": no_vacias,
                    "mapa": [k for k, s in enumerate(textos) if s],
                    "sha_texto": texto_id, **m}
        # misma tabla repetida byte a byte en otra posicion?
    # Identidad de contenido entre posiciones de un bloque (hash del texto)
    ident = {}
    for g in bloques:
        hashes = [datos[i]["sha_texto"] for i in g]
        ident[g[0]] = {
            "hash_igual": len(set(hashes)) == 1,
            "n_hash": len(set(hashes)),
            "sha_prefijos": sorted(set(h[:6] for h in hashes)),
        }

    # agregados por posicion (bloques sin el declarado, y con el declarado)
    def agrega(grupos):
        pos = [Counter() for _ in range(9)]
        for g in grupos:
            for p, i in enumerate(g):
                d = datos[i]
                for k, v in d["guion"].items():
                    pos[p]["guion:" + k] += v
                for k, v in d["testigos"].items():
                    pos[p]["t:" + k] += v
                pos[p]["tablas"] += 1
                pos[p]["chars"] += d["chars"]
                pos[p]["bytes"] += d["bytes"]
                pos[p]["no_vacias"] += d["no_vacias"]
                pos[p]["len0_mayor"] += 0
        return [{k: v for k, v in c.items()} for c in pos]

    bloques_censo = [g for g in bloques if g[0] != 4905]
    bloques_desc = [g for g in bloques if g[0] == 4905]

    res = {
        "n_tp": len(tp), "n_desc": len(desc), "n_todos": len(todos),
        "tramos": len(tramos), "bloques": len(bloques),
        "bloques_censo": len(bloques_censo), "sueltos": sueltos,
        "agregado_censo": agrega(bloques_censo),
        "agregado_desc": agrega(bloques_desc),
        "bloques_detalle": [
            {"ids": [g[0], g[-1]], "count": datos[g[0]]["count"],
             "no_vacias": datos[g[0]]["no_vacias"],
             "mismo_count": len({datos[i]["count"] for i in g}) == 1,
             "mismo_mapa": len({tuple(datos[i]["mapa"]) for i in g}) == 1,
             "ident": ident[g[0]],
             "guion_dom": [max(datos[i]["guion"].items(),
                               key=lambda kv: kv[1])[0] if datos[i]["guion"] else "vacio"
                           for i in g],
             "testigos": [datos[i]["testigos"] for i in g],
             "chars": [datos[i]["chars"] for i in g]}
            for g in bloques],
        "sueltos_detalle": {i: {k: datos[i][k] for k in
                                ("count", "no_vacias", "guion", "testigos", "chars", "bytes")}
                            for i in sueltos},
        "datos": {str(i): {k: datos[i][k] for k in
                           ("count", "no_vacias", "guion", "testigos", "chars", "bytes")}
                  for i in todos},
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "idiomas.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print("textpool %d + desc %d = %d ; tramos %d ; bloques de 9 %d (censo %d + desc 1) ; sueltos %s"
          % (len(tp), len(desc), len(todos), len(tramos), len(bloques),
             len(bloques_censo), sueltos))
    print("mismo count: %d/%d ; mismo mapa no vacias: %d/%d" % (
        sum(1 for b in res["bloques_detalle"] if b["mismo_count"]), len(bloques),
        sum(1 for b in res["bloques_detalle"] if b["mismo_mapa"]), len(bloques)))
    print("bloques con texto identico en las 9 posiciones: %d/%d" % (
        sum(1 for b in res["bloques_detalle"] if b["ident"]["hash_igual"]), len(bloques)))
    for nombre in ("agregado_censo", "agregado_desc"):
        print("== %s ==" % nombre)
        for p, c in enumerate(res[nombre]):
            g = {k.split(":")[1]: v for k, v in c.items() if k.startswith("guion:")}
            t = {k.split(":")[1]: v for k, v in c.items() if k.startswith("t:")}
            print("  pos %d tablas=%d chars=%d no_vacias=%d guion=%s testigos=%s"
                  % (p, c["tablas"], c["chars"], c["no_vacias"], g, t))


if __name__ == "__main__":
    main()
