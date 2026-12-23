#!/usr/bin/env python3
"""Sonda D: buscar los 1408 valores b como u32 en TODAS las demas entradas del contenedor 3.0.0
y en exefs (main/subsdk/...). Solo lectura."""
import os, struct, sys, collections, time

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl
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
print("b distintos:", len(bset))
bs = np.array(sorted(bset), dtype=np.uint32)

hits = collections.Counter()      # entry id -> count of b occurrences
hit_vals = collections.defaultdict(set)
PARE = set(range(12878, 12895))
for i in range(len(e)):
    if i in PARE:
        continue
    en = e[i]
    if en.raw_size < 8:
        continue
    try:
        x = ktgl.unpack_entry(bd, en, i)
    except Exception:
        continue
    if len(x) < 4:
        continue
    n4 = len(x) // 4
    arr = np.frombuffer(x[:n4 * 4], dtype="<u4")
    m = np.isin(arr, bs)
    if m.any():
        vals = np.unique(arr[m])
        hits[i] = int(m.sum())
        hit_vals[i] = set(int(v) for v in vals)
print("barrido contenedor: t=%.1fs" % (time.time() - t0))
print("entradas con algun b como u32 (excluidas las 17):", len(hits))
for i, c in hits.most_common(30):
    print("  #%d raw=%d flag=%d cabecera=%s  ocurrencias=%d  b_distintos=%d  muestra=%s" % (
        i, e[i].raw_size, e[i].flag, bd[e[i].offset:e[i].offset+16].hex()[:24] if e[i].flag == 0 else "comp",
        c, len(hit_vals[i]), [hex(v) for v in sorted(hit_vals[i])[:6]]))

# exefs
ex = os.path.join(os.path.dirname(ROMFS), "exefs")
print("\nexefs:", os.path.isdir(ex))
if os.path.isdir(ex):
    for fn in sorted(os.listdir(ex)):
        p = os.path.join(ex, fn)
        if not os.path.isfile(p):
            continue
        data = open(p, "rb").read()
        arr = np.frombuffer(data[:(len(data) // 4) * 4], dtype="<u4")
        m = np.isin(arr, bs)
        vals = np.unique(arr[m]) if m.any() else []
        print("  %-24s %10d B  b_hits=%d  distintos=%d %s" % (
            fn, len(data), int(m.sum()), len(vals), [hex(int(v)) for v in list(vals)[:5]]))
