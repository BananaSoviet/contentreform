"""Contrato de salida · de `[[edits]]` declarativos a un `.pkmod` instalable.

F19-C1 prohíbe que un mod **declarativo** lleve el contenedor: en la capa de
datos los mods se componen al instalar y un overlay del contenedor tiraría el
trabajo del otro. Pero el loader de Modtopia/Recompia **ignora `[[edits]]`**:
sirve ficheros del RomFS, y el banco del 28-nov midió que un paquete con solo
`mod.toml` + `SHA256SUMS` no produce la línea `RomFS: … from the mods folder`.

Este módulo es el puente, no un formato nuevo:

1. aplica los edits con `apply_mod()` a una **copia** del contenedor (nunca al
   dump; el original solo se lee);
2. deja en `payload/` el contenedor resultante y los `[[romfs]]` de overlay
   del autor (con la ruta RomFS de cada uno), declara cada fichero en
   `romfs[]` y fija `data = "payload"`: es lo que el loader sirve
   (`mt_manifest.c:145`, `mt_loader.c:398-400`);
3. marca el paquete con `compiled_payload = true` para que `validate` sepa que
   este contenedor es el resultado compilado, no una declaración compuesta;
4. reutiliza `empaquetar()` (`pkp mod pack`) para el ZIP reproducible.

El manifiesto sigue siendo `mod.toml` de Modtopia (D-025/D-028): la clave
nueva es una más de las que el loader ignora, como ya ignoraba `contract`.
"""

from __future__ import annotations

import copy
import hashlib
import os
import shutil
import tempfile

from .. import paths
from . import toml_manifest
from .apply import apply_mod
from .errors import ModError
from .manifest import MANIFEST, load_mod
from .overlay import empaquetar

#: Cadena que el backend de Recompia pasa a Modtopia (`pkp.log`: `2.0.1`).
#: La etiqueta del dump (`2.0.1a`) deja el mod `off`; ver docs/RECOMPIA-GAME-VERSION.md.
GAME_VERSION = "2.0.1"
#: Version que declara el paquete segun la base del contenedor compilado. 2.0.1a
#: se publica como `2.0.1` (es lo que Recompia informa de ese dump); 3.0.0 es la
#: base nueva de Recompia 0.25.5 y se declara tal cual.
GAME_VERSION_POR_BASE = {"2.0.1a": GAME_VERSION, "3.0.0": "3.0.0"}
#: Marca del contrato de salida: distingue paquete compilado de mod declarativo.
COMPILED_KEY = "compiled_payload"
#: Los dos ficheros del contenedor, en el orden en que se declaran siempre.
CONTAINER_FILES = ("LD_C0_R.BIN", "LI_C0_R.IDX")
PAYLOAD = "payload"


def _sha256(ruta: str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(chunk), b""):
            h.update(bloque)
    return h.hexdigest()


def _ruta_segura(base: str, rel: str) -> str:
    """Resuelve `rel` dentro de `base`, sin escapar del árbol del mod."""
    if not isinstance(rel, str) or not rel:
        raise ModError("romfs[].file no es una ruta", code="io")
    if os.path.isabs(rel) or rel.startswith(("/", "\\")):
        raise ModError("romfs[].file no puede ser absoluto: %r" % rel, code="io")
    destino = os.path.abspath(os.path.join(base, rel.replace("/", os.sep)))
    raiz = os.path.abspath(base)
    if destino != raiz and not destino.startswith(raiz + os.sep):
        raise ModError("romfs[].file sale de la carpeta del mod: %r" % rel, code="io")
    return destino


def _game_version_de(container_dir: str) -> str:
    """Version que declara el `.pkmod` segun la base del contenedor (por tamano)."""
    from .. import bases
    encontrada = bases.detect_romfs(container_dir)
    if encontrada is not None:
        return GAME_VERSION_POR_BASE.get(encontrada.name, GAME_VERSION)
    return GAME_VERSION


