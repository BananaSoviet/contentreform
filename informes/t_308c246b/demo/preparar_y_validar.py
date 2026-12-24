# -*- coding: utf-8 -*-
"""Prepara la demo de Fila 11 en build/t_308c246b (fuera del repo) y la valida en frio.

- Genera mapas/STGDAT06 a partir de una COPIA de STGDAT02.BIN 3.0.0 (solo lectura
  del save del banco), con una celda cambiada (marca propia).
- No toca dump, saves reales ni pkp.ini real (copia a build/t_308c246b).
- Ejecuta: mod validate, apply --dry-run, try --seco, pack, install, aoc-ini, uninstall.
"""
import json
import os
import shutil
import struct
import subprocess
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
PY = sys.executable
CONTAINER = r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
RECOMPIA = r"C:/Games/switch2/Recompia-0.25.5"
SAVE3 = r"C:/Games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341/G00/STGDAT02.BIN"
WORK = r"C:/Proyectos/dev/contentreform-kit/build/t_308c246b"
DEMO_SRC = os.path.join(KIT, "informes", "t_308c246b", "demo")
DEMO = os.path.join(WORK, "demo")
EVID = os.path.join(KIT, "informes", "t_308c246b", "evidencia")

sys.path.insert(0, KIT)
from pokopia.save import mapgrid  # noqa: E402


def run(args, *extra):
    cmd = [PY, os.path.join(KIT, "pkp.py")] + args + ["--json"] + list(extra)
    p = subprocess.run(cmd, cwd=KIT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return "$ pkp.py %s%s\n[exit %d]\n%s%s" % (
        " ".join(args), (" " + " ".join(extra)) if extra else "", p.returncode, p.stdout, p.stderr)


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(EVID, exist_ok=True)
    if os.path.isdir(DEMO):
        shutil.rmtree(DEMO)
    shutil.copytree(DEMO_SRC, DEMO)
    os.makedirs(os.path.join(DEMO, "mapas"), exist_ok=True)

    z = mapgrid.ZoneGrid.open(SAVE3, page="banco")
    payload = bytearray(z.payload)
    # marca propia: primer chunk asignado; ultima celda no-aire de su rejilla;
    # se copia su bloque 8 celdas por encima (si cabe y esta libre)
    cmap = struct.unpack_from("<4096H", z.payload, mapgrid.CHUNK_MAP)
    idx = next((i for i, s in enumerate(cmap) if s != 0xFFFF), None)
    assert idx is not None
    slot = cmap[idx]
    cz, cx = divmod(idx, 64)
    chunk = z.payload[mapgrid.GRID + slot * mapgrid.CHUNK_BYTES:
                      mapgrid.GRID + (slot + 1) * mapgrid.CHUNK_BYTES]
    local = None
    for li in range(mapgrid.CHUNK_CELLS - 1, -1, -1):
        if chunk[li * 3:li * 3 + 3] != b"\0\0\0":
            local = li
            break
    assert local is not None
    top_y = local >> 10
    lz = (local >> 5) & 31
    lx = local & 31
    x, zc = cx * 32 + lx, cz * 32 + lz
    top_id = int.from_bytes(chunk[local * 3:local * 3 + 3], "little")
    assert top_y + 8 < 128 and z.get_cell(x, top_y + 8, zc) == 0, (top_y, x, zc)
    off = z.cell_offset(x, top_y + 8, zc)
    payload[off:off + 3] = int(top_id).to_bytes(3, "little")
    res = mapgrid.write_zone(z, bytes(payload), os.path.join(DEMO, "mapas", "STGDAT06"),
                             dry_run=False, level=1)
    lines = [
        "zona origen (copia leida): %s" % SAVE3,
        "zona 3.0.0: %s  chunks=%d  grid_md5=%s" % (z.name, len(z.slots), z.grid_md5()),
        "celda propia: (%d,%d,%d) = %d (suelo en y=%d id=%d)" % (x, top_y + 8, zc, top_id, top_y, top_id),
        "STGDAT06 escrito: %s  md5=%s  roundtrip=%s  wrote=%s  bytes=%d" % (
            res.target, res.md5_after, res.roundtrip_ok, res.wrote, os.path.getsize(res.target)),
        "backup: %s" % res.backup,
        "",
    ]

    store = os.path.join(WORK, "store")
    out = os.path.join(WORK, "pkmod")
    ini_copy = os.path.join(WORK, "pkp-copia.ini")
    for pth in (store, out, ini_copy):
        if os.path.isdir(pth):
            shutil.rmtree(pth)
        elif os.path.isfile(pth):
            os.remove(pth)

    lines.append(run(["mod", "validate", DEMO], "--container", CONTAINER))
    lines.append(run(["mod", "apply", DEMO], "--container", CONTAINER, "--dry-run"))
    lines.append(run(["mod", "try", DEMO], "--container", CONTAINER, "--recompia", RECOMPIA, "--seco"))
    lines.append(run(["mod", "pack", DEMO], "--container", CONTAINER, "-o", out))
    pk = os.path.join(out, "aoc-indice2-demo-0.1.0.pkmod")
    if not os.path.isfile(pk):
        cands = [f for f in os.listdir(out) if f.endswith(".pkmod")] if os.path.isdir(out) else []
        lines.append("pkmod esperado no existe; candidatos: %s" % cands)
    lines.append(run(["mod", "install", pk], "--container", CONTAINER, "--overlay", store, "--crear", "--forzar"))
    aocdir = os.path.join(store, "aoc")
    lines.append(run(["mod", "aoc-ini", os.path.join(RECOMPIA, "pkp.ini")],
                     "--copia", ini_copy, "--aoc-dir", aocdir))
    if os.path.isfile(ini_copy):
        lines.append("--- copia ini (lineas con fs/aoc_dir/romfs) ---")
        for ln in open(ini_copy, encoding="utf-8", errors="replace").read().splitlines():
            if "aoc" in ln.lower() or ln.strip().startswith("[") or "romfs" in ln:
                lines.append("  " + ln)
    tree = []
    for dp, dn, fn in os.walk(store):
        for f in fn:
            fp = os.path.join(dp, f)
            tree.append("  %s  %d B" % (os.path.relpath(fp, store), os.path.getsize(fp)))
    lines.append("--- almacen tras install ---\n" + "\n".join(tree))
    lines.append(run(["mod", "uninstall", "aoc-indice2-demo"],
                     "--container", CONTAINER, "--overlay", store, "--forzar", "--sin-verificar"))
    lines.append("almacen existe tras uninstall: %s  aoc/ existe: %s" % (
        os.path.isdir(store), os.path.isdir(os.path.join(store, "aoc"))))
    with open(os.path.join(EVID, "validacion.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines)[:12000])


if __name__ == "__main__":
    main()
