#!/usr/bin/env python3
"""Reconstruye la fuente H0 de la ronda 2 (la que estaba en build/banco-unico-3.0.0/mod.toml,
sha256 7b4c16e3...) en un directorio aparte, sin tocar build/guion-h0-disco-3.0.0.

Motivo: el 20-dic 17:02 la tarjeta t_f44e3fe5 (H0 completo, en revision) regenero
build/guion-h0-disco-3.0.0 con cambios NO firmados (6 filas #23, prefijo CD, etc.). La ronda 3
del banco unico solo cambia Gyarados ("el resto queda igual y ya firmado"), asi que se
recompone con el H0 de la ronda 2: manifiesto recuperado del compuesto r2 (quitando lo que
pone el lote) y derivados de audio que siguen intactos en build/banco-unico-3.0.0/audio
(sha256 iguales a los del informe de t_0c419417).
"""
from __future__ import annotations

import hashlib
import os
import sys
import tomllib
from pathlib import Path

RAIZ = Path("C:/Proyectos/dev/contentreform-kit")
sys.path.insert(0, str(RAIZ))
from pokopia.mod import toml_manifest  # noqa: E402


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def restar(compuesto: list[dict], lote: list[dict], nombre: str) -> list[dict]:
    """Devuelve las entradas de compuesto que no son del lote, conservando orden."""
    pendientes = [dict(x) for x in lote]
    fuera = []
    for e in compuesto:
        if e in pendientes:
            pendientes.remove(e)
        else:
            fuera.append(e)
    if pendientes:
        raise SystemExit("lote[%s]: %d entradas no aparecen en el compuesto" % (nombre, len(pendientes)))
    return fuera


def main() -> int:
    ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    comp_path = RAIZ / "build/banco-unico-3.0.0/mod.toml"
    lote_path = RAIZ / "ejemplos/banco-lote-3.0.0/mod.toml"
    comp = tomllib.loads(comp_path.read_text(encoding="utf-8"))
    lote = tomllib.loads(lote_path.read_text(encoding="utf-8"))
    if sha256(comp_path) != "7b4c16e39d0944fa137484df3141467eb1125a960758fc6749b7044e66b2cd89":
        raise SystemExit("el compuesto no es el r2 firmado (sha distinto)")
    if sha256(lote_path) != "3636ace3976f2c52dcf3b8dbe99c6c99b16b4201dff3cbeba8ab5ba0d7d05942":
        raise SystemExit("el lote no es el de la ronda 2 (sha distinto)")

    edits = restar(comp["edits"], lote["edits"], "edits")
    text = restar(comp["text"], lote["text"], "text")
    text_ops = restar(comp.get("text_ops", []), lote.get("text_ops", []), "text_ops")
    ruta_shiny = {"motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata",
                  "motor_asset_re/KIDS_PLATFORM_OUNCE/0x00011c54.fdata"}
    romfs = [r for r in comp["romfs"] if r["path"] not in ruta_shiny]
    romfs_sh = [r for r in comp["romfs"] if r["path"] in ruta_shiny]

    print("H0 r2 reconstruido: edits=%d text=%d text_ops=%d romfs=%d (+ shinydex %d)"
          % (len(edits), len(text), len(text_ops), len(romfs), len(romfs_sh)))
    for e in edits:
        print("  edit tabla=%s fila=%s offset=%s type=%s value=%s"
              % (e.get("table"), e.get("row"), e.get("offset", 0), e.get("type"), str(e.get("value"))[:80]))
    for r in romfs:
        print("  romfs %s <- %s (%s B sha %s)" % (r["path"], r["file"], r.get("size"), str(r.get("sha256"))[:12]))
    if not (len(edits) == 4 and len(text) == 44 and len(text_ops) == 0 and len(romfs) == 3 and len(romfs_sh) == 2):
        raise SystemExit("conteos inesperados para H0 r2")
    fila54 = [e for e in edits if e.get("table") == 1097 and e.get("row") == 54][0]["value"]
    fila75 = [e for e in edits if e.get("table") == 537 and e.get("row") == 75][0]["value"]
    filas23 = sorted(e["row"] for e in edits if e.get("table") == 23)
    if "ec080000" not in fila54 or not fila75.startswith("6b026c0200006b026c0200006b026c020000020000000000") or filas23 != [619, 620]:
        raise SystemExit("valores de H0 r2 inesperados: %s %s %s" % (fila54, fila75, filas23))

    h0 = ws / "h0-r2"
    audio = h0 / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    esperados = {
        "0x272c6efb.file": "74719646cebf07756baaf8329a06ac488fb3f3e8d3cc468f4a6805bb9513e5be",
        "0x05d525ae.fdata": "60dca3389427de10689e37dd4fb1ac668b4c0e8d03a6a1f7692620569755c7e4",
        "root.rdb": "8431a50a850779e80253da16d68e2a6ec596e851954e59f64155c3a9edc0dbd3",
    }
    for nombre, sha in esperados.items():
        origen = RAIZ / "build/banco-unico-3.0.0/audio" / nombre
        if sha256(origen) != sha:
            raise SystemExit("%s: sha distinto del r2" % origen)
        destino = audio / nombre
        if not destino.exists():
            os.link(origen, destino)
        if sha256(destino) != sha:
            raise SystemExit("%s: enlace con sha distinto" % destino)

    raw = {
        "id": "guion-h0-disco",
        "version": "0.1.0",
        "name": "Guion H0 3.0.0: disco nuevo completo (ronda 2)",
        "authors": ["ContentReForm"],
        "description": "Fuente H0 de la ronda 2 reconstruida desde el compuesto r2 para recomponer el banco unico ronda 3.",
        "license": "GPL-3.0-or-later",
        "game": ["3.0.0"],
        "mod_format": 1,
        "title": "pokopia",
        "container_md5": comp["container_md5"],
        "contract": "1",
        "edits": edits,
        "text": text,
        "romfs": romfs,
    }
    doc = toml_manifest.from_toml(raw)
    (h0 / "mod.toml").write_text(toml_manifest.dumps(doc), encoding="utf-8", newline="\n")
    print("mod.toml -> %s (%d B sha256 %s)"
          % (h0 / "mod.toml", (h0 / "mod.toml").stat().st_size, sha256(h0 / "mod.toml")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
