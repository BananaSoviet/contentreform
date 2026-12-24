"""Lote J · `MigrateIds` sobre una copia del save (protocolo v1.5, camino A).

Criterio: el action de Content Patcher se baja al unico tipo con anclaje medido
en el kit (`Items` -> región `inventory` del layout 2.0.1). Todo lo demás se
rechaza explicitamente: no se implementa a ciegas. El save es sintetico (cero
datos del juego), escrito por `tests/save_fixture.py`.
"""
from __future__ import annotations

import json
import os
import struct
import sys
import tomllib

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import save_fixture as fx  # noqa: E402
from pokopia import save as S  # noqa: E402
from pokopia.save import layout as L  # noqa: E402
from pokopia.cli import main as cli_main  # noqa: E402
from pokopia.mod import load_mod
from pokopia.mod.migrate_ids import parse_migrate_ids  # noqa: E402
from pokopia.mod.toml_manifest import dumps  # noqa: E402


CABECERA = """id = "paridad-j-migrate"
version = "0.1.0"
mod_format = 1
authors = []
game = ["2.0.1a"]
container_md5 = { "LD_C0_R.BIN" = "00000000000000000000000000000000", "LI_C0_R.IDX" = "00000000000000000000000000000000" }
"""


def escribir_mod(tmp_path, cuerpo):
    carpeta = tmp_path / "mod"
    carpeta.mkdir(exist_ok=True)
    (carpeta / "mod.toml").write_text(CABECERA + cuerpo, encoding="utf-8")
    return str(carpeta)


def _payload():
    p = bytearray(fx.make_payload(items={0: (101, 5), 3: (4021, 2), 7: (7, 1)}))
    # slot 7: id 101 con bits altos de variante/colonizacion, para comprobar
    # que la migracion no los toca (medido en items.py: ITEM_ID_MASK).
    fx.write_record(p, L.LAYOUT_2_0_1, "inventory", 7,
                    struct.pack("<I", 0x1A2000 | 101) + bytes([9]))
    return bytes(p)


# ---------------------------------------------------------------------------
# 1 · esquema: reconocido, acotado, y sin tipos sin anclaje
# ---------------------------------------------------------------------------

def test_manifiesto_reconoce_migrate_ids_y_no_avisa_de_clave_desconocida(tmp_path):
    mod = load_mod(escribir_mod(tmp_path,
                                '[[migrate_ids]]\ntype = "Items"\n'
                                'pairs = [[101, 202], [7, 9]]\n'))
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    assert not any(i.code == "schema.unknown_key" for i in mod.report.issues)
    assert not any(i.code == "mod.empty" for i in mod.report.issues)
    assert [(m.type, m.old, m.new) for m in mod.migrate_ids] == [
        ("Items", 101, 202), ("Items", 7, 9)]
    escrito = tomllib.loads(dumps(mod.doc))
    assert escrito["migrate_ids"][0]["pairs"] == [[101, 202], [7, 9]]


@pytest.mark.parametrize("cuerpo,codigo", [
    ('[[migrate_ids]]\ntype = "Events"\npairs = [[1, 2]]\n', "migrate_ids.type"),
    ('[[migrate_ids]]\ntype = "Items"\npairs = [[1]]\n', "migrate_ids.pairs"),
    ('[[migrate_ids]]\ntype = "Items"\npairs = [[1, 2], [3, 4], [1, 5]]\n',
     "migrate_ids.duplicate"),
    ('[[migrate_ids]]\ntype = "Items"\npairs = [[101, 101]]\n',
     "migrate_ids.range"),
    ('[[migrate_ids]]\ntype = "Items"\npairs = [[1, 0x2000]]\n',
     "migrate_ids.range"),
])
def test_esquema_rechaza_lo_que_no_tiene_anclaje_o_no_es_valido(tmp_path,
                                                                 cuerpo, codigo):
    mod = load_mod(escribir_mod(tmp_path, cuerpo))
    assert not mod.report.ok
    assert any(i.code == codigo for i in mod.report.errors), [
        i.as_dict() for i in mod.report.errors]


def test_parse_migrate_ids_rechaza_raw_que_no_es_lista():
    from pokopia.mod.errors import Report
    rep = Report()
    assert parse_migrate_ids({}, rep) == []
    assert any(i.code == "migrate_ids.list" for i in rep.errors)


# ---------------------------------------------------------------------------
# 2 · aplicacion sobre copia: md5, idempotencia, guarda y deshacer
# ---------------------------------------------------------------------------

