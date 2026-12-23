#!/usr/bin/env python3
"""t_ae341b70 — barrido de criterios candidatos sobre las 10.479 no vacias sin spec."""
import csv
import math
import os
import struct
import sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
from pokopia.container import ktgl
from probe_texto import ROMFS, fam_of, classify_schema, UNK_LIST


def tab_offsets(b):
    """u32 n + n u32 offsets crecientes + n registros de longitud multiple de 4."""
    n = len(b)
    if n < 4:
        return None
    c = struct.unpack_from("<I", b, 0)[0]
    if c == 0:
        return (0,) if n == 4 else None
    if c > 100000 or 4 + 4 * c > n:
        return None
    offs = struct.unpack_from("<%dI" % c, b, 4)
    if offs[0] != 4 + 4 * c:
        return None
    for k in range(1, c):
        if offs[k] < offs[k - 1] or offs[k] > n:
            return None
    for k in range(c):
        end = offs[k + 1] if k + 1 < c else n
        if end <= offs[k] or (end - offs[k]) % 4:
            return None
    return (c, n - offs[0])


def nombres9(b):
    """64 B cab (count, ver=0, ceros) + count filas de 40 B: 9 ptr relativos +
    u32 flag; pool UTF-8 NUL; cola de ceros."""
    n = len(b)
    if n < 68:
        return None
    count, ver = struct.unpack_from("<II", b, 0)
    if ver != 0 or not (1 <= count <= 100000):
        return None
    if any(b[8:64]) or 64 + 40 * count > n:
        return None
    pool = 64 + 40 * count
    pos = pool
    flags = Counter()
    for r in range(count):
        base = 64 + 40 * r
        for j in range(9):
            fpos = base + 4 * j
            v = struct.unpack_from("<I", b, fpos)[0]
            if fpos + v != pos:
                return None
            e = b.find(b"\0", pos)
            if e < 0:
                return None
            try:
                b[pos:e].decode("utf-8")
            except UnicodeDecodeError:
                return None
            pos = e + 1
        flags[struct.unpack_from("<I", b, base + 36)[0]] += 1
    if any(b[pos:]) or n - pos > 16:
        return None
    return {"count": count, "flags": dict(flags), "cola": n - pos}


def creditos(b):
    """64 B cab (count, ver=0, ceros) + count filas de 44 B (u32 + 8 ptr + 2 u32);
    pool UTF-8 NUL (cada ranura, vacia o no, un NUL); cola de ceros."""
    n = len(b)
    if n < 68:
        return None
    count, ver = struct.unpack_from("<II", b, 0)
    if ver != 0 or not (1 <= count <= 100000):
        return None
    if any(b[8:64]) or 64 + 44 * count >= n:
        return None
    pool0 = 64 + 44 * count
    pos = pool0
    for r in range(count):
        base = 64 + 44 * r
        for j in range(1, 9):
            fpos = base + 4 * j
            v = struct.unpack_from("<I", b, fpos)[0]
            if fpos + v != pos:
                return None
            e = b.find(b"\0", pos)
            if e < 0:
                return None
            try:
                b[pos:e].decode("utf-8")
            except UnicodeDecodeError:
                return None
            pos = e + 1
    if any(b[pos:]) or pos == pool0:
        return None
    return {"count": count, "pool": pos - pool0, "cola": n - pos}


def filas_fijas(b, stride, nwords=None):
    """64 B cab (count, ver, ceros) + count filas de stride bytes."""
    n = len(b)
    if n < 64 + stride:
        return None
    count, ver = struct.unpack_from("<II", b, 0)
    if count < 1 or any(b[8:64]):
        return None
    if 64 + count * stride != n:
        return None
    return {"count": count, "ver": ver, "stride": stride}


def f32_todas(b, stride, base=64, count=None):
    if count is None:
        count = (len(b) - base) // stride
    for r in range(count):
        fl = struct.unpack_from("<%df" % (stride // 4), b, base + stride * r)
        if any(not math.isfinite(x) for x in fl):
            return False
    return True


def vec4_repetido(b):
    if len(b) < 64 or len(b) % 16:
        return None
    nf = len(b) // 4
    fl = struct.unpack_from("<%df" % nf, b, 0)
    if any(not math.isfinite(x) for x in fl):
        return None
    if any(abs(x) > 1e6 for x in fl):
        return None
    filas = [fl[j:j + 4] for j in range(0, nf, 4)]
    dist = len(set(filas))
    if len(filas) < 16 or dist * 2 > len(filas):
        return None
    return {"filas": len(filas), "distintas": dist}


def main():
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    resto = {int(r["id"]): (r["fam"], int(r["n"]))
             for r in csv.DictReader(open(os.path.join(KIT, "informes", "t_540631d4", "out", "resto-entradas.csv"), encoding="utf-8"))}
    ids = []
    for line in open(UNK_LIST, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        ids.append(int(line.split("\t")[0]))
    res = defaultdict(list)
    for i in ids:
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        if not b:
            continue
        hit = []
        r = tab_offsets(b)
        if r is not None:
            hit.append("tabla_offsets")
            res["tabla_offsets"].append((i, len(b), i in resto))
        for nm, fn in (("nombres9", nombres9), ("creditos", creditos)):
            r = fn(b)
            if r is not None:
                hit.append(nm)
                res[nm].append((i, len(b), i in resto, r))
        r = vec4_repetido(b)
        if r is not None:
            hit.append("vec4")
            res["vec4"].append((i, len(b), i in resto, r))
        if filas_fijas(b, 296):
            res["f296"].append((i, len(b), i in resto))
        if filas_fijas(b, 264) and f32_todas(b, 264):
            res["f264f32"].append((i, len(b), i in resto))
    for k, v in res.items():
        dentro = [x for x in v if x[2]]
        fuera = [x for x in v if not x[2]]
        print("%-14s total=%4d dentro=%4d fuera=%4d bytes_dentro=%d" % (
            k, len(v), len(dentro), len(fuera), sum(x[1] for x in dentro)))
        print("   fuera:", [(x[0], x[1]) for x in fuera[:15]])
        if k in ("vec4", "nombres9", "creditos"):
            print("   muestra dentro:", dentro[:4])
    with open(os.path.join(OUT, "barrido-criterios.json"), "w", encoding="utf-8") as fh:
        import json
        json.dump({k: [[x[0], x[1], x[2]] for x in v] for k, v in res.items()}, fh, indent=1)


if __name__ == "__main__":
    main()
