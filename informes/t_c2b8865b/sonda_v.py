#!/usr/bin/env python3
"""Sonda V: (1) los b de las 17 frente a la columna b (flags) de las 2.684 textpool;
(2) bateria aritmetica b=f(a) y b=K*a+C mod 2^32 sobre las tablas C;
(3) busqueda de los ids 12878..12894 como u32 dentro de las demas entradas del contenedor."""
import os, struct, sys, zlib, collections
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl
from pokopia.tables import textpool

e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def blob(i):
    return ktgl.unpack_entry(bd, e[i], i)


def load(i):
    x = blob(i)
    _, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return list(arr[0::2]), list(arr[1::2])


T = {i: load(i) for i in range(12878, 12895)}
bset = set()
for A, B in T.values():
    bset.update(B)
print("b distintos de las 17:", len(bset))

# (1) textpool b column
tb = collections.Counter()
n_pool = 0
for i in range(len(e)):
    if 12878 <= i <= 12894:
        continue
    if e[i].raw_size < 128:
        continue
    try:
        x = blob(i)
    except Exception:
        continue
    t = textpool.es_tabla(x, i)
    if t is None:
        continue
    n_pool += 1
    for v in t.flags(x):
        tb[v] += 1
print("textpool detectadas en 3.0.0:", n_pool, " b distintos en su columna b:", len(tb))
print("  b de textpool mas frecuentes:", tb.most_common(8))
print("  interseccion con los 1408 b:", len(set(tb) & bset), list(set(tb) & bset)[:10])
print("  rango de b de textpool: min=%d max=%d" % (min(tb), max(tb)))

# (2) bateria aritmetica sobre #12881 (C, N=798)
A, B = T[12881]
M = 0xFFFFFFFF


def fmix32(h):
    h ^= h >> 16; h = (h * 0x85EBCA6B) & M
    h ^= h >> 13; h = (h * 0xC2B2AE35) & M
    h ^= h >> 16
    return h


def fnv1a32(bs):
    h = 0x811C9DC5
    for c in bs:
        h = ((h ^ c) * 0x01000193) & M
    return h


def tests(tid):
    A, B = T[tid]
    out = []
    # lineal b = K*a + C
    a0, b0 = A[0], B[0]
    a1, b1 = A[1], B[1]
    da = (a1 - a0) & M
    if da % 2 == 1:
        K = ((b1 - b0) * pow(da, -1, 1 << 32)) & M
        C = (b0 - K * a0) & M
        ok = sum(1 for a, b in zip(A, B) if (K * a + C) & M == b)
        out.append(("lineal", ok, len(A)))
    fams = {
        "crc32(le4)": lambda a: zlib.crc32(struct.pack("<I", a)) & M,
        "crc32(str)": lambda a: zlib.crc32(str(a).encode()) & M,
        "fmix32(a)": fmix32,
        "fnv1a(le4)": lambda a: fnv1a32(struct.pack("<I", a)),
        "fnv1a(str)": lambda a: fnv1a32(str(a).encode()),
    }
    for name, f in fams.items():
        ok = sum(1 for a, b in zip(A, B) if f(a) == b)
        out.append((name, ok, len(A)))
    return out


for tid in (12881, 12880, 12878):
    print("\nbateria b=f(a) sobre #%d:" % tid)
    for name, ok, tot in tests(tid):
        print("   %-12s %d/%d" % (name, ok, tot))

# (3) ids 12878..12894 como u32 en las demas entradas
ids = set(range(12878, 12895))
hits = []
for i in range(len(e)):
    if i in ids or e[i].raw_size < 4:
        continue
    try:
        x = blob(i)
    except Exception:
        continue
    if len(x) < 4:
        continue
    arr = struct.unpack_from("<%dI" % (len(x) // 4), x, 0)
    c = sum(1 for v in arr if v in ids)
    if c:
        hits.append((i, e[i].raw_size, c))
print("\nentradas (fuera de las 17) con un id 12878..12894 como u32:", hits[:20], "total", len(hits))
