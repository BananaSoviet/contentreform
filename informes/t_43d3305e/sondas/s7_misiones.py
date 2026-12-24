#!/usr/bin/env python3
"""Sonda 7 (solo lectura, 3.0.0): misiones/peticiones del DLC 1 y kidstask.

Mide:
  A) Tabla de definicion de peticiones (2.0.1a = #65; 3.0.0 = #70): geometria, filas con
     id propio, raices, hijos, grupos del u16 +6 y recuentos por campo. Anclas documentadas
     en C:/proyectos/cerebro/wiki/pokopia/peticiones-grafo-de-datos.md (2.0.1a: #65, 652
     filas con id, 580 raices, 1201 filas, +6 con 470x325/466x259/467x60/468x7/0x1).
  B) Las 18 tablas de texto de peticiones en 3.0.0 (#2412-#2429: 9 idiomas x 2 variantes)
     via pokopia.tables.textpool.es_tabla. Se identifican #2426 (titulos ES, 686 filas) y
     #2417 (descripciones ES, 614 filas) por su contenido, sin volcar texto salvo --mostrar.
  C) Filas candidatas del DLC 1 (buceo/perlas/fondo del mar/Isla Ensueño) en #2417/#2426 y
     sus campos en #70; y apariciones literales de "Cuenca Coralina" en todo el contenedor.
  D) Campos de mision en rodata de main 3.0.0 (nombres de campo, no texto de juego).
  E) kidstask con kidstypeinfodb.yml (c:/Proyectos/dev/pokopia-tools/build/t_2097af8d):
     tipos resueltos de los 33 nodos.

Uso:
  export PKP_ROMFS="C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
  python3 informes/t_43d3305e/sondas/s7_misiones.py [--romfs R] [--mostrar] [--sin-ev]

Sin --mostrar no imprime ni guarda texto del juego: solo ids, filas, digests y recuentos.
"""
import hashlib
import os
import re
import struct
import sys
from collections import Counter

KIT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, KIT)

from pokopia import kidstask  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import textpool  # noqa: E402

YML_TIPOS = r"C:/Proyectos/dev/pokopia-tools/build/t_2097af8d/kidstypeinfodb.yml"
ID_DEF = 70
TXT = (2412, 2429)
FICHERO_TIT_ES = 2426
FICHERO_DESC_ES = 2417
FICHERO_NOM_ES = 5216

OUT = []
MOSTRAR_TEXTO = False


def p(s=""):
    OUT.append(s)
    print(s)


