#!/usr/bin/env python3
"""Compone el `mod.toml` del banco único 3.0.0 (texto + H0 + Shinydex Gyarados).

`pkp mod merge` no sirve para este banco: `pokopia/mod/merge.py` rechaza los
mods que declaran `romfs[]` (`merge.romfs`), y las tres piezas llevan overlay
(H0 y Gyarados). Se compone en origen, en UNA carpeta declarativa que después
se compila con `pkp mod compile`:

    python tools/banco_unico/componer.py
    python pkp.py mod compile build/banco-unico-3.0.0 \
        --container <romfs 3.0.0> -o build/pkmod --work build/compilados

Entradas (se leen, no se tocan):
  - ejemplos/banco-lote-3.0.0/mod.toml   (1) texto 3.0.0: R1–R3, text_ops
  - build/guion-h0-disco-3.0.0/mod.toml  (2) disco H0: edits, textos y audio/
  - build/shinydex-gyarados/mod.toml     (3) overlays 0x738d2a35 y 0x00011c54
  - tools/banco_unico/overlays-extra.toml    overlays futuros (hoy sin entradas)

Salida: build/banco-unico-3.0.0/ con `mod.toml`, los derivados copiados
(`audio/`, `gyarados/`, `extra/`) y nada más. Idempotente: si los ficheros ya
están con el mismo sha256 no los vuelve a copiar.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from pokopia.mod import textops, toml_manifest  # noqa: E402

NUEVO_ID = "banco-unico-3-0-0"
NUEVO_VERSION = "0.1.0"
NUEVO_NOMBRE = "Banco unico 3.0.0: texto, disco H0 y Shinydex Gyarados"
NUEVO_DESCRIPCION = (
    "Un solo .pkmod 3.0.0 con tres capacidades: texto (R1 nombre+descripcion "
    "hueco 0, R2 hueco 1, R3 Append hueco 2), disco H0 nuevo con pista propia "
    "(fila 54 de #1097, cue 0xC0FFEE01, srst y banco) y Gyarados repintado "
    "(overlay 0x738d2a35.fdata) con sus iconos de Pokodex (overlay "
    "0x00011c54.fdata). Compuesto en origen; ver docs/GUION-BANCO-UNICO-3.0.0.md."
)
IDS_FUENTE = {
    "lote": "banco-lote-3-0-0",
    "h0": "guion-h0-disco",
    "shinydex": "shinydex-gyarados",
}


def _sha256(ruta: Path, bloque: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for parte in iter(lambda: fh.read(bloque), b""):
            h.update(parte)
    return h.hexdigest()


def _cargar(ruta: Path) -> dict:
    with open(ruta, "rb") as fh:
        return tomllib.load(fh)


def _copiar(src: Path, dst: Path, esperado_size: int | None = None,
            esperado_sha: str | None = None) -> tuple[str, int, str]:
    """Copia `src` a `dst`; reutiliza si ya coincide. Devuelve (acción, tam, sha)."""
    if not src.is_file():
        raise SystemExit("falta el fichero fuente: %s" % src)
    tam = src.stat().st_size
    sha = _sha256(src)
    if esperado_size is not None and esperado_size != tam:
        raise SystemExit("%s: el manifiesto dice %d B y el fichero tiene %d"
                         % (src, esperado_size, tam))
    if esperado_sha is not None and esperado_sha != sha:
        raise SystemExit("%s: el manifiesto dice sha256 %s y el fichero da %s"
                         % (src, esperado_sha[:12], sha[:12]))
    if dst.is_file() and dst.stat().st_size == tam and _sha256(dst) == sha:
        return "reutilizado", tam, sha
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    if dst.stat().st_size != tam or _sha256(dst) != sha:
        raise SystemExit("la copia de %s a %s no coincide" % (src, dst))
    return "copiado", tam, sha


def _celdas_edits(doc: dict) -> set[tuple]:
    return {(int(e["table"]), int(e["row"]), int(e.get("offset", 0)),
             str(e.get("type", ""))) for e in doc.get("edits", [])}


def _celdas_text(doc: dict) -> set[tuple[int, int, int]]:
    return {(int(t["table"]), int(t["id"]), int(t["slot"]))
            for t in doc.get("text", [])}


def _celdas_text_ops(doc: dict) -> set[tuple[int, int, int]]:
    return {textops.parse_target(op["target"]) for op in doc.get("text_ops", [])}


def _comprobar_cabeceras(nombre: str, doc: dict) -> None:
    if doc.get("id") != IDS_FUENTE[nombre]:
        raise SystemExit("%s: id inesperado %r (se esperaba %r)"
                         % (nombre, doc.get("id"), IDS_FUENTE[nombre]))
    if doc.get("game") != ["3.0.0"]:
        raise SystemExit("%s: game inesperado %r" % (nombre, doc.get("game")))
    if str(doc.get("contract")) != "1":
        raise SystemExit("%s: contract inesperado %r" % (nombre, doc.get("contract")))


def _romfs_h0(h0_dir: Path, doc_h0: dict, out: Path) -> tuple[list[dict], list[str]]:
    entradas, avisos = [], []
    for item in doc_h0.get("romfs", []):
        rel = item["file"]
        accion, tam, sha = _copiar(h0_dir / rel, out / rel)
        nueva = {k: v for k, v in item.items()
                 if k not in ("size", "sha256", "original_sha256")}
        nueva["file"] = rel
        entradas.append(nueva)
        avisos.append("  romfs %s <- %s (%d B, sha %s…, %s)"
                      % (item["path"], rel, tam, sha[:12], accion))
    return entradas, avisos


def _romfs_shinydex(shiny_dir: Path, doc_shiny: dict, out: Path) -> tuple[list[dict], list[str]]:
    entradas, avisos = [], []
    for item in doc_shiny.get("romfs", []):
        origen_rel = item["file"]                    # payload/motor_asset_re/.../0x738d2a35.fdata
        destino_rel = "gyarados/" + Path(origen_rel).name
        _, tam, sha = _copiar(shiny_dir / origen_rel, out / destino_rel,
                              item.get("size"), item.get("sha256"))
        nueva = {k: v for k, v in item.items()
                 if k not in ("size", "sha256")}
        nueva["file"] = destino_rel
        entradas.append(nueva)
        avisos.append("  romfs %s <- %s (%d B, sha %s…%s)"
                      % (item["path"], destino_rel, tam, sha[:12],
                         ", original %s…" % item["original_sha256"][:12]
                         if item.get("original_sha256") else ""))
    return entradas, avisos


def _romfs_extra(config: Path, raiz: Path, out: Path) -> tuple[list[dict], list[str]]:
    """Overlays futuros: entradas `[[romfs]]` del config, relativo a la raíz."""
    entradas: list[dict] = []
    avisos: list[str] = []
    if not config.is_file():
        return entradas, avisos
    doc = _cargar(config)
    for i, item in enumerate(doc.get("romfs", [])):
        origen = raiz / item["file"]
        if not origen.is_file():
            avisos.append("  PENDIENTE (extra[%d]) %s: no existe %s; no entra"
                          % (i, item["path"], item["file"]))
            continue
        destino_rel = "extra/" + origen.name
        dst = out / destino_rel
        if origen.resolve() == dst.resolve():
            tam, sha = origen.stat().st_size, _sha256(origen)
            accion = "en su sitio"
        else:
            accion, tam, sha = _copiar(origen, dst, item.get("size"), item.get("sha256"))
        nueva = {k: v for k, v in item.items()
                 if k not in ("size", "sha256")}
        nueva["file"] = destino_rel
        entradas.append(nueva)
        avisos.append("  romfs %s <- %s (%d B, sha %s…, %s)"
                      % (item["path"], destino_rel, tam, sha[:12], accion))
    return entradas, avisos


def componer(*, lote: Path, h0: Path, shinydex: Path, extra: Path,
             out: Path, raiz: Path) -> int:
    doc_lote = _cargar(lote / "mod.toml")
    doc_h0 = _cargar(h0 / "mod.toml")
    doc_shiny = _cargar(shinydex / "mod.toml")
    _comprobar_cabeceras("lote", doc_lote)
    _comprobar_cabeceras("h0", doc_h0)
    _comprobar_cabeceras("shinydex", doc_shiny)
    md5 = doc_lote.get("container_md5")
    for nombre, doc in (("h0", doc_h0), ("shinydex", doc_shiny)):
        if doc.get("container_md5") != md5:
            raise SystemExit("%s: container_md5 distinto al del lote" % nombre)
    if doc_shiny.get("edits") or doc_shiny.get("text") or doc_shiny.get("text_ops"):
        raise SystemExit("shinydex dejo de ser overlay puro: revisar el compose")

    c_ed_l, c_ed_h = _celdas_edits(doc_lote), _celdas_edits(doc_h0)
    c_tx_l, c_tx_h = _celdas_text(doc_lote), _celdas_text(doc_h0)
    c_op_l = _celdas_text_ops(doc_lote)
    if c_ed_l & c_ed_h:
        raise SystemExit("edits solapadas lote/H0: %s" % sorted(c_ed_l & c_ed_h))
    if c_tx_l & c_tx_h:
        raise SystemExit("text solapados lote/H0: %s" % sorted(c_tx_l & c_tx_h))
    if (c_tx_l | c_tx_h) & c_op_l:
        raise SystemExit("text_ops pisa un text: %s"
                         % sorted((c_tx_l | c_tx_h) & c_op_l))

    out.mkdir(parents=True, exist_ok=True)
    romfs_h0, avisos_h0 = _romfs_h0(h0, doc_h0, out)
    romfs_sh, avisos_sh = _romfs_shinydex(shinydex, doc_shiny, out)
    romfs_ex, avisos_ex = _romfs_extra(extra, raiz, out)
    romfs = romfs_h0 + romfs_sh + romfs_ex
    vistos: dict[str, str] = {}
    for item in romfs:
        if item["path"] in vistos:
            raise SystemExit("romfs[].path duplicado %r (%s y %s)"
                             % (item["path"], vistos[item["path"]], item["file"]))
        vistos[item["path"]] = item["file"]

    raw = {
        "id": NUEVO_ID,
        "version": NUEVO_VERSION,
        "name": NUEVO_NOMBRE,
        "authors": list(doc_lote.get("authors", ["ContentReForm"])),
        "description": NUEVO_DESCRIPCION,
        "license": doc_lote.get("license", "GPL-3.0-or-later"),
        "game": ["3.0.0"],
        "mod_format": doc_lote.get("mod_format", 1),
        "title": doc_lote.get("title", "pokopia"),
        "container_md5": md5,
        "contract": doc_lote.get("contract", 1),
        "edits": list(doc_lote.get("edits", [])) + list(doc_h0.get("edits", [])),
        "text": list(doc_lote.get("text", [])) + list(doc_h0.get("text", [])),
        "text_ops": list(doc_lote.get("text_ops", [])),
        "romfs": romfs,
    }
    doc = toml_manifest.from_toml(raw)
    texto = toml_manifest.dumps(doc)
    (out / "mod.toml").write_text(texto, encoding="utf-8", newline="\n")

    print("banco unico -> %s" % out)
    print("id: %s@%s  game: %s  contract: %s"
          % (NUEVO_ID, NUEVO_VERSION, raw["game"], raw["contract"]))
    print("edits: %d (lote %d + H0 %d)  celdas disjuntas: si"
          % (len(raw["edits"]), len(doc_lote.get("edits", [])),
             len(doc_h0.get("edits", []))))
    print("text: %d (lote %d + H0 %d)  celdas disjuntas: si"
          % (len(raw["text"]), len(doc_lote.get("text", [])),
             len(doc_h0.get("text", []))))
    print("text_ops: %d (lote); no pisa ningun text: si" % len(raw["text_ops"]))
    print("romfs: %d" % len(romfs))
    for linea in avisos_h0 + avisos_sh + avisos_ex:
        print(linea)
    print("mod.toml: %d B sha256 %s" % ((out / "mod.toml").stat().st_size,
                                        _sha256(out / "mod.toml")))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lote", default="ejemplos/banco-lote-3.0.0")
    ap.add_argument("--h0", default="build/guion-h0-disco-3.0.0")
    ap.add_argument("--shinydex", default="build/shinydex-gyarados")
    ap.add_argument("--extra", default="tools/banco_unico/overlays-extra.toml")
    ap.add_argument("--out", default="build/banco-unico-3.0.0")
    ap.add_argument("--raiz", default=str(RAIZ))
    args = ap.parse_args(argv)
    raiz = Path(args.raiz).resolve()

    def _r(p: str) -> Path:
        q = Path(p)
        return q if q.is_absolute() else raiz / q

    return componer(lote=_r(args.lote), h0=_r(args.h0), shinydex=_r(args.shinydex),
                    extra=_r(args.extra), out=_r(args.out), raiz=raiz)


if __name__ == "__main__":
    raise SystemExit(main())
