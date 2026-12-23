#!/usr/bin/env python3
"""Sonda E: hipotesis de hash sobre los b (1408 distintos) contra cadenas del dump 3.0.0.

Corpus: cadenas ASCII (>=4) de TODAS las entradas del contenedor, de exefs, y rutas
relativas/nombres de fichero del romfs. Funciones: kt_hash, crc32, fnv1a-32, fnv1-32,
fnv1a-64 (lo|hi), djb2, sdbm, jenkins one-at-a-time, murmur3-x86-32, xxh32.
Solo lectura. Escribe /tmp/nada; imprime resultados.
"""
import os, sys, struct, re, zlib, time, collections

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl
from pokopia import catalog, fdata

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
print("b distintos:", len(bset), flush=True)

# ---------- corpus ----------
pat = re.compile(rb"[\x20-\x7e]{4,}")
cands = set()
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
    for m in pat.finditer(x):
        cands.add(m.group().decode("ascii"))
    if i % 2000 == 0:
        print("  contenedor %d/%d  cands=%d  t=%.1fs" % (i, len(e), len(cands), time.time() - t0), flush=True)
print("cadenas contenedor:", len(cands), "t=%.1fs" % (time.time() - t0), flush=True)

ex = os.path.join(os.path.dirname(ROMFS), "exefs")
if os.path.isdir(ex):
    for fn in sorted(os.listdir(ex)):
        p = os.path.join(ex, fn)
        if not os.path.isfile(p):
            continue
        data = open(p, "rb").read()
        for m in pat.finditer(data):
            cands.add(m.group().decode("ascii"))

print("cadenas con exefs:", len(cands), flush=True)

# rutas del romfs
base = ROMFS
for root, dirs, files in os.walk(base):
    rel = os.path.relpath(root, base).replace("\\", "/")
    for name in list(dirs) + list(files):
        if name in ("LD_C0_R.BIN", "LI_C0_R.IDX"):
            continue
        r = name if rel == "." else rel + "/" + name
        cands.add(r)
        cands.add(name)
        if "." in name:
            cands.add(name.rsplit(".", 1)[0])
            stem, ext = name.rsplit(".", 1)
            cands.add(stem + "." + ext.lower())
            cands.add(stem + "." + ext.upper())
print("cadenas con rutas romfs:", len(cands), "t=%.1fs" % (time.time() - t0), flush=True)

# variantes de mayusculas de un subconjunto? solo todo: lower/upper si no existen
extra = set()
for s in cands:
    extra.add(s.lower())
    extra.add(s.upper())
cands |= extra
cands = [s for s in cands if s]
print("candidatos finales:", len(cands), flush=True)

# ---------- hashes ----------
def fnv1a32(b):
    h = 0x811c9dc5
    for c in b:
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h

def fnv1_32(b):
    h = 0x811c9dc5
    for c in b:
        h = ((h * 0x01000193) & 0xFFFFFFFF) ^ c
    return h

def fnv1a64(b):
    h = 0xcbf29ce484222325
    for c in b:
        h = ((h ^ c) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h

def djb2(b):
    h = 5381
    for c in b:
        h = ((h * 33) + c) & 0xFFFFFFFF
    return h

def djb2x(b):
    h = 5381
    for c in b:
        h = ((h * 33) ^ c) & 0xFFFFFFFF
    return h

def sdbm(b):
    h = 0
    for c in b:
        h = (c + (h << 6) + (h << 16) - h) & 0xFFFFFFFF
    return h

def joaat(b):
    h = 0
    for c in b:
        h = (h + c) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    h = (h + (h << 15)) & 0xFFFFFFFF
    return h

def murmur3(b, seed=0):
    c1, c2 = 0xcc9e2d51, 0x1b873593
    h = seed
    n = len(b)
    for i in range(0, n - (n % 4), 4):
        k = struct.unpack_from("<I", b, i)[0]
        k = (k * c1) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * c2) & 0xFFFFFFFF
        h ^= k
        h = ((h << 13) | (h >> 19)) & 0xFFFFFFFF
        h = (h * 5 + 0xe6546b64) & 0xFFFFFFFF
    tail = b[n - (n % 4):]
    k = 0
    if len(tail) >= 3:
        k ^= tail[2] << 16
    if len(tail) >= 2:
        k ^= tail[1] << 8
    if len(tail) >= 1:
        k ^= tail[0]
        k = (k * c1) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * c2) & 0xFFFFFFFF
        h ^= k
    h ^= n
    h ^= h >> 16
    h = (h * 0x85ebca6b) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xc2b2ae35) & 0xFFFFFFFF
    h ^= h >> 16
    return h

