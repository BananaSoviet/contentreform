"""Layout del save 3.0.0 (version 0x02000258): solo la bolsa, sobre save sintetico.

La geometria medida vive en `layout.py`; aqui se comprueba que el mismo `items.py` /
`writer.py` la usan sin tocarlos: leer un hueco, escribir otro y releer.
"""
from __future__ import annotations

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import save_fixture as fx  # noqa: E402
from pokopia import save as S  # noqa: E402
from pokopia.save import layout as L  # noqa: E402
from pokopia.save import writer as W  # noqa: E402
from pokopia.save.page import SavePage  # noqa: E402


def test_layout_3_0_0_medido():
    lay = L.get(L.VERSION_3_0_0)
    assert lay.version == 0x02000258
    assert lay.game == "3.0.0"
    assert lay.payload_size == 4700837
    inv = lay.region_by_role("inventory")
    assert (inv.offset, inv.count, inv.stride) == (0x479AA2, 130, 5)
    # las regiones de 2.0.1 no se copian a 3.0.0: se declaran sin mapear
    assert {r.name for r in lay.regions} == {"inventory"}
    assert {d.key for d in lay.discarded} == {"aldeanos", "casas", "catalogo"}
    assert {p.key for p in lay.progress} == {"bolsa", "bolsa_ids"}


def test_lee_y_escribe_la_bolsa_3_0_0(tmp_path, monkeypatch):
    monkeypatch.setenv("PKP_BACKUP_DIR", str(tmp_path / "backups"))
    lay = L.get(L.VERSION_3_0_0)
    payload = fx.make_payload(items={0: (63, 9), 117: (1922, 12), 129: (7, 255)}, lay=lay)
    fx.make_save(str(tmp_path), payload=payload, version=lay.version)
    page = S.open_page(str(tmp_path))
    assert page.layout.game == "3.0.0"
    items = S.read_items(page)
    assert items[0].item_id == 63 and items[0].count == 9
    assert items[117].item_id == 1922 and items[117].count == 12
    assert S.occupied(page) == 3
    assert S.build_report(page).get("bolsa").value == 3

    nuevo = bytearray(page.payload)
    fx.write_record(nuevo, lay, "inventory", 102, fx.item_record(54, 1))
    res = W.write_payload(page, bytes(nuevo), target=str(tmp_path / "copia.bin"),
                          dry_run=False)
    assert res.wrote and res.roundtrip_ok
    assert res.payload_diff == 2
    inv_off = lay.region_by_role("inventory").offset + 102 * 5
    assert res.payload_offsets == [inv_off, inv_off + 4]
    re = SavePage.open(str(tmp_path / "copia.bin"))
    assert S.occupied(re) == 4
    assert S.read_items(re)[102].item_id == 54
