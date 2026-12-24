#!/usr/bin/env python3
"""Comprueba el resultado de la demo `migrate-ids-3-0-0` sobre una copia del save.

Uso (desde la raiz del kit, con `PKP_ROMFS` apuntando al dump 3.0.0):

    python informes/t_f15c9f6a/verificar.py --save <carpeta-save-o-CMNDAT.BIN>
    python informes/t_f15c9f6a/verificar.py --save <copia> --id 2035   # original
    python informes/t_f15c9f6a/verificar.py --save <copia> --id 2036 --count 52
    python informes/t_f15c9f6a/verificar.py --save <copia> --text-ids

No imprime nombres del juego: solo ids, offsets, md5 y el id de texto `#4919`
que resuelve cada id de objeto en el dump.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from pokopia import save as S          # noqa: E402
from pokopia import nombres            # noqa: E402
from pokopia.save.page import SavePage  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", required=True,
                    help="carpeta del save (con G00/) o un CMNDAT.BIN")
    ap.add_argument("--slot", type=int, default=13)
    ap.add_argument("--id", type=int, default=2036, help="id esperado en el hueco")
    ap.add_argument("--count", type=int, default=52, help="cantidad esperada")
    ap.add_argument("--text-ids", action="store_true",
                    help="resuelve el id de texto #4919 de cada id (requiere dump)")
    args = ap.parse_args()

    if os.path.isdir(args.save):
        pagina = S.open_page(args.save, "G00")
    else:
        pagina = SavePage.open(args.save)
    items = S.read_items(pagina)
    r = items[args.slot]
    doc = {
        "md5": pagina.md5,
        "version": "%#010x" % pagina.version,
        "game": pagina.layout.game,
        "occupied": S.occupied(pagina),
        "slot": args.slot,
        "id": r.item_id,
        "count": r.count,
        "variant": r.variant,
        "esperado_id": args.id,
        "esperado_count": args.count,
        "ok": r.item_id == args.id and r.count == args.count,
    }
    if args.text_ids:
        idx = nombres.NameIndex.desde_contenedor(None)
        doc["text_ids"] = {
            "tabla_items": nombres.ITEM_TABLE,
            "tabla_nombres": nombres.TEXT_TABLES["es"],
            "2035": idx.text_id(2035),
            "2036": idx.text_id(2036),
        }
    print(json.dumps(doc, indent=2, ensure_ascii=False))
    return 0 if doc["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
