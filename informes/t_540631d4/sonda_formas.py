#!/usr/bin/env python3
"""t_540631d4 — barrido de formas sobre las 1.286 sin lector que quedan tras los 4 lectores."""
import csv, json, os, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import ROMFS, fam_of

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
cub = {int(k) for k in json.load(open(os.path.join(OUT, "modelo0001-cubiertos.json")))}
IDS = [int(r["id"]) for r in filas]
B = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in IDS}


def forma_modelo1(b):
    n = len(b)
    if n < 12:
        return False
    c1, ver = struct.unpack_from("<HH", b, 0)
    base = 4 + 10 * c1
    if base + 8 > n:
        return False
    resto = n - base
    buenos = 0
    for k in range(1, resto // 4 + 1):
        r2 = resto - 4 * k
        if r2 < 0:
            break
        if r2 % 6:
            continue
        M = r2 // 6
        if M <= 0:
            continue
        if struct.unpack_from("<I", b, base + 4 * (k - 1))[0] != M:
            continue
        arr = struct.unpack_from("<%dI" % k, b, base)
        if all(arr[j] < arr[j + 1] for j in range(k - 1)):
            buenos += 1
    return buenos == 1


def forma_tabla33(b):
    n = len(b)
    if n < 64 + 4 * 510 + 2:
        return False
    if struct.unpack_from("<I", b, 0)[0] != 51 or any(b[4:64]):
        return False
    o = 64 + 4 * 510
    try:
        while o < n:
            fin = b.find(b"\0", o)
            if fin < 0:
                return False
            b[o:fin].decode("utf-8")
            o = fin + 1
        return True
    except UnicodeDecodeError:
        return False


def forma_reg14(b):
    n = len(b)
    if n != 4200:
        return False
    v = struct.unpack_from("<%dh" % (n // 2), b, 0)
    return max(abs(x) for x in v) <= 1000


def forma_cero4(b):
    return len(b) == 4 and b == b"\0\0\0\0"


def forma_ficha9(b):
    n = len(b)
    if n < 9:
        return False
    c = struct.unpack_from("<H", b, 7)[0]
    return n == 9 + 8 * c


def forma_fl32(b):
    n = len(b)
    if n % 4 or n < 4:
        return False
    fl = struct.unpack_from("<%df" % (n // 4), b, 0)
    return all(x == x and abs(x) != float("inf") for x in fl)


for nombre, f in [("modelo0001", forma_modelo1), ("tabla33", forma_tabla33),
                  ("reg14", forma_reg14), ("cero4", forma_cero4),
                  ("ficha9", forma_ficha9), ("float32_plano", forma_fl32)]:
    xs = [i for i in IDS if f(B[i])]
    print("%-14s %5d entradas %10d B" % (nombre, len(xs), sum(len(B[i]) for i in xs)))
