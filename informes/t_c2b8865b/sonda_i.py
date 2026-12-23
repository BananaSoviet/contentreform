#!/usr/bin/env python3
"""Sonda I: cruzar b con kidsobjdb (3.0.0): type_hash, pair hash y todos los u32."""
import os, struct, sys, collections, time

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl
from pokopia import fdata
import numpy as np

t0 = time.time()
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
print("b distintos:", len(bset), flush=True)

rutas = fdata.find_fdata(ROMFS)
print("fdata:", len(rutas), flush=True)

n_kids = 0
hit_type = collections.Counter()
hit_pair = collections.Counter()
hit_any = collections.Counter()
u32_tot = 0
for ruta in rutas:
    for en in fdata.iter_entries(ruta):
        if en.type_ktid != 0x20A6A0BB:
            continue
        n_kids += 1
        try:
            payload = fdata.read_entry_from(ruta, en)
        except Exception as ex:
            print("  error leyendo", ruta, en.name_hash, ex)
            continue
        n4 = len(payload) // 4
        arr = np.frombuffer(payload[:n4 * 4], dtype="<u4")
        m = np.isin(arr, bs)
        if m.any():
            vals = np.unique(arr[m])
            hit_any[en.name_hash] = int(m.sum())
            # marcar tambien cuantos b distintos
            # (las posiciones: cabeceras)
            for v in vals:
                hit_any["v%d" % 0] += 0
        u32_tot += n4
        if n_kids % 500 == 0:
            print("  kids", n_kids, "u32", u32_tot, "t=%.1fs" % (time.time() - t0), flush=True)
print("kidsobjdb entradas:", n_kids, "u32 totales:", u32_tot, "t=%.1fs" % (time.time() - t0))
print("kidsobjdb con algun b como u32:", len(hit_any))
for k, c in hit_any.most_common(20):
    print("   name_hash=%s ocurrencias=%d" % (k, c))
