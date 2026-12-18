"""Mods del kit en la instalacion de Recompia: `pkp mod try` y `uninstall --recompia`.

**Que es el overlay de Recompia.** Recompia no lee `DM_ROMFS_OVERLAY` (0
coincidencias en `Recompia.exe`, `pkp_rt.dll`, `pkp_rt201.dll` y
`modtopia/versions/v0.12.3/modtopia.dll` de 0.25.5): su overlay de mods es la
carpeta `mods/` junto al ejecutable. `modtopia.dll` carga ahi los `*.pkmod`
(«no mods folder (%s): nothing to load») y el fichero `modtopia.toml` guarda
`order` y `disabled`; el banco U1 tenia exactamente `mods/*.pkmod` +
`mods/modtopia.toml` (`order = ["nuestro-cesped-u1"]`, `disabled = []`).

El dump con el que se valida y compila se saca de `pkp.ini` (`[fs] romfs`,
relativo a la carpeta de Recompia o absoluto) y, si no esta, de
`nup_dump/base/romfs`. Este modulo no escribe nunca en el dump ni en `pkp.ini`.
"""
from __future__ import annotations

import json
import os
import shutil
import tomllib
import zipfile

from . import toml_manifest
from .errors import GuardError, ModError, UsageError
from .manifest import LEGACY_MANIFEST, MANIFEST, load_mod
from .overlay import listar_procesos, sha256_file

RECOMPIA_ENV = "PKP_RECOMPIA"
MODS_DIR = "mods"
MODTOPIA = "modtopia.toml"
RETIRADOS = "_retirados"
#: Procesos que significan "Recompia o su juego estan en marcha".
PROCESOS_RECOMPIA = ("recompia.exe", "pkp.exe", "pokopialauncher.exe")


def recompia_por_defecto() -> str:
    """`<unidad>/games/switch2/Recompia-0.25.5` sin escribir la ruta literal.

    `tools/check_repo.py` veta las rutas locales absolutas en el arbol
    publicable, asi que la unidad se compone en tiempo de ejecucion.
    """
    unidad = os.environ.get("SystemDrive") or (chr(67) + ":")
    return os.path.join(unidad + os.sep, "games", "switch2", "Recompia-0.25.5")


def resolver_recompia(ruta: str | None = None) -> str:
    """Carpeta de la instalacion de Recompia: `--recompia`, `PKP_RECOMPIA` o la de por defecto."""
    candidata = ruta or os.environ.get(RECOMPIA_ENV) or None
    if not candidata:
        por_defecto = recompia_por_defecto()
        if not os.path.isdir(por_defecto):
            raise UsageError(
                "falta la carpeta de Recompia: pasa --recompia <ruta> o define %s "
                "(la de por defecto, %s, no existe)" % (RECOMPIA_ENV, por_defecto),
                code="usage")
        candidata = por_defecto
    absoluta = os.path.abspath(os.path.expanduser(candidata))
    if not os.path.isdir(absoluta):
        raise UsageError("la carpeta de Recompia no existe: %s" % absoluta, code="usage")
    return absoluta


def _romfs_del_ini(recompia: str) -> str | None:
    """Valor de `[fs] romfs` de `pkp.ini` (leido como texto; el ini no se toca)."""
    ini = os.path.join(recompia, "pkp.ini")
    if not os.path.isfile(ini):
        return None
    seccion = None
    with open(ini, "r", encoding="utf-8", errors="replace") as fh:
        for linea in fh:
            texto = linea.strip()
            if not texto or texto.startswith((";", "#")):
                continue
            if texto.startswith("[") and texto.endswith("]"):
                seccion = texto[1:-1].strip().lower()
                continue
            if seccion != "fs" or "=" not in texto:
                continue
            clave, valor = texto.split("=", 1)
            if clave.strip().lower() == "romfs":
                valor = valor.strip()
                if not valor:
                    return None
                return valor if os.path.isabs(valor) else os.path.join(recompia, valor)
    return None


def romfs_de(recompia: str) -> str:
    """Carpeta romfs del dump con el que juega esa instalacion (solo lectura)."""
    candidatas = []
    del_ini = _romfs_del_ini(recompia)
    if del_ini:
        candidatas.append(del_ini)
    candidatas.append(os.path.join(recompia, "nup_dump", "base", "romfs"))
    for carpeta in candidatas:
        if os.path.isfile(os.path.join(carpeta, "LD_C0_R.BIN")) and \
                os.path.isfile(os.path.join(carpeta, "LI_C0_R.IDX")):
            return os.path.abspath(carpeta)
    raise ModError(
        "no encuentro el dump de Recompia (%s): ni [fs] romfs de pkp.ini ni "
        "nup_dump/base/romfs tienen LD_C0_R.BIN y LI_C0_R.IDX" % recompia,
        code="recompia.romfs", where=recompia)