def xxh32(b, seed=0):
    P1, P2, P3, P4, P5 = 2654435761, 2246822519, 3266489917, 668265263, 374761393
    n = len(b)
    i = 0
    if n >= 16:
        v1 = (seed + P1 + P2) & 0xFFFFFFFF
        v2 = (seed + P2) & 0xFFFFFFFF
        v3 = seed & 0xFFFFFFFF
        v4 = (seed - P1) & 0xFFFFFFFF
        while i <= n - 16:
            for vi in range(4):
                pass
            k1, k2, k3, k4 = struct.unpack_from("<4I", b, i)
            v1 = (v1 + k1 * P2) & 0xFFFFFFFF; v1 = (((v1 << 13) | (v1 >> 19)) & 0xFFFFFFFF) * P1 & 0xFFFFFFFF
            v2 = (v2 + k2 * P2) & 0xFFFFFFFF; v2 = (((v2 << 13) | (v2 >> 19)) & 0xFFFFFFFF) * P1 & 0xFFFFFFFF
            v3 = (v3 + k3 * P2) & 0xFFFFFFFF; v3 = (((v3 << 13) | (v3 >> 19)) & 0xFFFFFFFF) * P1 & 0xFFFFFFFF
            v4 = (v4 + k4 * P2) & 0xFFFFFFFF; v4 = (((v4 << 13) | (v4 >> 19)) & 0xFFFFFFFF) * P1 & 0xFFFFFFFF
            i += 16
        h = (((v1 << 1) | (v1 >> 31)) + ((v2 << 7) | (v2 >> 25)) + ((v3 << 12) | (v3 >> 20)) + ((v4 << 18) | (v4 >> 14))) & 0xFFFFFFFF
    else:
        h = (seed + P5) & 0xFFFFFFFF
    h = (h + n) & 0xFFFFFFFF
    while i <= n - 4:
        k = struct.unpack_from("<I", b, i)[0]
        h = (h + k * P3) & 0xFFFFFFFF
        h = ((((h << 17) | (h >> 15)) & 0xFFFFFFFF) * P4) & 0xFFFFFFFF
        i += 4
    while i < n:
        h = (h + b[i] * P5) & 0xFFFFFFFF
        h = (((h << 11) | (h >> 21)) & 0xFFFFFFFF) * P1 & 0xFFFFFFFF
        i += 1
    h ^= h >> 15
    h = (h * P2) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * P3) & 0xFFFFFFFF
    h ^= h >> 16
    return h

HASHES = [
    ("kt_hash", lambda b: catalog.kt_hash(b.decode("utf-8", "replace")) if False else None),
]

def kt_hash_bytes(b):
    v = (b[0] * 0x1F) & 0xFFFFFFFF
    k = 0x1F
    for c in b[1:]:
        prev = k
        k = (k * 0x1F) & 0xFFFFFFFF
        sg = c - 256 if c > 127 else c
        v = (v + 0x1F * prev * sg) & 0xFFFFFFFF
    return v

FUNCS = [
    ("kt_hash", kt_hash_bytes),
    ("crc32", lambda b: zlib.crc32(b) & 0xFFFFFFFF),
    ("fnv1a32", fnv1a32),
    ("fnv1_32", fnv1_32),
    ("fnv1a64_lo", lambda b: fnv1a64(b) & 0xFFFFFFFF),
    ("fnv1a64_hi", lambda b: (fnv1a64(b) >> 32) & 0xFFFFFFFF),
    ("djb2", djb2),
    ("djb2x", djb2x),
    ("sdbm", sdbm),
    ("joaat", joaat),
    ("murmur3", murmur3),
    ("xxh32", xxh32),
]

enc = [s.encode("utf-8", "ignore") for s in cands]
for name, fn in FUNCS:
    hits = []
    for s, b in zip(cands, enc):
        if not b:
            continue
        if fn(b) in bset:
            hits.append(s)
            if len(hits) >= 20:
                break
    print("%-12s aciertos(primeros 20): %d  %s  t=%.1fs" % (name, len(hits), hits[:8], time.time() - t0), flush=True)

# kt_hash de nombres de .fdata (name_hash) y de rutas de fdata: ya cubierto por corpus.
# control: mismo calculo sobre un b sintetico (no debe acertar)
print("control: bset contiene 0xdeadbeef?", 0xdeadbeef in bset)
