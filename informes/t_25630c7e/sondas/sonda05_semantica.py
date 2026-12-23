# -*- coding: utf-8 -*-
"""t_25630c7e sonda05: cierre de semantica de #537, #69 y #1227.

Solo lectura de los dos dumps y del save 3.0.0. Imprime cifras y listas cortas;
ningun texto de juego.
"""
import os
import struct
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)
from comun import g2, g3, rows, u8, u16, u32  # noqa: E402

SAVE3 = ("C:/games/switch2/Recompia-0.25.5/save/account/"
         "020000000000000070636552484e4341")


def campo(row, campo):
    return u16(row, campo)


# ---------------------------------------------------------------- #537 / #23
def sonda_537():
    print("=== #537 (3.0.0, 201 x 24 B) ===")
    r537 = rows(g3(537), 24, 201)
    r23 = rows(g3(23), 12, 1001)
    r1097 = rows(g3(1097), 56, 6000)
    disc3 = {i for i, r in enumerate(r1097) if u32(r, 20) == 48}
    ords_disc = sorted(u8(r1097[i], 39) for i in disc3)
    off = {n: 6 * i for i, n in enumerate("ABC")}
    print("filas no nulas: %d ; lista -> filas:" %
          sum(1 for r in r537 if any(r)))
    for n in "ABC":
        usados = [r for r in r537 if any(u16(r, off[n] + 2 * j) for j in range(3))]
        vals = [u16(r, off[n] + 2 * j) for r in r537 for j in range(3)]
        nz = [v for v in vals if v]
        print("  %s: filas=%d valores=%d rango=%d..%d" %
              (n, len(usados), len(nz), min(nz), max(nz)))
    # referencias a #23 (solo filas de disco: ordinales de #1097)
    refs_disc = []
    por_fila = []
    problemas = []
    no_disc = []
    for i, r in enumerate(r537):
        if not any(r):
            continue
        nvers = []
        for n in "ABC":
            ns = [u16(r, off[n] + 2 * j) for j in range(3)]
            nz = [v for v in ns if v]
            if nz != ns[:len(nz)]:
                problemas.append((i, n, "hueco intermedio", ns))
            nvers.append(len(nz))
            if i in ords_disc:
                refs_disc += nz
        if len(set(nvers)) != 1:
            problemas.append((i, "nvers desiguales", nvers))
        if i in ords_disc:
            por_fila.append((i, nvers[0]))
        else:
            no_disc.append((i, nvers[0], r.hex()))
    print("filas con item: %d (discos=%d ; no discos=%d %s) ; problemas de forma: %d %s" %
          (sum(1 for r in r537 if any(r)), len(por_fila), len(no_disc),
           [x[0] for x in no_disc], len(problemas), problemas[:5]))
    print("nvers por disco: %s ; posiciones (version) de disco: %d" %
          (dict(Counter(n for _, n in por_fila)),
           sum(n for _, n in por_fila)))
    print("refs de discos a #23: %d ; distintas: %d ; en 300..618: %d/%d ; cue_id != 0: %d/%d" %
          (len(refs_disc), len(set(refs_disc)),
           sum(1 for v in refs_disc if 300 <= v <= 618), len(refs_disc),
           sum(1 for v in refs_disc if u32(r23[v], 0) != 0), len(refs_disc)))
    print("cue_id de esas filas distintos: %d ; repetidos: %d ; rango de filas: %d..%d" %
          (len({u32(r23[v], 0) for v in refs_disc}),
           len(refs_disc) - len({u32(r23[v], 0) for v in refs_disc}),
           min(refs_disc), max(refs_disc)))
    refs_fuera = sorted(set(v for r in r537 if any(r)
                            for n in "ABC" for v in
                            [u16(r, off[n] + 2 * j) for j in range(3)]
                            if v and v < 300))
    print("refs de no discos fuera de 300..618: %s" % refs_fuera)

    # las tres listas y las versiones: mismo slot, distinto cue_id, dur/loop
    iguales = Counter()
    posiciones = []
    excepciones = []
    for i, nvers in por_fila:
        r = r537[i]
        for k in range(nvers):
            cues = [u16(r, off[n] + 2 * k) for n in "ABC"]
            vals = [r23[v] for v in cues]
            dur_loop = [(u16(x, 4), u16(x, 6)) for x in vals]
            fl = [u32(x, 8) for x in vals]
            iguales["mismo_dur_loop" if len(set(dur_loop)) == 1 else "distinto"] += 1
            iguales["cue_ids_distintos" if len(set(cues)) == 3 else "repetidos"] += 1
            posiciones.append((i, k, cues, dur_loop, fl))
            if len(set(dur_loop)) != 1:
                excepciones.append((i, k, cues, dur_loop, fl))
    print("posiciones version de disco (fila, slot) con 3 listas: %d ; %s ; 3 cue_id distintos %d/%d" %
          (len(posiciones), dict(iguales),
           sum(1 for p in posiciones if len(set(p[2])) == 3), len(posiciones)))
    print("excepciones dur/loop entre listas: %d %s" % (len(excepciones), excepciones))
    # flags de #23 por lista del disco (sobre las 106 posiciones)
    fpor = {}
    for i, nvers in por_fila:
        r = r537[i]
        for k in range(nvers):
            for n in "ABC":
                v = u16(r, off[n] + 2 * k)
                fpor.setdefault(n, Counter())[u32(r23[v], 8)] += 1
    print("flags de #23 por lista (106 posiciones): %s" %
          {n: {hex(k): v for k, v in c.items()} for n, c in fpor.items()})

    # cola: 6 bytes tras las 3 listas
    colas = Counter()
    anomalas = []
    for i, r in enumerate(r537):
        if not any(r):
            continue
        cola = r[18:]
        nvers = len([u16(r, 2 * j) for j in range(3) if u16(r, 2 * j)])
        nz = [b for b in cola[:nvers]]
        if len(set(nz)) == 1 and all(b == 0 for b in cola[nvers:]):
            colas[(nz[0], nvers)] += 1
        else:
            anomalas.append((i, cola.hex()))
    print("cola 6 B (k, nvers): %s ; anomalas: %d %s" %
          (dict(sorted(colas.items())), len(anomalas), anomalas[:5]))
    print("k rango: %d..%d" % (min(k for k, _ in colas), max(k for k, _ in colas)))

    # 2.0.1a #486: 6 u16 = 3 cues + cola 6 B
    print("--- #486 (2.0.1a, 201 x 12 B) ---")
    r486 = rows(g2(486), 12, 201)
    nz486 = [i for i, r in enumerate(r486) if any(r)]
    print("filas no nulas: %d %s" % (len(nz486), nz486[:8] + ["..."] +
                                     nz486[-8:] if nz486 else []))
    igual_486_B = 0
    igual_486_B_sin_cola = 0
    igual_486_A = 0
    igual_486_C = 0
    for i in range(201):
        b = r537[i][6:12] + r537[i][18:]
        a = r537[i][0:6] + r537[i][18:]
        c = r537[i][12:18] + r537[i][18:]
        igual_486_B += (r486[i] == b)
        igual_486_B_sin_cola += (r486[i][:6] == r537[i][6:12])
        igual_486_A += (r486[i] == a)
        igual_486_C += (r486[i] == c)
    print("486 == lista B+cola: %d/201 ; solo lista B: %d/201 ; == A+cola: %d ; == C+cola: %d" %
          (igual_486_B, igual_486_B_sin_cola, igual_486_A, igual_486_C))
    difs = [(i, r486[i].hex(), r537[i][6:12].hex() + r537[i][18:].hex())
            for i in range(201) if r486[i] != r537[i][6:12] + r537[i][18:]]
    print("difs 486 vs B+cola: %d -> %s" % (len(difs), difs))


