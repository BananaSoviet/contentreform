"""Lote L · integración final de los lotes G-K en un solo paquete.

Todo sintético: contenedor, tablas, texturas y save construidos aquí. No se lee
el dump, no se imprime texto del juego (D-020) y no se toca ningún original.
El test comprueba que las cinco capacidades declarativas conviven en un único
``mod.toml``, sobreviven al viaje ``.pkmod`` y producen cambios conjuntos en
una copia del contenedor y del save.
"""
from __future__ import annotations

import json
import os
import shutil
import struct

import numpy as np
import pytest
from PIL import Image

from pokopia import bases, g1t, paths, save as S, tables, textures
from pokopia.cli import main as cli_main
from pokopia.container import compare_payloads, read_container, unpack_entry, verify
from pokopia.mod import when as w
from pokopia.mod.apply import apply_mod
from pokopia.mod.manifest import ContainerView, load_mod
from pokopia.mod.overlay import Origen, empaquetar
from pokopia.mod.toml_manifest import dumps
from tests import helpers, save_fixture as fx

_B = bases.current()
TABLA_CELDA = _B.item_table              # tabla de items de la base activa
COUNT_CELDA = _B.item_count
STRIDE_CELDA = _B.item_stride
TABLA_TEXTO = helpers.TEXT_TABLE          # 6, texto sintético
TABLA_IMAGEN = 7                          # g1t rgba8 sintético
TABLA_MAPA = _B.variations_table          # variaciones: 4096×16 en ambas bases


def _g1t(width: int, height: int, fmt: int, pixeles: bytes) -> bytes:
    """g1t mínimo con una textura rgba8, sin ningún dato del juego."""
    cuerpo = bytes((0x10, fmt, ((height.bit_length() - 1) << 4)
                    | (width.bit_length() - 1))) + b"\x00" * 5 + pixeles
    tabla = struct.pack("<I", 4)  # offset relativo a header_size, como en el dump
    total = 0x1C + 4 + len(cuerpo)
    cabecera = b"GT1G" + b"0600" + struct.pack("<5I", total, 0x1C, 1, 0x18, 0)
    return cabecera + tabla + cuerpo


def _estructuras41() -> bytes:
    spec = tables.get(TABLA_MAPA)
    assert spec is not None and spec.kind == "records"
    buf = bytearray(spec.records_end)
    struct.pack_into("<II", buf, 0, spec.count, 3)
    struct.pack_into("<H", buf, spec.row_offset(2) + 4, 100)
    return bytes(buf)


def _png(rgba: np.ndarray) -> bytes:
    import io
    buf = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def geometria_texto():
    """La tabla #6 sintética necesita geometría declarada mientras se valida."""
    with helpers.text_spec(index=TABLA_TEXTO):
        yield


def _mundo(tmp_path):
    """Contenedor sintético con los cuatro recursos que tocan los lotes."""
    fila = struct.pack("<I", 5) + b"\x00" * (STRIDE_CELDA - 4)
    celdas = helpers.records_payload(
        {0: fila, 1: fila},
        count=COUNT_CELDA, stride=STRIDE_CELDA, version=3)
    textos = helpers.text_payload(
        [b"MARK-L0", b"MARK-L1", b"MARK-L2", b"MARK-L3"] + [b""] * 6)
    base = np.zeros((4, 4, 4), dtype=np.uint8)
    base[..., :3] = (200, 100, 50)
    base[..., 3] = 255
    return helpers.make_container(
        os.path.join(str(tmp_path), "original"),
        {TABLA_CELDA: celdas, TABLA_TEXTO: textos,
         TABLA_IMAGEN: _g1t(4, 4, 0x01, textures.encode_rgba(
             base, 4, 4, g1t.format_of(0x01))),
         TABLA_MAPA: _estructuras41()})