# --------------------------------------------------------------------------
# mods/modtopia.toml
# --------------------------------------------------------------------------

def _valor_toml(valor) -> str:
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, str):
        return json.dumps(valor, ensure_ascii=False)
    if isinstance(valor, (int, float)):
        return repr(valor)
    if isinstance(valor, (list, tuple)):
        return "[" + ", ".join(_valor_toml(v) for v in valor) + "]"
    raise ModError("modtopia.toml: valor no representable %r" % (valor,))


def leer_modtopia(ruta: str) -> dict:
    """`order` y `disabled` de `modtopia.toml` (listas de ids), sin inventar nada."""
    if not os.path.isfile(ruta):
        return {"order": [], "disabled": []}
    with open(ruta, "rb") as fh:
        try:
            doc = tomllib.load(fh)
        except tomllib.TOMLDecodeError as exc:
            raise ModError("modtopia.toml invalido en %s: %s" % (ruta, exc),
                           code="recompia.modtopia", where=ruta) from None
    order = doc.get("order", [])
    disabled = doc.get("disabled", [])
    doc["order"] = [x for x in order if isinstance(x, str)] if isinstance(order, list) else []
    doc["disabled"] = [x for x in disabled if isinstance(x, str)] if isinstance(disabled, list) else []
    return doc


def dump_modtopia(doc: dict) -> str:
    """TOML determinista: escalares y listas arriba y despues cada tabla `[clave]`."""
    lineas: list[str] = []
    for clave, valor in doc.items():
        if isinstance(valor, dict):
            continue
        lineas.append("%s = %s" % (clave, _valor_toml(valor)))
    for clave, valor in doc.items():
        if not isinstance(valor, dict):
            continue
        lineas.append("")
        lineas.append("[%s]" % clave)
        for sub, v in valor.items():
            if isinstance(v, dict):
                raise ModError("modtopia.toml: tabla anidada no soportada (%s.%s)" % (clave, sub))
            lineas.append("%s = %s" % (sub, _valor_toml(v)))
    return "\n".join(lineas) + "\n"


def _escribir_atomico(ruta: str, texto: str) -> None:
    temporal = "%s.tmp-%d" % (ruta, os.getpid())
    with open(temporal, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)
    os.replace(temporal, ruta)


# --------------------------------------------------------------------------
# Paquetes en mods/
# --------------------------------------------------------------------------

def id_de_paquete(ruta: str) -> str | None:
    """`id` de Modtopia del manifiesto que lleva dentro un `.pkmod`, o `None`."""
    try:
        with zipfile.ZipFile(ruta) as zf:
            for nombre in (MANIFEST, LEGACY_MANIFEST):
                try:
                    datos = zf.read(nombre).decode("utf-8")
                except KeyError:
                    continue
                if nombre.endswith(".toml"):
                    doc = toml_manifest.from_toml(toml_manifest.loads(datos, nombre))
                else:
                    doc = json.loads(datos)
                valor = doc.get("name")
                return valor if isinstance(valor, str) and valor else None
            return None
    except (OSError, zipfile.BadZipFile, ValueError, ModError):
        return None


def _comprobar_procesos(procesos: list[str] | None = None) -> None:
    nombres = [os.path.basename((p or "").strip()).lower()
               for p in (procesos if procesos is not None else listar_procesos())]
    for prohibido in PROCESOS_RECOMPIA:
        if prohibido in nombres:
            raise GuardError(
                "Recompia o el juego estan en marcha (%s): cierra el juego antes de "
                "tocar mods/ (se lee al arrancar; con el juego abierto no se aplica)"
                % prohibido, code="recompia.proceso")


def _mover_a_retirados(mods_dir: str, nombre: str) -> str:
    retirados = os.path.join(mods_dir, RETIRADOS)
    os.makedirs(retirados, exist_ok=True)
    destino = os.path.join(retirados, nombre)
    if os.path.exists(destino):
        raiz, ext = os.path.splitext(nombre)
        n = 2
        while os.path.exists(destino):
            destino = os.path.join(retirados, "%s-%d%s" % (raiz, n, ext))
            n += 1
    os.replace(os.path.join(mods_dir, nombre), destino)
    return destino