# ---------------------------------------------------------------- #69 / #64
def sonda_69():
    print("\n=== #69 (3.0.0, 512 x 12 B) ===")
    r69 = rows(g3(69), 12, 512)
    r1097 = rows(g3(1097), 56, 6000)
    disc3 = {i for i, r in enumerate(r1097) if u32(r, 20) == 48}
    ord3 = {i: u8(r1097[i], 39) for i in disc3}
    print("filas: %d ; con item: %d ; distintas: %d ; item 0: %d" %
          (len(r69), sum(1 for r in r69 if u16(r, 0)),
           len({u16(r, 0) for r in r69 if u16(r, 0)}),
           sum(1 for r in r69 if not u16(r, 0))))
    items69 = {u16(r, 0) for r in r69 if u16(r, 0)}
    print("items en #1097: %d/%d ; con marca disco +20==48: %d/%d ; discos cubiertos: %d/%d" %
          (sum(1 for v in items69 if v < 6000), len(items69),
           len(items69 & disc3), len(items69), len(items69 & disc3), len(disc3)))
    print("huerfanos (no disco): %s ; discos ausentes: %s" %
          (sorted(items69 - disc3), sorted(disc3 - items69)))
    # campos
    for off, nom in ((2, "a"), (4, "b"), (6, "c"), (8, "d"), (9, "e")):
        vals = Counter(u8(r69[i], off) if nom in "de" else u16(r69[i], off)
                       for i in range(512) if u16(r69[i], 0))
        print("%s de celdas con item: %s" % (nom, dict(sorted(vals.items()))))
    vals_vac = Counter(r.hex() for r in r69 if not u16(r, 0))
    print("formas de las %d celdas sin item: %s" %
          (sum(vals_vac.values()), dict(vals_vac)))
    # grupos
    print("grupos por u16@10 (filas, discos, ords):")
    por_g = {}
    for r in r69:
        g = u16(r, 10)
        por_g.setdefault(g, []).append(r)
    for g, rs in sorted(por_g.items()):
        its = [u16(r, 0) for r in rs if u16(r, 0)]
        ords = sorted(ord3[i] for i in its if i in ord3)
        extra = ""
        if g == 0x0009:
            extra = " (bytes +10..11 = %02x %02x)" % (rs[0][10], rs[0][11])
        print("  %#06x: %3d filas, %2d discos, ords %s%s" %
              (g, len(rs), len(set(its)), ords if len(ords) <= 12 else
               ("%d..%d" % (ords[0], ords[-1]) if ords else []), extra))
    # ocurrencias por disco y caso 3764
    occ = Counter(u16(r, 0) for r in r69 if u16(r, 0))
    print("ocurrencias por item en #69: %s" % dict(sorted(Counter(occ.values()).items())))
    caso = [(i, r69[i].hex()) for i in range(512)
            if u16(r69[i], 0) == 3764]
    print("celdas de 3764: %d -> %s" % (len(caso), caso))
    # e y c constantes
    print("e!=0: %d ; c!=0xFFFF: %d ; d!=10 y con item: %d" %
          (sum(1 for r in r69 if u8(r, 9) != 0),
           sum(1 for r in r69 if u16(r, 6) != 0xFFFF),
           sum(1 for r in r69 if u16(r, 0) and u8(r, 8) != 10)))

    print("--- #64 (2.0.1a, 512 x 12 B) ---")
    r64 = rows(g2(64), 12, 512)
    r983 = rows(g2(983), 68, 4600)
    disc2 = {i for i, r in enumerate(r983) if u32(r, 20) == 48}
    ord2 = {i: u8(r983[i], 39) for i in disc2}
    items64 = {u16(r, 0) for r in r64 if u16(r, 0)}
    print("con item: %d ; distintos: %d ; en #983: %d ; discos cubiertos: %d/%d ; huerfanos: %s" %
          (sum(1 for r in r64 if u16(r, 0)), len(items64),
           len(items64 & disc2), len(items64 & disc2), len(disc2),
           sorted(items64 - disc2)))
    print("grupos por u16@10:")
    por_g2 = {}
    for r in r64:
        g = u16(r, 10)
        por_g2.setdefault(g, []).append(r)
    for g, rs in sorted(por_g2.items()):
        its = [u16(r, 0) for r in rs if u16(r, 0)]
        ords = sorted(ord2[i] for i in its if i in ord2)
        print("  %#06x: %3d filas, %2d discos, ords %s" %
              (g, len(rs), len(set(its)),
               ords if len(ords) <= 12 else "%d..%d" % (ords[0], ords[-1]) if ords else []))
    print("formas de celdas sin item: %s" %
          dict(Counter(r.hex() for r in r64 if not u16(r, 0))))
    print("a/b/c/d/e con item: a=%s b=%s c=%s d=%s e=%s" % (
        dict(Counter(u16(r, 2) for r in r64 if u16(r, 0))),
        dict(Counter(u16(r, 4) for r in r64 if u16(r, 0))),
        dict(Counter(u16(r, 6) for r in r64 if u16(r, 0))),
        dict(Counter(u8(r, 8) for r in r64 if u16(r, 0))),
        dict(Counter(u8(r, 9) for r in r64 if u16(r, 0)))))
    print("celdas de 3764 en #64: %s" %
          [(i, r64[i].hex()) for i in range(512) if u16(r64[i], 0) == 3764])


