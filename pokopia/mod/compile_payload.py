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
             img: str | None = None, runtime_dll: str | None = None) -> dict:
    """Compila un mod declarativo en `.pkmod` con `payload/` real.

    `container_dir` es solo la **fuente de lectura**; la escritura ocurre
    siempre en una copia temporal bajo `work` (por defecto `build/compilados/`).
    Con `keep_work=False` la copia se retira al terminar; el paquete conserva
    los dos ficheros y sus hashes, así que el resultado es auditable sin ella.

    Si la carpeta del mod trae `runtime.toml` (ver `update_runtime.py`), el
    paquete lleva también el componente `bin/windows-x64/mod.dll` y su
    `update_plan.txt`: es lo que reevalúa los `when` con `update` en partida.
    """
    from . import update_runtime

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

    # `runtime.toml` en la carpeta del mod -> componente de Update en partida.
    runtime = update_runtime.leer_runtime(mod.path)
    reglas_runtime: list[dict] = []
    if runtime:
        reglas_runtime = update_runtime.reglas_de(mod, runtime)
        if not reglas_runtime:
            raise ModError("%s declara runtime.toml pero ningun `[[text]]` de #%d "
                           "con `when` y `update` que reevaluar"
                           % (mod.name, update_runtime.NAMES_TABLE),
                           code="update.runtime.vacio", where=mod_dir)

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

        aplicado = apply_mod(mod, copia, write=True, keep_backup=False,
                             romfs_dir=contenedor.dir)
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

        # `[[edit_image]]` sobre un g1t de un `.fdata` del romfs: el `.fdata`
        # reempaquetado queda en `copia/<ruta>` y viaja en `payload/<ruta>` como
        # un fichero de romfs mas (el loader de Recompia sustituye por ruta).
        fdata_cambios: list[dict] = []
        for rel in (aplicado.get("fdata_written") or []):
            src = os.path.join(copia, *rel.split("/"))
            dst = _ruta_segura(empaque, PAYLOAD + "/" + rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            original_rel = os.path.join(contenedor.dir, *rel.split("/"))
            fdata_cambios.append({
                "path": rel,
                "file": PAYLOAD + "/" + rel,
                "why": "fdata con g1t sustituido por EditImage sobre copia",
                "size": os.path.getsize(dst),
                "sha256": _sha256(dst),
                "original_sha256": _sha256(original_rel),
            })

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

        # Adjuntos que `empaquetar(empaque)` vuelve a leer del arbol del mod:
        # JSON de `[[include]]` (expand_includes corre al cargar el empaque),
        # `FromFile` de `[[load]]`, `config.json` e `i18n/*.json` (Lote C).
        # Sin copiarlos, `compile` falla al empaquetar o el `.pkmod` los pierde.
        adjuntos_rel: list[str] = []
        for inc in (getattr(mod, "includes", []) or []):
            adjuntos_rel.extend(inc.files)
        for carga in (getattr(mod, "loads", []) or []):
            if carga.from_file:
                adjuntos_rel.append(carga.from_file)
        if os.path.isfile(os.path.join(mod.path, "config.json")):
            adjuntos_rel.append("config.json")
        carpeta_i18n = os.path.join(mod.path, "i18n")
        if os.path.isdir(carpeta_i18n):
            for nombre in sorted(os.listdir(carpeta_i18n)):
                if nombre.endswith(".json"):
                    adjuntos_rel.append("i18n/" + nombre)
        for rel in dict.fromkeys(adjuntos_rel):
            src = _ruta_segura(mod.path, rel)
            if not os.path.isfile(src):
                raise ModError("falta el adjunto %r del mod (%s)" % (rel, src),
                               code="io", where=mod_dir)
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
        doc["romfs"] = sorted(nuevas + fdata_cambios + otras,
                              key=lambda e: (str(e.get("path") or ""),
                                             str(e.get("file") or "")))

        # Componente de Update en partida: el plan sale de los `[[text]]` de
        # #4919 con `when` + `update` y del contenedor ya compilado (para
        # anotar el largo de cada hueco); la DLL es la compilada aparte.
        extras_runtime: list[str] = []
        runtime_info: dict | None = None
        if runtime:
            pares = {(r["name_index"], r["form"]) for r in reglas_runtime}
            largos = update_runtime.largos_en(copia, pares)
            plan = update_runtime.texto_plan(reglas_runtime, runtime["source"], largos)
            with open(os.path.join(empaque, update_runtime.PLAN_NAME), "w",
                      encoding="utf-8", newline="\n") as fh:
                fh.write(plan)
            dll = update_runtime.ruta_dll(runtime_dll)
            dst_dll = _ruta_segura(empaque, update_runtime.LIB_REL)
            os.makedirs(os.path.dirname(dst_dll), exist_ok=True)
            shutil.copyfile(dll, dst_dll)
            extras_runtime = [update_runtime.PLAN_NAME, update_runtime.LIB_REL]
            runtime_info = {
                "plan": update_runtime.PLAN_NAME, "library": update_runtime.LIB_REL,
                "rules": len(reglas_runtime), "dll": dll,
                "dll_sha256": _sha256(dll),
                "plan_sha256": _sha256(os.path.join(empaque, update_runtime.PLAN_NAME)),
                "largos": {"%d.%d" % k: v for k, v in sorted(largos.items())},
            }

        with open(os.path.join(empaque, MANIFEST), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(toml_manifest.dumps(doc))

        resultado = empaquetar(empaque, salida=salida, img=img,
                               extras=extras_runtime)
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
            "fdata_written": aplicado.get("fdata_written", []),
            "runtime": runtime_info,
        })
        return resultado
    finally:
        if not keep_work:
            shutil.rmtree(temporal, ignore_errors=True)


def _tablas_de(aplicado: dict) -> list[dict]:
    """Tablas tocadas según el informe de `apply_mod`."""
    return [t for t in aplicado.get("tables", []) if isinstance(t, dict)]
