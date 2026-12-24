"""Lote P — EditMap declarativo sobre la rejilla del save (base 3.0.0).

Fuentes citadas en el informe: `cycalo/Pokopia-Editor` (GPL-3.0,
`pokopia_island.py`, `tools/extract_block_table.py`) y `berichan/PokoHex`
(GPL-3.0, `StageSave.cs`, `GameMapDumper.cs`, `MapPartInfo.cs`). Los datos de
estos tests son sinteticos: tablas con la geometria medida de 3.0.0
(#1097 6000x56, #44 4096x84, #45 4096x16, #46 1088, #48 4096x100) y una zona
`STGDATnn` sintetica; no se lee el dump ni el save real.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import zlib

import pytest

from pokopia import bases, paths, tables
from pokopia.mod import toml_manifest
from tests import helpers

GRID = 0x23FFEDC
CHUNK_CELLS = 0x20000
CHUNK_MAP = 0x58571B
CHUNK_COUNT = 0x58771B
PART_COUNT = 0x58771F
ZONE_HEADER = 0x124
ZONE_PAYLOAD = 138411448


@pytest.fixture(autouse=True)
def _base_300():
    previa = bases.active_name()
    tables.activate("3.0.0")
    yield
    tables.activate(previa)


def _item_table(*blocks: tuple[int, int]) -> bytes:
    """Tabla 1097 sintetica: (item, block) con kind 10 y sort de terreno."""
    buf = bytearray(64 + 6000 * 56)
    struct.pack_into("<II", buf, 0, 6000, 3)
    for item, block in blocks:
        at = 64 + item * 56
        struct.pack_into("<H", buf, at + 8, 10)
        struct.pack_into("<H", buf, at + 12, block)
        struct.pack_into("<H", buf, at + 16, 3000)
    return bytes(buf)


def _part_tables() -> dict[int, bytes]:
    """Variacion 1: pieza 2, modelo 3, item 1201, forma 2x1x3 (ids 3.0.0)."""
    parts = bytearray(64 + 4096 * 84)
    variations = bytearray(64 + 4096 * 16)
    sizes = bytearray(1088)
    models = bytearray(64 + 4096 * 100)
    struct.pack_into("<II", parts, 0, 4096, 0)
    struct.pack_into("<II", variations, 0, 4096, 3)
    struct.pack_into("<II", sizes, 0, 255, 0)
    struct.pack_into("<II", models, 0, 4096, 0)
    struct.pack_into("<H", variations, 64 + 1 * 16, 3)      # modelId
    struct.pack_into("<H", variations, 64 + 1 * 16 + 4, 2)  # partId
    struct.pack_into("<H", parts, 64 + 2 * 84 + 6, 1201)
    models[64 + 3 * 100 + 0x5B] = 1
    sizes[64 + 1 * 4:64 + 1 * 4 + 3] = bytes((2, 1, 3))
    return {44: bytes(parts), 45: bytes(variations),
            46: bytes(sizes), 48: bytes(models)}


def _zone_payload(chunk: int = 1690, total: int | None = None) -> bytearray:
    """Payload sintetico: tres chunks asignados, uno de ellos `chunk`.

    Con `total=ZONE_PAYLOAD` llena la medida real (para `ZoneGrid.open`).
    """
    size = total if total is not None else GRID + 3 * CHUNK_CELLS * 3 + 0x1000
    buf = bytearray(size)
    buf[CHUNK_MAP:CHUNK_MAP + 4096 * 2] = b"\xff" * (4096 * 2)
    struct.pack_into("<3H", buf, CHUNK_MAP + chunk * 2, 0, 1, 2)
    struct.pack_into("<i", buf, CHUNK_COUNT, 3)
    struct.pack_into("<i", buf, PART_COUNT, 1)
    at = GRID + (0 * CHUNK_CELLS + 0) * 3
    buf[at:at + 3] = (1, 0, 0)
    return buf


def _modo(container: paths.Container | None = None, *,
          target: str = "STGDAT02") -> dict:
    doc = {
        "mod_format": 1, "name": "paridad-p", "version": "0.1.0",
        "authors": ["tests"], "description": "", "requires": [],
        "edits": [], "text": [], "files": [],
        "game": {"title": "pokopia", "version": "3.0.0",
                 "container_md5": {"LD_C0_R.BIN": "0" * 32,
                                   "LI_C0_R.IDX": "0" * 32}},
    }
    doc["edit_map"] = [{
        "Target": target,
        "ExpectGridMd5": "0" * 32,
        "MapProperties": [{
            "Name": "PartCount", "Expect": 1, "Value": 2,
            "Why": "recuento medido de objetos",
        }],
        "MapTiles": [
            {"X": 848, "Y": 4, "Z": 848, "Block": 10, "Expect": 0,
             "Why": "bloque de terreno valido segun la tabla de items"},
            {"FromArea": {"X": 848, "Y": 4, "Z": 848,
                          "Width": 2, "Height": 1, "Depth": 1},
             "ToArea": {"X": 880, "Y": 4, "Z": 848,
                        "Width": 2, "Height": 1, "Depth": 1},
             "PatchMode": "Replace", "Why": "copia entre chunks"},
            {"Variation": 1, "X": 912, "Y": 4, "Z": 848, "Direction": 0,
             "Block": 10, "Why": "huella de una pieza 2x1x3"},
        ],
    }]
    return doc


def _carpeta_mod(tmp_path, container: paths.Container | None = None, *,
                 target="STGDAT02") -> str:
    root = os.path.join(str(tmp_path), "mod")
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(toml_manifest.dumps(_modo(container, target=target)))
    return root


def load_mod_dict(doc):
    from pokopia.mod.manifest import parse_mod

    mod = parse_mod(dict(doc), "mod.json")
    assert mod.report.ok, [str(i) for i in mod.report.errors]
    return mod


# ---------------------------------------------------------------------------
# Parseo: Target STGDATnn convive con el edit_map de tablas
# ---------------------------------------------------------------------------

def test_parsea_edit_map_de_rejilla_y_conserva_el_de_tablas(tmp_path):
    from pokopia.mod.manifest import load_mod

    container = helpers.make_container(os.path.join(str(tmp_path), "cont"),
                                       {41: b"\x00" * 64})
    doc = _modo(container)
    doc["edit_map"].append({
        "Target": 45,
        "MapProperties": [{"row": 0, "offset": 8, "type": "u16", "value": "1"}],
    })
    root = os.path.join(str(tmp_path), "mod-mixto")
    os.makedirs(root)
    with open(os.path.join(root, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(toml_manifest.dumps(doc))
    mod = load_mod(os.path.join(root, "mod.toml"))
    assert mod.report.ok, [str(i) for i in mod.report.errors]
    assert len(mod.maps) == 1 and mod.maps[0].target == 45
    patch = mod.grid_maps[0]
    assert patch.target == 2
    assert patch.expect_grid_md5 == "0" * 32
    assert patch.properties[0].name == "partcount"
    assert len(patch.tiles) == 3
    assert patch.tiles[1].from_area.width == 2


@pytest.mark.parametrize("target", ["STGDAT99.BIN", "STGDAT13", "STGDAT99", "foo"])
def test_target_de_save_invalido_se_rechaza(tmp_path, target):
    from pokopia.mod.manifest import load_mod

    container = helpers.make_container(os.path.join(str(tmp_path), "cont"),
                                       {41: b"\x00" * 64})
    root = _carpeta_mod(tmp_path, container, target=target)
    mod = load_mod(os.path.join(root, "mod.toml"))
    assert any("Target" in str(i) for i in mod.report.errors)


# ---------------------------------------------------------------------------
# Aplicacion sobre celda, area FromArea/ToArea y huella de pieza
# ---------------------------------------------------------------------------

def test_aplica_ida_vuelta_y_cuenta_celdas(tmp_path):
    from pokopia.mod.editmap_save import (BlockCatalog, PartCatalog, ZoneGrid,
                                          apply_grid_patches)

    raw_blocks = _item_table((10, 10), (1201, 135))
    cat = BlockCatalog(raw_blocks)
    assert cat.base == "3.0.0" and cat.table_id == 1097
    parts = PartCatalog(_part_tables(), base="3.0.0")
    zone = ZoneGrid("STGDAT02.BIN", "G00", bytes(_zone_payload()), synthetic=True)
    container = helpers.make_container(os.path.join(str(tmp_path), "cont"), {41: b"\x00" * 64})
    doc = _modo(container)
    doc["edit_map"][0]["ExpectGridMd5"] = zone.grid_md5()
    mod = load_mod_dict(doc)
    patch = mod.grid_maps[0]
    result = apply_grid_patches(zone, [patch], blocks=cat, parts=parts)
    assert result.old_grid_md5 == hashlib.md5(zone.grid_slice()).hexdigest()
    assert result.new_grid_md5 != result.old_grid_md5
    assert result.cells_changed == 8         # 1 celda + 1 copia + 6 de la huella 2x1x3
    assert result.properties_changed == 1
    assert result.length_unchanged
    celda = zone.cell_offset(848, 4, 848)
    assert result.payload[celda:celda + 3] == b"\x0a\x00\x00"
    assert zone.payload[celda:celda + 3] == b"\x00\x00\x00"
    assert struct.unpack_from("<i", result.payload, PART_COUNT)[0] == 2


def test_rechaza_2047_y_bloque_fuera_del_catalogo():
    from pokopia.mod.editmap_save import (BlockCatalog, PartCatalog, ZoneGrid,
                                          GridEditError, apply_grid_patches)

    cat = BlockCatalog(_item_table((10, 10)))
    parts = PartCatalog(_part_tables(), base="3.0.0")
    zone = ZoneGrid("STGDAT02.BIN", "G00", bytes(_zone_payload()), synthetic=True)
    container = paths.Container("", "", "")
    mod = load_mod_dict(_modo(container))
    patch = mod.grid_maps[0]
    patch.expect_grid_md5 = zone.grid_md5()
    patch.tiles[0].block = 2047
    with pytest.raises(GridEditError, match="2047"):
        apply_grid_patches(zone, [patch], blocks=cat, parts=parts)
    patch.tiles[0].block = 999
    with pytest.raises(GridEditError, match="tabla 1097"):
        apply_grid_patches(zone, [patch], blocks=cat, parts=parts)


def test_expect_y_area_desigual_se_rechazan():
    from pokopia.mod.editmap_save import (BlockCatalog, PartCatalog, ZoneGrid,
                                          GridEditError, apply_grid_patches)

    cat = BlockCatalog(_item_table((10, 10), (1201, 135)))
    parts = PartCatalog(_part_tables(), base="3.0.0")
    zone = ZoneGrid("STGDAT02.BIN", "G00", bytes(_zone_payload()), synthetic=True)
    container = paths.Container("", "", "")
    mod = load_mod_dict(_modo(container))
    patch = mod.grid_maps[0]
    patch.expect_grid_md5 = zone.grid_md5()
    patch.tiles[0].expect = 9
    with pytest.raises(GridEditError, match="expect"):
        apply_grid_patches(zone, [patch], blocks=cat, parts=parts)
    patch.tiles[0].expect = 0
    from dataclasses import replace
    patch.tiles[1].to_area = replace(patch.tiles[1].to_area, depth=2)
    with pytest.raises(GridEditError, match="mismo tamano"):
        apply_grid_patches(zone, [patch], blocks=cat, parts=parts)


def test_huella_de_pieza_usa_direction_y_dimensiones_de_tabla():
    from pokopia.mod.editmap_save import PartCatalog

    parts = PartCatalog(_part_tables(), base="3.0.0")
    item, w, h, d, soft = parts.variation(1)
    assert (item, w, h, d) == (1201, 2, 1, 3)
    assert soft is False                     # 3.0.0: flag de mobiliario no verificado
    assert parts.bounds(1, 912, 4, 848, 0) == (912, 4, 846, 2, 1, 3)
    assert parts.bounds(1, 912, 4, 848, 2) == (911, 4, 848, 2, 1, 3)


def test_catalogo_300_cubre_bloques_declarados_en_1097():
    from pokopia.mod.editmap_save import BlockCatalog, GridEditError

    cat = BlockCatalog(_item_table((3, 8), (4, 10), (5, 2047), (6, 0)))
    assert cat.ids == frozenset({8, 10})
    assert cat.item(8) == (3, 1)      # kind informativo (sort 3000..3899 y kind 10)
    with pytest.raises(GridEditError, match="tabla 1097"):
        cat.item(0)
    with pytest.raises(GridEditError, match="version 3"):
        BlockCatalog(b"\x00" * 64)
    with pytest.raises(GridEditError, match="no es 983/2.0.1a"):
        BlockCatalog(struct.pack("<ii", 7, 3) + b"\x00" * 56)


# ---------------------------------------------------------------------------
# Escritura segura: dry-run, copia, backup reversible y guarda de save vivo
# ---------------------------------------------------------------------------

def _zone_raw(payload: bytes) -> bytes:
    head = bytearray(ZONE_HEADER)
    head[0:4] = struct.pack("<I", 0x31227687)
    struct.pack_into("<I", head, 4, 0x0300018B)
    stream = zlib.compress(payload, 1)
    struct.pack_into("<i", head, 0x10, ZONE_HEADER + len(stream))
    return bytes(head) + stream + b"\x00" * 16


def test_no_escribe_save_real_y_backup_es_reversible(monkeypatch, tmp_path):
    from pokopia.save import writer
    from pokopia.save.errors import SaveReadOnlyError
    from pokopia.save.mapgrid import ZoneGrid, write_zone

    live = os.path.join(str(tmp_path), "live", "G00")
    os.makedirs(live)
    raw = _zone_raw(bytes(_zone_payload()))
    zone_payload_live = zlib.decompress(raw[ZONE_HEADER:struct.unpack_from("<i", raw, 0x10)[0]])
    live_path = os.path.join(live, "STGDAT04.BIN")
    with open(live_path, "wb") as fh:
        fh.write(raw)
    monkeypatch.setenv("PKP_SAVE", os.path.join(str(tmp_path), "live"))
    monkeypatch.setattr(writer, "backup_dir", lambda: os.path.join(str(tmp_path), "backups"))
    zone = ZoneGrid("STGDAT04.BIN", "G00", bytes(zone_payload_live), path=live_path,
                    raw=raw, synthetic=True,
                    md5=hashlib.md5(raw).hexdigest())
    with pytest.raises(SaveReadOnlyError):
        write_zone(zone, bytes(zone.payload), live_path, dry_run=False)
    assert hashlib.md5(open(live_path, "rb").read()).hexdigest() == zone.md5

    copia = os.path.join(str(tmp_path), "copia", "G00", "STGDAT04.BIN")
    os.makedirs(os.path.dirname(copia))
    shutil.copy2(live_path, copia)
    nueva = bytearray(zone.payload)
    nueva[GRID + 4 * 3] = 9
    result = write_zone(zone, bytes(nueva), copia, dry_run=True)
    assert not result.wrote and hashlib.md5(open(copia, "rb").read()).hexdigest() == zone.md5
    result = write_zone(zone, bytes(nueva), copia, dry_run=False)
    assert result.wrote and result.roundtrip_ok
    assert result.md5_after == hashlib.md5(open(copia, "rb").read()).hexdigest()
    assert os.path.isfile(result.backup)
    # deshacer con el mismo `undo` del save: el manifiesto tiene target y md5_after
    doc = writer.undo(result.backup, dry_run=False)
    assert doc["restored"] and doc["md5_target_after_undo"] == zone.md5


# ---------------------------------------------------------------------------
# CLI: `pkp save edit-map` sobre una zona sintetica con la longitud medida
# ---------------------------------------------------------------------------

def test_cli_edit_map_dry_run_escribe_y_deshace(tmp_path):
    from pokopia.mod.editmap_save import ZoneGrid

    tablas = dict(_part_tables())
    tablas[1097] = _item_table((10, 10), (1201, 135))
    container = helpers.make_container(os.path.join(str(tmp_path), "cont"), tablas)
    root = _carpeta_mod(tmp_path, container)
    copia = os.path.join(str(tmp_path), "copia")
    dest = os.path.join(copia, "G00")
    os.makedirs(dest)
    dest_file = os.path.join(dest, "STGDAT02.BIN")
    payload = bytes(_zone_payload(total=ZONE_PAYLOAD))
    with open(dest_file, "wb") as fh:
        fh.write(_zone_raw(payload))
    antes = hashlib.md5(open(dest_file, "rb").read()).hexdigest()

    zona = ZoneGrid.open(dest_file)
    doc = toml_manifest.from_toml(
        toml_manifest.loads(open(os.path.join(root, "mod.toml"), encoding="utf-8").read()))
    doc["edit_map"][0]["ExpectGridMd5"] = zona.grid_md5()
    prop = doc["edit_map"][0]["MapProperties"][0]
    prop["Expect"] = prop["Value"] = zona.part_count()
    with open(os.path.join(root, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(toml_manifest.dumps(doc))
    backups = os.path.join(str(tmp_path), "backups")
    entorno = dict(os.environ, PKP_SAVE=os.path.join(str(tmp_path), "save-vivo"),
                   PKP_ROMFS=container.dir, PKP_BACKUP_DIR=backups)
    cli = os.path.join(os.path.dirname(os.path.dirname(__file__)), "pkp.py")

    def correr(*extra):
        return subprocess.run([sys.executable, cli, "--container", container.dir,
                               "save", "edit-map", "--save", copia,
                               "--mod", root, "--json", *extra],
                              env=entorno, capture_output=True, text=True)

    proc = correr()
    assert proc.returncode == 0, proc.stderr + proc.stdout
    salida = json.loads(proc.stdout)
    assert salida["ok"] and salida["dry_run"] and salida["base"] == "3.0.0"
    assert salida["grids"][0]["md5_after"] != salida["grids"][0]["md5_before"]
    assert salida["grids"][0]["grid_md5_after"] != salida["grids"][0]["grid_md5_before"]
    assert salida["grids"][0]["cells_changed"] == 8
    assert salida["grids"][0]["properties_changed"] == 0
    assert hashlib.md5(open(dest_file, "rb").read()).hexdigest() == antes

    proc = correr("--yes")
    assert proc.returncode == 0, proc.stderr + proc.stdout
    salida = json.loads(proc.stdout)
    assert salida["written"] == [dest_file]
    assert hashlib.md5(open(dest_file, "rb").read()).hexdigest() == salida["grids"][0]["md5_after"]
    assert salida["grids"][0]["roundtrip_ok"]
    backup = salida["grids"][0]["backup"]
    assert os.path.isfile(backup)
    # la zona reescrita se relee con la misma geometria
    releida = ZoneGrid.open(dest_file)
    assert releida.grid_md5() == salida["grids"][0]["grid_md5_after"]

    proc = subprocess.run([sys.executable, cli, "save", "undo", backup, "--yes"],
                          env=entorno, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert hashlib.md5(open(dest_file, "rb").read()).hexdigest() == antes
