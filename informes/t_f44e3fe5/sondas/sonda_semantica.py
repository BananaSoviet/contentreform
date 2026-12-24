#!/usr/bin/env python3
"""Sonda de semántica de campos de disco (3.0.0) para t_f44e3fe5. Solo lectura.

Mide, sobre el dump:
  * +16 y +32: unicidad, rango, huecos libres, relación con fila/ordinal y qué
    filas los usan (efecto de la colisión que tenía el H0 anterior);
  * cola de #537: distribución de k por nº de versiones y por grupo;
  * grupo (+42/+45/+48) frente a flags de las listas A/B/C de #23;
  * ordinales [50, 51] de #537 sin fila de disco: contenido, filas de #23 y si
    sus cue_id viven en el srst 0x272c6efb o en otra tabla.
"""
import os
import struct
import sys
from collections import Counter, defaultdict

KIT = "C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases, srst  # noqa: E402
from pokopia.container import read_container, unpack_entry  # noqa: E402

ROMFS = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def main():
    bases.set_active("3.0.0")
    e, d = read_container(os.path.join(ROMFS, "LI_C0_R.IDX"),
                          os.path.join(ROMFS, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)  # noqa: E731
    items, ords, cues = g(1097), g(537), g(23)
    irow = lambda r: items[64 + 56 * r:64 + 56 * (r + 1)]  # noqa: E731
    orow = lambda o: ords[64 + 24 * o:64 + 24 * (o + 1)]  # noqa: E731
    crow = lambda c: cues[64 + 12 * c:64 + 12 * (c + 1)]  # noqa: E731

    discos = []
    for r in range(6000):
        f = irow(r)
        if u32(f, 20) == 48:
            discos.append({
                "row": r, "ord": f[39], "mas16": u16(f, 16), "mas32": u16(f, 32),
                "mas26": u16(f, 26), "ni": u16(f, 34), "u38": u16(f, 38),
                "grupo": (f[42], f[45], f[48])})
    print("== discos (fila #1097 con +20==48): %d ==" % len(discos))
    a16 = [x["mas16"] for x in discos]
    a32 = [x["mas32"] for x in discos]
    print("+16: %d valores, únicos=%d, rango %d..%d"
          % (len(a16), len(set(a16)), min(a16), max(a16)))
    print("+32: %d valores, únicos=%d, rango %d..%d"
          % (len(a32), len(set(a32)), min(a32), max(a32)))

    us16 = defaultdict(list)
    us32 = defaultdict(list)
    for r in range(6000):
        f = irow(r)
        us16[u16(f, 16)].append(r)
        us32[u16(f, 32)].append(r)
    for nombre, usado, desde in (("+16", us16, 2600), ("+32", us32, 7705)):
        libres = [v for v in range(desde, 9999) if v not in usado]
        choca = sorted(v for v in usado if len(usado[v]) > 1)
        print("  %s: valores duplicados en la tabla=%d %s; primer hueco >=%d: %s"
              % (nombre, len(choca), choca[:5], desde, libres[:5]))

    print("\n== relación de +16 y +32 con la fila/ordinal (por grupo) ==")
    por_g = defaultdict(list)
    for x in discos:
        por_g[x["grupo"]].append(x)
    for gk in sorted(por_g):
        xs = sorted(por_g[gk], key=lambda z: z["ord"])
        d16 = sorted({x["mas16"] - x["row"] for x in xs})
        d16o = sorted({x["mas16"] - x["ord"] for x in xs})
        oks = [(x["mas32"] - min(a32)) for x in xs]
        mono = all(oks[i] < oks[i + 1] for i in range(len(oks) - 1))
        print("  grupo %-10s n=%2d filas %d..%d ord %d..%d | +16-fila %s +16-ord %s | "
              "+32 monotono en ordinal: %s (%d..%d)"
              % (gk, len(xs), min(x["row"] for x in xs), max(x["row"] for x in xs),
                 min(x["ord"] for x in xs), max(x["ord"] for x in xs), d16, d16o,
                 mono, min(oks), max(oks)))

    print("\n== efecto de la colisión del H0 anterior: +16==2284 y +32==7694 ==")
    for nombre, usado, v in (("+16", us16, 2284), ("+32", us32, 7694)):
        print("  %s==%d usado por filas %s" % (nombre, v, usado[v]))
    for r in (2283, 2284, 2285):
        f = irow(r)
        print("  fila %d: +16=%d +32=%d +39=%d (plantilla=%s)"
              % (r, u16(f, 16), u16(f, 32), f[39], f == bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)))

    print("\n== cola de #537: k por nº de versiones y por grupo ==")
    k_nver = Counter()
    k_grupo = defaultdict(Counter)
    por_ord = {x["ord"]: x for x in discos}
    for o in range(201):
        f = orow(o)
        if f == bytes(24):
            continue
        A = [u16(f, 2 * i) for i in range(3)]
        B = [u16(f, 6 + 2 * i) for i in range(3)]
        C = [u16(f, 12 + 2 * i) for i in range(3)]
        cola = tuple(f[18:24])
        nz = sum(1 for x in (A, B, C) if any(x))
        nver = max(sum(1 for v in x if v) for x in (A, B, C))
        ks = tuple(x for x in cola if x)
        forma = "OK" if (ks == (cola[0],) * nver and nver == sum(1 for x in cola if x)) else "?"
        k_nver[(nver, ks)] += 1
        if o in por_ord:
            k_grupo[por_ord[o]["grupo"]][ks] += 1
        if forma != "OK":
            print("  forma rara ord %d: nver=%d cola=%s" % (o, nver, cola))
    for (nver, ks), n in sorted(k_nver.items()):
        print("  nver=%d k=%s: %d filas #537" % (nver, ks, n))
    for gk in sorted(k_grupo):
        print("  grupo %-10s k=%s" % (gk, dict(k_grupo[gk])))

    print("\n== grupo (+42/+45/+48) frente a flags de #23 por lista ==")
    fl = {"A": Counter(), "B": Counter(), "C": Counter()}
    fl_g = {"A": defaultdict(Counter), "B": defaultdict(Counter), "C": defaultdict(Counter)}
    for o in range(201):
        f = orow(o)
        if f == bytes(24):
            continue
        gk = por_ord[o]["grupo"] if o in por_ord else ("SIN-DISCO",)
        for li, base in (("A", 0), ("B", 6), ("C", 12)):
            for i in range(3):
                r = u16(f, base + 2 * i)
                if r:
                    fl[li][u32(crow(r), 8)] += 1
                    fl_g[li][gk][u32(crow(r), 8)] += 1
    for li in ("A", "B", "C"):
        print("  lista %s: flags %s" % (li, {("0x%03X" % k): v for k, v in fl[li].items()}))
        for gk in sorted(fl_g[li], key=str):
            if gk != ("SIN-DISCO",):
                print("    grupo %-10s -> %s" % (gk, {("0x%03X" % k): v for k, v in fl_g[li][gk].items()}))
            else:
                print("    SIN-DISCO (ord 50,51) -> %s"
                      % {("0x%03X" % k): v for k, v in fl_g[li][gk].items()})

    print("\n== ordinales [50, 51] de #537 (sin fila de disco en #1097) ==")
    for o in (50, 51):
        f = orow(o)
        A = [u16(f, 2 * i) for i in range(3)]
        B = [u16(f, 6 + 2 * i) for i in range(3)]
        C = [u16(f, 12 + 2 * i) for i in range(3)]
        print("  ord %d: fila %s A=%s B=%s C=%s cola=%s"
              % (o, f.hex(), A, B, C, tuple(f[18:24])))
        for li, rows in (("A", A), ("B", B), ("C", C)):
            for r in rows:
                if r:
                    c = crow(r)
                    print("    %s fila #23 %d: cue_id=0x%08X dur_s=%d loop_s=%d flags=0x%03X"
                          % (li, r, u32(c, 0), u16(c, 4), u16(c, 6), u32(c, 8)))
        cids = {u32(crow(r), 0) for r in A + B + C if r}
        # ¿alguna fila de #1097 los referencia por +39 ordinal o +38?
        refs = [r for r in range(6000) if irow(r)[39] in (o,) or u16(irow(r), 38) == 256 * o + 6]
        print("    #1097 filas con +39==%d o +38==256*%d+6: %s" % (o, o, refs))
        # ¿esos cue_id aparecen en otra fila de #23?
        otros = [r for r in range(1001) if r not in A + B + C and u32(crow(r), 0) in cids]
        print("    cue_ids%s en otras filas de #23: %s" % (sorted(hex(c) for c in cids), otros))
        # ¿en el srst 0x272c6efb?
        s0, _ = srst.read(os.path.join(
            ROMFS, "motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x272c6efb.file"))
        ids = {t.sound_id for t in s0.tracks}
        print("    en srst 0x272c6efb: %s (de %d pistas)"
              % ({hex(c): (c in ids) for c in cids}, len(ids)))

    print("\n== resumen ==")
    print("  [P] 58 discos, +16 y +32 únicos; huecos >=2600 y >=7705 listados arriba.")
    print("  [P] grupo <-> flags B 1:1; A y C siempre 0xB00.")
    print("  [I] +32 es correlativo del catálogo (orden por ordinal, 7647..7704).")
    print("  [NP] semántica de +16, +32, k, grupo y de los ordinales 50/51: no hay")
    print("       prueba en juego; se eligen valores libres/forma de vanilla.")


if __name__ == "__main__":
    main()
