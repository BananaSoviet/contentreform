#!/usr/bin/env python3
"""Sonda O: barrer pkp.exe (codigo recompilado) buscando los 1408 b y los N / constantes."""
import os, struct, sys, time

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl
import numpy as np

e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return list(arr[0::2]), list(arr[1::2])

bset = set()
for i in range(12878, 12895):
    A, B = load(i)
    bset.update(B)
bs = np.array(sorted(bset), dtype=np.uint32)
print("b distintos:", len(bs))

RUTAS = [r"C:/games/switch2/Recompia-0.25.5/pkp.exe",
         r"C:/games/switch2/Recompia-0.25.5/pkp_rt.dll",
         r"C:/games/switch2/Recompia-0.25.5/pkp_rt201.dll"]
for r in RUTAS:
    if not os.path.exists(r):
        print("no existe", r)
        continue
    t0 = time.time()
    with open(r, "rb") as f:
        datos = f.read()
    n = len(datos) // 4
    arr = np.frombuffer(datos[:n * 4], dtype="<u4")
    # filtrar primero: los b de las tablas son u32; isin sobre 247MB/4 = 61M
    m = np.isin(arr, bs)
    idx = np.nonzero(m)[0]
    print("%s tam=%d u32=%d hits=%d t=%.1fs" % (os.path.basename(r), len(datos), n, len(idx), time.time() - t0))
    vistos = {}
    for k in idx[:400]:
        v = int(arr[k])
        vistos.setdefault(v, []).append(int(k) * 4)
    for v, offs in list(vistos.items())[:20]:
        print("   b=0x%08x x%d en offsets %s" % (v, len(offs), ["0x%x" % o for o in offs[:4]]))
