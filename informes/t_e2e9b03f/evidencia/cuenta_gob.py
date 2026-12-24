"""Cuenta las texturas G1T de un .fdata del dump 3.0.0 y separa las que el
payload guarda en orden GOB con relleno (almacen == tiled_size > mip0_size) de
las que caben exactas. Solo lectura.

Uso: python cuenta_gob.py [<ruta al .fdata>]
Por defecto: motor_asset_re/KIDS_PLATFORM_OUNCE/0x00011c54.fdata del dump 3.0.0.
"""
import os
import sys

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit/build/t_e2e9b03f/pylib")
from pokopia import fdata, g1t

T_G1T = 0xAFBEC60C
ROM = os.environ.get("PKP_ROMFS", r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
RUTA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    ROM, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x00011c54.fdata")

total = 0
por_fmt = {}
relleno = []
gob_exacto = 0
with open(RUTA, "rb") as fh:
    for e in fdata.iter_entries(RUTA):
        if e.type_ktid != T_G1T:
            continue
        blob = fdata.read_entry(fh, e)
        if blob[:4] != b"GT1G":
            continue
        doc = g1t.parse(blob)
        for t in doc.textures:
            if t.truncated:
                continue
            total += 1
            por_fmt[t.format.name] = por_fmt.get(t.format.name, 0) + 1
            almacen = t.mip0_store_size
            tiled = g1t.tiled_size(t.width, t.height, t.format)
            if almacen == tiled > t.mip0_size:
                relleno.append((e.name_hash, t.index, t.format, t.width, t.height,
                                t.mip0_size, almacen))
            else:
                gob_exacto += 1

print("fichero: %s" % os.path.relpath(RUTA, ROM).replace("\\", "/"))
print("texturas totales: %d, no-GOB-exactas: %d" % (total, len(relleno)))
print("formatos:", ", ".join("%s %d" % kv for kv in sorted(por_fmt.items())))
print("gob exacto (mip0_store_size == tiled_size == mip0_size): %d" % gob_exacto)
print("relleno GOB (mip0_store_size == tiled_size > mip0_size): %d" % len(relleno))
ident = 0
for nh, ti, fmt, w, h, util, alm in relleno:
    mapa = g1t.tile_map(w, h, fmt, almacen=alm)
    es_ident = mapa == list(range(w * h))
    ident += int(es_ident)
    print("  g1t 0x%08x tex %d %s %dx%d util %d almacen %d identidad %s"
          % (nh, ti, fmt.name, w, h, util, alm, es_ident))
print("no-GOB-exactas con tile_map identidad (deberian ser 0): %d" % ident)