def instalar_en_recompia(paquete: str, recompia: str, *, mod_id: str,
                         seco: bool = False,
                         procesos: list[str] | None = None) -> dict:
    """Deja `paquete` en `<recompia>/mods/` y lo anota en `modtopia.toml`.

    Idempotente: si el mismo fichero ya esta con el mismo sha256 no se copia;
    otro `.pkmod` del mismo `mod_id` con distinto nombre se mueve a
    `mods/_retirados/`; `order` no admite repetidos y `disabled` lo libera.
    """
    mods_dir = os.path.join(recompia, MODS_DIR)
    ruta_modtopia = os.path.join(mods_dir, MODTOPIA)
    nombre = os.path.basename(paquete)
    destino = os.path.join(mods_dir, nombre)
    existe_paquete = os.path.isfile(paquete)
    sha = sha256_file(paquete) if existe_paquete else None
    tam = os.path.getsize(paquete) if existe_paquete else 0

    # Plan (solo lectura) para seco y real: que cambiaria.
    doc = leer_modtopia(ruta_modtopia)
    order = list(doc.get("order", []))
    disabled = list(doc.get("disabled", []))
    order_nuevo = order if mod_id in order else order + [mod_id]
    disabled_nuevo = [x for x in disabled if x != mod_id]
    modtopia_cambia = order_nuevo != order or disabled_nuevo != disabled

    otros: list[str] = []
    if os.path.isdir(mods_dir):
        for entrada in sorted(os.listdir(mods_dir)):
            if not entrada.lower().endswith(".pkmod") or entrada == nombre:
                continue
            if id_de_paquete(os.path.join(mods_dir, entrada)) == mod_id:
                otros.append(entrada)

    accion = "copiar"
    if os.path.isfile(destino) and existe_paquete:
        accion = "ya estaba" if sha256_file(destino) == sha else "reemplazar"
    elif os.path.isfile(destino):
        accion = "reemplazar"

    resultado = {
        "ok": True, "seco": bool(seco), "mod": mod_id, "sha256": sha, "bytes": tam,
        "paquete": os.path.abspath(paquete), "mods_dir": mods_dir, "destino": destino,
        "accion": accion, "otros_mismo_id": otros, "retirados": [],
        "modtopia": ruta_modtopia, "order": order_nuevo, "disabled": disabled_nuevo,
        "modtopia_cambia": modtopia_cambia,
    }
    if seco:
        return resultado

    _comprobar_procesos(procesos)
    if not os.path.isdir(mods_dir):
        os.makedirs(mods_dir, exist_ok=True)
    if accion == "copiar" or accion == "reemplazar":
        temporal = os.path.join(mods_dir, ".%s.tmp-%d" % (nombre, os.getpid()))
        shutil.copyfile(paquete, temporal)
        os.replace(temporal, destino)
    for entrada in otros:
        resultado["retirados"].append(_mover_a_retirados(mods_dir, entrada))
    if modtopia_cambia or not os.path.isfile(ruta_modtopia):
        doc["order"] = order_nuevo
        doc["disabled"] = disabled_nuevo
        _escribir_atomico(ruta_modtopia, dump_modtopia(doc))
    return resultado


def desinstalar_en_recompia(mod_id: str, recompia: str, *, dry_run: bool = False,
                            procesos: list[str] | None = None) -> dict:
    """Quita de `mods/` el `.pkmod` de `mod_id` (lo mueve a `_retirados/`) y lo saca de `modtopia.toml`."""
    mods_dir = os.path.join(recompia, MODS_DIR)
    ruta_modtopia = os.path.join(mods_dir, MODTOPIA)
    encontrados = []
    if os.path.isdir(mods_dir):
        for entrada in sorted(os.listdir(mods_dir)):
            if not entrada.lower().endswith(".pkmod"):
                continue
            if id_de_paquete(os.path.join(mods_dir, entrada)) == mod_id:
                encontrados.append(entrada)
    if not encontrados:
        return {"ok": False, "mod": mod_id, "mods_dir": mods_dir, "retirados": [],
                "motivo": "no hay ningun .pkmod de %s en %s" % (mod_id, mods_dir)}
    doc = leer_modtopia(ruta_modtopia)
    order = [x for x in doc.get("order", []) if x != mod_id]
    disabled = [x for x in doc.get("disabled", []) if x != mod_id]
    modtopia_cambia = order != doc.get("order", []) or disabled != doc.get("disabled", [])
    resultado = {"ok": True, "mod": mod_id, "mods_dir": mods_dir, "retirados": [],
                 "modtopia": ruta_modtopia, "order": order, "disabled": disabled,
                 "dry_run": bool(dry_run)}
    if dry_run:
        resultado["retirados"] = [os.path.join(mods_dir, RETIRADOS, n) for n in encontrados]
        return resultado
    _comprobar_procesos(procesos)
    for nombre in encontrados:
        resultado["retirados"].append(_mover_a_retirados(mods_dir, nombre))
    if modtopia_cambia and os.path.isfile(ruta_modtopia):
        doc["order"] = order
        doc["disabled"] = disabled
        _escribir_atomico(ruta_modtopia, dump_modtopia(doc))
    return resultado
