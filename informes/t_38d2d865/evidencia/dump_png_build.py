#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PNG (mip0) de los 5 g1t del mod construido, leidos del payload del .fdata."""
import os, sys
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
import probe

HASHES = [0x68f55f96, 0x255da9c0, 0xfd33cf35, 0xb99c195f, 0xb25fcecf]
fdata_path, out, tag = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
for h in HASHES:
    rgba, _, _ = probe.mip0_rgba(probe.read_g1t(fdata_path, h)[0])
    ruta = os.path.join(out, "%s_%s_%08x.png" % (tag, "mat0" if h in (0x68f55f96, 0x255da9c0) else ("mat1" if h in (0xfd33cf35, 0xb99c195f) else "sombra"), h))
    with open(ruta, "wb") as fh:
        fh.write(probe.textures.png_encode(rgba))
    print("escrito", ruta)