def _documento(container: paths.Container) -> dict:
    """Un manifiesto con las cinco familias declarativas a la vez."""
    doc = helpers.base_doc(container, name="paridad-l")
    # G: include con los cinco campos de action-include.md. El When se resuelve
    # contra el token declarado más abajo y el LocalTokens se usa en la traza.
    doc["include"] = [{
        "FromFile": "parches/incluido.json",
        "When": {"version": ["3"]},
        "LogName": "include-L",
        "Update": "OnDayStart",
        "LocalTokens": {"Etiqueta": "L"},
    }]
    # I: token de contexto con cita pública, alias y tasa de actualización.
    doc["token_context"] = [{"name": "time", "category": "date",
                             "values": ["600"],
                             "why": "CP-fuentes/tokens.md; valor declarado por el pack"}]
    doc["alias_token_names"] = {"hora_local": "time"}
    doc["tokens"] = [{"name": "version", "table": TABLA_CELDA, "row": 0,
                      "offset": 4, "type": "u32", "why": "version de la cabecera de la tabla de items (+4), sintético del lote L"}]
    doc["edits"] = [{
        "table": TABLA_CELDA, "row": 2, "offset": 0, "type": "u32",
        "expect": "0", "value": "43", "when": {"time": ["600"]},
        "update": "OnTimeChange", "why": "token de contexto y update rate del lote I",
    }]
    # H: Append sobre una celda sintética, sin imprimir su contenido.
    doc["text_ops"] = [{
        "operation": "Append", "target": [TABLA_TEXTO, 4, 0],
        "value": "ADD-L", "delimiter": "|", "expect": "MARK-L0",
        "why": "Append del lote H sobre celda sintética",
    }]
    # J: el único tipo con anclaje medido en el kit.
    doc["migrate_ids"] = [{"type": "Items", "pairs": [[101, 202]]}]
    # K: áreas declarativas sobre g1t propio y propiedad de la tabla de variaciones.
    img = np.zeros((2, 2, 4), dtype=np.uint8)
    img[..., :3] = (10, 20, 30)
    img[0, 0, 3] = 0
    img[1, 1, 3] = 128
    doc["edit_image"] = [{
        "target": TABLA_IMAGEN, "texture": 0, "from_file": "assets/parche.png",
        "from_area": {"x": 0, "y": 0, "width": 2, "height": 2},
        "to_area": {"X": 2, "Y": 2, "Width": 2, "Height": 2},
        "patch_mode": "Overlay", "why": "área declarativa del lote K",
    }]
    doc["edit_map"] = [{
        "target": TABLA_MAPA, "why": "propiedad sintetica de la tabla de variaciones",
        "properties": [{"row": 2, "offset": 4, "type": "u16",
                        "expect": "100", "value": "1768",
                        "why": "mismo campo medido del lote D"}],
    }]
    return doc


