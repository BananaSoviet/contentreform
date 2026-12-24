#!/usr/bin/env python3
"""q12b (solo lectura, 3.0.0 y 2.0.1a): nombres de asset/textura relacionados con el
cesped marino y con pelo/ropa (peinados) en los bundles.

Fuentes de nombres legibles de assets del dump:
  A) tablas texinfo (type_ktid 0xF20DE437) de los 31 .fdata: nombres de sprite (64 B
     ASCII por registro). Censo de s6 de t_43d3305e (4.751 tablas, 10.033 nombres).
  B) tabla de nombres de paquete #521 (1024 filas, 610 con nombre no vacio):
     PM<NNNNN>_<ESPECIE>_.... El resto de entradas .fdata solo tienen name_hash u32.
Se acota a los bundles de g10 medidos en t_43d3305e §1.3.1:
  0xc884bce7.fdata (modelos, 58 formas con g1t), 0x0017d6e2.fdata y 0x00184b41.fdata (iconos).
Se repite el barrido de nombres texinfo en 2.0.1a y se listan los nombres NUEVOS de
3.0.0 con terminos de pelo/ropa/accesorio/foto.
No escribe nada. Solo lectura.
"""
from __future__ import annotations
import os, struct, sys
from collections import Counter, defaultdict

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import fdata
from pokopia.container import ktgl

ROM3 = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
ROM2 = os.environ.get("PKP_ROMFS_201", "C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs")
T_TEXINFO = 0xF20DE437
BUNDLES_G10 = {"0xc884bce7.fdata", "0x0017d6e2.fdata", "0x00184b41.fdata"}
TERMS = ["grass", "seabed", "sea_grass", "seagrass", "seaweed", "lawn", "turf", "cesped",
         "c\u00e9sped", "moss", "coral", "algae", "kelp", "weed"]
NEW_TERMS = ["hair", "characre", "cloth", "wear", "dress", "cap", "hat", "glasses", "ribbon",
             "makeup", "photo", "pose", "fashion", "nail", "bag", "shoes", "socks", "wig"]


def scan_texinfo(rom):
    names = {}
    n_tab = 0
    per_file = Counter()
    for fp in sorted(fdata.find_fdata(rom)):
        base = os.path.basename(fp)
        for e in fdata.iter_entries(fp):
            if e.type_ktid != T_TEXINFO:
                continue
            n_tab += 1
            d = fdata.read_entry_from(fp, e)
            if len(d) < 4:
                continue
            n = struct.unpack_from("<I", d, 0)[0]
            if 4 + 104 * n != len(d):
                continue
            for j in range(n):
                nm = d[4 + 104 * j:4 + 104 * j + 64].split(b"\0")[0].decode("ascii", "replace")
                if nm:
                    names.setdefault(nm, base)
                    per_file[base] += 1
    return names, n_tab, per_file


def main():
    print("== q12b nombres de asset/textura: cesped marino y pelo/ropa (3.0.0 vs 2.0.1a) ==")
    print("romfs 3.0.0:", ROM3)
    print("romfs 2.0.1a:", ROM2, "| existe:", os.path.isdir(ROM2))
    names, n_tab, per_file = scan_texinfo(ROM3)
    print("\nA) 3.0.0 tablas texinfo: %d; nombres de sprite distintos: %d" % (n_tab, len(names)))
    print("   por fichero (top 8): %s" % per_file.most_common(8))
    print("   bundles g10: %s" % {b: per_file.get(b, 0) for b in sorted(BUNDLES_G10)})
    for t in TERMS:
        hits = sorted((nm, base) for nm, base in names.items() if t in nm.lower())
        print("   termino %-9s nombres=%d (en bundles g10: %d) %s"
              % (t, len(hits), sum(1 for h in hits if h[1] in BUNDLES_G10), [(h[0], h[1]) for h in hits[:6]]))
    for t in ("icon_poke", "sea", "hair", "characre"):
        hits = sorted(nm for nm in names if t in nm.lower())
        print("   control %-9s nombres=%d %s" % (t, len(hits), hits[:4]))

    if os.path.isdir(ROM2):
        n2, t2, pf2 = scan_texinfo(ROM2)
        nuevos = sorted(set(names) - set(n2))
        print("\nD) 2.0.1a tablas texinfo: %d; nombres: %d; 3.0.0 solo: %d; 2.0.1a solo: %d"
              % (t2, len(n2), len(nuevos), len(set(n2) - set(names))))
        print("   nombres nuevos de 3.0.0 por fichero (top 8): %s"
              % Counter(names[x] for x in nuevos).most_common(8))
        for t in NEW_TERMS:
            hits = [x for x in nuevos if t in x.lower()]
            tot = sum(1 for x in names if t in x.lower())
            if hits or tot:
                print("   nuevo %-9s nuevos=%d (total 3.0.0: %d) %s" % (t, len(hits), tot, hits[:6]))
        hair_new = [x for x in nuevos if "hair" in x.lower()]
        print("   'hair' nuevos: %d %s" % (len(hair_new), hair_new[:12]))
        import re as _re
        cnt = Counter(_re.sub(r"\d+", "#", x) for x in nuevos)
        print("E) 971 nombres nuevos de 3.0.0 por prefijo (dígitos->#), top 30:")
        for k, v in cnt.most_common(30):
            ex = [x for x in nuevos if _re.sub(r"\d+", "#", x) == k]
            print("   %-34s %3d  %s .. %s" % (k, v, ex[0], ex[-1]))
        for pre in ("icon_characre_hair_", "icon_pc_hair_", "icon_characre_hat_", "icon_characre_bag_",
                    "icon_characre_shoes_", "icon_characre_upperbody_", "icon_characre_lowerbody_",
                    "icon_emote_", "still_tutorial_", "still_habitat_", "icon_photo_frame_"):
            old = sorted(x for x in n2 if x.startswith(pre))
            nw = sorted(x for x in nuevos if x.startswith(pre))
            print("   %-26s 2.0.1a=%4d %s  |  nuevos=%3d %s"
                  % (pre, len(old), (old[0], old[-1]) if old else (), len(nw), (nw[0], nw[-1]) if nw else ()))

    # B) tabla de nombres de paquete #521
    idx = ktgl.read_index(os.path.join(ROM3, "LI_C0_R.IDX"))
    bd = ktgl.read_file(os.path.join(ROM3, "LD_C0_R.BIN"))
    b = ktgl.unpack_entry(bd, idx[521], 521)
    cnt, ver = struct.unpack_from("<II", b, 0)
    pk = []
    for k in range(1024):
        off, fl = struct.unpack_from("<iI", b, 64 + 8 * k)
        if off:
            ini = 64 + 8 * k + off
            fin = b.find(b"\0", ini)
            s = b[ini:fin]
            if s:
                pk.append(s.decode("ascii", "replace"))
    print("\nB) tabla de paquetes #521: count=%d ver=%d, filas con nombre no vacio=%d (de 1024)"
          % (cnt, ver, len(pk)))
    for t in TERMS:
        hits = [nm for nm in pk if t in nm.lower()]
        print("   termino %-9s nombres=%d %s" % (t, len(hits), hits[:6]))
    print("\nC) resto de entradas .fdata: solo name_hash u32 (no hay nombre legible); 0 cadenas de asset")
    print("== fin q12b ==")


if __name__ == "__main__":
    main()
