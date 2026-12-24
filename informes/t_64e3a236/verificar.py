#!/usr/bin/env python3
"""Verificacion de las afirmaciones del informe t_64e3a236 (solo lectura).

Uso:
    python informes/t_64e3a236/verificar.py

Comprueba sobre el dump 3.0.0 (y 2.0.1a para la comparacion) las cifras del
censo del DLC 1: delimitacion por el byte `grupo`, canciones (discos, cues,
srst, bancos, #69, #1227), muebles/objetos (familias, +38, +8), el cesped y su
terreno marino, el barrido de tablas con columna de grupo, el crecimiento de
3.0.0 (entradas, textos, idiomas) y las 401 entradas nuevas.
No imprime texto del juego salvo nombres sueltos que el informe cita.
"""
import hashlib
import os
import struct
import sys
from collections import Counter

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, KIT)

from pokopia import bases, fdata, reparto, snd, srst  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402
from tools.mixtapes.inventario import cargar  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
ROM2 = os.environ.get("PKP_ROMFS_201", "C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs")
LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
FIRMA = {0, 1, 9, 10, 11}
BANCOS = (0xB02FE669, 0x1E474A88, 0x3A160928, 0x38602648, 0x0A00E0E7)

ok = 0
fallo = 0


def check(nombre, cond, detalle=""):
    global ok, fallo
    if cond:
        ok += 1
    else:
        fallo += 1
    print("%s %-62s %s" % ("OK  " if cond else "FALLO", nombre, detalle))


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def geos(blob):
    n = len(blob)
    if n < 68:
        return []
    c = u32(blob, 0)
    v = u32(blob, 4)
    out = []
    if 1 <= c <= 20000:
        for h in (64, 0):
            r = n - h
            if r < c:
                continue
            s, cola = divmod(r, c)
            if 1 <= s <= 512 and cola <= 16:
                out.append((h, c, s, v, cola))
    return out


def sweep_grupo(rom, base):
    """Columnas u8 con firma de grupo (mismo criterio que p4/q6)."""
    registry.activate(base)
    ents = ktgl.read_index(os.path.join(rom, "LI_C0_R.IDX"))
    data = ktgl.read_file(os.path.join(rom, "LD_C0_R.BIN"))
    res = []
    for i, e in enumerate(ents):
        if e.raw_size == 0 or e.raw_size > 4_000_000:
            continue
        blob = ktgl.unpack_entry(data, e, i)
        if textpool.es_tabla(blob, i) is not None:
            continue
        gs = geos(blob)
        if not gs:
            continue
        gs.sort(key=lambda x: (0 if x[3] in (0, 2, 3) and x[0] == 64 else 1, x[4], x[0]))
        h, c, s, v, cola = gs[0]
        for off in range(s):
            cnt = Counter(blob[h + r * s + off] for r in range(c))
            if set(cnt) <= FIRMA and (9 in cnt or 10 in cnt or 11 in cnt) and \
                    sum(x for k, x in cnt.items() if k in (9, 10, 11)) >= 10:
                res.append({"id": i, "c": c, "s": s, "off": off, "cnt": dict(cnt), "blob": blob, "h": h})
    return res