# ---------------------------------------------------------------- #1227 / #1107
def parse_set(r):
    return {
        "counts": [u16(r, 2 * j) for j in range(4)],
        "weights": [u16(r, 8 + 2 * j) for j in range(4)],
        "items": [u16(r, 16 + 2 * j) for j in range(4)],
        "flags": u8(r, 24),
        "b25": u8(r, 25), "b26": u8(r, 26), "b27": u8(r, 27),
    }


def sonda_1227():
    print("\n=== #1227 (3.0.0, 5500 x 28 B) ===")
    r1227 = rows(g3(1227), 28, 5500)
    sets = [parse_set(r) for r in r1227]
    r1097 = rows(g3(1097), 56, 6000)
    disc3 = {i for i, r in enumerate(r1097) if u32(r, 20) == 48}
    nz = [i for i, s in enumerate(sets)
          if any(s["counts"]) or any(s["weights"]) or any(s["items"]) or
          s["flags"] or s["b25"] or s["b26"] or s["b27"]]
    con_item = [i for i in nz if any(sets[i]["items"])]
    sin_item = [i for i in nz if not any(sets[i]["items"])]
    print("filas con algun byte: %d ; con item: %d ; sin item pero con otros: %d" %
          (len(nz), len(con_item), len(sin_item)))
    print("filas 0 y 5499: %s %s" %
          (r1227[0].hex(), r1227[5499].hex()))
    print("flags: %s ; bytes +25..27 distintos de 0: %d" %
          (dict(Counter(s["flags"] for s in sets)),
           sum(1 for s in sets if s["b25"] or s["b26"] or s["b27"])))
    print("suma de weights por fila: %s" %
          dict(sorted(Counter(sum(s["weights"]) for s in sets if any(s["weights"])).items())))
    print("counts usados: max=%d ; weights usados: max=%d ; items usados: max=%d distintos=%d" %
          (max(max(s["counts"]) for s in sets),
           max(max(s["weights"]) for s in sets),
           max(max(s["items"]) for s in sets),
           len({v for s in sets for v in s["items"] if v})))
    print("count=0 con item>0: %d ; count>0 con item=0: %d" %
          (sum(1 for s in sets for c, it in zip(s["counts"], s["items"]) if it and not c),
           sum(1 for s in sets for c, it in zip(s["counts"], s["items"]) if c and not it)))
    print("weight=0 con item>0: %d ; weight>0 con item=0: %d" %
          (sum(1 for s in sets for w, it in zip(s["weights"], s["items"]) if it and not w),
           sum(1 for s in sets for w, it in zip(s["weights"], s["items"]) if w and not it)))
    print("slot con item pero count=0: filas %s" %
          [i for i, s in enumerate(sets)
           if any(it and not c for c, it in zip(s["counts"], s["items"]))])
    print("slot con count pero item=0: filas %s" %
          [i for i, s in enumerate(sets)
           if any(c and not it for c, it in zip(s["counts"], s["items"]))])
    print("slot con item pero weight=0: filas %s" %
          [i for i, s in enumerate(sets)
           if any(it and not w for w, it in zip(s["weights"], s["items"]))])
    print("slot con weight pero item=0: filas %s" %
          [i for i, s in enumerate(sets)
           if any(w and not it for w, it in zip(s["weights"], s["items"]))])
    # regla de tirada
    f0 = [s for s in sets if s["flags"] == 0]
    f1 = [s for s in sets if s["flags"] == 1]
    print("flags=0: %d filas, suma weights <=10000: %d ; max suma=%d" %
          (len(f0), sum(1 for s in f0 if sum(s["weights"]) <= 10000),
           max(sum(s["weights"]) for s in f0)))
    print("flags=1: %d filas, cada weight <=10000: %d ; max weight=%d" %
          (len(f1), sum(1 for s in f1 if all(w <= 10000 for w in s["weights"])),
           max(max(s["weights"]) for s in f1)))
    slots = Counter(sum(1 for it in s["items"] if it) for s in sets if any(s["items"]))
    print("slots activos por fila con item: %s" % dict(sorted(slots.items())))
    # sets de disco
    con_disco = [(i, s) for i, s in enumerate(sets) if set(s["items"]) & disc3]
    discs_vistos = {v for _, s in con_disco for v in s["items"] if v in disc3}
    def _forma(s):
        return (tuple(s["counts"]), tuple(s["weights"]),
                sum(1 for v in s["items"] if v), s["flags"])
    forma = Counter(_forma(s) for _, s in con_disco)
    print("sets con disco: %d ; discos distintos: %d/%d ; ausentes: %s" %
          (len(con_disco), len(discs_vistos), len(disc3),
           sorted(disc3 - discs_vistos)))
    print("forma de los sets de disco (counts, weights, n_items, flags): %s" %
          dict(forma))
    print("ids de sets de disco (primeros/ultimos 10): %s ... %s" %
          ([i for i, _ in con_disco[:10]], [i for i, _ in con_disco[-10:]]))
    # items 54 y no discos en #69
    item54 = [(i, s) for i, s in enumerate(sets) if 54 in s["items"]]
    print("sets con item 54: %d" % len(item54))
    item_huerf = sorted({v for s in sets for v in s["items"] if v and v not in disc3 and v >= 6000})
    print("items fuera de #1097 (>=6000): %d" % len(item_huerf))
    # 2.0.1a #1107
    print("--- #1107 (2.0.1a, 5500 x 28 B) ---")
    r1107 = rows(g2(1107), 28, 5500)
    iguales = sum(1 for a, b in zip(r1227, r1107) if a == b)
    difs = [i for i in range(5500) if r1227[i] != r1107[i]]
    print("filas identicas: %d/5500 ; distintas: %d ; rango difs: %d..%d" %
          (iguales, len(difs), difs[0], difs[-1]))
    sets2 = [parse_set(r) for r in r1107]
    r983 = rows(g2(983), 68, 4600)
    disc2 = {i for i, r in enumerate(r983) if u32(r, 20) == 48}
    con_d2 = [(i, s) for i, s in enumerate(sets2) if set(s["items"]) & disc2]
    print("2.0.1a: con item: %d ; sets con disco: %d ; discos distintos: %d/%d ; ausentes: %s" %
          (sum(1 for s in sets2 if any(s["items"])), len(con_d2),
           len({v for _, s in con_d2 for v in s["items"] if v in disc2}),
           len(disc2), sorted(disc2 - {v for _, s in con_d2 for v in s["items"]})))
    print("2.0.1a forma sets disco: %s" %
          dict(Counter(_forma(s) for _, s in con_d2)))
    print("2.0.1a flags: %s ; suma weights: %s" %
          (dict(Counter(s["flags"] for s in sets2)),
           dict(sorted(Counter(sum(s["weights"]) for s in sets2 if any(s["weights"])).items()))))
    # difs: que filas tienen contenido en uno y no en otro
    solo3 = [i for i in difs if any(r1227[i]) and not any(r1107[i])]
    solo2 = [i for i in difs if any(r1107[i]) and not any(r1227[i])]
    ambos = [i for i in difs if any(r1227[i]) and any(r1107[i])]
    print("difs: solo 3.0.0 con contenido %d ; solo 2.0.1a %d ; ambas con contenido %d" %
          (len(solo3), len(solo2), len(ambos)))
    if ambos:
        print("  primeras ambas: %s" % [(i, r1227[i].hex(), r1107[i].hex())
                                        for i in ambos[:3]])


