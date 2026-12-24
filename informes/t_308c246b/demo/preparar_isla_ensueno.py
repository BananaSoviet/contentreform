# -*- coding: utf-8 -*-
"""Prepara la prueba de falsacion de la ruta Isla Ensueno (stage 0xb) en build/t_308c246b.

Que hace (todo en frio, en copias; el save origen se lee y NO se toca):
  1. Copia la pagina G00 del save 3.0.0 del banco a build/t_308c246b/isla-ensueno/banco-copia/G00
     (CMNDAT.BIN, SCSHDAT.BIN y los STGDATnn.BIN que existan).
  2. Escribe en esa COPIA un STGDAT11.BIN (stage 0xb = isla ensueno) clonado de STGDAT02.BIN con
     una celda propia marcada (misma marca que la demo de Fila 11).
  3. Verifica roundtrip de lectura de la zona 11 escrita y que el save origen no ha cambiado.

Prediccion falsable (ver INFORME.md, frente isla ensueno): el juego genera la rejilla del
stage 0xb en codigo a partir del seed del dia (0x163de0 -> 0x164120 -> 0x168440 -> 0x16ff20) y
no persiste STGDAT11 en ningun save medido; por tanto al viajar a una isla ensueno con esta copia
del save NO debe verse la rejilla inyectada. Si se viera, la prediccion cae y la ruta esta viva.

uso: python informes/t_308c246b/demo/preparar_isla_ensueno.py
"""
import hashlib
import os
import shutil
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
SAVE_SRC = r"C:/Games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341/G00"
ZONA_BASE = os.path.join(SAVE_SRC, "STGDAT02.BIN")
WORK = os.path.join(KIT, "build", "t_308c246b", "isla-ensueno")
COPIA = os.path.join(WORK, "banco-copia", "G00")
EVID = os.path.join(KIT, "informes", "t_308c246b", "evidencia")

sys.path.insert(0, KIT)
from pokopia.save import mapgrid  # noqa: E402


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    os.makedirs(WORK, exist_ok=True)
    if os.path.isdir(COPIA):
        shutil.rmtree(COPIA)
    os.makedirs(COPIA)

    origen_sha = {f: sha256(os.path.join(SAVE_SRC, f)) for f in sorted(os.listdir(SAVE_SRC))}
    for f in origen_sha:
        shutil.copy2(os.path.join(SAVE_SRC, f), os.path.join(COPIA, f))

    # zona 11 = clon de STGDAT02 con una celda propia (marca)
    z = mapgrid.ZoneGrid.open(ZONA_BASE, page="banco")
    payload = bytearray(z.payload)
    cmap = struct.unpack_from("<4096H", z.payload, mapgrid.CHUNK_MAP)
    idx = next(i for i, s in enumerate(cmap) if s != 0xFFFF)
    slot = cmap[idx]
    cz, cx = divmod(idx, 64)
    chunk = z.payload[mapgrid.GRID + slot * mapgrid.CHUNK_BYTES:
                      mapgrid.GRID + (slot + 1) * mapgrid.CHUNK_BYTES]
    local = next(li for li in range(mapgrid.CHUNK_CELLS - 1, -1, -1)
                 if chunk[li * 3:li * 3 + 3] != b"\0\0\0")
    top_y = local >> 10
    lz = (local >> 5) & 31
    lx = local & 31
    x, zc = cx * 32 + lx, cz * 32 + lz
    top_id = int.from_bytes(chunk[local * 3:local * 3 + 3], "little")
    assert top_y + 8 < 128 and z.get_cell(x, top_y + 8, zc) == 0
    off = z.cell_offset(x, top_y + 8, zc)
    payload[off:off + 3] = int(top_id).to_bytes(3, "little")
    dst = os.path.join(COPIA, "STGDAT11.BIN")
    res = mapgrid.write_zone(z, bytes(payload), dst, dry_run=False, level=1)
    z2 = mapgrid.ZoneGrid.open(dst, page="banco")
    marca = z2.get_cell(x, top_y + 8, zc)

    origen_sha_post = {f: sha256(os.path.join(SAVE_SRC, f)) for f in origen_sha}
    huella_copia = {f: sha256(os.path.join(COPIA, f)) for f in sorted(os.listdir(COPIA))}

    lines = [
        "prueba isla ensueno (stage 0xb) — falsacion en frio",
        "origen (solo lectura): %s" % SAVE_SRC,
        "origen sha256 antes = despues: %s" % (origen_sha == origen_sha_post),
        "copia: %s" % COPIA,
        "zonas en la copia: %s" % sorted(f for f in huella_copia if f.startswith("STGDAT")),
        "STGDAT11.BIN escrito: %s  md5=%s  roundtrip=%s  wrote=%s  bytes=%d" % (
            dst, res.md5_after, res.roundtrip_ok, res.wrote, os.path.getsize(dst)),
        "celda propia en la zona 11: (%d,%d,%d) = %d (suelo en y=%d, id=%d)  [leida=%d]" % (
            x, top_y + 8, zc, top_id, top_y, top_id, marca),
        "huellas de la copia:",
    ]
    for f, h in huella_copia.items():
        lines.append("  %-14s %s" % (f, h))
    lines += [
        "",
        "PREDICCION: al viajar a una isla ensueno (peluche) con esta copia, la rejilla NO es la",
        "inyectada: el generador del stage 0xb (0x163de0..0x16ff20) la sintetiza del seed del dia.",
        "Si la isla mostrara la celda marcada -> la prediccion cae: ruta viva, medir load_mode.",
    ]
    os.makedirs(EVID, exist_ok=True)
    with open(os.path.join(EVID, "isla-ensueno-prueba.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
