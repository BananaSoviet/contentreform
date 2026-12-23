# -*- coding: utf-8 -*-
"""Sonda 04: estructura fina de #537/#23 (discos) y #1227 (reparto)."""
import sys
import os
import struct
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import E3, E2, g3, g2, rows, u16, u32

it3 = g3(1097)
r3 = rows(it3, 56, 6000)
disc = [r for r in range(6000) if u16(r3[r], 20) == 48]
ord2row = {u16(r3[r], 38) >> 8: r for r in disc}
print("discos:", len(disc), "ordinales:", sorted(ord2row))

b537 = g3(537)
t537 = rows(b537, 24, 201)
b23 = g3(23)
t23 = rows(b23, 12, 1001)
print("hdr 537:", b537[:16].hex(), "hdr 23:", b23[:16].hex())
print("23 count", u16(b23, 0), "ver", u16(b23, 4), "len", len(b23))

def cue(i):
    return (u32(t23[i], 0), u16(t23[i], 4), u16(t23[i], 6), u32(t23[i], 8))

def lista(row, k):
    o = 6 * k
    return [u16(row, o + 2 * j) for j in range(3)]

print("\n=== #537: discos, listas, versiones ===")
problemas = []
for o, r in sorted(ord2row.items()):
    row = t537[o]
    ls = [lista(row, k) for k in range(3)]
    lens = [sum(1 for x in l if x) for l in ls]
    tail = row[18:24]
    if len(set(lens)) != 1:
        problemas.append((o, "lens", lens))
    # todos los u16 en rango de #23 o 0
    for l in ls:
        for x in l:
            if x >= 1001:
                problemas.append((o, "fuera_rango", x))
    # flags por lista
    for k, l in enumerate(ls):
        for j, x in enumerate(l):
            if x:
                if cue(x)[3] == 0:
                    problemas.append((o, "flag0", k, j, x))
print("problemas de forma en discos:", problemas[:20], "total", len(problemas))
# nvers por disco y k
nvers = Counter()
kval = Counter()
kk = Counter()
for o in sorted(ord2row):
    row = t537[o]
    ls = [lista(row, k) for k in range(3)]
    nv = sum(1 for x in ls[0] if x)
    nvers[nv] += 1
    tail = row[18:24]
    k = tail[0]
    kk[(nv, k, tail.hex())] += 1
print("nvers:", dict(nvers))
print("(nvers, k, tail) -> n:", sorted(kk.items()))

# flags A/B/C por disco y por grupo de #1097
grupo = {}
for o, r in ord2row.items():
    f = r3[r]
    grupo[o] = (f[42], f[45], f[48])
print("\nflags #23 por lista y grupo:")
tab = Counter()
for o, r in sorted(ord2row.items()):
    row = t537[o]
    ls = [lista(row, k) for k in range(3)]
    for j in range(3):
        for k in range(3):
            x = ls[k][j]
            if x:
                tab[(k, grupo[o], hex(cue(x)[3]))] += 1
for (k, g, fl), n in sorted(tab.items()):
    print("  lista %s grupo %-12s flags %-6s x%d" % ("ABC"[k], g, fl, n))

# cues usados: unicos? solapados entre listas? dur/loop iguales en las 3 listas?
usados = [x for o in ord2row for k in range(3) for x in lista(t537[o], k) if x]
print("\ncues usados:", len(usados), "distintos:", len(set(usados)), "rango", min(usados), max(usados))
print("cues usados por >1 disco:", [(c, [o for o in ord2row if c in sum((lista(t537[o], k) for k in range(3)), [])]) for c, n in Counter(usados).items() if n > 1][:10])
# cue_id repetidos?
cid = Counter(cue(x)[0] for x in usados)
print("cue_id repetidos:", [(hex(c), n) for c, n in cid.items() if n > 1][:10], "total", sum(1 for n in cid.values() if n > 1))
# duracion/loop iguales en las 3 listas
dif_dur = []
for o in sorted(ord2row):
    row = t537[o]
    ls = [lista(row, k) for k in range(3)]
    for j in range(3):
        vals = [cue(ls[k][j]) if ls[k][j] else None for k in range(3)]
        pres = [v for v in vals if v]
        if pres and len({(v[1], v[2]) for v in pres}) > 1:
            dif_dur.append((o, j, [(ls[k][j], v) for k, v in enumerate(vals)]))
print("posiciones con dur/loop distinto entre listas:", len(dif_dur))
for d in dif_dur[:5]:
    print("  ", d)
# audios: los 3 cue_id son distintos entre si?
todos = []
for o in sorted(ord2row):
    row = t537[o]
    ls = [lista(row, k) for k in range(3)]
    for j in range(3):
        ids = [cue(ls[k][j])[0] for k in range(3) if ls[k][j]]
        if ids:
            todos.append(len(set(ids)))
print("por posicion (version) cuantos cue_id distintos entre listas:", Counter(todos))

