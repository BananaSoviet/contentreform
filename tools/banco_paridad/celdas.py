#!/usr/bin/env python3
"""Vuelca las celdas efectivas del banco de paridad 1.0 a JSON (evidencia).

Uso:
    python tools/banco_paridad/celdas.py build/banco-paridad-1.0 \
        informes/t_99094237/celdas_final.json

Lee la fuente compuesta con `load_mod` (el mismo camino que compile/apply) y
escribe, en orden estable, edits, texts, high_texts, text_ops, loads, adds,
copies, images, romfs, includes, tokens y config_schema. Idempotente.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from pokopia.mod.manifest import load_mod  # noqa: E402


def volcar(src: Path) -> dict:
    mod = load_mod(str(src))
    if not mod.report.ok:
        raise SystemExit("el mod no carga: %s" % [str(i) for i in mod.report.errors[:5]])
    out: dict[str, object] = {}
    out["edits"] = [{"table": e.table, "row": e.row, "offset": e.offset,
                     "type": e.type, "expect": e.expect, "value": e.value}
                    for e in mod.edits]
    out["texts"] = [{"table": t.table, "id": t.id, "slot": t.slot,
                     "value": t.value, "when": (t.when or None),
                     "expect_sha256": t.expect_sha256}
                    for t in mod.texts]
    out["high_texts"] = [{"id": h.id, "langs": list(h.langs),
                          "singular": h.singular, "plural": h.plural}
                         for h in mod.high_texts]
    out["text_ops"] = [{"table": o.table, "id": o.id, "slot": o.slot,
                        "operation": o.operation, "value": o.value}
                       for o in mod.text_ops]
    out["loads"] = [{"target": l.target, "from_file": l.from_file,
                     "target_locale": l.target_locale, "log_name": l.log_name}
                    for l in mod.loads]
    out["adds"] = [{"table": a.table, "row": a.row, "copy_from": a.copy_from}
                   for a in mod.adds]
    out["copies"] = [{"table": c.table, "row": c.row, "source_id": c.source_id,
                      "new_id": c.new_id, "langs": list(c.langs)}
                     for c in mod.copies]
    out["images"] = [{"target": i.target, "fdata": i.fdata, "entry": i.entry,
                      "texture": i.texture, "from_file": i.from_file}
                     for i in mod.images]
    out["romfs"] = [{"path": r.path, "file": r.file,
                     "original_sha256": r.original_sha256}
                    for r in mod.romfs]
    out["includes"] = [{"from_file": i.from_file, "log_name": i.log_name,
                        "when": i.when} for i in mod.includes]
    out["tokens"] = [{"name": t.name, "table": t.table, "row": t.row,
                      "offset": t.offset, "type": t.type} for t in mod.tokens]
    out["config_schema"] = str(mod.config_schema) if mod.config_schema else None
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src", nargs="?", default="build/banco-paridad-1.0")
    ap.add_argument("out", nargs="?", default="informes/t_99094237/celdas_final.json")
    args = ap.parse_args(argv)
    src = Path(args.src) if Path(args.src).is_absolute() else RAIZ / args.src
    dst = Path(args.out) if Path(args.out).is_absolute() else RAIZ / args.out
    datos = volcar(src)
    texto = json.dumps(datos, indent=1, ensure_ascii=False) + "\n"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_file() and dst.read_text(encoding="utf-8") == texto:
        accion = "reutilizado"
    else:
        dst.write_text(texto, encoding="utf-8", newline="\n")
        accion = "escrito"
    print("celdas -> %s (%s)" % (dst, accion))
    for k, v in datos.items():
        print("  %-14s %s" % (k, len(v) if isinstance(v, list) else ("sí" if v else "no")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
