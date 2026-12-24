"""GBSound Mixtapes — biblioteca: varios packs en un solo paquete que convive.

Medido en Modtopia 0.12.3 (docs/HOST.md:97-99; core/src/mt_loader.c,
`overlay_build` :987-994): el overlay es **por ruta de fichero**; si dos mods
traen la misma ruta, gana la raiz del que carga despues y el fichero del otro
no se fusiona. El manifiesto no deja que `data` salga del paquete
(`mt_manifest.c:165`, `mt_zip.c:228-240`), `[[edits]]` no lo aplica Modtopia y
los parches (`patches/`) se aplican contra el fichero original del juego, uno
por mod. Por eso dos `.pkmod` compilados que reescriben el mismo banco/srst no
suman: uno tapa al otro (medido en el banco con el CLI `modtopia 0.12.3`).

La unidad que convive es la **biblioteca**: N packs (sus proyectos del builder)
-> una asignacion disjunta de filas/ordinales/cues -> UN juego de derivados
(contenedor, srst, fdata, root.rdb) -> UN `.pkmod`.

- Cada pack conserva su nombre e id en el reparto (`biblioteca.json`).
- El reparto lo hace el propio `construir()` sobre la lista comun de discos:
  el pack 1 toma las primeras filas libres, el pack 2 las siguientes; cues,
  ordinales y nameIndex distintos; las pistas se anaden al srst al final y el
  banco 0x3a160928 se amplia una vez con los streams de todos.
- Los ficheros grandes se derivan **una vez** para todos los packs, no una vez
  por pack (dos .pkmod de ~2 GB cada uno no caben en un overlay de Modtopia).
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(os.path.dirname(AQUI))
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from . import construir as nucleo  # noqa: E402

#: Formato del fichero de biblioteca (lista de packs del builder).
FORMAT_BIB = "gbsound-mixtapes-biblioteca-1"
#: Formato de un proyecto del builder (`tools/mixtapes/app.py`).
FORMAT_PROY = "gbsound-mixtapes-proyecto-1"
#: Id por defecto del paquete que lleva la biblioteca.
MOD_ID_DEF = "gbsound-mixtapes-biblioteca"


class BibliotecaError(ValueError):
    """Error de la biblioteca (pack que falta, choque de reparto, ...)."""


def _autores(valor):
    """Normaliza `authors` a lista de cadenas (el proyecto lo guarda como lista)."""
    if valor is None:
        return []
    if isinstance(valor, str):
        return [a.strip() for a in valor.split(",") if a.strip()]
    return [str(a).strip() for a in valor if str(a).strip()]


def etiqueta_pack(proy):
    """Nombre legible de un pack: `Nombre [id]` (o solo uno de los dos)."""
    m = (proy or {}).get("mod") or {}
    nombre = (m.get("name") or "").strip()
    ident = (m.get("id") or "").strip()
    if nombre and ident and nombre != ident:
        return "%s [%s]" % (nombre, ident)
    return nombre or ident or "(pack sin nombre)"


def leer_pack(ruta):
    """Lee un proyecto del builder (`.proyecto.json`); devuelve el dict."""
    try:
        with open(ruta, encoding="utf-8") as fh:
            p = json.load(fh)
    except OSError as exc:
        raise BibliotecaError("no se puede leer el pack %s: %s" % (ruta, exc)) from exc
    except ValueError as exc:
        raise BibliotecaError("el pack %s no es JSON valido: %s" % (ruta, exc)) from exc
    if not isinstance(p, dict):
        raise BibliotecaError("el pack %s no es un proyecto del builder" % ruta)
    if p.get("format") != FORMAT_PROY:
        raise BibliotecaError(
            "el pack %s no es un proyecto del builder (format %r; se esperaba %r)"
            % (ruta, p.get("format"), FORMAT_PROY))
    if not isinstance(p.get("discos"), list) or not p["discos"]:
        raise BibliotecaError("el pack %s no tiene discos" % ruta)
    if not isinstance(p.get("mod"), dict):
        raise BibliotecaError("el pack %s no tiene seccion mod" % ruta)
    return p


def _validar_pack(proy, etiqueta):
    """Comprueba lo minimo de un pack antes de fusionarlo."""
    if not isinstance(proy, dict):
        raise BibliotecaError("pack %s: no es un proyecto" % etiqueta)
    discos = proy.get("discos")
    if not isinstance(discos, list) or not discos:
        raise BibliotecaError("pack %s: no tiene discos" % etiqueta)
    comun = proy.get("mod") or {}
    if not isinstance(comun, dict):
        raise BibliotecaError("pack %s: la seccion mod no es un objeto" % etiqueta)
    titulos = []
    for i, d in enumerate(discos, 1):
        if not isinstance(d, dict):
            raise BibliotecaError("pack %s: disco %d no es un objeto" % (etiqueta, i))
        nombre = (d.get("nombre") or "").strip()
        if not nombre:
            raise BibliotecaError("pack %s: disco %d sin nombre" % (etiqueta, i))
        vs = d.get("versiones")
        if not isinstance(vs, list) or not vs:
            raise BibliotecaError("pack %s: disco %d (%s) sin canciones" % (etiqueta, i, nombre))
        titulos.append(nombre)
    return titulos


def componer(packs, *, mod=None, romfs=None):
    """Fusiona varios proyectos del builder en uno.

    `packs`: lista de `(etiqueta, proyecto)` o de proyectos sueltos (la etiqueta
    sale de `mod.name`/`mod.id`). Devuelve `(proyecto_fusionado, reparto)`:
    `proyecto_fusionado` es un proyecto del builder normal cuyos discos son la
    concatenacion en orden de los packs y `reparto["packs"][k]["discos"]` dice
    que indices globales le tocan a cada pack. El reparto de celdas concretas
    (filas de #1097/#537/#23) lo hace `construir()` al construir; luego
    `asignacion()` lo lee del resumen.
    """
    if not packs:
        raise BibliotecaError("la biblioteca no tiene packs")
    etiquetas = []
    discos = []
    retirar = []
    retirar_de = {}
    autores = []
    partes = []
    reparto_packs = []
    vistas = {}
    for n, item in enumerate(packs, 1):
        if isinstance(item, (tuple, list)) and len(item) == 2 and isinstance(item[1], dict):
            etiq, proy = str(item[0]), item[1]
        else:
            proy = item
            etiq = etiqueta_pack(proy)
        if not etiq:
            etiq = "pack %d" % n
        titulos = _validar_pack(proy, etiq)
        for t in titulos:
            if t in vistas:
                raise BibliotecaError(
                    "disco %r repetido: esta en %s y en %s" % (t, vistas[t], etiq))
            vistas[t] = etiq
        m = proy.get("mod") or {}
        for a in _autores(m.get("authors")):
            if a not in autores:
                autores.append(a)
        ini = len(discos)
        discos.extend(copy.deepcopy(d) for d in proy["discos"])
        for r in (proy.get("retirar") or ()):
            try:
                r = int(r)
            except (TypeError, ValueError) as exc:
                raise BibliotecaError("pack %s: retirar tiene un valor no entero (%r)"
                                      % (etiq, r)) from exc
            if r in retirar_de and retirar_de[r] != etiq:
                raise BibliotecaError(
                    "el disco vanilla %d esta en retirar de %s y de %s: quitalo de uno"
                    % (r, retirar_de[r], etiq))
            if r not in retirar:
                retirar.append(r)
            retirar_de[r] = etiq
        canciones = sum(len(d.get("versiones") or []) for d in proy["discos"])
        reparto_packs.append({
            "n": n, "etiqueta": etiq,
            "mod_id": (m.get("id") or "").strip(),
            "version": (m.get("version") or "").strip(),
            "discos": list(range(ini, ini + len(proy["discos"]))),
            "canciones": canciones,
        })
        partes.append("%s (%d disco%s, %d cancion%s)"
                      % (etiq, len(proy["discos"]), "" if len(proy["discos"]) == 1 else "s",
                         canciones, "" if canciones == 1 else "es"))
        etiquetas.append(etiq)

    m = dict(mod or {})
    n_packs = len(reparto_packs)
    autores_def = autores or ["Edu"]
    meta = {
        "id": (m.get("id") or MOD_ID_DEF).strip(),
        "name": (m.get("name") or "GBSound Mixtapes — biblioteca (%d pack%s)"
                 % (n_packs, "" if n_packs == 1 else "s")).strip(),
        "version": (m.get("version") or "0.1.0").strip(),
        "authors": _autores(m.get("authors")) or autores_def,
        "descripcion": (m.get("descripcion")
                        or "Biblioteca de %d pack%s: %s"
                        % (n_packs, "" if n_packs == 1 else "s", "; ".join(partes))).strip(),
    }
    fusion = {
        "format": FORMAT_PROY,
        "romfs": romfs or "",
        "mod": meta,
        "discos": discos,
        "retirar": retirar,
    }
    reparto = {
        "packs": reparto_packs,
        "discos_globales": len(discos),
        "canciones_totales": sum(p["canciones"] for p in reparto_packs),
        "retirar": list(retirar),
    }
    return fusion, reparto


def asignacion(plan, reparto):
    """Lee del resumen (`resumen["discos"]`) las celdas de cada pack y comprueba
    que son disjuntas: filas de #1097, ordinales de #537, filas de #23, cue_id,
    nameIndex y nombre del stream del banco no se repiten entre packs.
    """
    if len(plan) != reparto.get("discos_globales"):
        raise BibliotecaError("el plan tiene %d discos y el reparto %d"
                              % (len(plan), reparto.get("discos_globales", -1)))
    usados = {"fila": {}, "ordinal": {}, "name_index": {}, "cue_row": {}, "cue_id": {},
              "banco": {}}
    salida = []
    for p in reparto["packs"]:
        reg = {"n": p["n"], "etiqueta": p["etiqueta"], "mod_id": p["mod_id"],
               "version": p["version"], "filas_1097": [], "ordinales_537": [],
               "cue_rows": [], "cue_ids": [], "name_index": [], "canciones": [],
               "discos": []}
        for idx in p["discos"]:
            d = plan[idx]
            dd = {"indice_global": idx, "nombre": d.get("nombre"),
                  "fila_1097": d.get("fila"), "ordinal_537": d.get("ordinal"),
                  "name_index": d.get("name_index"),
                  "apariencia": d.get("apariencia"), "pistas": []}
            for campo, valor in (("fila", d.get("fila")), ("ordinal", d.get("ordinal")),
                                 ("name_index", d.get("name_index"))):
                if valor in usados[campo] and usados[campo][valor] != p["etiqueta"]:
                    raise BibliotecaError(
                        "choque de reparto en %s=%r entre %s y %s"
                        % (campo, valor, usados[campo][valor], p["etiqueta"]))
                usados[campo][valor] = p["etiqueta"]
            reg["filas_1097"].append(d.get("fila"))
            reg["ordinales_537"].append(d.get("ordinal"))
            reg["name_index"].append(d.get("name_index"))
            for v in d.get("versiones") or []:
                cr = v.get("cue_rows") or {}
                cid = v.get("cue_id")
                bn = v.get("banco_nombre")
                for chave, val in (("cue_row", cr.get("A")), ("cue_row", cr.get("B")),
                                   ("cue_row", cr.get("C"))):
                    if val in usados[chave] and usados[chave][val] != p["etiqueta"]:
                        raise BibliotecaError("choque de reparto en %s=%r entre %s y %s"
                                              % (chave, val, usados[chave][val], p["etiqueta"]))
                    usados[chave][val] = p["etiqueta"]
                for chave, val in (("cue_id", cid), ("banco", bn)):
                    if val in usados[chave] and usados[chave][val] != p["etiqueta"]:
                        raise BibliotecaError("choque de reparto en %s=%r entre %s y %s"
                                              % (chave, val, usados[chave][val], p["etiqueta"]))
                    usados[chave][val] = p["etiqueta"]
                reg["cue_rows"].extend([cr.get("A"), cr.get("B"), cr.get("C")])
                reg["cue_ids"].append(cid)
                reg["canciones"].append({"n": v.get("n"), "titulo": v.get("titulo"),
                                         "cue_id": cid, "cue_rows": cr,
                                         "banco_nombre": bn})
                dd["pistas"].append(reg["canciones"][-1])
            reg["discos"].append(dd)
        salida.append(reg)
    # el mismo valor no puede repetirse ni dentro de un pack
    for campo in ("fila", "ordinal", "name_index"):
        vals = [x for r in salida for x in r[{"fila": "filas_1097", "ordinal": "ordinales_537",
                                              "name_index": "name_index"}[campo]]]
        if len(vals) != len(set(vals)):
            raise BibliotecaError("valores repetidos en %s dentro de la biblioteca" % campo)
    for campo in ("cue_ids", "cue_rows"):
        vals = [x for r in salida for x in r[campo]]
        if len(vals) != len(set(vals)):
            raise BibliotecaError("valores repetidos en %s dentro de la biblioteca" % campo)
    return {"packs": salida, "disjunto": True,
            "total_discos": len(plan),
            "total_canciones": sum(len(r["cue_ids"]) for r in salida)}


def construir_biblioteca(romfs, packs, out_dir, *, mod=None,
                         log=print, work_dir=None, saltar_audio=False):
    """Construye UN pack con los discos de todos los `packs` (proyectos).

    Llama a `construir.construir()` una vez con la lista fusionada: el reparto
    de filas libres es secuencial y disjunto por construccion. Escribe
    `biblioteca.json` en `out_dir` con el reparto de celdas por pack y
    devuelve el resumen de `construir()` con la clave `biblioteca` anadida.
    """
    fusion, reparto = componer(packs, mod=mod, romfs=romfs)
    meta = fusion["mod"]
    log("biblioteca: %d pack(s), %d disco(s), %d cancion(es) -> un solo .pkmod (%s %s)"
        % (len(reparto["packs"]), reparto["discos_globales"],
           reparto["canciones_totales"], meta["id"], meta["version"]))
    for p in reparto["packs"]:
        log("  pack %d/%d: %s -> %d disco(s) en indices %s"
            % (p["n"], len(reparto["packs"]), p["etiqueta"], len(p["discos"]),
               p["discos"]))
    res = nucleo.construir(
        romfs, fusion["discos"], out_dir,
        mod_id=meta["id"], mod_name=meta["name"], version=meta["version"],
        authors=tuple(meta["authors"]), descripcion=meta["descripcion"],
        retirar=tuple(fusion["retirar"]), log=log, work_dir=work_dir,
        saltar_audio=saltar_audio)
    asig = asignacion(res.get("discos") or [], reparto)
    doc = {
        "format": FORMAT_BIB,
        "mod": meta,
        "packs": asig["packs"],
        "asignacion": asig,
        "disjunto": asig["disjunto"],
    }
    with open(os.path.join(out_dir, "biblioteca.json"), "w", encoding="utf-8",
              newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False, default=str)
        fh.write("\n")
    res["biblioteca"] = doc
    log("biblioteca: reparto disjunto OK: filas #1097 %s ; ordinales #537 %s ; cue_rows #23 %s"
        % ([x for p in asig["packs"] for x in p["filas_1097"]],
           [x for p in asig["packs"] for x in p["ordinales_537"]],
           len([x for p in asig["packs"] for x in p["cue_rows"]])))
    log("biblioteca.json escrito en %s" % os.path.join(out_dir, "biblioteca.json"))
    return res


def cargar_biblioteca(ruta):
    """Lee un `biblioteca.json`: devuelve `(doc, [proyectos])`."""
    with open(ruta, encoding="utf-8") as fh:
        bib = json.load(fh)
    if bib.get("format") != FORMAT_BIB:
        raise BibliotecaError("el fichero %s no es una biblioteca (%r)"
                              % (ruta, bib.get("format")))
    base = os.path.dirname(os.path.abspath(ruta))
    proyectos = []
    for item in bib.get("packs") or []:
        if isinstance(item, str):
            r = item if os.path.isabs(item) else os.path.join(base, item)
            proyectos.append(leer_pack(r))
        elif isinstance(item, dict):
            proyectos.append(item)
        else:
            raise BibliotecaError("packs de la biblioteca: entrada invalida %r" % (item,))
    return bib, proyectos


def guardar_biblioteca(ruta, rutas_packs, *, mod=None):
    """Escribe una biblioteca a partir de rutas de proyectos del builder."""
    if not rutas_packs:
        raise BibliotecaError("hacen falta al menos un pack para la biblioteca")
    bib = {
        "format": FORMAT_BIB,
        "mod": dict(mod or {}),
        "packs": [os.path.abspath(r) for r in rutas_packs],
    }
    with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(bib, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return bib


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="python -m tools.mixtapes.biblioteca",
        description="GBSound Mixtapes — biblioteca: varios packs en un .pkmod que convive")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("componer", help="fusiona packs en un proyecto y muestra el reparto")
    c.add_argument("--pack", action="append", default=[], required=True,
                   help="proyecto .json del builder (repetible)")
    c.add_argument("--romfs", default="", help="romfs base (solo se anota en el proyecto)")
    c.add_argument("--id", dest="mod_id", default="", help="id del mod fusionado")
    c.add_argument("--name", default="", help="nombre del mod fusionado")
    c.add_argument("--version", default="", help="version del mod fusionado")
    c.add_argument("--out", default="", help="escribe el proyecto fusionado en este .json")

    b = sub.add_parser("construir", help="construye el .pkmod de la biblioteca")
    b.add_argument("--romfs", required=True)
    b.add_argument("--pack", action="append", default=[], help="proyecto .json (repetible)")
    b.add_argument("--biblioteca", default="", help="biblioteca.json en vez de --pack")
    b.add_argument("--out", required=True, help="carpeta de salida del pack")
    b.add_argument("--work", default="", help="carpeta de trabajo (entrada/audio)")
    b.add_argument("--id", dest="mod_id", default="", help="id del mod fusionado")
    b.add_argument("--name", default="", help="nombre del mod fusionado")
    b.add_argument("--version", default="", help="version del mod fusionado")
    b.add_argument("--saltar-audio", action="store_true",
                   help="solo para pruebas: no codifica el audio")

    w = sub.add_parser("validar", help="comprueba que los packs se pueden fusionar")
    w.add_argument("--pack", action="append", default=[], required=True)
    w.add_argument("--biblioteca", default="")

    a = ap.parse_args(argv)
    mod = {}
    if getattr(a, "mod_id", ""):
        mod["id"] = a.mod_id
    if getattr(a, "name", ""):
        mod["name"] = a.name
    if getattr(a, "version", ""):
        mod["version"] = a.version
    try:
        if a.cmd in ("componer", "construir", "validar"):
            packs = [leer_pack(r) for r in a.pack]
            if getattr(a, "biblioteca", ""):
                _bib, packs = cargar_biblioteca(a.biblioteca)
            if not packs:
                raise BibliotecaError("hacen falta packs (--pack o --biblioteca)")
            if a.cmd == "componer":
                fusion, reparto = componer(packs, mod=mod, romfs=getattr(a, "romfs", ""))
                print("packs: %d ; discos: %d ; canciones: %d"
                      % (len(reparto["packs"]), reparto["discos_globales"],
                         reparto["canciones_totales"]))
                for p in reparto["packs"]:
                    print("  %d) %s -> discos globales %s (%d cancion%s)"
                          % (p["n"], p["etiqueta"], p["discos"], p["canciones"],
                             "" if p["canciones"] == 1 else "es"))
                if a.out:
                    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
                        json.dump(fusion, fh, indent=2, ensure_ascii=False)
                        fh.write("\n")
                    print("proyecto fusionado: %s" % a.out)
                return 0
            if a.cmd == "validar":
                fusion, reparto = componer(packs, mod=mod)
                print("OK: %d pack(s) componen sin choque: %d disco(s), %d cancion(es)"
                      % (len(reparto["packs"]), reparto["discos_globales"],
                         reparto["canciones_totales"]))
                return 0
            res = construir_biblioteca(a.romfs, packs, a.out, mod=mod or None,
                                       log=print, work_dir=a.work or None,
                                       saltar_audio=a.saltar_audio)
            print("OK: pack %s con %d pack(s) de la biblioteca"
                  % (res["mod"]["id"], len(res["biblioteca"]["packs"])))
            return 0
    except (BibliotecaError, nucleo.BuilderError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