def _carpeta(tmp_path, container: paths.Container) -> str:
    root = os.path.join(str(tmp_path), "mod-l")
    os.makedirs(os.path.join(root, "assets"), exist_ok=True)
    os.makedirs(os.path.join(root, "parches"), exist_ok=True)
    parche = np.zeros((2, 2, 4), dtype=np.uint8)
    parche[..., :3] = (10, 20, 30)
    parche[0, 0, 3] = 0
    parche[1, 1, 3] = 128
    with open(os.path.join(root, "assets", "parche.png"), "wb") as fh:
        fh.write(_png(parche))
    # Fragmento del lote G: edita la celda que luego valida el When del include.
    fragmento = {"Changes": [{"edits": [{
        "table": TABLA_CELDA, "row": 1, "offset": 0, "type": "u32",
        "expect": "5", "value": "9001", "why": "lote {{Etiqueta}} vía include",
    }]}]}
    with open(os.path.join(root, "parches", "incluido.json"), "w",
              encoding="utf-8") as fh:
        json.dump(fragmento, fh)
    with open(os.path.join(root, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(_documento(container)))
    return root


def test_integracion_final_g_h_i_j_k(tmp_path, capsys, geometria_texto):
    cont = _mundo(tmp_path)
    root = _carpeta(tmp_path, cont)
    antes = paths.container_md5(cont)

    # Ida y vuelta por .pkmod: las cinco familias tienen que sobrevivir al zip.
    paquete = empaquetar(root, salida=os.path.join(str(tmp_path), "paquete"))
    origen = Origen(paquete["package"])
    mod = origen.leer_manifest()
    assert mod.report.ok, [str(i) for i in mod.report.issues]
    assert len(mod.includes) == 1 and mod.includes[0].log_name == "include-L"
    assert len(mod.text_ops) == 1
    assert mod.token_context[0].category == "date" and mod.aliases["hora_local"] == "time"
    assert len(mod.migrate_ids) == 1 and mod.migrate_ids[0].type == "Items"
    assert mod.images[0].patch_mode == "Overlay" and len(mod.maps[0].properties) == 1
    assert not any(i.code == "schema.unknown_key" for i in mod.report.issues)

    # Update rate: la caché conserva el veredicto hasta que cambia `time`.
    view = ContainerView(cont)
    cache = {}
    s1 = {"time": "600"}
    s2 = {"time": "1200"}
    eval1 = w.evaluate(mod, view, state=s1, cache=cache)
    eval2 = w.evaluate(mod, view, state=s2, cache=cache)
    assert any("edits[0]" in s for s in eval1.active)
    assert any("edits[0]" in s for s in eval2.skipped)

    # Aplicación conjunta sobre copia: celda include + texto + imagen + mapa.
    copia = os.path.join(str(tmp_path), "copia")
    shutil.copytree(cont.dir, copia)
    resultado = apply_mod(mod, copia, write=True)
    assert resultado["ok"], resultado["issues"]
    assert resultado["written"] is True
    cmp = compare_payloads(cont.idx, cont.bin,
                           os.path.join(copia, paths.IDX_NAME),
                           os.path.join(copia, paths.BIN_NAME))
    assert set(cmp["different"]) == {TABLA_CELDA, TABLA_TEXTO,
                                     TABLA_IMAGEN, TABLA_MAPA}
    assert verify(os.path.join(copia, paths.IDX_NAME),
                  os.path.join(copia, paths.BIN_NAME), verbose=False)["problems"] == []
    assert paths.container_md5(cont) == antes

    entries, data = read_container(os.path.join(copia, paths.IDX_NAME),
                                   os.path.join(copia, paths.BIN_NAME))
    payload_celdas = unpack_entry(data, entries[TABLA_CELDA], index=TABLA_CELDA)
    spec_celdas = tables.get(TABLA_CELDA)
    assert spec_celdas is not None
    fila1 = spec_celdas.row_offset(1)
    assert helpers.u32(payload_celdas, fila1) == 9001   # fila 1, include G
    payload_texto = unpack_entry(data, entries[TABLA_TEXTO], index=TABLA_TEXTO)
    assert b"ADD-L" in payload_texto and antes != paths.container_md5(
        paths.Container(copia, os.path.join(copia, paths.IDX_NAME),
                        os.path.join(copia, paths.BIN_NAME)))
    doc = g1t.parse(unpack_entry(data, entries[TABLA_IMAGEN], index=TABLA_IMAGEN))
    tex = doc.textures[0]
    pix = textures.decode_rgba(doc.payload(tex)[:tex.mip0_store_size],
                               tex.width, tex.height, tex.format)
    assert tuple(pix[3, 3]) == (105, 60, 40, 255)     # ToArea(2,2) <- FromArea(1,1)
    mapa = unpack_entry(data, entries[TABLA_MAPA], index=TABLA_MAPA)
    assert struct.unpack_from("<H", mapa,
                              tables.get(TABLA_MAPA).row_offset(2) + 4)[0] == 1768

    # J: MigrateIds sobre una copia del save, con md5 antes/después.
    save_dir = os.path.join(str(tmp_path), "save-copia")
    ruta = fx.make_save(save_dir, payload=fx.make_payload(items={0: (101, 5)}))
    md5_antes = S.page.md5_file(ruta)
    base = ["--json", "save", "migrate-ids", "--mod", root,
            "--save", save_dir]
    assert cli_main(base) == 0
    simulado = json.loads(capsys.readouterr().out)
    assert simulado["wrote"] is False and simulado["md5_before"] == md5_antes
    assert S.page.md5_file(ruta) == md5_antes
    assert cli_main(base + ["--yes"]) == 0
    escrito = json.loads(capsys.readouterr().out)
    assert escrito["wrote"] is True and escrito["md5_after"] != md5_antes
    page = S.open_page(save_dir)
    assert S.read_items(page)[0].item_id == 202
    origen.cerrar()