def test_cli_migra_inventario_en_copia_con_md5_antes_despues_y_idempotencia(
        tmp_path, capsys):
    save_dir = tmp_path / "save-copia"
    ruta = fx.make_save(str(save_dir), payload=_payload())
    md5_antes = S.page.md5_file(ruta)
    mod_dir = escribir_mod(tmp_path,
                           '[[migrate_ids]]\ntype = "Items"\n'
                           'pairs = [[101, 202]]\n')
    base = ["--json", "save", "migrate-ids", "--mod", mod_dir,
            "--save", str(save_dir)]

    assert cli_main(base) == 0
    simulado = json.loads(capsys.readouterr().out)
    assert simulado["wrote"] is False
    assert simulado["md5_before"] == md5_antes
    assert S.page.md5_file(ruta) == md5_antes  # el dry-run no toca el disco
    assert simulado["md5_after"] != md5_antes  # md5 del fichero candidato
    assert simulado["changed_slots"] == 2

    assert cli_main(base + ["--yes"]) == 0
    escrito = json.loads(capsys.readouterr().out)
    assert escrito["wrote"] is True
    assert escrito["md5_after"] != md5_antes
    assert escrito["md5_after"] == simulado["md5_after"]
    assert escrito["changed_slots"] == 2
    assert [c["old"] for c in escrito["changes"]] == [101, 101]

    page = S.open_page(str(save_dir))
    items = S.read_items(page)
    assert [r.item_id for r in items] == [202, 0, 0, 4021, 0, 0, 0, 202] + [0] * 122
    assert items[0].count == 5
    assert items[7].count == 9
    assert items[7].variant == 0x1A2000
    # solo las dos celdas del id cambiaron en el payload crudo
    reg = page.layout.region("inventory")
    original = bytearray(fx.make_payload(items={0: (101, 5), 3: (4021, 2),
                                                7: (7, 1)}))
    # el slot 7 tenia ademas bits de variante: se reconstruye igual que _payload()
    fx.write_record(original, L.LAYOUT_2_0_1, "inventory", 7,
                    struct.pack("<I", 0x1A2000 | 101) + bytes([9]))
    tocados = [i for i in range(len(page.payload))
               if page.payload[i] != original[i]]
    assert set(tocados) <= {reg.record(0)[0] + j for j in range(4)} | {
        reg.record(7)[0] + j for j in range(4)}

    assert cli_main(base + ["--yes"]) == 0
    repetido = json.loads(capsys.readouterr().out)
    assert repetido["changed_slots"] == 0
    assert repetido["md5_after"] == escrito["md5_after"]

    assert S.undo(escrito["backup"], dry_run=False)["restored"]
    assert S.page.md5_file(ruta) == md5_antes


def test_cli_bloquea_escribir_en_el_save_vivo(tmp_path, capsys, monkeypatch):
    save_dir = tmp_path / "save-vivo"
    ruta = fx.make_save(str(save_dir), payload=_payload())
    md5 = S.page.md5_file(ruta)
    monkeypatch.setenv("PKP_SAVE", str(save_dir))
    mod_dir = escribir_mod(tmp_path,
                           '[[migrate_ids]]\ntype = "Items"\n'
                           'pairs = [[101, 202]]\n')
    assert cli_main(["save", "migrate-ids", "--mod", mod_dir, "--yes"]) == 2
    assert S.page.md5_file(ruta) == md5
    assert "ERROR" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# 3 · `.pkmod` y base 3.0.0: la misma orden lee un ZIP (antes lo trataba como texto)
# ---------------------------------------------------------------------------

def test_cli_migra_desde_pkmod_en_save_3_0_0(tmp_path, capsys, monkeypatch):
    import zipfile
    monkeypatch.setenv("PKP_BACKUP_DIR", str(tmp_path / "backups"))
    save_dir = tmp_path / "save-3-0-0"
    lay = L.get(L.VERSION_3_0_0)
    payload = bytearray(fx.make_payload(items={0: (2035, 52), 3: (7, 1)}, lay=lay))
    # hueco 5 con variante: los bits altos tienen que quedar intactos
    fx.write_record(payload, lay, "inventory", 5,
                    struct.pack("<I", 0x1A2000 | 2035) + bytes([9]))
    ruta = fx.make_save(str(save_dir), payload=bytes(payload),
                        version=L.VERSION_3_0_0)
    md5_antes = S.page.md5_file(ruta)

    mod_dir = tmp_path / "mod-3-0-0"
    mod_dir.mkdir()
    (mod_dir / "mod.toml").write_text(
        'id = "migrate-pkmod-3-0-0"\nversion = "0.1.0"\nmod_format = 1\n'
        'authors = []\ngame = ["3.0.0"]\n'
        'container_md5 = { "LD_C0_R.BIN" = "00000000000000000000000000000000",'
        ' "LI_C0_R.IDX" = "00000000000000000000000000000000" }\n'
        '[[migrate_ids]]\ntype = "Items"\npairs = [[2035, 2036]]\n',
        encoding="utf-8")
    paquete = tmp_path / "migrate-3-0-0.pkmod"
    with zipfile.ZipFile(paquete, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(mod_dir / "mod.toml", "mod.toml")

    base = ["--json", "save", "migrate-ids", "--mod", str(paquete),
            "--save", str(save_dir)]
    assert cli_main(base) == 0
    simulado = json.loads(capsys.readouterr().out)
    assert simulado["wrote"] is False
    assert simulado["changed_slots"] == 2
    assert [c["slot"] for c in simulado["changes"]] == [0, 5]
    assert S.page.md5_file(ruta) == md5_antes

    assert cli_main(base + ["--yes"]) == 0
    escrito = json.loads(capsys.readouterr().out)
    assert escrito["wrote"] is True
    page = S.open_page(str(save_dir))
    items = S.read_items(page)
    assert items[0].item_id == 2036 and items[0].count == 52
    assert items[5].item_id == 2036 and items[5].variant == 0x1A2000
    assert items[3].item_id == 7
    assert S.undo(escrito["backup"], dry_run=False)["restored"]
    assert S.page.md5_file(ruta) == md5_antes
