#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PNG antes/despues de una receta sin construir el .pkmod (analizar + imagen)."""
import os, sys
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
import shinificar as S  # noqa: E402
from pokopia import fdata, g1t, textures  # noqa: E402


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", default=r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
    ap.add_argument("--receta", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    rec = S.cargar_receta(a.receta)
    roles = S.roles_de_receta(rec)
    rel = rec.get("fdata_mundo", S.REL_FDATA_MUNDO)
    src = os.path.join(a.romfs, *rel.split("/"))
    for h, rol in roles.items():
        e = fdata.find_entry(src, h)
        with open(src, "rb") as fh:
            datos = fdata.read_entry(fh, e)
        nuevo, _ = S.repintar_g1t(datos, rol["reglas"], exige_color=True)
        for nom, b in (("antes", datos), ("despues", nuevo)):
            gf = g1t.parse(b, source_name="x")
            t = gf.textures[0]
            off, w, hh, occ = t.mip_layout()[0]
            rgba = textures.decode_rgba(gf.payload(t)[off:off + occ], w, hh, t.format)
            ruta = os.path.join(a.out, "%s_%s_%08x.png" % (a.tag, nom, h))
            with open(ruta, "wb") as fo:
                fo.write(textures.png_encode(rgba))
            print("escrito", ruta)


if __name__ == "__main__":
    main()
