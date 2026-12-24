"""Parchea de verdad las 17 texturas con relleno GOB de 0x00011c54.fdata con
`area_edit.apply_image_patch` (mismo camino que `[[edit_image]]`) y comprueba
que la relectura cuadra. Antes del arreglo `tile_map` caia a orden de filas en
estas 17 y `apply` escribia en el hueco equivocado. Solo lectura del dump.

En las texturas con alto >= 32 el parche va en y=24 (bloques 6 y 7), donde el
mapa GOB ya no coincide con el orden de filas: en BC7 4x128, bloques 6 y 7 del
orden de filas son los 10 y 11 del GOB.

Uso: python gob-17-parche.py
"""
import io
import os
import sys

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit/build/t_e2e9b03f/pylib")
from PIL import Image

from pokopia import fdata, g1t
from pokopia.mod import area_edit

T_G1T = 0xAFBEC60C
ROM = os.environ.get("PKP_ROMFS", r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
RUTA = os.path.join(ROM, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x00011c54.fdata")


def png_solido(w, h):
    buf = io.BytesIO()
    Image.new("RGBA", (w, h), (255, 0, 255, 255)).save(buf, format="PNG")
    return buf.getvalue()


vistos = 0
fallos = 0
gob_distinto = 0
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
            tiled = g1t.tiled_size(t.width, t.height, t.format)
            if not (t.mip0_store_size == tiled > t.mip0_size):
                continue
            vistos += 1
            w = min(4, t.width)
            y = 24 if t.height >= 32 else 0
            h = min(8, t.height - y)
            origen = area_edit.Area(0, 0, w, h)
            destino = area_edit.Area(0, y, w, h)
            try:
                salida = area_edit.apply_image_patch(
                    blob, t.index, png_solido(w, h), origen, destino, "Replace")
            except Exception as ex:
                fallos += 1
                print("  g1t 0x%08x tex %d %dx%d %s FALLO: %s"
                      % (e.name_hash, t.index, t.width, t.height, t.format.name, ex))
                continue
            d2 = g1t.parse(salida)
            t2 = d2.textures[t.index]
            orig = doc.payload(t)[:t.mip0_store_size]
            new = d2.payload(t2)[:t.mip0_store_size]
            distintos = [i for i, (a, b) in enumerate(zip(orig, new)) if a != b]
            mapa = g1t.tile_map(t.width, t.height, t.format, almacen=t.mip0_store_size)
            bw = max(1, (t.width + 3) // 4)
            b0 = (y // 4) * bw                       # bloque del orden de filas
            fila_gob = mapa[b0] if b0 < len(mapa) else -1
            if fila_gob != b0:
                gob_distinto += 1
            print("  g1t 0x%08x tex %d %dx%d %s almacen %d | parche y=%d h=%d | "
                  "bytes distintos %d (offsets %d..%d) | bloque fila %d -> GOB %d"
                  % (e.name_hash, t.index, t.width, t.height, t.format.name,
                     t.mip0_store_size, y, h, len(distintos), distintos[0],
                     distintos[-1], b0, fila_gob))
            assert d2.payload(t2)[t.mip0_store_size:] == doc.payload(t)[t.mip0_store_size:]

print("texturas con relleno GOB parcheadas: %d, fallos: %d, con bloque GOB != fila: %d"
      % (vistos, fallos, gob_distinto))
sys.exit(1 if fallos else 0)
