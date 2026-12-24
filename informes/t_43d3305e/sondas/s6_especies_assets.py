#!/usr/bin/env python3
"""Sonda 6 (solo lectura, 3.0.0): especies del DLC 1 -> forma -> pkg -> modelo -> ktid -> g1t -> icono.

Mide:
  A) campo de grupo de #1654 (+8, u8) por fila de la tabla de nombres de especie #5216:
     valores 1 (base), 9 (Jirachi), 10 (61 filas), 11 (23 filas), 0 (5 variantes Doduo/Dodrio).
  B) tabla de definiciones #1147: campo +0x10E (u16) con los mismos grupos; cuenta y
     correspondencia con A (group 10: 61 especies / 61 formas; group 11: 23 especies / 25 formas).
  C) cadena de assets de TODAS las formas de los grupos 10 y 11: pkg (#521) -> kth ->
     cargador -> modelo (0xd40b3c8f) -> g1m -> texstate -> ktid -> g1t (entrada .fdata,
     dimensiones, formato, mips).
  D) iconos: censo de las tablas texinfo `icon_poke_%05d_*` y `icon_poke_uni_%05d_*`
     de los 31 .fdata; el numero es el que lleva el nombre del paquete PM<NNNNN>_*.

Uso:
    export PKP_ROMFS="C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
    python3 informes/t_43d3305e/sondas/s6_especies_assets.py [--romfs R] [--sin-ev] [--limite N]

Salida literal por pantalla; con --sin-ev no escribe el fichero de evidencia.
Sin texto del juego salvo nombres de especie y nombres de paquete/sprites (identificadores).
"""
import os
import struct
import sys
from collections import Counter

KIT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))

from pokopia import fdata, g1t as g1t_mod  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import textpool  # noqa: E402
import personajes as P  # noqa: E402

T_TEXINFO = 0xF20DE437
T_G1T = 0xAFBEC60C
T_KTID = 0x8E39AA37
T_MODEL = 0xD40B3C8F
T_G1M = 0x563BDEF1

OUT = []
MOSTRAR = True


def p(s=""):
    OUT.append(s)
    if MOSTRAR:
        print(s)


