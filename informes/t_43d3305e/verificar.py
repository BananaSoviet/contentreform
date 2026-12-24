#!/usr/bin/env python3
"""Verificacion de las afirmaciones del informe t_43d3305e (solo lectura, 3.0.0).

Uso:
    export PKP_ROMFS="C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
    python informes/t_43d3305e/verificar.py

Salida: una linea OK/FALLO por comprobacion y recuento final. Sin texto del juego
salvo los nombres de zona que se citan en el informe (D-020: cifras y digests).
"""
import os
import struct
import sys

KIT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, KIT)
from pokopia import tables  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import textpool  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
SAVE = os.environ.get("PKP_SAVE_300",
                      r"C:/Games/switch2/Recompia-0.25.5/save/account/"
                      r"020000000000000070636552484e4341/G00")
RODATA = os.path.join(KIT, "build", "t_308c246b", "nso300", "rodata.bin")

ok = 0
fallo = 0


def check(nombre, cond, detalle=""):
    global ok, fallo
    if cond:
        ok += 1
        print("OK   %-58s %s" % (nombre, detalle))
    else:
        fallo += 1
        print("FALLO %-58s %s" % (nombre, detalle))


def main():
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

    def pay(i):
        return ktgl.unpack_entry(bin_data, entries[i], i)

    def tp(i):
        b = pay(i)
        t = textpool.es_tabla(b, i)
        return t, (t.slots(b) if t else None)

    # 1) tabla de zonas #5369
    t, sl = tp(5369)
    check("zonas #5369 count=32", bool(t) and t.count == 32, "count=%s" % (t.count if t else None))
    no_vac = [r for r, s in enumerate(sl) if s]
    check("zonas #5369 filas con nombre = 9", no_vac == [1, 2, 3, 4, 5, 11, 12, 13, 17], str(no_vac))
    check("zonas #5369 r5 = Cuenca Coralina", sl[5] == "Cuenca Coralina".encode())
    check("zonas #5369 r11 = Isla Ensueño", sl[11] == "Isla Ensueño".encode())
    check("zonas #5369 r12 == r13 (Pradera Paleta)", sl[12] == sl[13] == "Pradera Paleta".encode())
    check("zonas #5369 r17 = Isla Nube", sl[17] == "Isla Nube".encode())
    check("zonas #5369 filas libres = 23", len([r for r, s in enumerate(sl) if not s]) == 23)

    # 2) donde aparece "Cuenca Coralina"
    hits = {}
    for i in (5369, 4793, 3488):
        _, s2 = tp(i)
        hits[i] = [r for r, x in enumerate(s2) if x and "Cuenca Coralina".encode() in x]
    check("Cuenca en #4793 (ayuda) r46,51,56,64", hits[4793] == [46, 51, 56, 64], str(hits[4793]))
    check("Cuenca en #3488 r89", hits[3488] == [89], str(hits[3488]))

    # 3) habitats: desc ES #4811 (501 filas, 277 con texto)
    t, sl = tp(4811)
    check("habitat desc ES #4811 count=501", bool(t) and t.count == 501)
    check("habitat desc ES #4811 no vacias=277", sum(1 for s in sl if s) == 277,
          "n=%d" % sum(1 for s in sl if s))

    # 4) tutorial: cuerpo ES #5459, titulos ES #5468 (501 filas cada una)
    t1, b1 = tp(5459)
    t2, b2 = tp(5468)
    check("tutorial cuerpo #5459 count=501", bool(t1) and t1.count == 501)
    check("tutorial titulos #5468 count=501", bool(t2) and t2.count == 501)
    check("tutorial titulos #5468 no vacias=245", sum(1 for s in b2 if s) == 245)
    check("#5468 r210 y r211 hablan de la Isla Ensueño",
          b"Ensue\xc3\xb1o" in (b2[210] or b"") and b"Ensue\xc3\xb1o" in (b2[211] or b""))
    check("#5459 r210 menciona peluche y Drifloon",
          b"peluche" in b1[210] and b"Drifloon" in b1[210])

    # 5) especies: familia #5211..#5219 (9 idiomas), 1024 filas, 402 con nombre; ES #5216
    cuenta = []
    for i in range(5211, 5220):
        _, s3 = tp(i)
        cuenta.append((i, sum(1 for s in s3 if s)))
    check("especies #5211..#5219 count=1024 y 402 con nombre",
          all(c == 402 for _, c in cuenta) and tp(5216)[0].count == 1024, str(cuenta))
    _, es = tp(5216)
    check("especies ES #5216 r466 = Starmie", es[466] == b"Starmie")

    # 6) peluches: 9 nombres 'peluche de ...' en #4919 y su fila en #1097
    ns, _ = tables.parse_pool(tables.get(4919), pay(4919))
    pel = []
    for k in range(0, len(ns), 6):
        if ns[k] and ns[k].lower().startswith(b"peluche"):
            pel.append(k // 6)
    check("peluches en #4919 = 9", len(pel) == 9, str(len(pel)))
    items = pay(1097)
    n_items, = struct.unpack_from("<I", items, 0)
    idx2fila = {}
    for fi in range(n_items):
        ni = struct.unpack_from("<H", items, 64 + fi * 56 + 34)[0]
        idx2fila.setdefault(ni, []).append(fi)
    filas = sorted(idx2fila.get(r + 1, [-1])[0] for r in pel)
    esperado = [540, 1270, 1506, 1508, 1564, 1565, 1682, 1689, 2497]
    check("filas #1097 de los 9 peluches", filas == esperado, str(filas))
    # tabla estatica en rodata de main 3.0.0: 9 u16 en 0x295aa84
    if os.path.isfile(RODATA):
        ro = open(RODATA, "rb").read()
        vals = struct.unpack_from("<9H", ro, 0x295aa84 - 42532864)
        check("main rodata 0x295aa84 = 9 u16 de los peluches",
              sorted(vals) == esperado, str(vals[:9]))
        for campo in (b"m_storyQuestDLC1History", b"m_storyQuestDLC2History",
                      b"m_storyQuestDLC3History"):
            check("rodata main: %s" % campo.decode(), ro.count(campo) == 1, str(ro.count(campo)))
    else:
        print("AVISO  no esta %s (no se comprueba la tabla de main)" % RODATA)

    # 7) tabla de items #1097
    check("items #1097 count=6000", n_items == 6000, str(n_items))
    nnz = 0
    resuelven = 0
    for fi in range(n_items):
        ni = struct.unpack_from("<H", items, 64 + fi * 56 + 34)[0]
        if ni:
            nnz += 1
            k = 6 * (ni + 3 - 4)
            if k < len(ns) and ns[k]:
                resuelven += 1
    check("items #1097 nameIndex != 0 = 4011", nnz == 4011, str(nnz))
    check("items #1097 con nombre ES resuelto = 3919", resuelven == 3919, str(resuelven))

    # 9) especies DLC: grupos de #1654 y formas de #1147
    b1654 = pay(1654)
    c5, v5 = struct.unpack_from("<II", b1654, 0)
    st5 = (len(b1654) - 64) // c5
    check("#1654 count=1024 ver=3 stride=20", (c5, v5, st5) == (1024, 3, 20), str((c5, v5, st5)))
    gr = {}
    for r in range(c5):
        gr.setdefault(b1654[64 + r * st5 + 8], []).append(r)
    check("#1654 grupo 10 = 61 filas con nombre", len([r for r in gr.get(10, []) if es[r]]) == 61)
    check("#1654 grupo 11 = 23 filas con nombre", len([r for r in gr.get(11, []) if es[r]]) == 23)
    check("#1654 grupo 0 = 599 filas / 5 con nombre",
          len(gr.get(0, [])) == 599 and len([r for r in gr.get(0, []) if es[r]]) == 5)
    check("#1654 grupo 9 = [402]", gr.get(9) == [402], str(gr.get(9)))
    b141 = pay(1147)
    c7, v7 = struct.unpack_from("<II", b141, 0)
    st7 = (len(b141) - 64) // c7
    check("#1147 count=1001 ver=3 stride=296", (c7, v7, st7) == (1001, 3, 296), str((c7, v7, st7)))
    fg = {}
    for f in range(1, 1001):
        o = 64 + f * st7
        fg.setdefault(struct.unpack_from("<H", b141, o + 0x10E)[0], []).append(
            (f, struct.unpack_from("<H", b141, o + 0xD4)[0]))
    pk10 = dict(fg.get(10, []))
    pk11 = dict(fg.get(11, []))
    check("#1147 grupo 10 = 61 formas, grupo 11 = 25",
          (len(fg.get(10, [])), len(fg.get(11, []))) == (61, 25),
          str((len(fg.get(10, [])), len(fg.get(11, [])))))
    check("#1147 forma 376 -> pkg 436", pk10.get(376) == 436, str(pk10.get(376)))
    check("#1147 formas 421/423 -> pkg 500/502", pk11.get(421) == 500 and pk11.get(423) == 502,
          str((pk11.get(421), pk11.get(423))))

    # 10) paquetes #521 y cadena de assets
    bp = pay(521)
    cp, vp = struct.unpack_from("<II", bp, 0)
    check("#521 paquetes count=1024 ver=3", (cp, vp) == (1024, 3), str((cp, vp)))

    def nom_pkg(r):
        o = 0x40 + r * 8
        p2 = o + struct.unpack_from("<i", bp, o)[0]
        e2 = bp.find(b"\0", p2)
        return bp[p2:e2].decode("ascii", "replace")

    check("#521 r436 = PM00121_SUTAMI_00_00", nom_pkg(436) == "PM00121_SUTAMI_00_00", nom_pkg(436))
    check("#521 r422 = PM00349_HIMBASU_00_00", nom_pkg(422) == "PM00349_HIMBASU_00_00", nom_pkg(422))
    check("#521 r502 = PM00012_BATAFURI_01_00", nom_pkg(502) == "PM00012_BATAFURI_01_00", nom_pkg(502))
    from pokopia import fdata as fdata_mod, g1t as g1t_mod  # noqa: E402
    icon = None
    for fp in sorted(fdata_mod.find_fdata(ROMFS)):
        ents = list(fdata_mod.iter_entries(fp))
        for k, e in enumerate(ents):
            if e.type_ktid != 0xF20DE437:
                continue
            d = fdata_mod.read_entry_from(fp, e)
            if len(d) < 4:
                continue
            n = struct.unpack_from("<I", d, 0)[0]
            if 4 + 104 * n != len(d):
                continue
            for j in range(n):
                nm = d[4 + 104 * j:4 + 104 * j + 64].split(b"\0")[0]
                if nm == b"icon_poke_0121_00_00_00":
                    ge = ents[k - 1]
                    gt = g1t_mod.parse(fdata_mod.read_entry_from(fp, ge)).textures[0]
                    icon = (os.path.basename(fp), ge.name_hash, gt.width, gt.height,
                            gt.format.name.lower())
    check("icono Starmie: icon_poke_0121 -> g1t 256x256 bc7",
          icon is not None and icon[2:] == (256, 256, "bc7"), str(icon))

    # 11) peticiones / misiones
    bpet = pay(70)
    c70, v70 = struct.unpack_from("<II", bpet, 0)
    st70 = (len(bpet) - 64) // c70
    check("peticiones #70 count=1201 ver=3 stride=56", (c70, v70, st70) == (1201, 3, 56),
          str((c70, v70, st70)))
    propios = [r for r in range(c70) if struct.unpack_from("<H", bpet, 64 + r * st70 + 18)[0] != 0]
    raices = [r for r in propios
              if struct.unpack_from("<H", bpet, 64 + r * st70 + 12)[0]
              == struct.unpack_from("<H", bpet, 64 + r * st70 + 18)[0]]
    check("peticiones #70: 686 con id, 614 raices, 72 hijos",
          (len(propios), len(raices), len(propios) - len(raices)) == (686, 614, 72),
          str((len(propios), len(raices), len(propios) - len(raices))))
    g6 = {}
    for r in range(c70):
        v = struct.unpack_from("<H", bpet, 64 + r * st70 + 6)[0]
        g6[v] = g6.get(v, 0) + 1
    check("peticiones #70 u16+6 = 0:515 466:264 467:83 468:7 470:332",
          g6 == {0: 515, 466: 264, 467: 83, 468: 7, 470: 332}, str(sorted(g6.items())))
    tx = {}
    for i in range(2412, 2430):
        t3, s3 = tp(i)
        tx[i] = (t3.count, t3.version, sum(1 for s in s3 if s), s3)
    check("peticiones texto #2412..#2429: 1201/ver2, 9x614 y 9x686",
          all(v[0] == 1201 and v[1] == 2 for v in tx.values())
          and sorted(v[2] for v in tx.values()) == [614] * 9 + [686] * 9)
    check("peticiones titulos ES #2426 = 686", tx[2426][2] == 686, str(tx[2426][2]))
    check("peticiones desc ES #2417 = 614", tx[2417][2] == 614, str(tx[2417][2]))
    cand = [r for r, s in enumerate(tx[2417][3]) if s and any(
        k in s for k in (b"fondo del mar", b"bajo el mar", b"limpiar perlas",
                         b"Isla Ensue", b"remolinos relucientes"))]
    check("desc ES #2417: filas DLC candidatas [720,741,742,743]", cand == [720, 741, 742, 743], str(cand))
    check("18 tablas de peticiones: 0 filas con Cuenca/Coralina/coral/buce",
          all(not any(k in s for s in tx[i][3]
                      for k in (b"Cuenca", b"Coralina", b"coral", b"Coral", b"buce", b"Buce"))
              for i in tx))
    lit = {}
    for i, e in enumerate(entries):
        if e.raw_size == 0 or e.raw_size > 3_000_000:
            continue
        b = pay(i)
        for k in (b"Cuenca Coralina", b"limpiar perlas"):
            n = b.count(k)
            if n:
                lit.setdefault(k, []).append((i, n))
    check("contenedor: Cuenca Coralina = 3 tablas / 6",
          sorted(lit.get(b"Cuenca Coralina", [])) == [(3488, 1), (4793, 4), (5369, 1)],
          str(sorted(lit.get(b"Cuenca Coralina", []))))
    check("contenedor: limpiar perlas = solo #2417",
          lit.get(b"limpiar perlas") == [(2417, 1)], str(lit.get(b"limpiar perlas")))
    from pokopia import kidstask as kt_mod  # noqa: E402
    datos_kt, origen_kt = kt_mod.leer_de_romfs(ROMFS)
    kt = kt_mod.parse(datos_kt, origen_kt)
    check("kidstask: 33 nodos, 58 aristas",
          (kt.recuento, len(kt.aristas())) == (33, 58), str((kt.recuento, len(kt.aristas()))))

    # 8) save 3.0.0: STGDAT05 del G00 existe (si esta el save)
    if os.path.isdir(SAVE):
        z5 = os.path.join(SAVE, "STGDAT05.BIN")
        z1 = os.path.join(SAVE, "STGDAT01.BIN")
        check("save: STGDAT05.BIN existe", os.path.isfile(z5))
        if os.path.isfile(z5):
            raw = open(z5, "rb").read(16)
            magic, ver = struct.unpack_from("<II", raw, 0)
            check("save: STGDAT05 cabecera 31227687/0300018b",
                  magic == 0x31227687 and ver == 0x0300018B, "%08x/%08x" % (magic, ver))
        z11 = os.path.join(SAVE, "STGDAT11.BIN")
        check("save: no hay STGDAT11 (isla ensueño no se guarda)", not os.path.isfile(z11))
        v25d = []
        for nm in ("STGDAT01.BIN", "STGDAT02.BIN", "STGDAT03.BIN", "STGDAT04.BIN",
                   "STGDAT05.BIN", "STGDAT12.BIN"):
            p = os.path.join(SAVE, nm)
            if os.path.isfile(p):
                v = struct.unpack_from("<I", open(p, "rb").read(8), 4)[0]
                if v != 0x0300018B:
                    v25d.append((nm, "%08x" % v))
        check("save: 01,04,12 con version 0300025d", v25d == [("STGDAT01.BIN", "0300025d"),
                                                             ("STGDAT04.BIN", "0300025d"),
                                                             ("STGDAT12.BIN", "0300025d")],
              str(v25d))
    else:
        print("AVISO  no esta el save %s (no se comprueban los STGDAT)" % SAVE)

    print("\nRESUMEN: %d OK, %d FALLO" % (ok, fallo))
    return 0 if fallo == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
