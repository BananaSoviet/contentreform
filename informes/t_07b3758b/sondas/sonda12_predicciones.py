# -*- coding: utf-8 -*-
"""t_07b3758b sonda 12 — predicciones sobre las tablas identificadas por
mapeos de Modtopia (geometria/campos del comentario frente a los datos)."""
from __future__ import annotations

import json
import os
import struct
import sys

RAIZ = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, RAIZ)
from pokopia.container import ktgl  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
byid = {f["index"]: f for f in filas}
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))


def body(i):
    f = byid[i]
    blob = ktgl.unpack_entry(b3, e3[i], i)
    return blob[64:64 + f["count"] * f["stride"]]


def rows(i):
    f = byid[i]
    bd = body(i)
    s = f["stride"]
    return [bd[r * s:(r + 1) * s] for r in range(f["count"])]


# --- #574 (= 2.0.1a #516): umbrales u16 +0..+0x12 y conjunto bajo +0x14..+0x24
r = rows(574)
print("== #574 c=%d s=%d ==" % (byid[574]["count"], byid[574]["stride"]))
ok_asc = ok_asc2 = 0
for k, row in enumerate(r):
    hi = struct.unpack_from("<10H", row, 0) if len(row) >= 20 else ()
    lo = struct.unpack_from("<9H", row, 20) if len(row) >= 38 else ()
    asc = all(hi[x] <= hi[x + 1] for x in range(9))
    asc2 = all(lo[x] <= lo[x + 1] for x in range(8))
    ok_asc += asc
    ok_asc2 += asc2
    if k < 4 or not asc:
        print("  r%-2d hi=%s lo=%s asc=%s asc2=%s" % (k, hi, lo, asc, asc2))
print("  filas con +0..+0x12 no decreciente: %d/%d ; +0x14..+0x24 no decreciente: %d/%d"
      % (ok_asc, len(r), ok_asc2, len(r)))

# --- #1326 (= 2.0.1a #1183): tabla de stages, +2 byte tipo 1..4
r = rows(1326)
tipos = [row[2] for row in r]
print("\n== #1326 c=%d s=%d == tipo@+2: %s" % (byid[1326]["count"], byid[1326]["stride"],
                                                sorted(set(tipos))))
print("  reparto:", {t: tipos.count(t) for t in sorted(set(tipos))})
for k in range(0, min(len(r), 6)):
    print("  r%-2d %s" % (k, r[k].hex()))

# --- #599 (= 2.0.1a #537): u16 BGM por stage
r = rows(599)
u16s = [struct.unpack_from("<H", row, 0)[0] for row in r]
print("\n== #599 c=%d s=%d == u16@+0: no nulos %d, max %d" %
      (byid[599]["count"], byid[599]["stride"], sum(1 for v in u16s if v), max(u16s)))

# --- #1213 (= 2.0.1a #1093): 8x12 selector de charla, bytes +6/+7/+8
r = rows(1213)
print("\n== #1213 c=%d s=%d ==" % (byid[1213]["count"], byid[1213]["stride"]))
for k, row in enumerate(r):
    print("  r%-2d %s  b6=%d b7=%d b8=%d" % (k, row.hex(), row[6], row[7], row[8]))

# --- #1225 (= 1105) 6x4 ; #1228 (=1108) 32x16 ; #1345 (=1200) 21x12 tail4
for i in (1225, 1228, 1345, 55, 1213, 572, 1073, 1355, 1356):
    f = byid[i]
    print("\n== #%d c=%d s=%d v=%d t=%d ==" % (i, f["count"], f["stride"], f["version"], f["tail"]))
    rr = rows(i)
    nz = sum(1 for x in rr if any(x))
    print("  filas no nulas: %d/%d" % (nz, len(rr)))
    for k in (0, 1, 2, min(3, len(rr) - 1), len(rr) - 1):
        if k < len(rr):
            print("  r%-4d %s" % (k, rr[k][:64].hex()))

# --- tablas de zona/quest 1348,1351..1357
print("\n== tablas #1348..#1357 (184 B) ==")
for i in (1348, 1351, 1352, 1353, 1354, 1357):
    f = byid[i]
    rr = rows(i)
    nz = sum(1 for x in rr if any(x))
    print("  #%d c=%d s=%d v=%d nz=%d  r1=%s" % (i, f["count"], f["stride"], f["version"], nz, rr[1][:40].hex()))