def carga(args):
    romfs = os.environ.get("PKP_ROMFS", r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
    sin_ev = False
    limite = 0
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--romfs":
            romfs = args[i + 1]
            i += 2
        elif a == "--sin-ev":
            sin_ev = True
            i += 1
        elif a == "--limite":
            limite = int(args[i + 1])
            i += 2
        else:
            raise SystemExit("opcion desconocida: %s" % a)
    return romfs, sin_ev, limite


def texinfo_censo(romfs):
    """{nombre_sprite: (fichero, hash_texinfo, hash_g1t_previo)} de los 31 .fdata."""
    out = {}
    dups = []
    files = sorted(fdata.find_fdata(romfs))
    n_tab = 0
    for fp in files:
        ents = list(fdata.iter_entries(fp))
        base = os.path.basename(fp)
        for k, e in enumerate(ents):
            if e.type_ktid != T_TEXINFO:
                continue
            n_tab += 1
            d = fdata.read_entry_from(fp, e)
            if len(d) < 4:
                continue
            n = struct.unpack_from("<I", d, 0)[0]
            if 4 + 104 * n != len(d):
                continue
            prev = ents[k - 1] if k else None
            prev_g1t = prev.name_hash if (prev is not None and prev.type_ktid == T_G1T) else None
            for j in range(n):
                nm = d[4 + 104 * j:4 + 104 * j + 64].split(b"\0")[0].decode("ascii", "replace")
                reg = (base, e.name_hash, prev_g1t, fp, prev)
                if nm in out and out[nm][:3] != reg[:3]:
                    dups.append(nm)
                out[nm] = reg
    return out, n_tab, len(files), dups


def main(argv):
    romfs, sin_ev, limite = carga(argv)
    p("== s6 especies DLC1 -> modelo/ktid/g1t/icono (solo lectura) ==")
    p("romfs: %s" % romfs)

    idx = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    bd = ktgl.read_file(os.path.join(romfs, "LD_C0_R.BIN"))
    p("contenedor: %d entradas" % len(idx))

    def pay(i):
        return ktgl.unpack_entry(bd, idx[i], i)

    # -------- A) tabla de nombres de especie + campo de grupo de #1654
    tp = textpool.es_tabla(pay(5216), 5216)
    ss = tp.slots(pay(5216))
    p("A) nombres de especie ES #5216: count=%d no_vacias=%d" % (tp.count, sum(1 for s in ss if s)))
    b1654 = pay(1654)
    c1654, v1654 = struct.unpack_from("<II", b1654, 0)
    st1654 = (len(b1654) - 64) // c1654
    p("   #1654: count=%d version=%d stride=%d (len %d)" % (c1654, v1654, st1654, len(b1654)))
    grupos = {}
    for r in range(1024):
        grupos.setdefault(b1654[64 + r * st1654 + 8], []).append(r)
    for g in sorted(grupos):
        filas = grupos[g]
        con_nombre = [r for r in filas if ss[r]]
        p("   grupo +8=%-2d filas=%-3d con_nombre=%-3d  (filas con nombre: %s%s)"
          % (g, len(filas), len(con_nombre), con_nombre[:12], " ..." if len(con_nombre) > 12 else ""))
    g10 = [r for r in grupos.get(10, []) if ss[r]]
    g11 = [r for r in grupos.get(11, []) if ss[r]]
    p("   grupo 10: %d especies con nombre; grupo 11: %d" % (len(g10), len(g11)))
    for nombre, filas in (("10", g10), ("11", g11)):
        p("   nombres ES grupo %s: %s" % (nombre, ", ".join("%d=%s" % (r, ss[r].decode("utf-8", "replace")) for r in filas)))

    # -------- B) tabla de definiciones de forma #1147
    defs = P.tabla_definiciones(romfs)
    if not defs:
        p("FALLO: no se encontro la tabla de definiciones (#1147)")
        return 1
    ti, stride, tb = defs[0]
    p("B) definiciones de forma: entrada #%d stride=%d count=%d version=%d"
      % (ti, stride, struct.unpack_from("<I", tb, 0)[0], struct.unpack_from("<I", tb, 4)[0]))
    fgrupos = {}
    for f in range(1, 1001):
        off = 64 + f * stride
        pkg = struct.unpack_from("<H", tb, off + 0xD4)[0]
        grp = struct.unpack_from("<H", tb, off + 0x10E)[0]
        fgrupos.setdefault(grp, []).append((f, pkg))
    for g in sorted(fgrupos):
        p("   formas grupo %-2d: %d" % (g, len(fgrupos[g])))
    p("   grupos: 10->%d formas, 11->%d formas (especies: 10->%d, 11->%d)"
      % (len(fgrupos.get(10, [])), len(fgrupos.get(11, [])), len(g10), len(g11)))

    # -------- C) cadena de assets de las formas de los grupos 10 y 11
    p("C) cadena forma -> pkg -> modelo -> ktid -> g1t (grupos 10 y 11)")
    pidx, pkgs = P.tabla_paquetes(romfs)
    p("   tabla de paquetes #%d: %d filas con nombre" % (pidx, sum(1 for s in pkgs if s)))
    kod = P.Kod(romfs)
    kod.tipos()
    p("   kidsobjdb escaneados: %d entradas, %d oids" % (kod.leidos, len(kod.por_oid)))
    cargador = P.cargar_cargador_paquetes(kod)
    fmap = P.indice_fdata(romfs)
    p("   entradas .fdata indexadas: %d" % len(fmap))

    formas = [(g, f, pkg) for g in (10, 11) for f, pkg in fgrupos.get(g, [])]
    if limite:
        formas = formas[:limite]
    resumen = Counter()
    dices = []
    sin_modelo = []
    for g, f, pkg in formas:
        r = P.resolver_forma(romfs, f, defs=defs, pkgtab=(pidx, pkgs), kod=kod, cargador=cargador)
        nombre = r.get("nombre") or ""
        diz = None
        if len(nombre) >= 7 and nombre.startswith("PM") and nombre[2:7].isdigit():
            diz = int(nombre[2:7])
            dices.append((g, f, diz, nombre))
        if r.get("err") or not r.get("model_oid"):
            sin_modelo.append((g, f, pkg, nombre, r.get("err")))
            resumen["forma_sin_modelo"] += 1
            p("   [FALLO] g%d form %d pkg %d %s err=%s" % (g, f, pkg, nombre, r.get("err")))
            continue
        cad = P.cadena(romfs, r["model_oid"], kod=kod, fmap=fmap, verbose=False)
        if cad is None:
            sin_modelo.append((g, f, pkg, nombre, "cadena_none"))
            resumen["sin_cadena"] += 1
            continue
        g1ts = cad.get("g1t", [])
        resumen["formas"] += 1
        resumen["modelo"] += 1
        if cad.get("g1m") and (T_G1M, cad["g1m"]) in fmap:
            resumen["g1m"] += 1
        if cad.get("ktid") and (T_KTID, cad["ktid"]) in fmap:
            resumen["ktid"] += 1
        resumen["pares"] += cad.get("pares", 0)
        resumen["pares_sin_g1t"] += cad.get("pares", 0) - len(g1ts)
        resumen["g1t"] += len(g1ts)
        resumen["g1t_distintos"] += len({x["g1t"] for x in g1ts})
        reales = [x for x in g1ts if x["ancho"] > 1 or x["alto"] > 1]
        resumen["g1t_reales"] += len(reales)
        ficheros = sorted({x["archivo"] for x in g1ts})
        p("   g%-2d form %-3d pkg %-3d %-26s idx=%-4s model=0x%08x g1m=0x%08x ktid=0x%08x pares=%-2d g1t=%-2d (reales %-2d) %s"
          % (g, f, pkg, nombre, r.get("idx"), r["model_oid"], cad.get("g1m") or 0,
             cad.get("ktid") or 0, cad.get("pares", 0), len(g1ts), len(reales),
             ",".join(ficheros)))
    p("   RESUMEN formas=%d con_modelo=%d g1m=%d ktid=%d pares=%d pares_sin_g1t=%d g1t=%d distintos=%d reales(>1px)=%d sin_modelo=%s"
      % (resumen["formas"], resumen["modelo"], resumen["g1m"], resumen["ktid"], resumen["pares"],
         resumen["pares_sin_g1t"], resumen["g1t"], resumen["g1t_distintos"], resumen["g1t_reales"],
         sin_modelo))
    p("   dex distintos en nombres de paquete (grupos 10/11): %d" % len({d[2] for d in dices}))
    if not dices:
        dices = [(g, 0, int(n[2:7]), n) for g, f, pkg in formas for n in [pkgs[pkg] or ""]
                 if len(n) >= 7 and n.startswith("PM") and n[2:7].isdigit()]

    # -------- D) iconos
    p("D) iconos de especie en los 31 .fdata (tablas texinfo icon_poke*)")
    iconos, n_tab, n_files, dups = texinfo_censo(romfs)
    p("   texinfo: %d tablas en %d .fdata; nombres de sprite indexados: %d; duplicados: %d"
      % (n_tab, n_files, len(iconos), len(dups)))
    icon_poke = {k: v for k, v in iconos.items() if k.startswith("icon_poke")}
    p("   sprites icon_poke*: %d" % len(icon_poke))
    encontrados = 0
    con_uni = 0
    sin_icono = []
    for g, f, diz, nombre in sorted(dices, key=lambda x: (x[0], x[2], x[1])):
        nm = "icon_poke_%04d_00_00_00" % diz
        nmu = "icon_poke_uni_%04d_00_00_00" % diz
        reg = iconos.get(nm)
        regu = iconos.get(nmu)
        if reg:
            encontrados += 1
        if regu:
            con_uni += 1
        if not reg:
            sin_icono.append((g, f, diz, nombre))
            continue
        base, thash, ghash, fp, ge = reg
        det = ""
        if ge is not None:
            gb = fdata.read_entry_from(fp, ge)
            gf = g1t_mod.parse(gb)
            t0 = gf.textures[0]
            det = "%s %dx%d %s mips=%d usz=%d" % (os.path.basename(fp), t0.width, t0.height,
                                                  t0.format.name, t0.mip_count, ge.uncompressed_size)
        detu = ""
        if regu is not None:
            baseu, thash_u, ghash_u, fpu, geu = regu
            if geu is not None:
                gbu = fdata.read_entry_from(fpu, geu)
                gfu = g1t_mod.parse(gbu)
                tu = gfu.textures[0]
                detu = "%s %dx%d %s mips=%d usz=%d" % (os.path.basename(fpu), tu.width, tu.height,
                                                      tu.format.name, tu.mip_count, geu.uncompressed_size)
        p("   g%-2d form %-3d dex %04d %-26s %s texinfo=0x%08x g1t=0x%08x %s | uni=0x%s %s"
          % (g, f, diz, nombre, nm, thash, ghash or 0, det,
             ("%08x" % regu[1]) if regu else "-", detu))
    p("   RESUMEN iconos: dex con icon_poke_%04d=%d de %d; con icon_poke_uni=%d; sin icono=%s"
      % (0, encontrados, len(dices), con_uni, sin_icono))
    # control: iconos de especies base conocidas
    for diz_c, nom_c in ((25, "Pikachu"), (130, "Gyarados"), (133, "Eevee")):
        a = iconos.get("icon_poke_%04d_00_00_00" % diz_c)
        b = iconos.get("icon_poke_uni_%04d_00_00_00" % diz_c)
        p("   control base dex %04d %-8s icon_poke=%s uni=%s"
          % (diz_c, nom_c, hex(a[1]) if a else None, hex(b[1]) if b else None))
    p("== fin s6 ==")

    if not sin_ev:
        dst = os.path.join(KIT, "informes", "t_43d3305e", "evidencia", "s6_especies_assets.txt")
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(OUT) + "\n")
        if MOSTRAR:
            print("->", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