def compilar(mod_dir: str, salida: str | None = None, *, container_dir: str | None = None,
             work: str | None = None, keep_work: bool = False,
             img: str | None = None) -> dict:
    """Compila un mod declarativo en `.pkmod` con `payload/` real.

    `container_dir` es solo la **fuente de lectura**; la escritura ocurre
    siempre en una copia temporal bajo `work` (por defecto `build/compilados/`).
    Con `keep_work=False` la copia se retira al terminar; el paquete conserva
    los dos ficheros y sus hashes, así que el resultado es auditable sin ella.
    """
    mod = load_mod(mod_dir)
    if not mod.report.ok:
        raise ModError("el mod no es válido: %s"
                       % "; ".join(str(i) for i in mod.report.errors[:5]),
                       code="mod.invalid", where=mod_dir)
    #: Mismas secciones que `apply_mod` considera parche activo sobre el
    #: contenedor (`apply.py:842-846`): `edits`, `text`, texto de alto nivel,
    #: `add`, `copy`, `text_ops`, `edit_image`, `edit_map` y `load`. Un mod que
    #: solo traiga una de ellas se puede empaquetar igual que uno con `edits`.
    declaradas = (list(mod.edits) + list(mod.texts) + list(mod.high_texts)
                  + list(mod.adds) + list(mod.copies)
                  + list(getattr(mod, "text_ops", []))
                  + list(getattr(mod, "images", []))
                  + list(getattr(mod, "maps", []))
                  + list(getattr(mod, "loads", [])))
    if not declaradas:
        raise ModError("%s no declara ediciones: no hay nada que compilar "
                       "(para un overlay sin edits usa `pkp mod pack`)"
                       % mod.name, code="mod.empty", where=mod_dir)

    contenedor = paths.resolve_container(container_dir)   # solo lectura
    raiz_trabajo = os.path.abspath(work or os.path.join("build", "compilados"))
    os.makedirs(raiz_trabajo, exist_ok=True)
    temporal = tempfile.mkdtemp(prefix="compilar-", dir=raiz_trabajo)
    try:
        copia = os.path.join(temporal, "copia")
        os.makedirs(copia)
        originales: dict[str, str] = {}
        for nombre in CONTAINER_FILES:
            src = os.path.join(contenedor.dir, nombre)
            dst = os.path.join(copia, nombre)
            shutil.copyfile(src, dst)
            originales[nombre] = _sha256(src)

        aplicado = apply_mod(mod, copia, write=True, keep_backup=False)
        if not aplicado["ok"] or not aplicado["written"]:
            raise ModError("no se pudo aplicar el mod a la copia: %s"
                           % "; ".join(i.get("message", str(i))
                                       for i in aplicado["issues"][:5]),
                           code="mod.apply", where=copia)

        empaque = os.path.join(temporal, "empaque")
        payload = os.path.join(empaque, PAYLOAD)
        os.makedirs(payload)
        generadas: dict[str, str] = {}
        for nombre in CONTAINER_FILES:
            src = os.path.join(copia, nombre)
            dst = os.path.join(payload, nombre)
            shutil.copyfile(src, dst)
            generadas[nombre] = _sha256(dst)

        doc = copy.deepcopy(mod.doc)
        doc[COMPILED_KEY] = True
        # El compilado manda sus ficheros a `payload/`: declararlo evita que
        # Modtopia busque en `assets` (mt_manifest.c:145).
        doc["data"] = PAYLOAD
        juego = doc.get("game")
        juego_version = _game_version_de(contenedor.dir)
        if isinstance(juego, dict):
            juego["version"] = juego_version

        # Los ficheros de overlay declarados por el autor se copian al arbol
        # que Modtopia sirve (`data = payload`), con su ruta RomFS: el loader
        # monta `data_root = mod_dir/<data>` y superpone cada fichero relativo
        # a esa raiz (mt_loader.c:398-400,942). Si se copiaran con el `file`
        # del autor (p. ej. `audio/...`), quedarian fuera de `payload/` y no
        # se servirian; ademas `data` no se podria deducir (dos raices).
        otras: list[dict] = []
        for item in (mod.doc.get("romfs") or []):
            if not isinstance(item, dict):
                continue
            if item.get("path") in CONTAINER_FILES:
                continue
            rel = item.get("file")
            romfs_path = item.get("path")
            if not rel or not romfs_path:
                continue
            src = _ruta_segura(mod.path, rel)
            destino_rel = PAYLOAD + "/" + romfs_path
            dst = _ruta_segura(empaque, destino_rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            movida = copy.deepcopy(item)
            movida["file"] = destino_rel
            otras.append(movida)

        # Lote K: el PNG fuente de `[[edit_image]]` viaja en el paquete en su
        # ruta relativa `from_file` (`overlay.py:645-658`); `empaquetar` lo lee
        # del arbol de empaque, asi que hay que copiarlo aqui desde la carpeta
        # del mod o el compilado de un mod con imagen no se puede empaquetar.
        for patch in (getattr(mod, "images", []) or []):
            rel = patch.from_file
            if not rel:
                continue
            src = _ruta_segura(mod.path, rel)
            dst = _ruta_segura(empaque, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)

        nuevas = [{
            "path": nombre,
            "file": PAYLOAD + "/" + nombre,
            "why": "contenedor resultante de aplicar las ediciones declaradas a una copia",
            "size": os.path.getsize(os.path.join(payload, nombre)),
            "sha256": generadas[nombre],
            "original_sha256": originales[nombre],
        } for nombre in CONTAINER_FILES]
        doc["romfs"] = sorted(nuevas + otras,
                              key=lambda e: (str(e.get("path") or ""),
                                             str(e.get("file") or "")))
        with open(os.path.join(empaque, MANIFEST), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(toml_manifest.dumps(doc))

        resultado = empaquetar(empaque, salida=salida, img=img)
        resultado.update({
            "container_source": contenedor.dir,
            "container_copy": copia if keep_work else "(retirada)",
            "compiled_payload": True,
            "game": juego_version,
            "tables_changed": sorted({w["table"] for w in
                                      _tablas_de(aplicado)}),
            "edits": len(declaradas),
            "original_sha256": originales,
            "payload_sha256": generadas,
        })
        return resultado
    finally:
        if not keep_work:
            shutil.rmtree(temporal, ignore_errors=True)


def _tablas_de(aplicado: dict) -> list[dict]:
    """Tablas tocadas según el informe de `apply_mod`."""
    return [t for t in aplicado.get("tables", []) if isinstance(t, dict)]
