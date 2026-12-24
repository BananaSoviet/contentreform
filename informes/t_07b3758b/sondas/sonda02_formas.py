# -*- coding: utf-8 -*-
"""t_07b3758b sonda 2 — forma de las filas de los grupos mayores y tramos de ids.

Solo lectura. Imprime perfil de valores por offset (u8/u16/u32) y hexdumps
cortos de tablas representativas, sin volcar texto del juego.
"""
from __future__ import annotations

import collections
import json
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)

from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import censo300  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
ROMFS = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
por_index = {f["index"]: f for f in filas}

# --- tramos de ids consecutivos ---
ids = sorted(por_index)
tramos = []
ini = prev = ids[0]
for i in ids[1:]:
    if i == prev + 1:
        prev = i
        continue
    tramos.append((ini, prev))
    ini = prev = i
tramos.append((ini, prev))
print("tramos de ids consecutivos: %d (tamanos %s)"
      % (len(tramos), dict(collections.Counter(b - a + 1 for a, b in tramos))))
print("tramos >= 5:")
for a, b in tramos:
    if b - a + 1 >= 5:
        # perfil dominante del tramo
        perfil = collections.Counter((por_index[i]["count"], por_index[i]["stride"],
                                      por_index[i]["version"], por_index[i]["tail"])
                                     for i in range(a, b + 1))
        print("  %d..%d (%d)  %s" % (a, b, b - a + 1,
              ", ".join("%s×%d" % (k, v) for k, v in perfil.most_common(4))))


def blob_de(index: int) -> bytes:
    return ktgl.unpack_entry(bin_data, entries[index], index)


def perfil_columnas(blob: bytes, stride: int, count: int):
    """Por cada offset 0..stride-1: cuantos valores distintos como u8."""
    out = []
    for c in range(stride):
        vals = blob[64 + c:64 + count * stride: stride]
        out.append((c, len(set(vals)), min(vals), max(vals)))
    return out


def muestras(index: int, n=6, fila_bytes=None):
    f = por_index[index]
    blob = blob_de(index)
    s = f["stride"]
    c = f["count"]
    print("#%d count=%d stride=%d v=%d tail=%d len=%d" % (index, c, s, f["version"], f["tail"], len(blob)))
    for r in range(min(n, c)):
        o = 64 + r * s
        hx = blob[o:o + min(s, 48)].hex()
        print("   fila %3d  %s" % (r, hx))
    # fila no nula mas alta
    for r in range(c - 1, -1, -1):
        o = 64 + r * s
        if any(blob[o:o + s]):
            print("   ultima fila no nula: %d" % r)
            break
    cols = perfil_columnas(blob, s, c)
    raras = [(c2, dv, lo, hi) for c2, dv, lo, hi in cols if dv > 1]
    print("   offsets con >1 valor distinto (u8): %d de %d; primeros: %s"
          % (len(raras), s, raras[:16]))


print("\n== muestras por grupo mayor ==")
muestras(0)        # count=201 stride=4 v0 tail4
muestras(1)        # count=100 stride=68 v3
muestras(1307, 4)  # mayor: 6400 x 40
muestras(1688, 4)  # 17239 x 8
muestras(538, 4)   # 3000 x 36
muestras(1186, 4)  # 1024 x 104 v3
muestras(1068, 4)  # 1000 x 104 v0
muestras(1635, 4)  # 3200 x 32
muestras(31, 4)    # 4095 x 24
muestras(1680, 4)  # 12001 x 8
muestras(1634, 4)  # 1801 x 52 v3 tail4
muestras(1079, 4)  # 2048 x 40 v3
muestras(1315, 4)  # 4000 x 20
muestras(1641, 4)  # 1024 x 64 v3 (4.1% ceros, denso)
muestras(2250, 4)  # 1000 x 9 v2
muestras(2700, 4)  # count=1 stride=4 v0 tail4
muestras(2817, 4)  # count=1 stride=12 v2 tail4
muestras(5256, 4)  # count=32 stride=7

# grupo count=31 stride=48: tres miembros
g31 = [f["index"] for f in filas if (f["count"], f["stride"], f["version"], f["tail"]) == (31, 48, 0, 0)]
print("\ngrupo 31x48 v0: %d tablas; ids primeros/ultimos: %s ... %s" % (len(g31), g31[:10], g31[-5:]))
for i in g31[:4]:
    muestras(i, 6)
# count=401 stride=16 (52)
g401 = [f["index"] for f in filas if (f["count"], f["stride"], f["version"], f["tail"]) == (401, 16, 0, 0)]
print("\ngrupo 401x16 v0: %d tablas; ids: %s" % (len(g401), g401[:8]))
for i in g401[:3]:
    muestras(i, 5)