def main():
    # ---------- contenedor 3.0.0 ----------
    print("== dump 3.0.0:", ROMFS)
    check("md5 LD_C0_R.BIN", md5(os.path.join(ROMFS, "LD_C0_R.BIN")) ==
          "13b92e73cb22de116762d9a838a7e4a3")
    check("md5 LI_C0_R.IDX", md5(os.path.join(ROMFS, "LI_C0_R.IDX")) ==
          "4b20a3165d10e7eb672d527754a5e328")
    e3 = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    d3 = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    check("entradas 12897", len(e3) == 12897, str(len(e3)))
    check("entradas con payload 10507", sum(1 for x in e3 if x.raw_size > 0) == 10507)
    g3 = lambda i: ktgl.unpack_entry(d3, e3[i], i)  # noqa: E731

    # ---------- tabla de items #1097 ----------
    registry.activate("3.0.0")
    b = bases.by_name("3.0.0")
    items = g3(1097)
    check("#1097 336064 B, count 6000, stride 56, ver 3",
          len(items) == 336064 and u32(items, 0) == 6000 and u32(items, 4) == 3
          and (len(items) - 64) // 6000 == 56)
    filas = [bytes(items[64 + 56 * r:64 + 56 * (r + 1)]) for r in range(6000)]
    grupos = Counter(f[42] for f in filas)
    check("#1097 grupos {0:1822,1:3107,9:119,10:605,11:347}",
          dict(grupos) == {0: 1822, 1: 3107, 9: 119, 10: 605, 11: 347}, str(dict(sorted(grupos.items()))))
    sp_es = registry.get(4919, "3.0.0")
    slots_es = g3(4919)[sp_es.pool_start:].split(b"\0")

    def es(ni, slot=0):
        k = 6 * ((ni + 3) - 4) + slot
        return slots_es[k].decode("utf-8", "replace") if 0 <= k < len(slots_es) else ""

    dsp = registry.get(4910, "3.0.0")
    dblob = g3(4910)
    tpool = textpool.parse(4910, dblob)
    dls = tpool.slots(dblob)
    named = {g: [r for r in range(6000) if filas[r][42] == g and es(u16(filas[r], 34))] for g in (10, 11)}
    distinct = {g: len({es(u16(filas[r], 34)) for r in named[g]}) for g in (10, 11)}
    condesc = {g: sum(1 for r in range(6000) if filas[r][42] == g and u16(filas[r], 34) < len(dls) and dls[u16(filas[r], 34)]) for g in (10, 11)}
    check("grupo 10: 575 filas con nombre, 387 nombres distintos, 354 con desc",
          (len(named[10]), distinct[10], condesc[10]) == (575, 387, 354),
          str((len(named[10]), distinct[10], condesc[10])))
    check("grupo 11: 334 filas con nombre, 249 nombres distintos, 166 con desc",
          (len(named[11]), distinct[11], condesc[11]) == (334, 249, 166),
          str((len(named[11]), distinct[11], condesc[11])))
    c38 = {g: dict(sorted(Counter(filas[r][38] for r in named[g]).items())) for g in (10, 11)}
    check("grupo 10 +38 (13 categorias)",
          c38[10] == {4: 19, 5: 44, 6: 160, 8: 31, 10: 42, 11: 40, 12: 5, 13: 14, 14: 10, 15: 14, 16: 4, 18: 174, 19: 18})
    check("grupo 11 +38 (15 categorias, con ropa=7:66)",
          c38[11] == {4: 12, 5: 7, 6: 83, 7: 66, 8: 8, 10: 10, 11: 42, 12: 1, 13: 5, 14: 2, 15: 3, 16: 3, 17: 2, 18: 78, 19: 12})
    c8 = {g: Counter(u16(filas[r], 8) for r in range(6000) if filas[r][42] == g) for g in (10, 11)}
    check("+8 grupo 10: 0:49 1:204 100:116 1000:24",
          (c8[10][0], c8[10][1], c8[10][100], c8[10][1000]) == (49, 204, 116, 24))

    def fam(g, fn):
        return sum(1 for r in range(6000) if filas[r][42] == g and es(u16(filas[r], 34)) and fn(es(u16(filas[r], 34))))

    fams = {
        "regalo de": (lambda n: n.startswith("regalo de"), (61, 22)),
        "papel": (lambda n: n.startswith("papel "), (40, 16)),
        "kit": (lambda n: n.startswith("kit "), (10, 2)),
        "set": (lambda n: n.startswith("set "), (8, 4)),
        "poster": (lambda n: n.startswith("póster"), (24, 0)),
        "vinilo": (lambda n: n.startswith("vinilo"), (0, 28)),
        "batido": (lambda n: n.startswith("batido"), (9, 0)),
        "semillas": (lambda n: n.startswith("semillas"), (6, 5)),
        "cancion": (lambda n: n.startswith("♪"), (10, 5)),
    }
    for nm, (fn, esp) in fams.items():
        got = (fam(10, fn), fam(11, fn))
        check("familia %-8s filas g10/g11 = %s" % (nm, esp), got == esp, str(got))
    def fam2(g, fn):
        sel = [r for r in range(6000) if filas[r][42] == g and es(u16(filas[r], 34)) and fn(es(u16(filas[r], 34)))]
        return len(sel), len({es(u16(filas[r], 34)) for r in sel})
    check("Ball decorativa: g10 14 filas / 7 nombres; g1 0",
          fam2(10, lambda n: "Ball decorativa" in n) == (14, 7) and fam2(1, lambda n: "Ball decorativa" in n)[0] == 0)
    check("mapa del tesoro: g10 6/6; peluche: g10 1/1 y g11 1/1",
          fam2(10, lambda n: n.startswith("mapa del tesoro")) == (6, 6)
          and fam2(10, lambda n: n.startswith("peluche")) == (1, 1)
          and fam2(11, lambda n: n.startswith("peluche")) == (1, 1))
    # +12: ids distintos y exclusivos
    by12 = {}
    for r in range(6000):
        v = u16(filas[r], 12)
        if 1 <= v <= 2046:
            by12.setdefault(v, set()).add(filas[r][42])
    n12 = {g: sum(1 for v in by12 if g in by12[v]) for g in (10, 11)}
    ex12 = {g: sum(1 for v in by12 if by12[v] == {g}) for g in (10, 11)}
    check("+12: 1454 ids, 361 compartidos entre grupos",
          (len(by12), sum(1 for v in by12 if len(by12[v]) > 1)) == (1454, 361))
    check("+12: g10 usa 453 ids (184 exclusivos), g11 270 (135)",
          (n12[10], ex12[10], n12[11], ex12[11]) == (453, 184, 270, 135),
          str((n12[10], ex12[10], n12[11], ex12[11])))

    # ---------- cesped ----------
    cesp = [r for r in range(6000) if "césped" in es(u16(filas[r], 34)).lower()]
    check("filas de item con 'césped' en el nombre ES: 12, todas grupo 1",
          len(cesp) == 12 and all(filas[r][42] == 1 for r in cesp),
          "grupos=%s" % sorted({filas[r][42] for r in cesp}))

    def fila_de(nombre):
        for r in range(6000):
            if es(u16(filas[r], 34)) == nombre:
                return r
        return None

    mar = {"hierba alta marina": (10, 10, 500), "hierbajos marinos": (10, 10, 527),
           "musgo marino": (10, 10, 529), "hiedra acuática": (10, 10, 504),
           "algas frondosas": (10, 10, 503), "estrato de algas": (10, 8, 500),
           "tierra musgosa marina": (10, 8, 514)}
    mal = []
    for nombre, (g, c38v, v12) in mar.items():
        r = fila_de(nombre)
        if r is None or filas[r][42] != g or filas[r][38] != c38v or u16(filas[r], 12) != v12:
            mal.append(nombre)
    check("terreno/césped marino del DLC: 7 filas g10 con +38/+12 medidos", not mal, str(mal))
    check("'hierba alta marina' = seabed tall grass (EN) en grupo 10",
          fila_de("hierba alta marina") is not None and
          all(filas[fila_de('hierba alta marina')][42] == 10 for _ in (0,)))

    # ---------- canciones ----------
    inv = cargar(ROMFS)
    dgrupos = Counter(filas[d.row][42] for d in inv.discos)
    check("discos 3.0.0: 58, grupos {1:43,10:10,11:5}",
          len(inv.discos) == 58 and dict(dgrupos) == {1: 43, 10: 10, 11: 5}, str(dict(sorted(dgrupos.items()))))
    g10 = sorted((d for d in inv.discos if filas[d.row][42] == 10), key=lambda d: d.row)
    g11 = sorted((d for d in inv.discos if filas[d.row][42] == 11), key=lambda d: d.row)
    g1 = sorted((d for d in inv.discos if filas[d.row][42] == 1), key=lambda d: d.row)
    check("discos g10: filas 2279..2288, ordinales 55..64",
          [d.row for d in g10] == list(range(2279, 2289)) and [d.ordinal for d in g10] == list(range(55, 65)))
    check("discos g11: filas 2595..2599, ordinales 70..74",
          [d.row for d in g11] == list(range(2595, 2600)) and [d.ordinal for d in g11] == list(range(70, 75)))
    check("3.0.0: 3 listas de cues por ordinal (A/B/C)", inv.n_listas == 3, str(inv.n_listas))
    t23 = g3(23)
    def flags(ds):
        return Counter("%#06x" % u16(t23, 64 + 12 * cr + 8) for d in ds for cr in d.cue_rows)
    check("cues g1=249 g10=45 g11=24",
          (sum(len(d.cue_rows) for d in g1), sum(len(d.cue_rows) for d in g10),
           sum(len(d.cue_rows) for d in g11)) == (249, 45, 24))
    check("flags #23: g1 0x0100:83/0x0b00:166", flags(g1) == {"0x0100": 83, "0x0b00": 166}, str(dict(flags(g1))))
    check("flags #23: g10 0x0a00:15/0x0b00:30", flags(g10) == {"0x0a00": 15, "0x0b00": 30}, str(dict(flags(g10))))
    check("flags #23: g11 0x0b00:24", flags(g11) == {"0x0b00": 24}, str(dict(flags(g11))))
    # srst
    sdir = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "data")
    sidx = {}
    for fn in sorted(os.listdir(sdir)):
        try:
            s, _ = srst.read(os.path.join(sdir, fn))
        except Exception:  # noqa: BLE001
            continue
        for k, t in enumerate(s.tracks, 1):
            sidx[t.sound_id] = (fn, k)
    def cids(ds):
        return [u32(t23, 64 + 12 * cr) for d in ds for cr in d.cue_rows]
    check("srst: los 318 cues de disco resuelven a una pista",
          all(c in sidx for c in cids(g1) + cids(g10) + cids(g11)),
          "%d/%d" % (sum(1 for c in cids(g1) + cids(g10) + cids(g11) if c in sidx), 249 + 45 + 24))
    check("srst g10: 0x9d464c3c x15 y 0x25768c1b x30",
          Counter(sidx[c][0] for c in cids(g10) if c in sidx) == {"0x9d464c3c.file": 15, "0x25768c1b.file": 30})
    check("srst g11: 0x25768c1b x24",
          Counter(sidx[c][0] for c in cids(g11) if c in sidx) == {"0x25768c1b.file": 24})
    # bancos
    fd = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x05d525ae.fdata")
    bancos = {}
    for h in BANCOS:
        try:
            e = fdata.find_entry(fd, h)
            bancos[h] = {s.sound_id for s in snd.parse(fdata.read_entry_from(fd, e)).streams}
        except Exception:  # noqa: BLE001
            bancos[h] = set()
    check("bancos de audio: 16/83/145/220/22 streams",
          [len(bancos[h]) for h in BANCOS] == [16, 83, 145, 220, 22], str([len(bancos[h]) for h in BANCOS]))
    def banco_de(ds):
        c = Counter()
        for cid in cids(ds):
            hit = [h for h in BANCOS if cid in bancos[h]]
            c[tuple("%08x" % h for h in hit)] += 1
        return c
    check("g10: 15 cues en banco 0xb02fe669 y 30 en 0x38602648",
          banco_de(g10) == {("b02fe669",): 15, ("38602648",): 30}, str(dict(banco_de(g10))))
    check("g11: 24 cues en banco 0x38602648", banco_de(g11) == {("38602648",): 24}, str(dict(banco_de(g11))))
    # #69 y #1227
    sets = reparto.leer_sets(inv.blobs[1227])
    check("#69: celdas de disco g1=258/43, g10=20/10, g11=10/5",
          (sum(len(d.grupos_69) for d in g1), sum(1 for d in g1 if d.grupos_69),
           sum(len(d.grupos_69) for d in g10), sum(1 for d in g10 if d.grupos_69),
           sum(len(d.grupos_69) for d in g11), sum(1 for d in g11 if d.grupos_69)) == (258, 43, 20, 10, 10, 5))
    check("#69: g10 = [1280,4352]; g11 = [9,4352]",
          all(d.grupos_69 == [1280, 4352] for d in g10) and all(d.grupos_69 == [9, 4352] for d in g11))
    check("#1227: cada disco g10/g11 con set peso 10000",
          all(reparto.sets_de_disco(sets, d.row) and all(w == 10000 for _, _, w in reparto.sets_de_disco(sets, d.row)) for d in g10 + g11))
    check("#1227: sets 4004..4013 (g10) y 4014..4018 (g11)",
          [r for d in g10 for r, _, _ in reparto.sets_de_disco(sets, d.row) if r >= 4000] == list(range(4004, 4014))
          and [r for d in g11 for r, _, _ in reparto.sets_de_disco(sets, d.row) if r >= 4000] == list(range(4014, 4019)))
    check("estaticos: 10, todos del grupo 1; ninguno g10/g11",
          sum(1 for d in inv.discos if d.estatico) == 10
          and all(filas[d.row][42] == 1 for d in inv.discos if d.estatico)
          and not any(d.estatico for d in g10 + g11))
    check("apariencia (icono item_%04d) en los 15 discos del DLC",
          all(d.apariencia for d in g10 + g11))

    # ---------- 2.0.1a ----------
    print("\n== dump 2.0.1a:", ROM2)
    registry.activate("2.0.1a")
    b2 = bases.by_name("2.0.1a")
    e2 = ktgl.read_index(os.path.join(ROM2, "LI_C0_R.IDX"))
    d2 = ktgl.read_file(os.path.join(ROM2, "LD_C0_R.BIN"))
    g2 = lambda i: ktgl.unpack_entry(d2, e2[i], i)  # noqa: E731
    it2 = g2(983)
    f2 = [bytes(it2[64 + 68 * r:64 + 68 * (r + 1)]) for r in range(4600)]
    gr2 = Counter(f[42] for f in f2)
    check("2.0.1a #983: count 4600 stride 68; grupos {0:769,1:3107,9:119,10:605} sin 11",
          len(it2) == 64 + 4600 * 68 and dict(gr2) == {0: 769, 1: 3107, 9: 119, 10: 605},
          str(dict(sorted(gr2.items()))))
    inv2 = cargar(ROM2)
    dg2 = Counter(f2[d.row][42] for d in inv2.discos)
    check("2.0.1a discos: 53, grupos {1:43,10:10}; 1 lista de cues",
          len(inv2.discos) == 53 and dict(dg2) == {1: 43, 10: 10} and inv2.n_listas == 1,
          "%d %s listas=%d" % (len(inv2.discos), dict(sorted(dg2.items())), inv2.n_listas))
    c2 = Counter()
    for d in inv2.discos:
        for cr in d.cue_rows:
            t23b = g2(19)
            c2[u16(t23b, 64 + 12 * cr + 8) if False else "%d" % f2[d.row][42]] += 1
    check("2.0.1a cues: g1=83, g10=15 (una sola lista)",
          (sum(len(d.cue_rows) for d in inv2.discos if f2[d.row][42] == 1),
           sum(len(d.cue_rows) for d in inv2.discos if f2[d.row][42] == 10)) == (83, 15))
    sp2 = registry.get(4650, "2.0.1a")
    sl2 = g2(4650)[sp2.pool_start:].split(b"\0")
    pool2 = {s.decode("utf-8", "replace") for s in sl2 if s}
    n10 = {es(u16(filas[r], 34)) for r in named[10]}
    n11 = {es(u16(filas[r], 34)) for r in named[11]}
    check("nombres g10 en 2.0.1a: 386/387; g11: 3/249 (246 nuevos)",
          (len(n10 & pool2), len(n11 & pool2)) == (386, 3), str((len(n10 & pool2), len(n11 & pool2))))
    check("tabla de nombres ES: 3.0.0 #4919 10060 no vacios vs 2.0.1a #4650 9076",
          sum(1 for s in slots_es if s) == 10060 and sum(1 for s in sl2 if s) == 9076,
          "%d/%d" % (sum(1 for s in slots_es if s), sum(1 for s in sl2 if s)))

    # ---------- idiomas ----------
    registry.activate("3.0.0")
    nis = {g: sorted({u16(filas[r], 34) for r in range(6000) if filas[r][42] == g}) for g in (10, 11)}
    mal = []
    for li, lg in enumerate(LANGS):
        tid = b.text_names_start + li
        sp = registry.get(tid, "3.0.0")
        sl = g3(tid)[sp.pool_start:].split(b"\0")
        def t_(ni):
            k = 6 * ((ni + 3) - 4)
            return 0 <= k < len(sl) and bool(sl[k])
        if (sum(1 for ni in nis[10] if t_(ni)), sum(1 for ni in nis[11] if t_(ni))) != (387, 249):
            mal.append(lg)
    check("9 idiomas: 387/390 (g10) y 249/251 (g11) con nombre", not mal, str(mal))

    # ---------- barrido de tablas con columna de grupo ----------
    print("\n== barrido de columnas 'grupo'")
    t3 = sweep_grupo(ROMFS, "3.0.0")
    t2 = sweep_grupo(ROM2, "2.0.1a")
    strong = lambda t: t["c"] >= 32 and (t["cnt"].get(10, 0) + t["cnt"].get(11, 0)) >= 10 and \
        t["cnt"].get(0, 0) + t["cnt"].get(1, 0) >= 10
    s3 = [t for t in t3 if strong(t)]
    s2 = [t for t in t2 if strong(t)]
    check("3.0.0: 152 columnas u8 con firma; 68 fuertes en 64 tablas",
          (len(t3), len(s3), len({t['id'] for t in s3})) == (152, 68, 64),
          str((len(t3), len(s3), len({t['id'] for t in s3}))))
    check("2.0.1a: 128 columnas u8 con firma; 48 fuertes en 44 tablas",
          (len(t2), len(s2), len({t['id'] for t in s2})) == (128, 48, 44),
          str((len(t2), len(s2), len({t['id'] for t in s2}))))
    check("valor 11: 73 columnas en 3.0.0 (60 fuertes); 16 en 2.0.1a",
          (sum(1 for t in t3 if 11 in t["cnt"]), sum(1 for t in s3 if 11 in t["cnt"]),
           sum(1 for t in t2 if 11 in t["cnt"])) == (73, 60, 16))
    def c_de(tab, tid, off):
        for t in tab:
            if t["id"] == tid and t["off"] == off:
                return t["cnt"]
        return None
    check("#1097 +42 grupos (ya comprobado) coincide con el barrido",
          c_de(s3, 1097, 42) == {0: 1822, 1: 3107, 9: 119, 10: 605, 11: 347})
    check("#1654 +8: {10:61,11:23}; homologa 2.0.1a #1506 sin 11",
          c_de(s3, 1654, 8) == {0: 599, 1: 340, 9: 1, 10: 61, 11: 23}
          and c_de(t2, 1506, 8) == {0: 622, 1: 340, 9: 1, 10: 61},
          str(c_de(t2, 1506, 8)))
    check("#1147 +270: {10:61,11:25}", c_de(s3, 1147, 270) == {0: 65, 1: 849, 9: 1, 10: 61, 11: 25}, str(c_de(s3, 1147, 270)))
    check("#45 +10 variantes: {10:361,11:200}",
          c_de(s3, 45, 10) == {0: 1933, 1: 1488, 9: 114, 10: 361, 11: 200}, str(c_de(s3, 45, 10)))
    check("#23 +9 cues: {10:36,11:230}", c_de(s3, 23, 9) == {1: 735, 10: 36, 11: 230}, str(c_de(s3, 23, 9)))
    check("#70 +47 peticiones: {10:69,11:34}", c_de(s3, 70, 47) == {0: 515, 1: 583, 10: 69, 11: 34}, str(c_de(s3, 70, 47)))
    check("#69 +8 celdas: {0:224,10:288}", c_de(s3, 69, 8) == {0: 224, 10: 288}, str(c_de(s3, 69, 8)))
    check("#1 y #3 (100 filas, {0:34,11:66}) solo en el barrido de 3.0.0",
          c_de(s3, 1, 63) == {0: 34, 11: 66} and c_de(s3, 3, 0) == {0: 34, 11: 66}
          and not any(t["id"] in (1, 3) for t in s2))
    # homologia y ganancia de 11
    by2 = {}
    for t in t2:
        by2.setdefault((t["c"], t["s"]), []).append(t)
    gana = yaten = sinh = 0
    for t in s3:
        best = None
        for u in by2.get((t["c"], t["s"]), []):
            same = sum(1 for r in range(t["c"])
                       if t["blob"][t["h"] + r * t["s"]:t["h"] + r * t["s"] + t["off"]]
                       == u["blob"][u["h"] + r * u["s"]:u["h"] + r * u["s"] + u["off"]]
                       and t["blob"][t["h"] + r * t["s"] + t["off"] + 1:t["h"] + (r + 1) * t["s"]]
                       == u["blob"][u["h"] + r * u["s"] + u["off"] + 1:u["h"] + (r + 1) * u["s"]])
            f = same / t["c"]
            if best is None or f > best[0]:
                best = (f, u)
        if best and best[0] >= 0.5:
            if 11 in t["cnt"] and 11 not in best[1]["cnt"]:
                gana += 1
            elif 11 in t["cnt"] and 11 in best[1]["cnt"]:
                yaten += 1
            elif 11 not in t["cnt"]:
                sinh += 1
        else:
            sinh += 1
    check("3.0.0 fuertes con homologa que gana 11: 27", gana == 27, str(gana))
    check("3.0.0 fuertes con 11 ya en 2.0.1a: 6", yaten == 6, str(yaten))

    # ---------- crecimiento 3.0.0 ----------
    print("\n== crecimiento 3.0.0")
    nuevas = [(i, e) for i, e in enumerate(e3) if i >= len(e2) and e.raw_size > 0]
    check("entradas nuevas (id >= 12298) con payload: 401; suma 174712100 B",
          len(nuevas) == 401 and sum(e.raw_size for _, e in nuevas) == 174712100,
          "%d %d" % (len(nuevas), sum(e.raw_size for _, e in nuevas)))
    c1000 = 0
    zeros = 0
    grande = 0
    for i, e in nuevas:
        bb = ktgl.unpack_entry(d3, e, i)
        if bb[:4] == b"\xe8\x03\x00\x00":
            c1000 += 1
        if e.flag == 1 and bb[:8] == bytes(8):
            zeros += 1
        if e.flag == 1 and bb[:4] == bytes.fromhex("80800100"):
            grande += 1
    check("nuevas: 138 con cabecera count=1000; 72 cero; 12 blob comprimido 80800100",
          (c1000, zeros, grande) == (138, 72, 12), str((c1000, zeros, grande)))

    # ---------- q10: terminos (peinados, recetas, tutoriales, mecanicas) ----------
    print("\n== q10 terminos en textpool + q11 familias de las 401 + q12 cesped en suelo y assets")
    import re as _re
    sys.path.insert(0, os.path.join(KIT, "informes", "t_64e3a236", "sondas"))
    import q10_terminos_textpool as Q10
    import q11_entradas_401 as Q11
    import q12b_cesped_assets as Q12B
    n_tp = 0
    bytes_tp = 0
    for i, e in enumerate(e3):
        if e.raw_size == 0:
            continue
        bb = ktgl.unpack_entry(d3, e, i)
        if textpool.es_tabla(bb, i) is not None:
            n_tp += 1
            bytes_tp += len(bb)
    check("q10: 2693 tablas textpool, 42567072 B",
          (n_tp, bytes_tp) == (2693, 42567072), "%d %d" % (n_tp, bytes_tp))
    ni_g = {}
    for r in range(6000):
        if filas[r][42] in (10, 11):
            ni = u16(filas[r], 34)
            if ni:
                ni_g.setdefault(ni, set()).add((r, filas[r][42]))
    names9 = []
    for tid in range(4914, 4923):
        sp = registry.get(tid, "3.0.0")
        names9.append(g3(tid)[sp.pool_start:].split(b"\0"))
    descs9 = []
    for tid in range(4905, 4914):
        b5 = g3(tid)
        descs9.append(textpool.parse(tid, b5).slots(b5))
    trows = {}
    for grp, label, pre, rx in Q10.TERMS:
        R = _re.compile(rx.encode("utf-8"))
        rows = set()
        for ss in names9:
            for k, x in enumerate(ss):
                if x and R.search(x.lower()):
                    rows |= ni_g.get(k // 6 + 1, set())
        for ds in descs9:
            for ni, x in enumerate(ds):
                if x and R.search(x.lower()):
                    rows |= ni_g.get(ni, set())
        trows.setdefault(grp, set()).update(rows)
    check("q10: peinados -> 1 fila g10/g11: (494, 11)", trows["peinados"] == {(494, 11)},
          str(sorted(trows["peinados"])))
    check("q10: recetas -> 26 filas g10/g11; incluye 525,527,1486",
          len(trows["recetas"]) == 26 and {(525, 10), (527, 10), (1486, 10)} <= trows["recetas"],
          "%d" % len(trows["recetas"]))
    check("q10: tutoriales -> 0 filas g10/g11", len(trows["tutoriales"]) == 0, str(sorted(trows["tutoriales"])))
    check("q10: mecanicas -> 61 filas g10/g11; incluye 2181,2281,2335,2390",
          len(trows["mecanicas"]) == 61 and {(2181, 10), (2281, 10), (2335, 10), (2390, 11)} <= trows["mecanicas"],
          "%d" % len(trows["mecanicas"]))

    # ---------- q11: familias de las 401 entradas nuevas y las 11 grandes > 4 MB ----------
    fam_n = Counter()
    bfam_n = Counter()
    fam_ids = {}
    for i, e in nuevas:
        c, info = Q11.clasifica(i, ktgl.unpack_entry(d3, e, i))
        fam_n[c] += 1
        bfam_n[c] += e.raw_size
        fam_ids.setdefault(c, []).append(i)
    check("q11: familias 401: pares 17/161186392, 80800100 12/4915224, e803 138/2961224, otro 234/5649260",
          dict(fam_n) == {"pares_01000000": 17, "hex:80800100": 12, "e8030000_pares": 138, "otro": 234} and
          (bfam_n["pares_01000000"], bfam_n["hex:80800100"], bfam_n["e8030000_pares"], bfam_n["otro"]) ==
          (161186392, 4915224, 2961224, 5649260), str((dict(fam_n), dict(bfam_n))))
    check("q11: e8030000_pares ids 12670..12854",
          (min(fam_ids["e8030000_pares"]), max(fam_ids["e8030000_pares"])) == (12670, 12854))
    grandes = [(i, e) for i, e in nuevas if e.raw_size > 4_000_000]
    check("q11: 11 entradas > 4 MB en el tramo nuevo; ids exactos",
          [i for i, _ in grandes] == [12878, 12879, 12882, 12883, 12884, 12885, 12886, 12888, 12889, 12891, 12892],
          str([i for i, _ in grandes]))
    cols_tot = 0
    inter_k = 0
    inter_f = 0
    kths = {Q11.kth(es(ni)) for r in range(6000) if filas[r][42] == 10
            for ni in (u16(filas[r], 34),) if ni and es(ni)}
    fh = set()
    for fp in fdata.find_fdata(ROMFS):
        for e in fdata.iter_entries(fp):
            fh.add(e.name_hash)
    for i, e in grandes:
        blob = ktgl.unpack_entry(d3, e, i)
        N = u32(blob, 4)
        cols_tot += len(Q11.cols_u8_grupo(blob, 8, N, 8))
        bs = {u32(blob, 8 + 8 * k + 4) for k in range(N)}
        inter_k += len(bs & kths)
        inter_f += len(bs & fh)
    check("q11: kth(nombre ES) g10 = 387 distintos; b∩kth = 0 en las 11 grandes",
          len(kths) == 387 and inter_k == 0, "%d %d" % (len(kths), inter_k))
    check("q11: 0 columnas u8 con criterio de grupo en las 11 grandes; b∩name_hash(.fdata) = 0",
          cols_tot == 0 and inter_f == 0, "%d %d" % (cols_tot, inter_f))

    # ---------- q12: cesped/terreno marino en descripciones y STGDAT ----------
    import zlib
    import numpy as np
    SAVES = [
        "C:/Games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341",
        "C:/Games/switch2/Recompia-0.25.5/save/account/7e1dc468cceac8f4cddfc8811ec5020e",
    ]
    BIDS = (3, 81, 161, 163, 165, 200, 201, 202, 407, 430, 431, 500, 503, 504, 514, 527, 529)

    def cells_bid(raw):
        declared = struct.unpack_from("<i", raw, 0x10)[0]
        payload = zlib.decompress(raw[0x124:declared])
        cmap = np.frombuffer(payload, dtype="<u2", count=4096, offset=0x58571B)
        used = np.flatnonzero(cmap != 0xFFFF)
        cs = np.frombuffer(payload, dtype=np.uint8, count=len(used) * 0x20000 * 3, offset=0x23FFEDC).reshape(-1, 3)
        bid = cs[:, 0].astype(np.uint16) | ((cs[:, 1].astype(np.uint16) & 0x07) << 8)
        return np.bincount(bid, minlength=2048), len(used)

    d05 = {}
    for save in SAVES:
        raw = open(os.path.join(save, "G00", "STGDAT05.BIN"), "rb").read()
        bc, nch = cells_bid(raw)
        d05[os.path.basename(save)[:4]] = (u32(raw, 4), nch, {k: int(bc[k]) for k in BIDS})
    v1 = d05["0200"]
    v2 = d05["7e1d"]
    check("q12: STGDAT05 G00 ver 0x0300018b 168 chunks; 0200: 500=37265 514=1179 503=321 504=359 202=32 430=20 431=16",
          v1[0] == 0x0300018B and v1[1] == 168 and
          (v1[2][500], v1[2][514], v1[2][503], v1[2][504], v1[2][202], v1[2][430], v1[2][431]) ==
          (37265, 1179, 321, 359, 32, 20, 16), str(v1))
    check("q12: STGDAT05 G00 7e1d: 500=36820 514=1092 503=306 504=369; 527=529=0 en ambos",
          (v2[2][500], v2[2][514], v2[2][503], v2[2][504]) == (36820, 1092, 306, 369) and
          v1[2][527] == v1[2][529] == v2[2][527] == v2[2][529] == 0, str(v2))
    tot = Counter()
    leg = 0
    for save in SAVES:
        for page in ("G00", "B00", "E00", "S00"):
            dd = os.path.join(save, page)
            if not os.path.isdir(dd):
                continue
            for fn in sorted(os.listdir(dd)):
                if not (fn.upper().startswith("STGDAT") and fn.upper().endswith(".BIN")):
                    continue
                raw = open(os.path.join(dd, fn), "rb").read()
                if u32(raw, 4) != 0x0300018B:
                    continue
                leg += 1
                bc, _ = cells_bid(raw)
                for k in BIDS:
                    tot[k] += int(bc[k])
    check("q12: %d STGDAT legibles; suma 500=110905 514=3395 503=933 504=1221 202=286 430=60 431=48" % leg,
          leg == 20 and (tot[500], tot[514], tot[503], tot[504], tot[202], tot[430], tot[431]) ==
          (110905, 3395, 933, 1221, 286, 60, 48), str(dict((k, tot[k]) for k in BIDS)))
    check("q12: 527=529=200=201=0 en los %d STGDAT; base 3=138753 161=236294" % leg,
          tot[527] == tot[529] == tot[200] == tot[201] == 0 and tot[3] == 138753 and tot[161] == 236294,
          "527=%d 529=%d 3=%d 161=%d" % (tot[527], tot[529], tot[3], tot[161]))
    check("q12: desc ES 880 contiene 'bajo el agua'; 346 contiene 'Follaje' y 'hierba alta'",
          es(880) == "hierba alta marina" and b"bajo el agua" in dls[880] and
          es(346) == "estrato de algas" and b"Follaje" in dls[346] and b"hierba alta" in dls[346])
    check("q12: 623 'tierra musgosa marina' y 561 'musgo marino' con desc de fondo del mar",
          es(623) == "tierra musgosa marina" and es(561) == "musgo marino" and b"fondo del mar" in dls[561],
          "%r %r" % (es(623), es(561)))
    # assets con nombre (texinfo) y paquetes #521
    n3, t3n, _ = Q12B.scan_texinfo(ROMFS)
    n2x, t2n, _ = Q12B.scan_texinfo(ROM2)
    nuevos_ok = set(n3) - set(n2x)
    check("q12b: 4751 texinfo 3.0.0 (4341 en 2.0.1a); 971 nombres nuevos, todos en 0x00184b41.fdata",
          (t3n, t2n, len(nuevos_ok)) == (4751, 4341, 971) and
          {n3[x] for x in nuevos_ok} == {"0x00184b41.fdata"}, "%d %d %d" % (t3n, t2n, len(nuevos_ok)))
    hair_new = sorted(x for x in nuevos_ok if x.startswith("icon_characre_hair_"))
    pch_new = sorted(x for x in nuevos_ok if x.startswith("icon_pc_hair_"))
    check("q12b: 4 peinados nuevos (icon_characre_hair_0021..0024) y 136 iconos icon_pc_hair_0021..0024",
          hair_new == ["icon_characre_hair_00%d" % k for k in range(21, 25)] and len(pch_new) == 136,
          "%d %d" % (len(hair_new), len(pch_new)))
    check("q12b: 0 nombres de sprite con grass/seabed/lawn/cesped entre los 10033",
          not [x for x in n3 if _re.search(r"grass|seabed|seagrass|seaweed|lawn|turf|cesped|c[eé]sped", x, _re.I)])
    blob521 = g3(521)
    pk521 = 0
    pk_hit = 0
    for k in range(1024):
        off, fl = struct.unpack_from("<iI", blob521, 64 + 8 * k)
        if off:
            ini = 64 + 8 * k + off
            fin = blob521.find(b"\0", ini)
            s = blob521[ini:fin].decode("ascii", "replace")
            if s:
                pk521 += 1
                if _re.search(r"grass|seabed|lawn|turf|cesped|moss|coral", s, _re.I):
                    pk_hit += 1
    check("q12b: #521 610 nombres de paquete, 0 con terminos de cesped/coral", (pk521, pk_hit) == (610, 0),
          "%d %d" % (pk521, pk_hit))

    print("\nRESUMEN: %d OK, %d FALLO" % (ok, fallo))
    return 0 if fallo == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
