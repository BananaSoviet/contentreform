#!/usr/bin/env python3
"""Bloques de 9 textpool: caracteriza los patrones de guion anomalos.

Para cada bloque de 9 alineado dentro de un tramo (ver probe_textpool.py):
- fraccion de filas identicas byte a byte entre el miembro 0 y el miembro 1;
- cuantos de los 9 miembros tienen el mismo numero de filas no vacias (ya 298/298);
- reparto de patrones de guion y, dentro de un patron, cuantos bloques tienen
  el miembro 0 con mayor longitud total (como el bloque declarado #4905).
Sin imprimir texto.
"""
import json
import os
import sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import textpool  # noqa: E402

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(HERE, "out")
geom = json.load(open(os.path.join(out, "geom.json"), encoding="utf-8"))
grupos = json.load(open(os.path.join(out, "textpool_grupos.json"), encoding="utf-8"))["grupos"]
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def textos(i):
    blob = ktgl.unpack_entry(bin_data, entries[i], i)
    t = textpool.parse(i, blob)
    return t.textos(blob)


def guion(txts):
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
    if c.get("hangul"):
        return "hangul"
    if c.get("kana"):
        return "kana"
    if c.get("cjk"):
        return "cjk"
    return "latin" if c.get("ascii") or c.get("latin_ext") else "vacio"


por_patron = defaultdict(list)
for g in grupos:
    txts = [textos(i) for i in g]
    pat = tuple(guion(t) for t in txts)
    largos = [sum(len(s) for s in t) for t in txts]
    ident = sum(1 for a, b in zip(txts[0], txts[1]) if a == b)
    total = max(1, sum(1 for s in txts[0] if s))
    por_patron[pat].append({
        "ids": [g[0], g[-1]],
        "count": len(txts[0]),
        "no_vacias": total,
        "identicas_0_1": round(ident / total, 2),
        "len0_mayor": largos[0] == max(largos),
        "largos": largos,
    })

print("patrones de guion por bloque (n bloques, fraccion identica 0/1 media, "
      "bloques con miembro 0 mas largo):")
for pat, filas in sorted(por_patron.items(), key=lambda kv: -len(kv[1])):
    ident = sum(f["identicas_0_1"] for f in filas) / len(filas)
    l0 = sum(1 for f in filas if f["len0_mayor"])
    cuenta = Counter(f["count"] for f in filas).most_common(3)
    print("  %-52s n=%-3d ident0/1=%.2f len0_max=%d/%d counts=%s"
          % (" ".join(pat), len(filas), ident, l0, len(filas), cuenta))
    if len(filas) <= 8:
        for f in filas:
            print("      ids %d..%d count=%d no_vacias=%d ident0/1=%.2f largos=%s"
                  % (f["ids"][0], f["ids"][1], f["count"], f["no_vacias"],
                     f["identicas_0_1"], f["largos"][:4]))

json.dump({",".join(k): v for k, v in por_patron.items()},
          open(os.path.join(out, "textpool_patrones.json"), "w", encoding="utf-8"),
          ensure_ascii=False)