# ---------------------------------------------------------------- save
def sonda_save():
    print("\n=== cruce con save 3.0.0 (solo lectura) ===")
    try:
        from pokopia.save import open_page, read_items
    except Exception as exc:  # pragma: no cover
        print("no se pudo importar pokopia.save: %r" % (exc,))
        return
    if not os.path.isdir(SAVE3):
        print("save ausente: %s" % SAVE3)
        return
    page = open_page(SAVE3, "G00")
    regs = [r for r in read_items(page) if r.occupied]
    ids = {r.item_id for r in regs}
    r1097 = rows(g3(1097), 56, 6000)
    disc3 = {i for i, r in enumerate(r1097) if u32(r, 20) == 48}
    r69 = rows(g3(69), 12, 512)
    items69 = {u16(r, 0) for r in r69 if u16(r, 0)}
    r1227 = rows(g3(1227), 28, 5500)
    sets = [parse_set(r) for r in r1227]
    items1227 = {v for s in sets for v in s["items"] if v}
    print("save: %s pagina G00 ; huecos ocupados: %d ; ids distintos: %d" %
          (page.path, len(regs), len(ids)))
    print("ids de save: rango %d..%d" % (min(ids), max(ids)))
    discos_en_save = sorted(ids & disc3)
    print("ids de disco en inventario: %s" %
          [(r.item_id, r.count) for r in regs if r.item_id in disc3])
    print("de esos: en #69 %s ; en #1227 %s ; discos 3.0.0 totales %d" %
          ([v for v in discos_en_save if v in items69],
           [v for v in discos_en_save if v in items1227], len(disc3)))
    print("ids de save fuera de #1097 (<6000): %s" %
          sorted(v for v in ids if v >= 6000)[:20])
    print("ids de save que son disco pero no en #69: %s" %
          sorted((ids & disc3) - items69))
    cat = page.raw if False else None  # noqa: F841
    print("regiones: %s" % ", ".join(
        "%s@0x%X x%d(%dB,%s)" % (x.name, x.offset, x.count, x.stride, x.confidence)
        for x in page.layout.regions))


if __name__ == "__main__":
    sonda_537()
    sonda_69()
    sonda_1227()
    sonda_save()