def carga(args):
    romfs = os.environ.get("PKP_ROMFS", r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
    sin_ev = False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--romfs":
            romfs = args[i + 1]
            i += 2
        elif a == "--sin-ev":
            sin_ev = True
            i += 1
        elif a == "--mostrar":
            global MOSTRAR_TEXTO
            MOSTRAR_TEXTO = True
            i += 1
        else:
            raise SystemExit("opcion desconocida: %s" % a)
    return romfs, sin_ev


def slots(b, i):
    t = textpool.es_tabla(b, i)
    if t is None:
        return None
    sl = t.slots(b)
    return [(sl[r] or b"").decode("utf-8", "replace") for r in range(t.count)]


def main(argv):
    romfs, sin_ev = carga(argv)
    p("== s7 misiones/peticiones DLC1 + kidstask (solo lectura) ==")
    p("romfs: %s" % romfs)
    idx = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    bd = ktgl.read_file(os.path.join(romfs, "LD_C0_R.BIN"))
    p("contenedor: %d entradas" % len(idx))

    def pay(i):
        return ktgl.unpack_entry(bd, idx[i], i)

    # -------- A) definicion de peticiones (2.0.1a #65 -> 3.0.0 #70)
    tb = pay(ID_DEF)
    cnt, ver = struct.unpack_from("<II", tb, 0)
    stride = (len(tb) - 64) // cnt
    p("A) definicion de peticiones: entrada #%d count=%d version=%d len=%d stride=%d" % (ID_DEF, cnt, ver, len(tb), stride))
    defs = [tb[64 + r * stride:64 + (r + 1) * stride] for r in range(cnt)]

    def u16(r, off):
        return struct.unpack_from("<H", defs[r], off)[0]

    propios = [r for r in range(cnt) if u16(r, 18) != 0]
    raices = [r for r in propios if u16(r, 12) == u16(r, 18)]
    hijos = [r for r in propios if u16(r, 12) != u16(r, 18)]
    p("   filas con id propio (+18!=0): %d ; raices (+12==+18): %d ; hijos: %d" % (len(propios), len(raices), len(hijos)))
    g6 = Counter(u16(r, 6) for r in range(cnt))
    p("   u16 +6: %s" % dict(sorted(g6.items())))
    g6_prop = Counter(u16(r, 6) for r in propios)
    p("   u16 +6 solo filas con id propio: %s" % dict(sorted(g6_prop.items())))
    for col, tipo, ancho in ((0, "B", 1), (2, "H", 2), (4, "B", 1), (11, "B", 1), (20, "H", 2)):
        c = Counter()
        for r in range(cnt):
            c[defs[r][col] if ancho == 1 else struct.unpack_from("<H", defs[r], col)[0]] += 1
        p("   +%-2d (%s): %d valores distintos, top %s" % (col, tipo, len(c), c.most_common(6)))
    # arbol: cuantos hijos por raiz
    raiz_de = {r: (r if u16(r, 12) == u16(r, 18) else u16(r, 12)) for r in propios}
    cadenas = Counter(raiz_de[r] for r in hijos)
    p("   raices con hijos: %s" % dict(cadenas.most_common()))
    p("   NOTA: 2.0.1a documentado en peticiones-grafo-de-datos.md: #65 count=1201 ver=3, 652 con id, 580 raices, 72 hijos en 4 raices (31+21+11+9), +6: 470x325/466x259/467x60/468x7/0x1")

    # -------- B) 18 tablas de texto
    p("B) tablas de texto de peticiones en 3.0.0 (#%d-#%d, idiomas x variantes)" % TXT)
    textos = {}
    for i in range(TXT[0], TXT[1] + 1):
        b = pay(i)
        c, v = struct.unpack_from("<II", b, 0)
        sl = slots(b, i)
        nc = sum(1 for s in sl if s)
        textos[i] = (c, v, len(b), nc, sl)
        p("   #%d count=%d version=%d len=%d no_vacias=%d" % (i, c, v, len(b), nc))
    p("   #%d (titulos ES) no_vacias=%d ; #%d (desc ES) no_vacias=%d ; filas con id propio en #%d=%d ; raices=%d"
      % (FICHERO_TIT_ES, textos[FICHERO_TIT_ES][3], FICHERO_DESC_ES, textos[FICHERO_DESC_ES][3], ID_DEF, len(propios), len(raices)))
    p("   (2.0.1a: 18 tablas #2233-#2250, count=1201, version=2; 1.195 desc ES con texto segun la ficha del vault)")

    # -------- C) claves y filas candidatas del DLC 1
    p("C) claves en las 18 tablas de texto y filas candidatas del DLC 1")
    CLAVES = ["Cuenca", "Coralina", "coral", "Coral", "buce", "Buce", "fondo del mar", "bajo el mar",
              "limpiar perlas", "Drifloon", "Isla Ensueño", "Islas Ensueño", "remolinos relucientes"]
    for k in CLAVES:
        tot_tab = []
        for i in range(TXT[0], TXT[1] + 1):
            rows = [r for r, s in enumerate(textos[i][4]) if s and k in s]
            if rows:
                tot_tab.append((i, len(rows)))
        p("   clave %-22s tablas=%d filas=%d %s" % (repr(k), len(tot_tab), sum(n for _, n in tot_tab), tot_tab[:6]))
    # filas candidatas en ES
    tit = textos[FICHERO_TIT_ES][4]
    des = textos[FICHERO_DESC_ES][4]
    cand = []
    for r, s in enumerate(des):
        if s and any(k in s for k in ("fondo del mar", "bajo el mar", "limpiar perlas", "Isla Ensueño", "remolinos relucientes")):
            cand.append(r)
    p("   filas ES desc candidatas (%s): %s" % (FICHERO_DESC_ES, cand))
    for r in cand:
        o = 64 + r * stride
        v0 = tb[o]
        v2 = u16(r, 2)
        v4 = tb[o + 4]
        v6 = u16(r, 6)
        v12 = u16(r, 12)
        v18 = u16(r, 18)
        v14 = u16(r, 14)
        p("   r%-4d def: +0=%d +2=%d +4=%d +6=%d +12=%d +14=%d +18=%d | md5_tit=%s md5_desc=%s"
          % (r, v0, v2, v4, v6, v12, v14, v18,
             hashlib.md5(tit[r].encode("utf-8")).hexdigest()[:12],
             hashlib.md5(des[r].encode("utf-8")).hexdigest()[:12]))
        if MOSTRAR_TEXTO:
            p("        TITULO: %s" % tit[r].replace("\n", " "))
            p("        DESC:   %s" % des[r].replace("\n", " "))

    # barrido global de literales
    p("   barrido global (todas las entradas, solo lectura):")
    LIT = [b"Cuenca Coralina", b"Coralina", b"fondo del mar", b"bajo el mar", b"limpiar perlas", b"Rumbo a una Isla"]
    lit_hits = {k: [] for k in LIT}
    for i, e in enumerate(idx):
        if e.raw_size == 0 or e.raw_size > 3_000_000:
            continue
        try:
            b = pay(i)
        except Exception:
            continue
        for k in LIT:
            n = b.count(k)
            if n:
                lit_hits[k].append((i, n))
    for k in LIT:
        p("   literal %-22s tablas=%d total=%d %s" % (repr(k.decode("utf-8")), len(lit_hits[k]), sum(n for _, n in lit_hits[k]), lit_hits[k][:12]))

    # zonas: fila 5 = Cuenca Coralina en #5369
    bz = pay(5369)
    slz = slots(bz, 5369)
    p("   #5369 fila 5 nombre no vacio=%s md5=%s" % (bool(slz[5]), hashlib.md5(slz[5].encode("utf-8")).hexdigest()[:12]))
    if MOSTRAR_TEXTO:
        p("   #5369 r5: %s" % slz[5])

    # -------- D) campos de mision en rodata de main 3.0.0
    p("D) campos de mision en rodata de main 3.0.0")
    ro = os.path.join(KIT, "build", "t_308c246b", "nso300", "rodata.bin")
    if os.path.isfile(ro):
        t = open(ro, "rb").read()
        ss = sorted(set(m.group(0).decode("latin1") for m in re.finditer(rb"[A-Za-z_][A-Za-z0-9_\[\]\.]{4,}", t)))
        q = [s for s in ss if s.startswith("m_") and ("Quest" in s or "Request" in s)]
        p("   main rodata strings m_*Quest/Request: %d" % len(q))
        for s in q:
            p("     %s" % s)
        claves = [b"m_storyQuestDLC1History", b"m_storyQuestDLC2History", b"m_storyQuestDLC3History",
                  b"m_storyQuestHistory", b"m_GeneralQuestHistoryVer3.m_RequestId", b"m_contentsQuestSaveData"]
        for k in claves:
            p("   literal %-40s en rodata=%s" % (k.decode(), t.count(k)))
    else:
        p("   FALTA %s (main 3.0.0 no extraido en este workspace)" % ro)

    # -------- E) kidstask con tipos
    p("E) kidstask (motor) con %s" % YML_TIPOS)
    try:
        tipos, props = kidstask.cargar_nombres(YML_TIPOS)
        p("   YAML tipos=%d propiedades=%d" % (len(tipos), len(props)))
        datos, origen = kidstask.leer_de_romfs(romfs)
        kt = kidstask.parse(datos, origen)
        d = kt.as_dict(tipos=tipos, props=props)
        p("   fichero: %s (%d B)" % (origen, len(datos)))
        p("   nodos=%d aristas=%d propiedades=%d" % (len(d["nodos"]), len(d["aristas"]), sum(len(n["propiedades"]) for n in d["nodos"])))
        ct = Counter(n["tipo_nombre"] or "SIN_TIPO(0x0)" for n in d["nodos"])
        for k, v in ct.most_common():
            p("     %2d %s" % (v, k))
        # cuantos nodos tienen propiedades con pinta de peticion (Request/Task/text id)
        sospechosos = [n["indice"] for n in d["nodos"] for pr in n["propiedades"]
                       if ("Request" in (pr.get("nombre") or "")) or ("Quest" in (pr.get("nombre") or "")) or ("Task" in (pr.get("nombre") or ""))]
        p("   propiedades con Request/Quest/Task en el nombre: %s" % sorted(set(sospechosos)))
    except Exception as e:
        p("   FALLO kidstask: %r" % (e,))

    p("== fin s7 ==")
    if not sin_ev:
        dst = os.path.join(KIT, "informes", "t_43d3305e", "evidencia", "s7_misiones.txt")
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(OUT) + "\n")
        print("->", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
