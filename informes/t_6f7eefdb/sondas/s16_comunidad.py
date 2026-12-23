# -*- coding: utf-8 -*-
"""Cruce de los bloques textpool 3.0.0 con el catalogo comunitario ChicoEevee/PokopiaTexts.

Fuente: https://github.com/ChicoEevee/PokopiaTexts (commit 4941282, 2026-12-10, "3.0.0 Update").
Trae 291 ficheros JSON por idioma (es/, en/, ja/...) y `all/<Nombre>.json` con los 9 idiomas por fila.
Clave = `<Nombre>_NNNN` (fila 1-based) o `<Nombre>_NNNN_<variante>` (4 ficheros con variantes:
Building_Name, Habitat_Name, Item_Name, Location_Facility). No trae ids de entrada ni campos del
contenedor: la correspondencia con un bloque del dump se demuestra por igualdad de texto en la misma
fila y en los 9 idiomas. Solo lectura; no se copia texto del juego a la salida.
"""
import sys, os, json, re, csv
from collections import defaultdict, Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import textpool, censo300

ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
CAT = r"D:/Proyectos-build/contentreform-kit-build/t_6f7eefdb/comunidad/ChicoEevee-PokopiaTexts-4941282"
OUTD = KIT + "/informes/t_6f7eefdb/out"
JORDER = ["ja", "en", "fr", "it", "de", "es", "zh-Hant", "ko", "zh-Hans"]
# posicion (0..8) en el bloque de 9 del dump segun NAMES_LANGS (jp,en,fr,it,de,es,zh-TW,kr,zh-CN)
CAT_SLOT = {"ja": 0, "en": 1, "fr": 2, "it": 3, "de": 4, "es": 5, "zh-Hant": 6, "ko": 7, "zh-Hans": 8}
KEYRE = re.compile(r"^(?:.*_)?(\d+)(?:_(.+))?$")

idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
bl = json.load(open(OUTD + "/blocks9.json"))
firma = {f["start"]: f for f in json.load(open(OUTD + "/firma.json"))}
REJ = {2358, 2475, 2484, 3591, 4131, 4176, 4932, 4959, 4374, 4833, 5094, 5184, 5202, 4752, 4761}
CACHE = {}


def textos(t):
    v = CACHE.get(t)
    if v is None:
        b = ktgl.unpack_entry(bd, idx[t], t)
        v = CACHE[t] = textpool.parse(t, b).textos(b)
    return v


def grupos(d):
    """Agrupa un JSON por variante: suf -> {fila: {idioma: texto}}."""
    g = defaultdict(dict)
    for k, v in d.items():
        m = KEYRE.match(k)
        if not m:
            continue
        g[m.group(2) or ""][int(m.group(1))] = v
    return g


# 1) indice ES del catalogo: (fila, texto_es) -> etiquetas '<Fichero>' o '<Fichero>#<variante>'
es_index = defaultdict(list)
es_files = sorted(f[:-5] for f in os.listdir(CAT + "/es") if f.endswith(".json"))
labels_all = set()
for name in es_files:
    d = json.load(open(f"{CAT}/es/{name}.json", encoding="utf-8"))
    for suf, rows in grupos(d).items():
        label = name if not suf else f"{name}#{suf}"
        labels_all.add(label)
        for row, lm in rows.items():
            es = lm.get("es", "") if isinstance(lm, dict) else lm
            if es:
                es_index[(row, es)].append(label)
print("catalogo: %d ficheros por idioma, %d grupos con variantes, %d claves ES no vacias" %
      (len(es_files), len(labels_all), sum(1 for v in es_index.values() for _ in v)))

cat_all = {}


def all_grupos(name):
    if name not in cat_all:
        cat_all[name] = grupos(json.load(open(f"{CAT}/all/{name}.json", encoding="utf-8")))
    return cat_all[name]


def verify(label, b):
    """hits (9 idiomas, misma fila), no vacios del bloque, no vacios del catalogo, filas del catalogo."""
    name, _, suf = label.partition("#")
    jrows = all_grupos(name).get(suf, {})
    hits = ne_b = ne_j = 0
    for k in range(9):
        ne_b += sum(1 for x in textos(b["start"] + k) if x)
    for row, lm in jrows.items():
        for lg in JORDER:
            v = lm.get(lg, "") if isinstance(lm, dict) else ""
            if not v:
                continue
            ne_j += 1
            tx = textos(b["start"] + CAT_SLOT[lg])
            if row < len(tx) and tx[row] == v:
                hits += 1
    return hits, ne_b, ne_j, len(jrows)


# 2) votos por bloque con la tabla ES (slot 5) y verificacion de los 3 primeros candidatos
rows = []
for b in bl["bloques"]:
    es = textos(b["start"] + 5)
    votes = Counter()
    for r, s in enumerate(es):
        if s:
            for lab in es_index.get((r, s), ()):
                votes[lab] += 1
    cand = votes.most_common(3)
    best = None
    for lab, v in cand:
        hits, ne_b, ne_j, filas = verify(lab, b)
        exacto = hits == ne_b == ne_j and ne_b > 0
        item = (exacto, hits, lab, v, ne_b, ne_j, filas)
        if best is None or item > best:
            best = item
    if best is None:
        exacto, hits, lab, v, ne_b, ne_j, filas = False, 0, "", 0, sum(1 for x in es if x), 0, 0
    else:
        exacto, hits, lab, v, ne_b, ne_j, filas = best
    empate = sum(1 for n, vv in votes.items() if vv == cand[0][1]) if cand else 0
    rows.append({"inicio": b["start"], "fin": b["end"], "count": b["count"],
                 "catalogo": lab, "votos_es": v, "empate_es": empate,
                 "hits_9": hits, "ne_9": ne_b, "json_9": ne_j, "filas_json": filas,
                 "exacto": "si" if exacto else "no",
                 "raw_bloque": int(sum(idx[i].raw_size for i in range(b["start"], b["end"] + 1))),
                 "familia": firma[b["start"]]["fam"], "idioma": "no" if b["start"] in REJ else "si"})

