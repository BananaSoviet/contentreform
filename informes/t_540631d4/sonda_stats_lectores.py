#!/usr/bin/env python3
"""t_540631d4 — estadisticas de los 5 lectores nuevos para documentar."""
import csv, json, os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
asig = json.load(open(os.path.join(OUT, "lectores-resueltos.json")))
B = {int(r["id"]): ktgl.unpack_entry(bin_data, entries[int(r["id"])], int(r["id"])) for r in filas}


def parse0001(b):
    n = len(b)
    c1, ver = struct.unpack_from("<HH", b, 0)
    base = 4 + 10 * c1
    resto = n - base
    buenos = []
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
            buenos.append((k, M, arr))
    if len(buenos) != 1:
        return None
    k, M, arr = buenos[0]
    r10 = [struct.unpack_from("<BBHIH", b, 4 + 10 * j) for j in range(c1)]
    r6 = [struct.unpack_from("<HHH", b, base + 4 * k + 6 * j) for j in range(M)]
    return c1, ver, r10, arr, M, r6


st = {s: Counter() for s in ("e_nz", "v0", "k1", "ver", "c1_0", "a8", "b9", "c2", "e4")}
kmin, kmax, Mmin, Mmax = 10**9, 0, 10**9, 0
ds = []
for i, s in asig.items():
    i = int(i)
    b = B[i]
    if s == "modelo0001":
        c1, ver, r10, arr, M, r6 = parse0001(b)
        st["ver"][ver] += 1
        st["c1_0"][c1 == 0] += 1
        st["k1"][len(arr) == 1] += 1
        st["v0"][arr[0]] += 1
        kmin, kmax = min(kmin, len(arr)), max(kmax, len(arr))
        Mmin, Mmax = min(Mmin, M), max(Mmax, M)
        for r in r10:
            st["e_nz"][r[4] != 0] += 1
            st["a8"][r[0]] += 1
            st["b9"][r[1]] += 1
            st["c2"][r[2]] += 1
            ds.append(r[3])
        for r in r6:
            st["e4"][r[2]] += 1
print("modelo0001: ver=%s c1==0=%s k==1=%s v0 top=%s k=%d..%d M=%d..%d e_nz=%s" % (
    dict(st["ver"]), dict(st["c1_0"]), dict(st["k1"]), st["v0"].most_common(3), kmin, kmax, Mmin, Mmax, dict(st["e_nz"])))
print("  r10 a (u8) distintos=%d top=%s" % (len(st["a8"]), st["a8"].most_common(5)))
print("  r10 b (u8) distintos=%d top=%s" % (len(st["b9"]), st["b9"].most_common(5)))
print("  r10 c (u16) distintos=%d top=%s" % (len(st["c2"]), st["c2"].most_common(6)))
print("  r6 c (u16) distintos=%d top=%s" % (len(st["e4"]), st["e4"].most_common(6)))
print("  r10 d (u32): n=%d min=%d max=%d distintos=%d top=%s" % (
    len(ds), min(ds), max(ds), len(set(ds)), Counter(ds).most_common(5)))

f9 = [int(i) for i, s in asig.items() if s == "fichas9"]
c_cnt = Counter()
recs = []
for i in f9:
    b = B[i]
    c = struct.unpack_from("<H", b, 7)[0]
    c_cnt[c] += 1
    for j in range(c):
        recs.append(struct.unpack_from("<BBBBHI", b, 9 + 8 * j))
print("\nfichas9: %d entradas, %d filas; c (u16@7) top=%s max=%d" % (
    len(f9), len(recs), c_cnt.most_common(6), max(c_cnt)))
u8s = [Counter(r[t] for r in recs) for t in range(4)]
u32s = Counter(r[4] for r in recs)
for t in range(4):
    print("  rec u8[%d]: distintos=%d top=%s" % (t, len(u8s[t]), u8s[t].most_common(4)))
print("  rec u32: distintos=%d max=%d top=%s" % (len(u32s), max(u32s), u32s.most_common(6)))
h3 = Counter(struct.unpack_from("<H", B[i], 3)[0] for i in f9)
h5 = Counter(struct.unpack_from("<H", B[i], 5)[0] for i in f9)
h0 = [Counter(B[i][t] for i in f9) for t in range(3)]
print("  hdr u8[0] d=%d top=%s | u8[1] d=%d | u8[2] d=%d | u16@3 d=%d top=%s | u16@5 d=%d top=%s" % (
    len(h0[0]), h0[0].most_common(3), len(h0[1]), len(h0[2]), len(h3), h3.most_common(4), len(h5), h5.most_common(4)))
# por categoria
print("  fichas9 por categoria:", Counter(CAT[i] for i in f9).most_common())
