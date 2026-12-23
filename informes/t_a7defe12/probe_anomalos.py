#!/usr/bin/env python3
"""Comprueba 2 cosas sin imprimir texto del juego:
1) patrones de igualdad de texto entre las 9 posiciones de los bloques anomalos
   (posiciones que comparten el mismo hash de texto).
2) marcas de idioma en las 9 tablas de nombres #4914-#4922 (orden declarado).
"""
import hashlib
import json
import os
import sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl  # noqa: E402
from pokopia import tables  # noqa: E402
from pokopia.tables import textpool  # noqa: E402

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MARKS = {
    "es": "ñÑ¿¡", "de": "ßäöüÄÖÜ", "fr": "çÇœŒæÆêÊâÂîÎôÔûÛëËïÏÿŸ«»",
    "it": "ìÌòÒùÙàÀèÈéÉíÍóÓúÚ",
}
SIMP = set("这个们为说国时会发学关与点见样经还进开无长门问间东车马鱼鸟龙风飞头买卖语话讲设"
           "计认识让请谢试该变边过达运远选连迟适遗邮队阳阴际陆陈险随隐难离种积称稳穷")
TRAD = set("這個們為說國時會發學關與點見樣經還進開無長門問間東車馬魚鳥龍風飛頭買賣語話講設"
           "計認識讓請謝試該變邊過達運遠選連遲適遺郵隊陽陰際陸陳險隨隱難離種積稱穩窮")


def clasifica(txts):
    c = Counter()
    for s in txts:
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
            for k, v in MARKS.items():
                if ch in v:
                    c["m_" + k] += 1
            if ch in SIMP:
                c["simp"] += 1
            if ch in TRAD:
                c["trad"] += 1
    return dict(c)


def main():
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    i18 = json.load(open(os.path.join(OUT, "idiomas.json"), encoding="utf-8"))
    anomalos = []
    for b in i18["bloques_detalle"]:
        ids = list(range(b["ids"][0], b["ids"][1] + 1))
        ms = []
        for i in ids:
            g = i18["datos"][str(i)]["guion"]
            t = i18["datos"][str(i)]["testigos"]
            ms.append((g, t))
        aligned = (g.get("kana", 0) and ms[7][0].get("hangul", 0)
                   and ms[6][0].get("cjk", 0) and ms[8][0].get("cjk", 0))
        if not aligned:
            anomalos.append(b)

    print("== bloques no alineados por guion: grupos de posiciones con texto identico ==")
    for b in anomalos:
        ids = range(b["ids"][0], b["ids"][1] + 1)
        hashes = []
        for i in ids:
            blob = ktgl.unpack_entry(bin_data, entries[i], i)
            t = textpool.parse(i, blob)
            textos = t.textos(blob)
            hashes.append(hashlib.sha256("\x00".join(textos).encode("utf-8")).hexdigest()[:8])
        grupos = {}
        for p, h in enumerate(hashes):
            grupos.setdefault(h, []).append(p)
        nobles = sorted((v for v in grupos.values()), key=lambda v: -len(v))
        print("  #%d-#%d count=%d novac=%d grupos=%s"
              % (b["ids"][0], b["ids"][1], b["count"], b["no_vacias"],
                 " ".join("".join(str(x) for x in g) for g in nobles)))

    print("== marcas por tabla de nombres #4914-#4922 (orden registry) ==")
    tables.activate("3.0.0")
    langs = tables.NAMES_LANGS
    for k, lang in enumerate(langs):
        idx = 4914 + k
        spec = tables.get(idx)
        blob = ktgl.unpack_entry(bin_data, entries[idx], idx)
        slots, terminado = tables.parse_pool(spec, blob)
        txts = [s.decode("utf-8", "replace") for s in slots]
        c = clasifica(txts)
        print("  #%d declarado=%s slots=%d term=%s classes=%s"
              % (idx, lang, len(slots), terminado,
                 {kk: vv for kk, vv in c.items() if kk in
                  ("kana", "cjk", "hangul", "latin_ext", "m_es", "m_de",
                   "m_fr", "m_it", "trad", "simp") and vv}))


if __name__ == "__main__":
    main()