# orden de versiones: comparar con 2.0.1a #486
b486 = g2(486)
t486 = rows(b486, 12, 201)
print("\n=== #537 lista B vs #486 (2.0.1a) ===")
eqB = 0; eqA = 0; eqC = 0; difs = []
for r in range(201):
    x = tuple(u16(t486[r], o) for o in (0, 2, 4))
    A = tuple(lista(t537[r], 0)); B = tuple(lista(t537[r], 1)); C = tuple(lista(t537[r], 2))
    if x == B: eqB += 1
    if x == A: eqA += 1
    if x == C: eqC += 1
    if tuple(t486[r][6:12]) != tuple(t537[r][18:24]):
        difs.append((r, t486[r][6:12].hex(), t537[r][18:24].hex()))
print("igual a lista B:", eqB, "/201 ; a A:", eqA, "; a C:", eqC)
print("colas distintas:", len(difs), difs[:10])

# #23 vs #19 (2.0.1a)
b19 = g2(19)
print("\n=== #23 vs #19 ===")
print("#23 len", len(b23), "#19 len", len(b19), "hdr 19:", b19[:16].hex())
t19 = rows(b19, 12, 1001)
mismo = sum(1 for a, b in zip(t23, t19) if a == b)
print("filas identicas #23 vs #19:", mismo, "/1001")
# filas usadas por discos: ¿iguales en #19?
eqc = sum(1 for x in set(usados) if t23[x] == t19[x])
print("cues de discos identicos en #19:", eqc, "/", len(set(usados)))
# usados por 2.0.1a discos (#983) a traves de #486
it2 = g2(983)
r2 = rows(it2, 68, 4600)
disc2 = {r for r in range(4600) if u16(r2[r], 20) == 48}
usados2 = [x for r in disc2 for x in (u16(t486[u16(r2[r], 38) >> 8], o) for o in (0, 2, 4)) if x]
print("cues 2.0.1a usados:", len(usados2), "distintos", len(set(usados2)))
print("2.0.1a: cue_id presentes en #19:", sum(1 for x in set(usados2) if u32(t19[x], 0) != 0))
print("2.0.1a flags de esos cues:", Counter(hex(u32(t19[x], 8)) for x in set(usados2)))

print("\n=== #1227 censo ===")
t1227 = rows(g3(1227), 28, 5500)
print("hdr 1227:", g3(1227)[:16].hex())
nos = [i for i, x in enumerate(t1227) if any(x)]
print("no vacias:", len(nos), "rango", min(nos), max(nos))
con_item = [i for i in nos if any(u16(t1227[i], 16 + 2 * j) for j in range(4))]
print("con algun item:", len(con_item))
sums = Counter()
for i in nos:
    x = t1227[i]
    counts = struct.unpack_from("<4H", x, 0)
    weights = struct.unpack_from("<4H", x, 8)
    items = struct.unpack_from("<4H", x, 16)
    flags, pad = struct.unpack_from("<HH", x, 24)
    # analizar coherencia
    for j in range(4):
        if (counts[j] != 0) != (items[j] != 0):
            sums["count/item incoherente"] += 1
        if weights[j] != 0 and items[j] == 0:
            sums["peso sin item"] += 1
    sums["filas"] += 1
    sums["flags=%d" % flags] += 1
    sums["pad=%d" % pad] += 1
print("coherencia:", dict(sums))
print("flags:", Counter(u16(t1227[i], 24) for i in nos).most_common())
print("pad:", Counter(u16(t1227[i], 26) for i in nos).most_common())
# cuantos slots activos
slots = Counter()
for i in nos:
    x = t1227[i]
    items = struct.unpack_from("<4H", x, 16)
    slots[sum(1 for v in items if v)] += 1
print("slots activos por fila:", dict(slots))
# counts y weights dominios
cc = Counter(); ww = Counter()
for i in nos:
    x = t1227[i]
    for j in range(4):
        c = u16(x, 2 * j); w = u16(x, 8 + 2 * j)
        if c: cc[c] += 1
        if w: ww[w] += 1
print("counts:", cc.most_common(20))
print("weights:", ww.most_common(20))
# suma de pesos por fila
sumw = Counter()
for i in nos:
    x = t1227[i]
    s = sum(u16(x, 8 + 2 * j) for j in range(4))
    sumw[s] += 1
print("suma pesos por fila:", sumw.most_common(15))
# filas con discos
discset = set(ord2row.values())
filas_disco = []
for i in nos:
    x = t1227[i]
    its = [u16(x, 16 + 2 * j) for j in range(4)]
    if any(v in discset for v in its):
        filas_disco.append(i)
print("filas con disco:", len(filas_disco), "discos distintos:", len({u16(t1227[i], 16 + 2 * j) for i in filas_disco for j in range(4) if u16(t1227[i], 16 + 2 * j) in discset}))
for i in filas_disco[:8]:
    x = t1227[i]
    print("  set %4d counts=%s weights=%s items=%s flags=%d pad=%d" % (
        i, struct.unpack_from("<4H", x, 0), struct.unpack_from("<4H", x, 8),
        struct.unpack_from("<4H", x, 16), u16(x, 24), u16(x, 26)))
# discs that are NOT in any set
en_set = {u16(t1227[i], 16 + 2 * j) for i in filas_disco for j in range(4)}
print("discos sin set:", sorted(set(ord2row.values()) - en_set))
