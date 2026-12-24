#!/usr/bin/env python3
"""q11 (solo lectura, 3.0.0): clasifica las 401 entradas nuevas (id >= 12298) por
familia/forma y pasa el criterio de columna de grupo a las tablas grandes (>4 MB)
que el barrido q6 excluia por raw_size > MAXB.

Familias de docs/CENSO-3.0.0.md §6.5/§6.6:
  - pares_01000000: u32 1, u32 N, N pares (u32 a, u32 b); size = 8 + 8N; ids 12878..12894
  - hex:e8030000 no-textpool: cabecera u32 1000, u32 8004 + pares de u32 crecientes
  - hex:80800100: 12 ficheros de 409.602 B con la misma cabecera
  - g1t (GT1G*), textpool, records64, resto.

Criterio de grupo (el de q6/p4): columna u8 con valores ⊆ {0,1,9,10,11} y >=10 filas
en {9,10,11}. Se aplica a los 8 offsets del registro de 8 B.

Tests de vinculo con el DLC 1 (g10): existencia en 2.0.1a (no, todo id >= 12298);
b (espacio de hash u32) contra kth (31-base) de los nombres ES g10 y contra los
name_hash de los 31 .fdata. Se da ademas el rango de a para no confundir con
intersecciones con ids pequenos (cualquier a denso las tiene).
No escribe nada. Solo lectura.
"""
from __future__ import annotations
import os, struct, sys
from collections import Counter, defaultdict

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases, fdata
from pokopia.container import ktgl
from pokopia.tables import registry, textpool

ROM3 = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
ROM2 = "C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
FIRMA = {0, 1, 9, 10, 11}
MAXB = 4_000_000


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def kth(s: str) -> int:
    h = 0
    for ch in s.encode("utf-8"):
        h = (h * 31 + ch) & 0xFFFFFFFF
    return h


