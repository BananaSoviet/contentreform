# -*- coding: utf-8 -*-
"""t_07b3758b sonda 15 — recuento final de lo identificado y % de cobertura."""
from __future__ import annotations

import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
byid = {f["index"]: f for f in filas}
TOT_T = len(filas)
TOT_B = sum(f["len"] for f in filas)

MAP = {
    55: "tabla de edificios (World::ObjectIdToBuildingRow; 2.0.1a #51)",
    75: "filas de condicion de tienda (Shop::EvalShopCondition; 2.0.1a #70)",
    572: "filas de materiales de gimmick (2.0.1a #514)",
    574: "umbrales de nivel de entorno (2.0.1a #516)",
    599: "BGM por stage (2.0.1a #537)",
    1073: "selector de charla (2.0.1a #960)",
    1174: "grupos de habitat (2.0.1a #1054)",
    1213: "etapa del selector de charla (2.0.1a #1093)",
    1225: "bonus de instalacion (2.0.1a #1105)",
    1228: "registros de materiales de gimmick (2.0.1a #1108)",
    1326: "tabla de stages (2.0.1a #1183)",
    1345: "nivel de historia por fila (2.0.1a #1200)",
    1348: "tabla de zona/quest (2.0.1a #1203)",
    1351: "tabla de zona/quest (2.0.1a #1204)",
    1352: "tabla de zona/quest (2.0.1a #1205)",
    1353: "tabla de zona/quest (2.0.1a #1206)",
    1354: "tabla de zona/quest (2.0.1a #1207)",
    1355: "tabla de quests en espera (2.0.1a #1208)",
    1356: "fila de UI de mision (2.0.1a #1209)",
    1357: "tabla de zona/quest (2.0.1a #1210)",
}
TXT = {
    26: "nombres TrackGain_* (ganancia de pistas de audio)",
    1229: "nombres Scene_* (transiciones de escena)",
    1261: "nombres SE_EVT_EMO_* (eventos de sonido de emocion)",
    1281: "nombres SE_GMK_S002_* (eventos de sonido de gimmick)",
    1373: "marcador -2146826265 repetido",
    1372: "texto localizado (JP)",
    1621: "texto localizado (JP)",
    1599: "texto localizado (KR)",
    1603: "texto localizado (FR)",
    1607: "texto localizado (DE)",
    2522: "etiquetas localizadas (FR)",
    2524: "etiquetas localizadas (DE)",
    3511: "texto localizado (EN)",
    3513: "texto localizado (IT)",
    3517: "texto localizado (KR)",
}
for i in range(5256, 5265):
    TXT[i] = "plantilla de texto repetida en 9 copias"
for i in range(3042, 3051):
    TXT[i] = "cadena localizada (JP) repetida en 9 copias"

todos = {}
todos.update(MAP)
todos.update(TXT)
print("identificadas: %d tablas (mapeos Modtopia %d + texto %d)"
      % (len(todos), len(MAP), len(TXT)))
b = sum(byid[i]["len"] for i in todos)
print("bytes: %d de %d  (%.2f %% de tablas, %.2f %% de bytes)"
      % (b, TOT_B, 100.0 * len(todos) / TOT_T, 100.0 * b / TOT_B))
falt = [i for i in byid if i not in todos]
print("sin identificar: %d tablas, %d B" % (len(falt), TOT_B - b))
# reparto por familia de forma de las identificadas
fams = json.load(open(os.path.join(AQUI, "sonda13_familias.json"), encoding="utf-8"))["tipos"]
import collections
c = collections.Counter(fams[str(i)] for i in todos)
print("formas de las identificadas:", dict(c))
# solapamiento con stubs de clase
stubs = json.load(open(os.path.join(AQUI, "sonda04_stubs.json"), encoding="utf-8"))
con = sum(1 for i in todos if str(i) in stubs)
print("de las identificadas, con stub de clase en main: %d/%d" % (con, len(todos)))
# sin identificar: cuantas con stub de clase / sin texto
print("ejemplo de 12 sin identificar de mayor tamano:")
for i in sorted(falt, key=lambda k: -byid[k]["len"])[:12]:
    f = byid[i]
    print("  #%-5d c=%-5d s=%-3d v=%d t=%d len=%d" %
          (i, f["count"], f["stride"], f["version"], f["tail"], f["len"]))
json.dump({"identificadas": todos, "bytes": b, "tablas": len(todos)},
          open(os.path.join(AQUI, "sonda15_identificadas.json"), "w"), ensure_ascii=False)
