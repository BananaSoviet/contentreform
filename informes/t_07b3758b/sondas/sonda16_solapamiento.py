# -*- coding: utf-8 -*-
"""t_07b3758b sonda 16 — solapamiento de filas de las 20 tablas mapeadas.

Para cada 3.0.0 identificada por Modtopia, compara fila a fila (stride igual)
con su 2.0.1a; y con el candidato vecino de igual geometria si lo hay.
"""
from __future__ import annotations

import json
import os
import sys

RAIZ = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, RAIZ)
from pokopia.container import ktgl  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
R2 = "C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs"
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))
e2 = ktgl.read_index(os.path.join(R2, "LI_C0_R.IDX"))
b2 = ktgl.read_file(os.path.join(R2, "LD_C0_R.BIN"))
filas = {f["index"]: f for f in json.load(open(os.path.join(AQUI, "sonda01_filas.json")))}


def B(b, e, i):
    e = e[i] if isinstance(e, list) else e
    return ktgl.unpack_entry(b, e, i)[64:]


PARES = [(55, 51), (75, 70), (572, 514), (574, 516), (599, 537), (1073, 960),
         (1174, 1054), (1213, 1093), (1225, 1105), (1228, 1108), (1326, 1183),
         (1345, 1200), (1348, 1203), (1351, 1204), (1352, 1205), (1353, 1206),
         (1354, 1207), (1355, 1208), (1356, 1209), (1357, 1210)]
for i3, i2 in PARES:
    f = filas[i3]
    c, s = f["count"], f["stride"]
    x3 = B(b3, e3, i3)
    x2 = B(b2, e2, i2)
    misma_geom = (c * s <= len(x2) <= c * s + 4)
    if not misma_geom:
        print("  #%d <- #%d  geometria distinta (len2=%d s=%d c=%d)" %
              (i3, i2, len(x2), s, c))
        continue
    same = sum(1 for r in range(c) if x3[r * s:(r + 1) * s] == x2[r * s:(r + 1) * s])
    print("  #%-5d <- 2.0.1a#%-5d  c=%-5d s=%-3d filas iguales %d/%d (%.1f%%)" %
          (i3, i2, c, s, same, c, 100.0 * same / c))