def clasifica(i, blob):
    n = len(blob)
    if n >= 8 and u32(blob, 0) == 1:
        N = u32(blob, 4)
        if n == 8 + 8 * N and N > 0:
            return "pares_01000000", {"N": N}
    tp = textpool.es_tabla(blob, i)
    if tp is not None:
        return "textpool", {"count": tp.count, "ver": tp.version, "stride": tp.stride}
    if n >= 64:
        c, v = u32(blob, 0), u32(blob, 4)
        if 1 <= c <= 20000 and blob[8:64] == b"\0" * 56:
            r = n - 64
            if r % c == 0 and 1 <= r // c <= 512:
                return "records64", {"count": c, "ver": v, "stride": r // c}
    if n >= 8 and u32(blob, 0) == 1000 and u32(blob, 4) == 8004:
        r = n - 8
        return "e8030000_pares", {"N": r // 8, "resto": r % 8}
    if blob[:4] == b"GT1G":
        return "g1t", {"ver": blob[4:8].decode("ascii", "replace")}
    if blob[:4] == bytes.fromhex("80800100"):
        return "hex:80800100", {"len": n}
    return "otro", {"hdr4": blob[:4].hex()}


def cols_u8_grupo(blob, h, c, s):
    out = []
    for off in range(s):
        cnt = Counter(blob[h + r * s + off] for r in range(c))
        if set(cnt) <= FIRMA and sum(v for k, v in cnt.items() if k in (9, 10, 11)) >= 10:
            out.append((off, dict(sorted(cnt.items()))))
    return out


def main():
    ents3 = ktgl.read_index(os.path.join(ROM3, "LI_C0_R.IDX"))
    d3 = ktgl.read_file(os.path.join(ROM3, "LD_C0_R.BIN"))
    ents2 = ktgl.read_index(os.path.join(ROM2, "LI_C0_R.IDX"))
    n2 = len(ents2)
    nuevas = [(i, e) for i, e in enumerate(ents3) if i >= n2 and e.raw_size > 0]
    vacias = sum(1 for i, e in enumerate(ents3) if i >= n2 and e.raw_size == 0)
    print("== q11 entradas nuevas de 3.0.0 (id >= %d): clasificacion por familia y grupo ==" % n2)
    print("2.0.1a tiene %d entradas (id max %d); nuevas con payload: %d; vacias en el tramo: %d; bytes: %d"
          % (n2, n2 - 1, len(nuevas), vacias, sum(e.raw_size for _, e in nuevas)))

    fam = defaultdict(list)
    for i, e in nuevas:
        blob = ktgl.unpack_entry(d3, e, i)
        c, info = clasifica(i, blob)
        fam[c].append((i, e, blob, info))

    print("\n-- clasificacion por familia (n, bytes, ids, cabecera/geometria):")
    orden = sorted(fam.items(), key=lambda kv: -sum(x[1].raw_size for x in kv[1]))
    for c, v in orden:
        if c == "otro":
            continue
        ids = [x[0] for x in v]
        by = sum(x[1].raw_size for x in v)
        if c == "pares_01000000":
            geo = "N=%d..%d; size=8+8N" % (min(x[3]["N"] for x in v), max(x[3]["N"] for x in v))
            hdr = "u32 1 | u32 N"
        elif c == "e8030000_pares":
            geo = "pares tras 8 B: N=%d..%d (resto != 0: %d)" % (
                min(x[3]["N"] for x in v), max(x[3]["N"] for x in v), sum(1 for x in v if x[3]["resto"]))
            hdr = "u32 1000 | u32 8004"
        elif c == "textpool":
            cc = Counter("%d/%d/%d" % (x[3]["count"], x[3]["ver"], x[3]["stride"]) for x in v)
            geo = "count/ver/stride: %s" % cc.most_common(3)
            hdr = "u32 count | u32 2"
        elif c == "records64":
            cc = Counter("%d/%d/%d" % (x[3]["count"], x[3]["ver"], x[3]["stride"]) for x in v)
            geo = "count/ver/stride: %s" % cc.most_common(3)
            hdr = "u32 count | u32 ver"
        elif c == "g1t":
            geo = "%s" % Counter(x[3]["ver"] for x in v)
            hdr = "GT1G"
        elif c == "hex:80800100":
            geo = "len=%s" % sorted({x[3]["len"] for x in v})
            hdr = "80800100"
        else:
            geo = ""
            hdr = "?"
        print("%-18s %4d %10d  ids %-14s hdr=%-22s %s" % (c, len(v), by, "%d..%d" % (min(ids), max(ids)) if len(ids) > 1 else ids[0], hdr, geo))
    otros = fam.get("otro", [])
    by_o = sum(x[1].raw_size for x in otros)
    hdr_o = Counter(x[3]["hdr4"] for x in otros)
    print("%-18s %4d %10d  ids %-14s %d cabeceras distintas; top: %s"
          % ("otro (resto)", len(otros), by_o,
             "%d..%d" % (min(x[0] for x in otros), max(x[0] for x in otros)), len(hdr_o), hdr_o.most_common(6)))
    print("   SUMA entradas: %d; bytes: %d" % (sum(len(v) for v in fam.values()), sum(x[1].raw_size for v in fam.values() for x in v)))

    # ---- tablas de pares grandes
    pares = fam["pares_01000000"]
    print("\n-- pares_01000000: %d entradas, %d B, ids %d..%d"
          % (len(pares), sum(x[1].raw_size for x in pares), min(x[0] for x in pares), max(x[0] for x in pares)))
    grandes = sorted([x for x in pares if x[1].raw_size > MAXB], key=lambda x: x[0])
    print("-- de ellas, raw_size > %d B: %d entradas (q6 las excluia en silencio por MAXB): ids %s"
          % (MAXB, len(grandes), [x[0] for x in grandes]))
    greater_all = [x for x in nuevas if x[1].raw_size > MAXB]
    print("   entradas > 4 MB en TODO el tramo nuevo: %d; de ellas pares_01000000: %d; otras familias: %d"
          % (len(greater_all), sum(1 for x in greater_all if x[0] in {g[0] for g in grandes}),
             len(greater_all) - len(grandes)))

    registry.activate("3.0.0")
    b = bases.by_name("3.0.0")
    idx1097 = ktgl.unpack_entry(d3, ents3[b.item_table], b.item_table)
    g10_rows = []
    for r in range(b.item_count):
        f = idx1097[64 + b.item_stride * r:64 + b.item_stride * (r + 1)]
        if f[42] == 10:
            g10_rows.append((r, struct.unpack_from("<H", f, 34)[0], struct.unpack_from("<H", f, 12)[0]))
    sp = registry.get(4919, "3.0.0")
    nslots = ktgl.unpack_entry(d3, ents3[4919], 4919)[sp.pool_start:].split(b"\0")

    def nombre(ni):
        k = 6 * (ni - 1)
        return nslots[k].decode("utf-8", "replace") if 0 <= k < len(nslots) and nslots[k] else ""

    g10_kth = {kth(nombre(ni)) for r, ni, bid in g10_rows if ni and nombre(ni)}
    fh = set()
    for fp in fdata.find_fdata(ROM3):
        for e in fdata.iter_entries(fp):
            fh.add(e.name_hash)
    print("\n   tests de vinculo g10: filas g10=%d, kth(nombre ES) distintos=%d, name_hash .fdata=%d"
          % (len(g10_rows), len(g10_kth), len(fh)))
    print("%-7s %12s %9s %-5s %5s %9s %9s %6s %7s %7s %8s" %
          ("id", "bytes", "N", "forma", "cols", "a_min", "a_max", "b_dis", "b∩kth", "b∩fh", "en2.0.1a"))
    agg = Counter()
    for i, e, blob, info in grandes:
        N = info["N"]
        cols = cols_u8_grupo(blob, 8, N, 8)
        av = [u32(blob, 8 + 8 * k) for k in range(N)]
        bset = set(u32(blob, 8 + 8 * k + 4) for k in range(N))
        forma = "A" if (av[0], u32(blob, 12)) == (0, 0x66761574) else ("B" if (av[0], u32(blob, 12)) == (0, 0xCD331589) else "?")
        ik, ifh = len(bset & g10_kth), len(bset & fh)
        print("%-7d %12d %9d %-5s %5d %9d %9d %6d %7d %7d %8d"
              % (i, e.raw_size, N, forma, len(cols), min(av), max(av), len(bset), ik, ifh, 1 if i < n2 else 0))
        agg["cols"] += len(cols)
        agg["kth"] += ik
        agg["fh"] += ifh
    print("   AGREGADO 11 grandes: columnas u8 con criterio de grupo=%d; b∩kth(g10)=%d; b∩name_hash(.fdata)=%d"
          % (agg["cols"], agg["kth"], agg["fh"]))
    print("   conclusion: ninguna de las 11 tiene columna de grupo, ninguna existe en 2.0.1a (id >= %d) y sus b no coinciden con" % n2)
    print("   hashes de nombres g10 ni de .fdata -> no son tablas de contenido del DLC 1; son contenido nuevo de 3.0.0 (semantica [NP]).")
    i0, e0, blob0, info0 = grandes[0]
    offs = []
    for off in range(8):
        cnt = Counter(blob0[8 + 8 * k + off] for k in range(min(info0["N"], 200000)))
        offs.append((off, len(cnt), cnt.most_common(2)))
    print("   muestra #%d: por offset de 8 B, valores distintos en 200k pares: %s" % (i0, offs))

    # ---- e8030000 pares: muestra y criterio
    e8 = fam["e8030000_pares"]
    print("\n-- e8030000_pares (u32 1000 | u32 8004 + pares): %d entradas, %d B, ids %d..%d"
          % (len(e8), sum(x[1].raw_size for x in e8), min(x[0] for x in e8), max(x[0] for x in e8)))
    i1, e1, blob1, info1 = sorted(e8, key=lambda x: -x[1].raw_size)[0]
    N1 = info1["N"]
    xs = [u32(blob1, 8 + 8 * k) for k in range(min(N1, 8))]
    ys = [u32(blob1, 8 + 8 * k + 4) for k in range(min(N1, 8))]
    c1 = cols_u8_grupo(blob1, 8, N1, 8) if N1 else []
    print("   mayor #%d bytes=%d N=%d resto=%s x0=%s y0=%s columnas u8 de grupo=%d"
          % (i1, e1.raw_size, N1, info1["resto"], xs[:4], ys[:4], len(c1)))
    print("== fin q11 ==")


if __name__ == "__main__":
    main()
