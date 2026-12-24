# -*- coding: utf-8 -*-
"""t_07b3758b sonda 14 — clases de las 171 tablas con texto.

Clasifica por el contenido: nombres de fichero/evento SE_, Scene_, TrackGain_,
plantillas con <...>, marcador -2146826265, texto localizado (idioma por
escritura), etc. Imprime recuento por clase (sin volcar prosa).
"""
from __future__ import annotations

import json
import os
import re
import sys

RAIZ = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, RAIZ)
from pokopia.container import ktgl  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
fams = json.load(open(os.path.join(AQUI, "sonda13_familias.json"), encoding="utf-8"))["tipos"]
byid = {f["index"]: f for f in filas}
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))


def analiza(i):
    f = byid[i]
    blob = ktgl.unpack_entry(b3, e3[i], i)
    x = blob[64:]
    asc = [m.group().decode("ascii") for m in re.finditer(rb"[\x20-\x7e]{5,}", x)]
    t = x.decode("utf-8", "ignore")
    kana = sum(1 for ch in t if 0x3040 <= ord(ch) <= 0x30ff)
    han = sum(1 for ch in t if 0x4e00 <= ord(ch) <= 0x9fff)
    hangul = sum(1 for ch in t if 0xac00 <= ord(ch) <= 0xd7a3)
    r = {"i": i, "c": f["count"], "s": f["stride"], "len": f["len"]}
    if sum(1 for a in asc if a.startswith("SE_")) >= 3:
        r["clase"] = "SE_nombres"
    elif sum(1 for a in asc if a.startswith("Scene_")) >= 3:
        r["clase"] = "Scene_nombres"
    elif any(a.startswith("TrackGain_") for a in asc):
        r["clase"] = "TrackGain"
    elif sum(1 for a in asc if a == "-2146826265") >= 10:
        r["clase"] = "marcador"
    elif sum(1 for a in asc if a.startswith("<")) >= 2:
        r["clase"] = "plantilla"
    elif kana or han or hangul or sum(1 for a in asc if len(a) > 12) >= 2:
        r["clase"] = "texto_localizado"
        r["esc"] = {"kana": kana, "han": han, "hangul": hangul, "asc": len(asc)}
    else:
        r["clase"] = "ruido"
    return r


res = [analiza(int(i)) for i, k in sorted(fams.items()) if k in ("cadena", "pool4")]
por = {}
for r in res:
    por.setdefault(r["clase"], []).append(r)
print("tablas con texto: %d" % len(res))
for k, v in sorted(por.items(), key=lambda kv: -sum(x["len"] for x in kv[1])):
    print("  %-18s %4d tablas  %9d B" % (k, len(v), sum(x["len"] for x in v)))
print("\nno ruido:")
for r in res:
    if r["clase"] not in ("ruido",):
        print("  #%-5d c=%-4d s=%-3d %-16s %s" %
              (r["i"], r["c"], r["s"], r["clase"], r.get("esc", "")))
json.dump(res, open(os.path.join(AQUI, "sonda14_texto.json"), "w"))
