#!/usr/bin/env python3
"""Compone el `mod.toml` del banco de paridad 1.0 (3.0.0).

Parte del banco unico r3 (texto R1-R3, disco H0, iconos G3) y le suma, en UNA
carpeta declarativa, las demos que caben en el mismo `.pkmod`.
**No entra** el overlay de repintado de Gyarados (`0x738d2a35.fdata`, v5): se
vio roto en pantalla (cresta y cola grises, corona sin cambiar), pertenece a la
ronda 4 (`t_38d2d865`, no APTO) y no se empaqueta hasta que esa ronda sea APTO;
el dump conserva su `0x738d2a35.fdata` original. El overlay de iconos
(`0x00011c54.fdata`, G3 ya firmado) si entra, fusionado con el parche R1 de
texturas-3-0-0.

Entran:

  - filas 1, 5, 6, 7, 8  -> build/t_65aa4734/mod-lote-datos   (Load, Include,
                            tokens/when, ConfigSchema+config.json, i18n)
  - fila 2               -> ejemplos/objeto-nuevo-3-0-0       (add+copy)
  - fila 3               -> ejemplos/texturas-3-0-0           (EditImage)
  - fila 14 (composicion)-> ejemplos/compuesto-merge-3-0-0    (celdas identicas
                            a las R2 que ya estan en r3; se comprueban y no se
                            duplican)

No entran en este `.pkmod` (y el guion lo dice):
  - fila 14 (`Update` en partida, ejemplos/update-zona-3-0-0): necesita
    `runtime.toml`, y `update_runtime.reglas_de` exige que TODO `when` de
    #4919 sea un token con fuente en runtime.toml; los `when` del lote usan
    `fichas`/`version` (celdas medidas, no fuentes de partida) -> conflicto de
    compilacion. Va en su propio `.pkmod` (secuencia).
  - criterio 5 (`build/t_15db2ada-demo/gbsound-grow-demo-0.1.0.pack`) y H3
    (`prueba-h3-reparto`): pisan las mismas celdas de disco que el disco H0 de
    r3 y entre si (#1097/#537/#23 y #4905..#4922); van en fases separadas.

Transformaciones de celdas medidas en este script (no se inventan valores):

  1. `[[load]] #4910` del lote choca con cualquier otra edicion de #4910
     (apply.py: "Load y otras ediciones sobre la misma entrada"). Se regenera
     `assets/load_4910_es.bin` a partir del #4910 original del dump aplicando
     el cambio de la fila 1851 de la fuente del lote Y las celdas de #4910 de
     r3 (`158`, `2962`, `2963`) y de objeto-nuevo (`3998`). Esas cuatro (mas la
     1851) se quitan de `text`; el resto de `text` se conserva.
  2. texturas `[[edit_image]]` R1 (Pikachu en `0x00011c54.fdata`, entrada
     `0x6a2b9701`) comparte fichero con el overlay de iconos de Gyarados de r3
     (`0x1969d79c`/`0x41a54d0b`). Se precompone el `.fdata` (base de r3 +
     parche R1 con la misma `apply_image_patch` del kit) y se declara como un
     unico `[[romfs]]`; R2a/R2b (#6187) y R3 (0xc884bce7.fdata) siguen siendo
     `[[edit_image]]`.

Uso:
    python tools/banco_paridad/componer.py
    python pkp.py mod compile build/banco-paridad-1.0 \
        --container <romfs 3.0.0> -o build/pkmod --work build/compilados

Idempotente: mismas fuentes -> mismo `mod.toml` y mismos derivados.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from pokopia import fdata, paths, tables
from pokopia.mod import area_edit, toml_manifest  # noqa: E402
from pokopia.mod.apply import make_plan  # noqa: E402
from pokopia.mod.manifest import ContainerView, load_mod  # noqa: E402

NUEVO_ID = "banco-paridad-1-0"
NUEVO_NOMBRE = "Banco de paridad 1.0 (3.0.0)"
NUEVO_VERSION = "0.1.0"
NUEVO_DESCRIPCION = (
    "Banco unico de paridad 1.0 sobre la base 3.0.0: conserva las celdas ya "
    "firmadas del banco unico r3 (texto R1-R3, disco H0, iconos G3) y "
    "anade filas 1 Load, 5 Include, 6 tokens/when, 7 ConfigSchema, 8 i18n, "
    "2 add+copy de objeto nuevo, 3 EditImage y la composicion de la fila 14 "
    "(celdas R2 identicas). Compuesto en origen; ver docs/GUION-PARIDAD-1.0.md."
)
DESC_ES = 4910
LOAD_FILE = "assets/load_4910_es.bin"


def _sha256(ruta: Path, bloque: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for parte in iter(lambda: fh.read(bloque), b""):
            h.update(parte)
    return h.hexdigest()


def _cargar(ruta: Path) -> dict:
    with open(ruta, "rb") as fh:
        return tomllib.load(fh)


def _txt_cells(doc: dict) -> set[tuple[int, int, int]]:
    return {(int(t["table"]), int(t["id"]), int(t["slot"]))
            for t in doc.get("text", []) if "table" in t and "slot" in t}


def _txt_block_vars(doc: dict, table: int, text_id: int) -> list[tuple[str, object]]:
    """Variables que toman los `[[text]]` de un bloque (para comparar piezas)."""
    out = []
    for t in doc.get("text", []):
        if int(t["table"]) == table and int(t["id"]) == text_id:
            out.append((str(t.get("value", t.get("singular"))), t.get("when")))
    return out


def _copiar(src: Path, dst: Path) -> tuple[str, int, str]:
    if not src.is_file():
        raise SystemExit("falta el fichero fuente: %s" % src)
    tam, sha = src.stat().st_size, _sha256(src)
    if dst.is_file() and dst.stat().st_size == tam and _sha256(dst) == sha:
        return "reutilizado", tam, sha
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    if dst.stat().st_size != tam or _sha256(dst) != sha:
        raise SystemExit("la copia de %s a %s no coincide" % (src, dst))
    return "copiado", tam, sha


def _payload_original(romfs: str, table: int) -> bytes:
    cont = paths.resolve_container(romfs)
    view = ContainerView(cont)
    return view.payload(table)


def _regenerar_load_4910(romfs: str, lote_dir: Path, doc_r3: dict, doc_obj: dict,
                         out: Path) -> tuple[str, int, int]:
    """#4910 original + fila 1851 de la fuente + celdas de r3/objeto -> load asset."""
    spec = tables.get(DESC_ES)
    original = _payload_original(romfs, DESC_ES)
    fuente = (lote_dir / LOAD_FILE).read_bytes()
    c0, _ = tables.check_header(spec, original, modificado=True)
    c1, _ = tables.check_header(spec, fuente, modificado=True)
    if (c0, c1) != (spec.count, spec.count):
        raise SystemExit("#4910: counts %d/%d; esperaba %d" % (c0, c1, spec.count))
    slots0, _ = tables.parse_pool(tables.con_conteo(spec, c0), original)
    slots1, _ = tables.parse_pool(tables.con_conteo(spec, c1), fuente)
    if len(slots0) != len(slots1):
        raise SystemExit("#4910: slots %d vs %d" % (len(slots0), len(slots1)))
    diff = [i for i, (a, b) in enumerate(zip(slots0, slots1)) if a != b]
    if diff != [1851]:
        raise SystemExit("#4910: la fuente del lote difiere en %r; esperaba solo 1851" % diff)
    row = 1851
    valor_1851 = slots1[row].decode("utf-8")

    # celdas que ya no pueden ir como `[[text]]` porque conviven con el Load
    extras: dict[int, str] = {row: valor_1851}
    for doc, nombre in ((doc_r3, "r3"), (doc_obj, "objeto")):
        for t in doc.get("text", []):
            if int(t["table"]) == DESC_ES and int(t["slot"]) == 0:
                tid = int(t["id"])
                if tid in extras and extras[tid] != t["value"]:
                    raise SystemExit("#4910 id %d: valores distintos entre fuentes" % tid)
                if tid != row:
                    extras[tid] = str(t["value"])
    if sorted(extras) != [158, 1851, 2962, 2963, 3998]:
        raise SystemExit("#4910: celdas a hornear inesperadas %r" % sorted(extras))

    textos = []
    for tid in sorted(extras):
        exp = tables.block_sha256(spec, slots0, tid)
        textos.append({"table": DESC_ES, "id": tid, "slot": 0,
                       "expect_sha256": exp, "value": extras[tid],
                       "why": "celda de #4910 horneada en el payload de Load (id %d)" % tid})
    raw = {
        "id": "gen-load-4910-paridad", "version": "0.1.0",
        "name": "gen load 4910 paridad", "authors": ["ContentReForm"],
        "description": "generador temporal del payload #4910 del banco de paridad",
        "license": "GPL-3.0-or-later", "game": ["3.0.0"], "mod_format": 1,
        "title": "pokopia",
        "container_md5": doc_r3["container_md5"],
        "text": textos,
    }
    tmp = Path(tempfile.mkdtemp(prefix="banco-paridad-load-", dir=str(RAIZ / "build")))
    try:
        (tmp / "mod.toml").write_text(toml_manifest.dumps(toml_manifest.from_toml(raw)),
                                      encoding="utf-8", newline="\n")
        mod = load_mod(str(tmp))
        if not mod.report.ok:
            raise SystemExit("mod temporal de #4910 invalido: %s"
                             % [str(i) for i in mod.report.errors[:5]])
        cont = paths.resolve_container(romfs)
        view = ContainerView(cont)
        plan = make_plan(mod, cont, view=view)
        nuevo = plan.updated[DESC_ES]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # Comprobar que el payload nuevo es el original con exactamente esas filas
    s_nuevos, _ = tables.parse_pool(tables.con_conteo(spec, c0), nuevo)
    for i, (a, b) in enumerate(zip(slots0, s_nuevos)):
        if i in extras:
            if b != extras[i].encode("utf-8"):
                raise SystemExit("#4910 fila %d no quedo con el valor declarado" % i)
        elif a != b:
            raise SystemExit("#4910 fila %d cambio sin declararla" % i)
    destino = out / LOAD_FILE
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.is_file() and destino.read_bytes() == nuevo:
        accion = "reutilizado"
    else:
        destino.write_bytes(nuevo)
        accion = "escrito"
    return accion, len(nuevo), len(nuevo) - len(original)


