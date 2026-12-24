# -*- coding: utf-8 -*-
"""t_07b3758b sonda 7 — alineamiento 2.0.1a -> 3.0.0 por payload sha256.

Usa los payloads identicos como anclas (indice 2.0.1a -> indice 3.0.0) y
mide el desplazamiento local; con el, propone el id 3.0.0 de tablas
anotadas por Modtopia que cambiaron de contenido. Solo lectura.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import sys

RAIZ = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, RAIZ)
from pokopia.container import ktgl  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R2 = "C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs"
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"

e2 = ktgl.read_index(os.path.join(R2, "LI_C0_R.IDX"))
b2 = ktgl.read_file(os.path.join(R2, "LD_C0_R.BIN"))
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))


def shas(e, b):
    out = []
    for i, x in enumerate(e):
        if x.raw_size == 0:
            out.append(None)
            continue
        out.append(hashlib.sha256(ktgl.unpack_entry(b, x, i)).hexdigest())
    return out


s2 = shas(e2, b2)
s3 = shas(e3, b3)
pos3 = collections.defaultdict(list)
for i, h in enumerate(s3):
    if h:
        pos3[h].append(i)

anchors = []
for i, h in enumerate(s2):
    if h and h in pos3:
        j = pos3[h][0]
        anchors.append((i, j))
print("anclas exactas (id 2.0.1a -> primer id 3.0.0 con mismo sha): %d" % len(anchors))
anclas_de = dict(anchors)

json.load(open(os.path.join(AQUI, "sonda06_anotaciones.json"), encoding="utf-8"))
targets = [51, 70, 537, 960, 983, 1054, 1183, 1200, 1208, 1209, 1, 112, 514, 516, 1093,
           1105, 1108, 1203, 1204, 1205, 1206, 1207, 1210]

# delta local en una ventana de anclas alrededor de i
print("\nobjetivo  delta_prev  delta_next  id3_prob  en_2450?")
filas3 = {f["index"]: f for f in json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))}
for t in targets:
    prev = [a for a in anchors if a[0] <= t]
    nxt = [a for a in anchors if a[0] >= t]
    dp = prev[-1][1] - prev[-1][0] if prev else None
    dn = nxt[0][1] - nxt[0][0] if nxt else None
    cand = None
    if dp is not None and dn is not None and dp == dn:
        cand = t + dp
    elif t in anclas_de:
        cand = anclas_de[t]
    f3 = filas3.get(cand) if cand is not None else None
    print("  #%-5d  %-10s  %-10s  %-8s  %s" % (
        t, dp, dn, "-" if cand is None else cand,
        "no" if f3 is None else "si c=%d s=%d v=%d t=%d" % (
            f3["count"], f3["stride"], f3["version"], f3["tail"])))
# histograma de deltas
c = collections.Counter(j - i for i, j in anchors)
print("\ndeltas mas frecuentes:", c.most_common(15))
# rangos: cambios de delta
cambios = []
anti = None
for i, j in anchors:
    d = j - i
    if d != anti:
        cambios.append((i, j, d))
        anti = d
print("tramos de delta constante (anclas): %d; primeros 25:" % len(cambios))
for c3 in cambios[:25]:
    print("   id2=%d -> id3=%d delta=%+d" % c3)
