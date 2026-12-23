#!/usr/bin/env python3
"""Estructura de familias textpool de 3.0.0: tramos, bloques de 9 e idioma.

Mide sin imprimir texto del juego:
- tramos de ids consecutivos (textpool + las 9 descripciones #4905-#4913);
- bloques de 9 dentro de cada tramo: mismo count, mismo mapa de filas no
  vacias y mismo histograma de `b`;
- firma de guion Unicode por miembro (solo recuentos de caracteres por rango).
"""
import json
import os
import sys
import unicodedata
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
geom = json.load(open(os.path.join(HERE, "out", "geom.json"), encoding="utf-8"))
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def blob_of(i):
    return ktgl.unpack_entry(bin_data, entries[i], i)


def guion(texto):
    """Recuento por bloque Unicode (sin guardar el texto)."""
    c = Counter()
    for ch in texto:
        o = ord(ch)
        if 0x3040 <= o <= 0x30FF:
            c["kana"] += 1
        elif 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF:
            c["cjk"] += 1
        elif 0xAC00 <= o <= 0xD7A3:
            c["hangul"] += 1
        elif 0x00C0 <= o <= 0x024F:
            c["latin_ext"] += 1
        elif 0x4E00 <= o <= 0x9FFF:
            c["cjk"] += 1
        elif o < 128:
            c["ascii"] += 1
        else:
            c["otro"] += 1
    return dict(c)


tp_ids = sorted(x["index"] for x in geom["textpool"])
tp_meta = {x["index"]: x for x in geom["textpool"]}


def measure(i):
    blob = blob_of(i)
    t = textpool.parse(i, blob)
    textos = t.textos(blob)
    no_vacias = [k for k, s in enumerate(textos) if s]
    b = t.flags(blob)
    g = Counter()
    for s in textos:
        if s:
            g[guion_dominante(s)] += 1
    return {"count": t.count, "no_vacias": len(no_vacias),
            "mapa": hash(tuple(no_vacias)),
            "len_total": sum(len(s.encode("utf-8")) for s in textos),
            "guion": dict(g), "b": dict(Counter(b)),
            "firma_guion": firma_guion(textos)}


def guion_dominante(s):
    return max(guion(s).items(), key=lambda kv: kv[1])[0]


def firma_guion(textos):
    tot = Counter()
    for s in textos:
        for k, v in guion(s).items():
            tot[k] += v
    return dict(tot)


# tramos de ids consecutivos (incluye las 9 descripciones declaradas)
ids = tp_ids + list(range(4905, 4914))
ids = sorted(set(ids))
tramos = []
ini = prev = ids[0]
for i in ids[1:]:
    if i == prev + 1:
        prev = i
        continue
    tramos.append((ini, prev))
    ini = prev = i
tramos.append((ini, prev))

print("textpool %d ids + 9 desc = %d; tramos de ids consecutivos: %d"
      % (len(tp_ids), len(ids), len(tramos)))
print("largos de tramo (top): %s"
      % sorted(Counter(b - a + 1 for a, b in tramos).items(), key=lambda x: -x[1])[:12])
print("tramos con largo >=9: %d ; ids cubiertos: %d"
      % (sum(1 for a, b in tramos if b - a + 1 >= 9),
         sum(b - a + 1 for a, b in tramos if b - a + 1 >= 9)))

# bloques de 9 dentro de cada tramo (alineados al inicio del tramo)
grupos = []
for a, b in tramos:
    for k in range(a, b - 7, 9):
        grupo = list(range(k, k + 9))
        if all(i in tp_meta for i in grupo):
            grupos.append(grupo)
print("bloques alineados de 9 (todos textpool): %d" % len(grupos))

cache = {}
def med(i):
    if i not in cache:
        cache[i] = measure(i)
    return cache[i]

mismo_count = 0
mismo_mapa = 0
mismo_b = 0
guion_ok = Counter()
patrones_guion = Counter()
for g in grupos:
    ms = [med(i) for i in g]
    if len({m["count"] for m in ms}) == 1:
        mismo_count += 1
    if len({m["mapa"] for m in ms}) == 1:
        mismo_mapa += 1
    if len({json.dumps(m["b"], sort_keys=True) for m in ms}) == 1:
        mismo_b += 1
    # firma de guion dominante por posicion 0..8
    pos = []
    for m in ms:
        d = m["guion"]
        # dominante entre no-ascii: kana/cjk/hangul si los hay
        el = "na"
        if d.get("hangul", 0):
            el = "hangul"
        elif d.get("kana", 0):
            el = "kana"
        elif d.get("cjk", 0):
            el = "cjk"
        elif m["len_total"]:
            el = "latin"
        pos.append(el)
    patrones_guion[tuple(pos)] += 1
print("  de los %d bloques: mismo count %d, mismo mapa de no vacias %d, mismo b %d"
      % (len(grupos), mismo_count, mismo_mapa, mismo_b))
print("  patrones de guion por posicion (top 8):")
for p, n in patrones_guion.most_common(8):
    print("    %s x%d" % (" ".join(p), n))

# los 9 descritos, para contraste
print("bloque declarado #4905-#4913:")
for i in range(4905, 4914):
    m = med(i)
    print("  #%d count=%d no_vacias=%d len=%d guion=%s"
          % (i, m["count"], m["no_vacias"], m["len_total"], m["guion"]))

with open(os.path.join(HERE, "out", "textpool_grupos.json"), "w", encoding="utf-8") as fh:
    json.dump({"tramos": tramos, "grupos": grupos,
               "resumen": {"grupos": len(grupos), "mismo_count": mismo_count,
                           "mismo_mapa": mismo_mapa, "mismo_b": mismo_b}}, fh,
              ensure_ascii=False)