def _fusionar_iconos(texturas_dir: Path, r3_dir: Path, out: Path) -> tuple[str, int, str, str]:
    """r3/gyarados/0x00011c54.fdata + parche R1 de texturas -> texturas/0x00011c54.fdata."""
    mod_t = load_mod(str(texturas_dir))
    if not mod_t.report.ok:
        raise SystemExit("texturas invalido: %s" % [str(i) for i in mod_t.report.errors[:5]])
    r1 = [p for p in mod_t.images if p.fdata and p.entry == 0x6A2B9701]
    if len(r1) != 1 or r1[0].target is not None or r1[0].texture != 0:
        raise SystemExit("no encontrado el parche R1 esperado en texturas")
    patch = r1[0]
    base = r3_dir / "gyarados" / "0x00011c54.fdata"
    if not base.is_file():
        raise SystemExit("falta %s" % base)
    tmp = Path(tempfile.mkdtemp(prefix="banco-paridad-icon-", dir=str(RAIZ / "build")))
    try:
        rom = tmp / "romfs"
        dst = rom / patch.fdata
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base, dst)
        payload = area_edit.leer_g1t_fdata(str(rom), patch)
        fuente = (texturas_dir / patch.from_file).read_bytes()
        nuevo = area_edit.apply_image_patch(payload, patch.texture, fuente,
                                            patch.from_area, patch.to_area, patch.patch_mode)
        ruta, entry = area_edit.resolver_entrada_fdata(str(rom), patch)
        fdata.slot_entry(ruta, entry, nuevo)       # comprueba que cabe en la ranura
        salida = tmp / "0x00011c54.fdata"
        fdata.inject(str(dst), str(salida), entry.name_hash, nuevo, route="slot")
        if salida.stat().st_size != base.stat().st_size:
            raise SystemExit("0x00011c54 fusionado cambia de tamano: %d vs %d"
                             % (salida.stat().st_size, base.stat().st_size))
        sha = _sha256(salida)
        destino = out / "texturas" / "0x00011c54.fdata"
        destino.parent.mkdir(parents=True, exist_ok=True)
        if destino.is_file() and _sha256(destino) == sha:
            accion = "reutilizado"
        else:
            shutil.copyfile(salida, destino)
            accion = "escrito"
        return accion, salida.stat().st_size, sha, _sha256(base)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def componer(r3: Path, lote: Path, objeto: Path, texturas: Path,
             update: Path, comp: Path, romfs: str, out: Path) -> int:
    doc_r3 = _cargar(r3 / "mod.toml")
    doc_lote = _cargar(lote / "mod.toml")
    doc_obj = _cargar(objeto / "mod.toml")
    doc_tex = _cargar(texturas / "mod.toml")
    doc_upd = _cargar(update / "mod.toml")
    doc_cn = _cargar(comp / "pieza-nombre" / "mod.toml")
    doc_cd = _cargar(comp / "pieza-desc" / "mod.toml")

    if doc_r3.get("id") != "banco-unico-3-0-0":
        raise SystemExit("r3: id inesperado %r" % doc_r3.get("id"))
    if doc_lote.get("id") != "paridad-lote-datos-3-0-0":
        raise SystemExit("lote: id inesperado %r" % doc_lote.get("id"))
    if doc_obj.get("id") != "objeto-nuevo-3-0-0":
        raise SystemExit("objeto: id inesperado %r" % doc_obj.get("id"))
    if doc_tex.get("id") != "texturas-3-0-0":
        raise SystemExit("texturas: id inesperado %r" % doc_tex.get("id"))
    if doc_upd.get("id") != "demo-update-zona":
        raise SystemExit("update: id inesperado %r" % doc_upd.get("id"))
    if not (doc_cn.get("id") == "pieza-nombre-hueco1"
            and doc_cd.get("id") == "pieza-desc-hueco1"):
        raise SystemExit("compuesto: ids inesperados")
    md5 = doc_r3.get("container_md5")
    for nombre, doc in (("lote", doc_lote), ("objeto", doc_obj),
                        ("texturas", doc_tex), ("update", doc_upd)):
        if doc.get("container_md5") != md5:
            raise SystemExit("%s: container_md5 distinto" % nombre)

    # --- composicion: las celdas de compuesto-merge son identicas a las R2 de r3
    for table, tid, doc in ((4919, 2965, doc_cn), (4910, 2962, doc_cd)):
        a = sorted(_txt_block_vars(doc_r3, table, tid), key=repr)
        b = sorted(_txt_block_vars(doc, table, tid), key=repr)
        if not a or a != b:
            raise SystemExit("compuesto: celdas #%d id %d ya no coinciden con r3" % (table, tid))
    def _ed_cells(doc: dict) -> set[tuple]:
        return {(int(e["table"]), int(e["row"]), int(e.get("offset", 0)),
                 str(e.get("type", "")), str(e.get("expect", "")),
                 str(e.get("value", ""))) for e in doc.get("edits", [])}

    r3_ed = _ed_cells(doc_r3)
    cn_ed = _ed_cells(doc_cn)
    if len(doc_cn.get("edits", [])) != 1 or not cn_ed <= r3_ed:
        raise SystemExit("compuesto: edits no contenidos en r3")

    out.mkdir(parents=True, exist_ok=True)

    # --- derivados
    avisos: list[str] = []
    # lote: config, i18n, parches (el load asset sale de _regenerar_load_4910)
    for rel in ("config.json", "i18n/default.json", "i18n/es.json",
                "parches/padre.json", "parches/hijos/nieto.json"):
        acc, tam, sha = _copiar(lote / rel, out / rel)
        avisos.append("  %s <- %s (%d B, sha %s…, %s)" % (rel, "lote/" + rel, tam, sha[:12], acc))
    # texturas: solo los PNG que siguen declarados (R1 va horneado en el fdata)
    for rel in ("assets/cesped-1024x512.png", "assets/bc6h-32.png"):
        acc, tam, sha = _copiar(texturas / rel, out / rel)
        avisos.append("  %s <- texturas/%s (%d B, sha %s…, %s)" % (rel, rel, tam, sha[:12], acc))

    # romfs de r3: copiar tal cual los que no se fusionan; el icono se fusiona
    # y el repintado de Gyarados (0x738d2a35.fdata, v5 roto, ronda 4 no APTO) se omite
    romfs_nuevo: list[dict] = []
    omitidos: list[str] = []
    for item in doc_r3.get("romfs", []):
        ruta = item["path"]
        if ruta.endswith("/0x738d2a35.fdata"):
            omitidos.append(ruta)
            continue
        if ruta.endswith("/0x00011c54.fdata"):
            acc, tam, sha, base_sha = _fusionar_iconos(texturas, r3, out)
            if base_sha == item.get("original_sha256"):
                raise SystemExit("0x00011c54 de r3 es el original sin los iconos de Gyarados; "
                                 "no hay overlay que fusionar")
            nuevo = {k: v for k, v in item.items() if k not in ("size", "sha256")}
            nuevo["file"] = "texturas/0x00011c54.fdata"
            nuevo["why"] = (item.get("why", "").rstrip(". ") +
                            "; ademas el g1t 0x6a2b9701 (icono de especie 0025) lleva el "
                            "parche R1 de texturas-3-0-0 horneado sobre esta base (misma "
                            "apply_image_patch, ranura conservada)")
            romfs_nuevo.append(nuevo)
            avisos.append("  romfs %s <- texturas/0x00011c54.fdata (%d B, sha %s…%s, %s)"
                          % (ruta, tam, sha[:12], "", acc))
            continue
        rel = item["file"]
        acc, tam, sha = _copiar(r3 / rel, out / rel)
        nuevo = {k: v for k, v in item.items() if k not in ("size", "sha256")}
        romfs_nuevo.append(nuevo)
        avisos.append("  romfs %s <- %s (%d B, sha %s…, %s)" % (ruta, rel, tam, sha[:12], acc))

    if len(omitidos) != 1:
        raise SystemExit("r3: esperaba 1 overlay de Gyarados (0x738d2a35.fdata); hay %r"
                         % omitidos)
    if len(romfs_nuevo) != 4:
        raise SystemExit("romfs compuesto inesperado: %d (esperaba 4)" % len(romfs_nuevo))
    # limpiar el derivado obsoleto de una composicion anterior (idempotente)
    obsoleto = out / "gyarados" / "0x738d2a35.fdata"
    if obsoleto.is_file():
        obsoleto.unlink()
    if (out / "gyarados").is_dir() and not any((out / "gyarados").iterdir()):
        (out / "gyarados").rmdir()
    avisos.append("  romfs %s OMITIDO: repintado de Gyarados v5 roto; ronda 4 "
                  "(t_38d2d865) no APTO, fuera del banco" % omitidos[0])

    acc, tam, delta = _regenerar_load_4910(romfs, lote, doc_r3, doc_obj, out)
    avisos.append("  %s <- regenerado #4910 (%d B, %+d B; %s)"
                  % (LOAD_FILE, tam, delta, acc))

    # --- textos: quitar los de #4910 (van horneados en el Load)
    r3_text = [t for t in doc_r3.get("text", [])
               if not (int(t["table"]) == DESC_ES and int(t["slot"]) == 0)]
    obj_text = [t for t in doc_obj.get("text", [])
                if not (int(t["table"]) == DESC_ES and int(t["slot"]) == 0)]
    if len(doc_r3.get("text", [])) - len(r3_text) != 3:
        raise SystemExit("r3: #4910 con textos inesperados")
    if len(doc_obj.get("text", [])) - len(obj_text) != 1:
        raise SystemExit("objeto: #4910 con textos inesperados")

    ed_text = list(r3_text) + list(doc_lote.get("text", [])) + list(obj_text)

    # --- comprobaciones de celdas disjuntas
    if doc_lote.get("edits"):
        raise SystemExit("lote: edits inesperados")
    # texts de fuentes de distinto origen no comparten (tabla,id,slot)
    lo = _txt_cells({"text": doc_lote.get("text", [])})
    r3c = _txt_cells({"text": r3_text})
    ob = _txt_cells({"text": obj_text})
    if r3c & lo or r3c & ob or lo & ob:
        raise SystemExit("text solapados entre r3/lote/objeto: %r"
                         % sorted((r3c & lo) | (r3c & ob) | (lo & ob))[:10])
    # text_ops no pisa ningun text
    from pokopia.mod import textops
    ops = {textops.parse_target(o["target"]) for o in doc_r3.get("text_ops", [])}
    tx_all = r3c | lo | ob
    # high_texts (id/langs) no tienen (table,id,slot) en crudo: se comprueba abajo con load_mod
    if ops & tx_all:
        raise SystemExit("text_ops pisa un text: %r" % sorted(ops & tx_all)[:10])

    # --- documento compuesto
    raw = {
        "id": NUEVO_ID,
        "version": NUEVO_VERSION,
        "name": NUEVO_NOMBRE,
        "authors": ["ContentReForm"],
        "description": NUEVO_DESCRIPCION,
        "license": doc_r3.get("license", "GPL-3.0-or-later"),
        "game": ["3.0.0"],
        "mod_format": 1,
        "title": doc_r3.get("title", "pokopia"),
        "container_md5": md5,
        "contract": str(doc_r3.get("contract") or "1"),
        "ConfigSchema": doc_lote.get("ConfigSchema"),
        "tokens": list(doc_lote.get("tokens", [])),
        "token_context": list(doc_lote.get("token_context", [])),
        "include": list(doc_lote.get("include", [])),
        "load": list(doc_lote.get("load", [])),
        "edits": list(doc_r3.get("edits", [])),
        "text": ed_text,
        "text_ops": list(doc_r3.get("text_ops", [])),
        "add": list(doc_obj.get("add", [])),
        "copy": list(doc_obj.get("copy", [])),
        "edit_image": [p for p in doc_tex.get("images", [])
                       or doc_tex.get("edit_image", [])
                       if not (p.get("fdata", "").endswith("/0x00011c54.fdata"))],
        "romfs": romfs_nuevo,
    }
    if raw["ConfigSchema"] is None:
        raw.pop("ConfigSchema")
    doc = toml_manifest.from_toml(raw)
    texto = toml_manifest.dumps(doc)
    (out / "mod.toml").write_text(texto, encoding="utf-8", newline="\n")

    mod = load_mod(str(out))
    if not mod.report.ok:
        raise SystemExit("el mod compuesto no carga: %s"
                         % [str(i) for i in mod.report.errors[:10]])
    print("banco paridad 1.0 -> %s" % out)
    print("id: %s@%s  game: %s  contract: %s"
          % (NUEVO_ID, NUEVO_VERSION, raw["game"], raw["contract"]))
    print("edits: %d (r3; incluye compuesto)  text: %d (r3 %d + lote %d + objeto %d)  high_rows: %d"
          % (len(mod.edits), len(mod.texts), len(r3_text), len(doc_lote.get("text", [])),
             len(obj_text), len(mod.high_texts)))
    print("text_ops: %d  add: %d  copy: %d  edit_image: %d  romfs: %d  tokens: %d  include: %d  load: %d"
          % (len(mod.text_ops), len(mod.adds), len(mod.copies), len(mod.images),
             len(romfs_nuevo), len(mod.tokens), len(mod.includes), len(mod.loads)))
    print("fila 14 Update (runtime) NO entra: %d textos con when/update quedan fuera" % len(doc_upd.get("text", [])))
    print("criterio 5 y H3 NO entran: pisan celdas de disco de r3 (ver informe)")
    for linea in avisos:
        print(linea)
    print("mod.toml: %d B sha256 %s" % ((out / "mod.toml").stat().st_size,
                                        _sha256(out / "mod.toml")))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--r3", default="build/banco-unico-3.0.0")
    ap.add_argument("--lote", default="build/t_65aa4734/mod-lote-datos")
    ap.add_argument("--objeto", default="ejemplos/objeto-nuevo-3-0-0")
    ap.add_argument("--texturas", default="ejemplos/texturas-3-0-0")
    ap.add_argument("--update", default="ejemplos/update-zona-3-0-0")
    ap.add_argument("--comp", default="ejemplos/compuesto-merge-3-0-0")
    ap.add_argument("--romfs", default="C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
    ap.add_argument("--out", default="build/banco-paridad-1.0")
    args = ap.parse_args(argv)

    def _r(p: str) -> Path:
        q = Path(p)
        return q if q.is_absolute() else RAIZ / q

    return componer(r3=_r(args.r3), lote=_r(args.lote), objeto=_r(args.objeto),
                    texturas=_r(args.texturas), update=_r(args.update),
                    comp=_r(args.comp), romfs=args.romfs, out=_r(args.out))


if __name__ == "__main__":
    raise SystemExit(main())