with open(KIT + "/informes/t_6f7eefdb/catalogo-comunidad-3.0.0.tsv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter="\t")
    w.writeheader()
    w.writerows(rows)

ok = [r for r in rows if r["idioma"] == "si"]
ex = [r for r in ok if r["exacto"] == "si"]
TOT_TP = sum(idx[i].raw_size for i, _ in censo300.TEXTPOOL)
raw_ex = sum(r["raw_bloque"] for r in ex)
print("\n== bloques con idioma (%d) ==" % len(ok))
print("exactos contra catalogo: %d bloques, %d tablas, %d B = %.2f%% de los %d B textpool" %
      (len(ex), 9 * len(ex), raw_ex, 100 * raw_ex / TOT_TP, TOT_TP))
noex = [r for r in ok if r["exacto"] != "si"]
print("sin exacto: %d bloques, %d B" % (len(noex), sum(r["raw_bloque"] for r in noex)))
print("exactos con empate ES a 1er voto:", sum(1 for r in ex if r["empate_es"] > 1))
labels_ex = Counter(r["catalogo"] for r in ex)
print("etiquetas repetidas entre bloques exactos:", [x for x in labels_ex.items() if x[1] > 1][:10])
print("\n== por familia (exactos / bloques con idioma) ==")
for fam in sorted({r["familia"] for r in ok}):
    g = [r for r in ok if r["familia"] == fam]
    e = [r for r in g if r["exacto"] == "si"]
    print("  %-16s %3d/%3d bloques  %9d B" % (fam, len(e), len(g), sum(r["raw_bloque"] for r in e)))
print("\n== 15 bloques sin idioma ==")
for r in rows:
    if r["idioma"] == "no":
        print("  %d-%d N=%d -> %-36s votos=%d exacto=%s hits=%d/%d/%d" %
              (r["inicio"], r["fin"], r["count"], r["catalogo"] or "-", r["votos_es"],
               r["exacto"], r["hits_9"], r["ne_9"], r["json_9"]))
print("\n== exactos (bloque, catalogo, votos, hits/ne/json, filas, B) ==")
for r in ex:
    print("  %5d-%5d N=%4d -> %-40s v=%4d h=%6d/%6d/%6d f=%4d B=%8d" %
          (r["inicio"], r["fin"], r["count"], r["catalogo"], r["votos_es"], r["hits_9"],
           r["ne_9"], r["json_9"], r["filas_json"], r["raw_bloque"]))
print("\n== no exactos ==")
for r in noex:
    print("  %5d-%5d N=%4d ne=%5d -> %-36s v=%4d emp=%d h=%5d/%5d/%5d %s" %
          (r["inicio"], r["fin"], r["count"], r["ne_9"], r["catalogo"] or "-", r["votos_es"],
           r["empate_es"], r["hits_9"], r["ne_9"], r["json_9"], r["familia"]))
print("\n== etiquetas del catalogo sin bloque exacto ==")
unused = sorted(labels_all - set(labels_ex))
print("%d de %d: %s" % (len(unused), len(labels_all), ", ".join(unused)))

# 3) descripciones #4905-#4913 = Item_Description (1796 filas -> 1746 con texto, 9 idiomas)
print("\n== Item_Description: #4905-#4913 frente al catalogo ==")
for k, lg in enumerate(JORDER):
    d = json.load(open(f"{CAT}/{lg}/Item_Description.json", encoding="utf-8"))
    rows = {int(kk.rsplit("_", 1)[1]): v for kk, v in d.items() if v}
    s = textos(4905 + k)
    m = sum(1 for r, v in rows.items() if r < len(s) and s[r] == v)
    print("  entrada #%d (%s): catalogo=%d filas=%d match=%d no_vacias=%d -> %s" %
          (4905 + k, lg, len(rows), len(s), m, sum(1 for x in s if x),
           "exacto" if m == len(rows) == sum(1 for x in s if x) else "parcial"))

# 4) los 2 sueltos (#1625, #1722): mejor coincidencia de valores contra todo el catalogo
print("\n== sueltos frente al catalogo (cualquier idioma y etiqueta) ==")
for st in (1625, 1722):
    s = textos(st)
    nz = set(x for x in s if x)
    hits = []
    for lg in JORDER:
        for f in os.listdir(f"{CAT}/{lg}"):
            if not f.endswith(".json"):
                continue
            d = json.load(open(f"{CAT}/{lg}/{f}", encoding="utf-8"))
            vals = set(v for v in d.values() if isinstance(v, str) and v)
            inter = len(nz & vals)
            if inter >= 3:
                hits.append((inter, lg, f))
    hits.sort(reverse=True)
    print("  #%d count=%d no_vacias=%d top=%s" % (st, len(s), len(nz),
          hits[:3] if hits else "sin coincidencia >=3"))

