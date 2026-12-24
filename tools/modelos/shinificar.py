#!/usr/bin/env python3
"""Shinydex — motor de repintado de una especie por RECETA declarativa (Pokopia 3.0.0).

Cada especie es un JSON en `tools/modelos/recetas/<id>.json` (datos, no codigo):
su cadena medida (forma -> paquete -> modelo -> g1m -> ktid), las regiones de
color con sus anclas RGB medidas y sus vecinos de mezcla/antialias, el tono
objetivo sacado del dibujo oficial del shiny, la regla de los iconos y los
umbrales de validacion. `tools/modelos/PROTOCOLO-REPINTADO.md` explica como
medir y rellenar una receta nueva; el caso resuelto es `recetas/gyarados.json`.
La receta se puede comprobar sin escribir nada con `medir`/`analizar`, se
construye con `construir` (validando los pixeles ANTES de empaquetar y el
resultado en frio DESPUES) y se puede validar un mod ya construido con `validar`.

Que hace `construir` (solo lectura del dump):
  1. Resuelve la forma con `personajes.py` (misma cadena que `personajes.py ruta`).
  2. Selecciona los g1t del ktid por geometria (`seleccion`: p.ej. DXT1 1024x1024)
     y les da el papel que la receta declara por `name_hash`.
  3. Decodifica cada mip, clasifica los pixeles por COLOR REAL contra las anclas
     medidas de la receta (recta de mezcla vecino<->ancla en RGB para el
     antialias; familia residual por ventana de tono/saturacion declarada), y
     aplica el mapeo por region: tono objetivo conservando S y V, o giro continuo
     de tono en los mapas de sombreado. Reglas de una misma textura deben ser
     disjuntas (ningun pixel fuera de su region).
  4. Recompila cada bloque 4x4 solo si toca la mascara (el resto conserva sus
     bytes) y valida el resultado decodificado ANTES de empaquetar: histogramas
     por region, diferencias antes/despues, cero pixeles de la familia de origen
     restantes, cero transparentes pintados, nada fuera de la mascara mas alla
     del ruido de recompresion, tamano/dims/mips intactos.
  5. Descubre los iconos de especie `icon_poke_NNNN_*` por el texinfo y su g1t
     previo (mismo hecho medido en t_865c0001), les aplica la regla de iconos y
     los mete en su bundle.
  6. Empaqueta cada `.fdata` en su MISMA ranura (`fdata.slot_entry`: mismo offset
     y mismo entry_size; `repack` de una vez; es la forma de `inject(route="slot")`)
     para que `root.rdb` siga valiendo (7.711/7.711 y 7.872/7.872 en 3.0.0).
  7. Valida en frio: lee del disco el mod generado, compara cabeceras de todas
     las entradas con el dump, relee cada ranura y comprueba sha256/hash del g1t,
     que solo cambian bytes dentro de las ranuras declaradas, y que `mod.toml`
     declara los tamanos y sha256 reales. Con `--comprobar-regresion` ademas
     contrasta los sha256 del payload con los esperados de la receta (Gyarados).

El repo no lleva ningun byte del juego: esto es la receta (JSON + codigo); el
binario se genera en `build/` a partir del dump del usuario.

Uso:
    python tools/modelos/shinificar.py medir     --romfs <romfs> --form 121
    python tools/modelos/shinificar.py analizar  --romfs <romfs> --receta tools/modelos/recetas/gyarados.json
    python tools/modelos/shinificar.py construir --romfs <romfs> --receta tools/modelos/recetas/gyarados.json \
        --salida build/shinydex-gyarados --paquete-dir build/pkmod --comprobar-regresion
    python tools/modelos/shinificar.py validar   --romfs <romfs> --moddir build/shinydex-gyarados \
        --receta tools/modelos/recetas/gyarados.json --informe build/shinydex-gyarados.json

Dependencias: las del backend de texturas del kit (numpy, imagecodecs, etcpak);
no se declara ninguna nueva.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import os
import struct
import sys
import zlib

_KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _KIT not in sys.path:
    sys.path.insert(0, _KIT)
_AQUI = os.path.dirname(os.path.abspath(__file__))
if _AQUI not in sys.path:
    sys.path.insert(0, _AQUI)

import personajes as PJ  # noqa: E402  (herramienta hermana, mismo directorio)
import piezas as PZ  # noqa: E402  (mascaras UV por pieza anatomica del g1m)
from pokopia import fdata, g1t, textures  # noqa: E402

#: Recetas versionadas (una por especie; la tabla es dato, no codigo).
RECETAS_DIR = os.path.join(_AQUI, "recetas")
RECETA_POR_DEFECTO = os.path.join(RECETAS_DIR, "gyarados.json")

#: Bundle de modelos de personajes del build 3.0.0 (por defecto; la receta puede
#: declarar otro en `fdata_mundo`).
REL_FDATA_MUNDO = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"

#: Bundles de iconos de especie del build 3.0.0 (censo de t_865c0001).
FDATAS_ICONOS = (
    "motor_asset_re/KIDS_PLATFORM_OUNCE/0x00011c54.fdata",
    "motor_asset_re/KIDS_PLATFORM_OUNCE/MountPoint_1/0x00176283.fdata",
    "motor_asset_re/KIDS_PLATFORM_OUNCE/MountPoint_2/0x0017d6e2.fdata",
    "motor_asset_re/KIDS_PLATFORM_OUNCE/MountPoint_3/0x00184b41.fdata",
)

T_G1T = 0xAFBEC60C
T_TEXINFO = 0xF20DE437
G1T_KTID = T_G1T
TEXINFO_KTID = T_TEXINFO

GAME_VERSION = "3.0.0"
CONTAINER_MD5 = {
    "LD_C0_R.BIN": "13b92e73cb22de116762d9a838a7e4a3",
    "LI_C0_R.IDX": "4b20a3165d10e7eb672d527754a5e328",
}

_TIPOS_REGLA = ("color_a_tono", "giro_tono", "giro_banda", "proyeccion", "solido", "escala",
                "conservar")
_VALIDACION_DEFECTO = {
    "diff_fuera_visible_max": 48.0,   # ruido de recompresion BC en bloques tocados
    "diff_fuera_medio_max": 1.0,      # media de |delta| RGB fuera de la mascara
    "familia_restante_max": 0,        # pixeles que siguen en la familia de origen
    "azules_restantes_max": 0,        # pixeles azules que quedan tras la regla
    "palidos_frios_max": 0,           # blancos/azulados frios sin colorear
    "sin_clasificar_max": 0,          # texeles de pieza que ninguna regla reclama
    "alfa_transparentes_pintados_max": 0,
    "solapes_max": 0,
    "pixeles_repintados_min": 1,
}


# --------------------------------------------------------------------------- utils
def _np():
    import numpy as np
    return np


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _sha256_bytes(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def _hex(v) -> int:
    return v if isinstance(v, int) else int(str(v), 0)


def _hex8(v) -> str:
    return "0x%08x" % _hex(v)


def _hsv(rgb):
    """rgb float32 (...,3) en 0..1 -> (tono 0..360, saturacion 0..1, valor 0..1)."""
    np = _np()
    mx = rgb.max(-1)
    mn = rgb.min(-1)
    d = mx - mn
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.zeros_like(mx)
    nz = d > 1e-6
    es_r = nz & (mx == r)
    es_g = nz & (mx == g) & ~es_r
    es_b = nz & ~es_r & ~es_g
    h[es_r] = np.mod(((g - b)[es_r] / d[es_r]), 6.0)
    h[es_g] = (b - r)[es_g] / d[es_g] + 2.0
    h[es_b] = (r - g)[es_b] / d[es_b] + 4.0
    h = h * 60.0
    s = np.where(mx > 0, d / np.maximum(mx, 1e-9), 0.0)
    return h, s, mx


def _rgb_de_hsv(h, s, v):
    """HSV (tono 0..360, s, v en 0..1) -> rgb float (...,3) en 0..1."""
    np = _np()
    h = np.mod(h, 360.0) / 60.0
    c = v * s
    x = c * (1.0 - np.abs(np.mod(h, 2.0) - 1.0))
    m = v - c
    z = np.zeros_like(h)
    i = h.astype(np.int32) % 6
    r = np.choose(i, [c, x, z, z, x, c])
    g = np.choose(i, [x, c, c, x, z, z])
    b = np.choose(i, [z, z, x, c, c, x])
    return np.dstack([r + m, g + m, b + m])


# --------------------------------------------------------------------------- receta
def _num(valor, campo: str, errores: list, minimo=None, maximo=None):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        errores.append("%s: se esperaba numero, hay %r" % (campo, valor))
        return None
    v = float(valor)
    if minimo is not None and v < minimo:
        errores.append("%s: %g < minimo %g" % (campo, v, minimo))
    if maximo is not None and v > maximo:
        errores.append("%s: %g > maximo %g" % (campo, v, maximo))
    return v


def _rgb3(valor, campo: str, errores: list):
    if not isinstance(valor, (list, tuple)) or len(valor) != 3:
        errores.append("%s: se esperaba [r,g,b], hay %r" % (campo, valor))
        return None
    for i, x in enumerate(valor):
        _num(x, "%s[%d]" % (campo, i), errores, 0.0, 255.0)
    return [float(x) for x in valor]


def _num_hex(valor, campo: str, errores: list) -> int:
    try:
        return _hex(valor)
    except Exception:
        errores.append("%s: no es un entero/hex valido: %r" % (campo, valor))
        return 0


def validar_receta(rec: dict) -> None:
    """Comprueba la forma de la receta; lanza SystemExit con todos los fallos."""
    errores: list[str] = []
    if not isinstance(rec, dict):
        raise SystemExit("receta invalida: la raiz no es un objeto JSON")
    if rec.get("esquema") != 1:
        errores.append("esquema: se esperaba 1, hay %r" % (rec.get("esquema"),))
    for k in ("id", "especie"):
        if not isinstance(rec.get(k), str) or not rec.get(k):
            errores.append("%s: falta o no es texto" % k)
    if not isinstance(rec.get("forma"), int) or rec.get("forma", 0) <= 0:
        errores.append("forma: falta o no es entero positivo")
    cad = rec.get("cadena")
    if not isinstance(cad, dict):
        errores.append("cadena: falta el objeto")
    else:
        for k in ("paquete", "modelo_oid", "g1m", "ktid"):
            if not cad.get(k):
                errores.append("cadena.%s: falta" % k)
            elif k != "paquete":
                _num_hex(cad[k], "cadena.%s" % k, errores)
    objetivo = rec.get("objetivo")
    if not isinstance(objetivo, dict):
        errores.append("objetivo: falta el objeto")
    else:
        _num(objetivo.get("tono"), "objetivo.tono", errores, 0.0, 360.0)
        if not objetivo.get("fuente_shiny"):
            errores.append("objetivo.fuente_shiny: falta la cita del dibujo oficial del shiny")
    sel = rec.get("seleccion")
    if not isinstance(sel, dict):
        errores.append("seleccion: falta el objeto")
    else:
        if not isinstance(sel.get("formato"), str) or not sel.get("formato"):
            errores.append("seleccion.formato: falta")
        for k in ("ancho", "alto"):
            if not isinstance(sel.get(k), int) or sel.get(k) <= 0:
                errores.append("seleccion.%s: falta o no es entero positivo" % k)
    fdata_mundo = rec.get("fdata_mundo", REL_FDATA_MUNDO)
    if not isinstance(fdata_mundo, str) or ".." in fdata_mundo or fdata_mundo.startswith("/"):
        errores.append("fdata_mundo: ruta relativa invalida")

    piezas_rec = rec.get("piezas")
    nombres_piezas: set[str] = set()
    if piezas_rec is not None:
        if not isinstance(piezas_rec, dict):
            errores.append("piezas: no es un objeto")
            piezas_rec = None
        else:
            if "g1m" in piezas_rec:
                _num_hex(piezas_rec["g1m"], "piezas.g1m", errores)
            if "dilatar" in piezas_rec:
                _num(piezas_rec["dilatar"], "piezas.dilatar", errores, 0.0, 16.0)
            defs = piezas_rec.get("definiciones")
            if not isinstance(defs, dict) or not defs:
                errores.append("piezas.definiciones: falta el objeto de piezas")
                defs = {}
            for nom, d in defs.items():
                pp = "piezas.definiciones.%s" % nom
                if not isinstance(nom, str) or not nom or nom == "resto":
                    errores.append("%s: nombre de pieza invalido" % pp)
                    continue
                if not isinstance(d, dict):
                    errores.append("%s: no es un objeto" % pp)
                    continue
                if not isinstance(d.get("submalla"), int) or d["submalla"] < 0:
                    errores.append("%s.submalla: falta o no es entero >= 0" % pp)
                raices = d.get("raices")
                if (not isinstance(raices, list) or not raices
                        or not all(isinstance(x, int) and x >= 0 for x in raices)):
                    errores.append("%s.raices: se esperaba lista de enteros >= 0" % pp)
                elif len(set(raices)) != len(raices):
                    errores.append("%s.raices: hay raices repetidas" % pp)
                nombres_piezas.add(nom)
            if not defs:
                piezas_rec = None

    def _lista_piezas(valor, campo):
        if not isinstance(valor, list) or not all(isinstance(x, str) for x in valor):
            errores.append("%s: se esperaba lista de nombres de pieza" % campo)
            return []
        for x in valor:
            if x not in nombres_piezas:
                errores.append("%s: pieza %r no declarada en piezas.definiciones" % (campo, x))
        return valor

    regiones = rec.get("regiones")
    vistos: set[int] = set()
    if not isinstance(regiones, list) or not regiones:
        errores.append("regiones: falta la lista (al menos una region)")
        regiones = []
    for i, reg in enumerate(regiones):
        pre = "regiones[%d]" % i
        if not isinstance(reg, dict):
            errores.append("%s: no es un objeto" % pre)
            continue
        if not reg.get("nombre"):
            errores.append("%s.nombre: falta" % pre)
        g1ts = reg.get("g1t")
        if not isinstance(g1ts, list) or not g1ts:
            errores.append("%s.g1t: falta la lista de hashes" % pre)
            g1ts = []
        for j, g in enumerate(g1ts):
            h = _num_hex(g, "%s.g1t[%d]" % (pre, j), errores)
            if h in vistos:
                errores.append("%s.g1t[%d]: 0x%08x repetido en dos regiones" % (pre, j, h))
            vistos.add(h)
        if reg.get("mascaras") is not None:
            _lista_piezas(reg["mascaras"], pre + ".mascaras")
        if reg.get("exenciones") is not None:
            _lista_piezas(reg["exenciones"], pre + ".exenciones")
        mats = reg.get("materiales")
        if mats is not None:
            if not isinstance(mats, dict) or not mats:
                errores.append("%s.materiales: falta el objeto material->g1t" % pre)
            else:
                for k, v in mats.items():
                    if not str(k).isdigit():
                        errores.append("%s.materiales: %r no es indice de material" % (pre, k))
                    for j, g in enumerate(v if isinstance(v, list) else [v]):
                        _num_hex(g, "%s.materiales.%s[%d]" % (pre, k, j), errores)
        reglas = reg.get("reglas")
        if not isinstance(reglas, list) or not reglas:
            errores.append("%s.reglas: falta la lista (al menos una regla)" % pre)
            reglas = []
        for j, rl in enumerate(reglas):
            p = "%s.reglas[%d]" % (pre, j)
            if not isinstance(rl, dict):
                errores.append("%s: no es un objeto" % p)
                continue
            tipo = rl.get("tipo")
            if tipo not in _TIPOS_REGLA:
                errores.append("%s.tipo: %r no es uno de %s" % (p, tipo, _TIPOS_REGLA))
                continue
            if rl.get("piezas") is not None:
                _lista_piezas(rl["piezas"], p + ".piezas")
                if not reg.get("mascaras"):
                    errores.append("%s.piezas: la region no declara 'mascaras'" % p)
            if "pisa" in rl and not isinstance(rl["pisa"], bool):
                errores.append("%s.pisa: se esperaba booleano" % p)
            if "resto" in rl:
                if not isinstance(rl["resto"], bool):
                    errores.append("%s.resto: se esperaba booleano" % p)
                elif rl["resto"] and not reg.get("mascaras"):
                    errores.append("%s.resto: la region no declara 'mascaras'" % p)
            if tipo == "escala":
                par = rl.get("par")
                if not isinstance(par, list) or len(par) != 2:
                    errores.append("%s.par: se esperaban dos RGB [oscuro, claro]" % p)
                else:
                    _rgb3(par[0], p + ".par[0]", errores)
                    _rgb3(par[1], p + ".par[1]", errores)
                v0 = _num(rl.get("v_min"), p + ".v_min", errores, 0.0, 1.0)
                v1 = _num(rl.get("v_max"), p + ".v_max", errores, 0.0, 1.0)
                if v0 is not None and v1 is not None and v0 >= v1:
                    errores.append("%s: v_min >= v_max" % p)
                filtro = rl.get("filtro")
                if filtro is not None:
                    if not isinstance(filtro, dict):
                        errores.append("%s.filtro: no es un objeto" % p)
                    else:
                        for k in filtro:
                            if k not in ("s_min", "s_max", "h_min", "h_max", "v_min", "v_max"):
                                errores.append("%s.filtro.%s: umbral desconocido" % (p, k))
                        for k in ("s_min", "s_max", "v_min", "v_max"):
                            if k in filtro:
                                _num(filtro[k], "%s.filtro.%s" % (p, k), errores, 0.0, 1.0)
                        for k in ("h_min", "h_max"):
                            if k in filtro:
                                _num(filtro[k], "%s.filtro.%s" % (p, k), errores, 0.0, 360.0)
            elif tipo == "conservar":
                filtro = rl.get("filtro")
                if filtro is not None:
                    if not isinstance(filtro, dict):
                        errores.append("%s.filtro: no es un objeto" % p)
                    else:
                        for k in filtro:
                            if k not in ("s_min", "s_max", "h_min", "h_max", "v_min", "v_max"):
                                errores.append("%s.filtro.%s: umbral desconocido" % (p, k))
                        for k in ("s_min", "s_max", "v_min", "v_max"):
                            if k in filtro:
                                _num(filtro[k], "%s.filtro.%s" % (p, k), errores, 0.0, 1.0)
                        for k in ("h_min", "h_max"):
                            if k in filtro:
                                _num(filtro[k], "%s.filtro.%s" % (p, k), errores, 0.0, 360.0)
            elif tipo == "color_a_tono":
                _rgb3(rl.get("ancla"), p + ".ancla", errores)
                vecinos = rl.get("vecinos", [])
                if not isinstance(vecinos, list):
                    errores.append("%s.vecinos: no es lista" % p)
                    vecinos = []
                for k, v in enumerate(vecinos):
                    _rgb3(v, "%s.vecinos[%d]" % (p, k), errores)
                banda = rl.get("banda_h")
                if not isinstance(banda, list) or len(banda) != 2:
                    errores.append("%s.banda_h: se esperaba [min,max]" % p)
                else:
                    lo = _num(banda[0], p + ".banda_h[0]", errores, 0.0, 360.0)
                    hi = _num(banda[1], p + ".banda_h[1]", errores, 0.0, 360.0)
                    if lo is not None and hi is not None and lo >= hi:
                        errores.append("%s.banda_h: min >= max" % p)
                _num(rl.get("sat_min"), p + ".sat_min", errores, 0.0, 1.0)
                _num(rl.get("tol_mezcla"), p + ".tol_mezcla", errores, 0.0)
                dest = rl.get("destino")
                if not isinstance(dest, dict):
                    errores.append("%s.destino: falta" % p)
                else:
                    _num(dest.get("tono"), p + ".destino.tono", errores, 0.0, 360.0)
                    for k in ("sat", "val"):
                        if k in dest:
                            _num(dest[k], "%s.destino.%s" % (p, k), errores, 0.0, 1.0)
            elif tipo == "giro_tono":
                if "giro" not in rl and "ancla_h" not in rl:
                    errores.append("%s: falta 'giro' (o 'ancla_h' + destino.tono)" % p)
                if "giro" in rl:
                    _num(rl["giro"], p + ".giro", errores)
                if "ancla_h" in rl:
                    _num(rl["ancla_h"], p + ".ancla_h", errores, 0.0, 360.0)
                dest = rl.get("destino")
                if not isinstance(dest, dict) or "tono" not in dest:
                    errores.append("%s.destino.tono: falta" % p)
                else:
                    _num(dest.get("tono"), p + ".destino.tono", errores, 0.0, 360.0)
            elif tipo == "proyeccion":
                for k in ("extremos", "destino"):
                    v2 = rl.get(k)
                    if (not isinstance(v2, list) or len(v2) != 2):
                        errores.append("%s.%s: se esperaban dos RGB [a,b]" % (p, k))
                    else:
                        _rgb3(v2[0], "%s.%s[0]" % (p, k), errores)
                        _rgb3(v2[1], "%s.%s[1]" % (p, k), errores)
                for k, v in enumerate(rl.get("reservar", []) or []):
                    _rgb3(v, "%s.reservar[%d]" % (p, k), errores)
                if "radio_reserva" in rl:
                    _num(rl["radio_reserva"], p + ".radio_reserva", errores, 0.0)
                if "cuantizar" in rl and not isinstance(rl["cuantizar"], bool):
                    errores.append("%s.cuantizar: se esperaba booleano" % p)
                if "umbral" in rl:
                    _num(rl["umbral"], p + ".umbral", errores, 0.0, 1.0)
                pal = rl.get("palidos")
                if pal is not None:
                    if not isinstance(pal, dict):
                        errores.append("%s.palidos: no es un objeto" % p)
                    else:
                        _num(pal.get("sat_max"), p + ".palidos.sat_max", errores, 0.0, 1.0)
                        if "rampa" in pal:
                            rampa = pal.get("rampa")
                            if not isinstance(rampa, list) or len(rampa) != 2:
                                errores.append("%s.palidos.rampa: se esperaban dos RGB" % p)
                            else:
                                _rgb3(rampa[0], p + ".palidos.rampa[0]", errores)
                                _rgb3(rampa[1], p + ".palidos.rampa[1]", errores)
                            pv0 = _num(pal.get("v_min"), p + ".palidos.v_min", errores, 0.0, 1.0)
                            pv1 = _num(pal.get("v_max"), p + ".palidos.v_max", errores, 0.0, 1.0)
                            if pv0 is not None and pv1 is not None and pv0 >= pv1:
                                errores.append("%s: palidos.v_min >= palidos.v_max" % p)
                        else:
                            _num(pal.get("tono"), p + ".palidos.tono", errores, 0.0, 360.0)
                            _num(pal.get("sat"), p + ".palidos.sat", errores, 0.0, 1.0)
            elif tipo == "solido":
                _rgb3(rl.get("destino"), p + ".destino", errores)
            else:  # giro_banda
                lo = _num(rl.get("hue_min"), p + ".hue_min", errores, 0.0, 360.0)
                hi = _num(rl.get("hue_max"), p + ".hue_max", errores, 0.0, 360.0)
                if lo is not None and hi is not None and lo >= hi:
                    errores.append("%s: hue_min >= hue_max" % p)
                _num(rl.get("shift"), p + ".shift", errores)
                _num(rl.get("min_sat"), p + ".min_sat", errores, 0.0, 1.0)

    ic = rec.get("iconos")
    if ic is not None:
        if not isinstance(ic, dict):
            errores.append("iconos: no es un objeto")
        else:
            if not ic.get("nombres") and not ic.get("numeros"):
                errores.append("iconos: falta 'nombres' o 'numeros'")
            buscar = ic.get("buscar_en", list(FDATAS_ICONOS))
            if not isinstance(buscar, list) or not buscar:
                errores.append("iconos.buscar_en: falta la lista de bundles")
            else:
                for k, rel in enumerate(buscar):
                    if not isinstance(rel, str) or ".." in rel or rel.startswith("/"):
                        errores.append("iconos.buscar_en[%d]: ruta relativa invalida" % k)
            reglas = ic.get("reglas")
            if not isinstance(reglas, list) or not reglas:
                errores.append("iconos.reglas: falta la lista (al menos una regla)")
            else:
                for j, rl in enumerate(reglas):
                    p = "iconos.reglas[%d]" % j
                    if not isinstance(rl, dict) or rl.get("tipo") not in _TIPOS_REGLA:
                        errores.append("%s.tipo: invalido" % p)
                        continue
                    if rl["tipo"] != "giro_banda":
                        errores.append("%s: los iconos usan 'giro_banda' (hay otras reglas)" % p)
                        continue
                    lo = _num(rl.get("hue_min"), p + ".hue_min", errores, 0.0, 360.0)
                    hi = _num(rl.get("hue_max"), p + ".hue_max", errores, 0.0, 360.0)
                    if lo is not None and hi is not None and lo >= hi:
                        errores.append("%s: hue_min >= hue_max" % p)
                    _num(rl.get("shift"), p + ".shift", errores)
                    _num(rl.get("min_sat"), p + ".min_sat", errores, 0.0, 1.0)

    mod = rec.get("mod")
    if not isinstance(mod, dict):
        errores.append("mod: falta el objeto")
    else:
        for k in ("id", "version", "nombre"):
            if not mod.get(k):
                errores.append("mod.%s: falta" % k)

    val = rec.get("validacion", {})
    if not isinstance(val, dict):
        errores.append("validacion: no es un objeto")
    else:
        for k, v in val.items():
            if k not in _VALIDACION_DEFECTO:
                errores.append("validacion.%s: umbral desconocido" % k)
            else:
                _num(v, "validacion.%s" % k, errores, 0.0)

    if errores:
        raise SystemExit("receta invalida:\n  - " + "\n  - ".join(errores))


def cargar_receta(ruta: str) -> dict:
    if not ruta or not os.path.isfile(ruta):
        raise SystemExit("no existe la receta: %s" % ruta)
    try:
        with open(ruta, "r", encoding="utf-8") as fh:
            rec = json.load(fh)
    except Exception as exc:
        raise SystemExit("receta %s: JSON ilegible: %s" % (ruta, exc))
    validar_receta(rec)
    rec["_ruta"] = os.path.abspath(ruta)
    rec["_sha256"] = _sha256_file(ruta)
    return rec


def umbrales(receta: dict) -> dict:
    v = dict(_VALIDACION_DEFECTO)
    v.update(receta.get("validacion", {}))
    return v


# --------------------------------------------------------------------------- reglas de color
def _destino_rgb_de_ancla(ancla, destino: dict):
    """RGB (0..255) del destino conservando S y V del ancla (o los de la receta)."""
    np = _np()
    az = np.asarray(ancla, np.float32)
    v = float(az.max() / 255.0)
    s = float((az.max() - az.min()) / az.max())
    if "sat" in destino:
        s = float(destino["sat"])
    if "val" in destino:
        v = float(destino["val"])
    out = _rgb_de_hsv(np.array([float(destino["tono"])], np.float32),
                      np.array([s], np.float32), np.array([v], np.float32)).reshape(3)
    return np.clip(np.rint(out * 255.0), 0, 255).astype(np.float32)


def _evaluar_color_a_tono(regla, rgb, h, s, v, alfa):
    """Familia de color -> UN tono destino conservando S,V; mezclas por recta RGB.

    Clasificacion por color real: primero las mezclas/antialias que caen sobre
    la recta vecino<->ancla en RGB (residuo <= tol_mezcla, fraccion t > 0.04),
    que se repintan sumando t*(destino-ancla); despues la familia residual
    (ventana de tono [banda_h] y saturacion >= sat_min declaradas en la receta)
    con tono fijo destino y S,V propios. Devuelve mascaras y valores 0..255.
    """
    np = _np()
    ancla = np.asarray(regla["ancla"], np.float32)
    rojo = _destino_rgb_de_ancla(ancla, regla["destino"])
    tol = float(regla["tol_mezcla"])
    vals = rgb.copy()
    mezclas = []
    valores_mezcla = []
    for vecino in regla.get("vecinos", []):
        ve = np.asarray(vecino, np.float32)
        dv = ancla - ve
        den = float(dv @ dv)
        if den <= 0:
            continue
        t = ((rgb - ve) @ dv) / den
        tc = np.clip(t, 0.0, 1.0)
        res = np.sqrt(((rgb - (ve + tc[..., None] * dv)) ** 2).sum(-1))
        m = alfa & (t > 0.04) & (res <= tol)
        mezclas.append(m)
        valores_mezcla.append((t, tc))
    mezcla_total = np.zeros(rgba_shape(rgb), bool)
    for m in mezclas:
        mezcla_total |= m
    # aplicar mezclas (si dos vecinos solapan, se detecta como solape arriba)
    for m, idx in zip(mezclas, range(len(mezclas))):
        if m.any():
            t, tc = valores_mezcla[idx]
            vals[m] = rgb[m] + tc[m, None] * (rojo - ancla)
    lo, hi = regla["banda_h"]
    familia = alfa & ~mezcla_total & (s >= float(regla["sat_min"])) \
        & (h >= float(lo)) & (h < float(hi))
    if familia.any():
        n = int(familia.sum())
        f = _rgb_de_hsv(np.full(n, float(regla["destino"]["tono"]), np.float32),
                        s[familia], v[familia]).reshape(-1, 3)
        vals[familia] = f * 255.0
    return {"mascara": mezcla_total | familia, "vals": vals,
            "piezas": mezclas + [familia], "mezcla": mezcla_total, "familia": familia,
            "destino_rgb": rojo}


def _evaluar_giro_tono(regla, rgb, h, s, v, alfa):
    """Giro continuo de tono de todo pixel opaco (mapa de sombreado / degradado)."""
    np = _np()
    if "giro" in regla:
        giro = float(regla["giro"])
    else:
        giro = float(regla["destino"]["tono"]) - float(regla["ancla_h"])
    m = alfa
    vals = rgb.copy()
    if m.any():
        rgb2 = _rgb_de_hsv(h[m] + giro, s[m], v[m]).reshape(-1, 3)
        vals[m] = rgb2 * 255.0
    return {"mascara": m, "vals": vals, "piezas": [m], "mezcla": np.zeros_like(m),
            "familia": m, "giro": giro}


def _evaluar_giro_banda(regla, rgb, h, s, v, alfa):
    """Iconos: giro de la banda [hue_min,hue_max) con S>=min_sat y alfa>0."""
    np = _np()
    m = alfa & (s >= float(regla["min_sat"])) & (h >= float(regla["hue_min"])) \
        & (h < float(regla["hue_max"]))
    vals = rgb.copy()
    if m.any():
        rgb2 = _rgb_de_hsv(h[m] + float(regla["shift"]), s[m], v[m]).reshape(-1, 3)
        vals[m] = rgb2 * 255.0
    return {"mascara": m, "vals": vals, "piezas": [m], "mezcla": np.zeros_like(m),
            "familia": m, "shift": float(regla["shift"])}


_EVALUADORES = {
    "color_a_tono": _evaluar_color_a_tono,
    "giro_tono": _evaluar_giro_tono,
    "giro_banda": _evaluar_giro_banda,
}


def _evaluar_proyeccion(regla, rgb, h, s, v, alfa):
    """Cobertura total por proyeccion sobre la recta origen a->b.

    Todo pixel opaco fuera de `reservar` (radio RGB) se lleva a la recta
    destino a'->b' con el mismo parametro t (mezcla / antialias / sombreado).
    `palidos` pinta antes los pixeles de poca saturacion con un tono fijo
    conservando su V (brillos/azulados claros: dejan de leerse sin colorear).
    `zonas` (cajas en pixeles de textura) fija un color base escalado por V
    para sub-regiones de UV (p. ej. la cresta que comparte hoja con la aleta).
    """
    np = _np()
    a = np.asarray(regla["extremos"][0], np.float32)
    b = np.asarray(regla["extremos"][1], np.float32)
    da = np.asarray(regla["destino"][0], np.float32)
    db = np.asarray(regla["destino"][1], np.float32)
    dv = b - a
    den = float(dv @ dv)
    if den <= 1e-6:
        raise SystemExit("regla proyeccion %r: extremos coincidentes" % regla.get("nombre"))
    reserva = np.zeros(alfa.shape, bool)
    rad = float(regla.get("radio_reserva", 30.0)) ** 2
    for c in regla.get("reservar", []) or []:
        cc = np.asarray(c, np.float32)
        reserva |= (((rgb - cc) ** 2).sum(-1) <= rad)
    m = alfa & ~reserva
    t = np.clip(((rgb - a) @ dv) / den, 0.0, 1.0)
    if regla.get("cuantizar"):
        # dos tonos: el parametro t se lleva a 0 o 1 segun `umbral`. Evita miles de
        # colores intermedios (antialias) que no caben en la ranura del dump.
        umbral = float(regla.get("umbral", 0.5))
        t = np.where(t >= umbral, 1.0, 0.0)
    nuevo = (da[None, None, :] + t[..., None] * (db - da)[None, None, :]) / 255.0
    pal = regla.get("palidos")
    if pal and m.any():
        ms = m & (s <= float(pal["sat_max"]))
        if ms.any():
            if "rampa" in pal:
                par = np.asarray(pal["rampa"], np.float32) / 255.0
                vv0, vv1 = float(pal["v_min"]), float(pal["v_max"])
                tt = np.clip((v[ms] - vv0) / (vv1 - vv0), 0.0, 1.0)
                nuevo[ms] = par[0][None, :] + tt[:, None] * (par[1] - par[0])[None, :]
            else:
                n = int(ms.sum())
                nuevo[ms] = _rgb_de_hsv(np.full(n, float(pal["tono"]), np.float32),
                                        np.full(n, float(pal["sat"]), np.float32),
                                        v[ms]).reshape(-1, 3)
    vals = rgb.copy()
    vals[m] = np.clip(np.rint(nuevo[m] * 255.0), 0, 255)
    ceros = np.zeros(alfa.shape, bool)
    return {"mascara": m, "vals": vals, "piezas": [m], "mezcla": ceros,
            "familia": ceros}


def _evaluar_solido(regla, rgb, h, s, v, alfa):
    """Mapa uniforme (p. ej. neutralizar el mapa de sombreado): todo opaco al destino."""
    np = _np()
    vals = rgb.copy()
    dest = np.asarray(regla["destino"], np.float32)
    m = alfa.copy()
    vals[m] = dest
    ceros = np.zeros(alfa.shape, bool)
    return {"mascara": m, "vals": vals, "piezas": [m], "mezcla": ceros,
            "familia": ceros}


_EVALUADORES["proyeccion"] = _evaluar_proyeccion
_EVALUADORES["solido"] = _evaluar_solido


def _evaluar_escala(regla, rgb, h, s, v, alfa):
    """Rampa de dos colores por valor V: sombreado -> tinte del destino.

    `par` = [RGB en v_min, RGB en v_max]; t = clip((V - v_min)/(v_max - v_min)).
    `filtro` opcional (todo AND): s_min/s_max, h_min/h_max (h_min > h_max = banda
    que cruza 0), v_min/v_max. Es la regla de las piezas de un solo tono: corona
    (rojo oscuro), aletas (blanco plateado), espigas/frillo/bigotes (rojo), y del
    fondo no usado del atlas.
    """
    np = _np()
    m = _aplica_filtro(alfa.copy(), regla.get("filtro"), h, s, v)
    par = np.asarray(regla["par"], np.float32)
    vmin, vmax = float(regla["v_min"]), float(regla["v_max"])
    vals = rgb.copy()
    if m.any():
        tt = np.clip((v[m] - vmin) / (vmax - vmin), 0.0, 1.0)[:, None]
        vals[m] = par[0][None, :] + tt * (par[1] - par[0])[None, :]
    ceros = np.zeros(alfa.shape, bool)
    return {"mascara": m, "vals": vals, "piezas": [m], "mezcla": ceros,
            "familia": ceros}


_EVALUADORES["escala"] = _evaluar_escala


def _aplica_filtro(m, filtro, h, s, v):
    """AND de umbrales opcionales de la receta: s_min/s_max, v_min/v_max, h_min/h_max.

    Si h_min > h_max la banda cruza el 0 (p. ej. 330..360 y 0..50).
    """
    filtro = filtro or {}
    if "s_min" in filtro:
        m = m & (s >= float(filtro["s_min"]))
    if "s_max" in filtro:
        m = m & (s <= float(filtro["s_max"]))
    if "v_min" in filtro:
        m = m & (v >= float(filtro["v_min"]))
    if "v_max" in filtro:
        m = m & (v <= float(filtro["v_max"]))
    if "h_min" in filtro or "h_max" in filtro:
        lo = float(filtro.get("h_min", 0.0))
        hi = float(filtro.get("h_max", 360.0))
        if lo <= hi:
            m = m & (h >= lo) & (h < hi)
        else:
            m = m & ((h >= lo) | (h < hi))
    return m


def _evaluar_conservar(regla, rgb, h, s, v, alfa):
    """Texeles CLASIFICADOS Y CONSERVADOS: entran en la mascara repintada con su
    color original (boca, lengua, dientes). Asi el gate `diff_fuera` no confunde
    lo que se conserva a proposito con lo que la receta no supo clasificar; un
    `filtro` opcional restringe (p. ej. solo la lengua de una pieza)."""
    np = _np()
    m = _aplica_filtro(alfa.copy(), regla.get("filtro"), h, s, v)
    ceros = np.zeros(alfa.shape, bool)
    return {"mascara": m, "vals": rgb.copy(), "piezas": [m], "mezcla": ceros,
            "familia": ceros}


_EVALUADORES["conservar"] = _evaluar_conservar


def rgba_shape(rgb):
    return rgb.shape[:-1]


def _hist_tono(rgb_sel, bins: int = 12):
    """Histograma de tono (bins de 360/bins grados) sobre pixeles RGB 0..255."""
    np = _np()
    if len(rgb_sel) == 0:
        return [0] * bins
    h, _s, _v = _hsv(np.asarray(rgb_sel, np.float32) / 255.0)
    b = np.mod((h / (360.0 / bins)).astype(np.int32), bins)
    return [int(x) for x in np.bincount(b, minlength=bins)]


def _union_mascaras(mascaras: dict, nombres: list[str]):
    np = _np()
    u = None
    for n in nombres:
        if n not in mascaras:
            raise SystemExit("la regla pide la pieza %r y no esta entre las mascaras "
                             "de la region" % n)
        u = mascaras[n].copy() if u is None else (u | mascaras[n])
    return u


def aplicar_reglas(rgba, reglas: list[dict], mascaras: dict | None = None):
    """Aplica las reglas de una textura. Devuelve (nuevo, info).

    `mascaras` (opcional) = nombre de pieza -> mascara bool (h,w), calculada de la
    geometria del g1m (ver `piezas.py`). Una regla puede declarar `piezas` (se
    limita a la union de esas piezas) o `resto` (fuera de todas las piezas de la
    region); las reglas se evaluan TODAS sobre la textura original y se pintan en
    el orden de la receta. Una regla que pisa pixeles ya pintados por otra debe
    declarar `pisa: true` (prioridad explicita); sin `pisa`, dos reglas que
    reclaman el mismo pixel son un error de receta (`SystemExit`).
    """
    np = _np()
    rgb = rgba[..., :3].astype(np.float32)
    alfa = rgba[..., 3] > 0
    h, s, v = _hsv(rgb / 255.0)
    evaluadas = []
    for regla in reglas:
        ev = _EVALUADORES[regla["tipo"]](regla, rgb, h, s, v, alfa)
        if regla.get("piezas") or regla.get("resto"):
            if not mascaras:
                raise SystemExit("la regla %r usa piezas/resto y no hay mascaras"
                                 % regla.get("nombre", regla["tipo"]))
            base = None
            if regla.get("resto"):
                todas = None
                for mm in mascaras.values():
                    todas = mm.copy() if todas is None else (todas | mm)
                base = np.ones(alfa.shape, bool) if todas is None else ~todas
            if regla.get("piezas"):
                u = _union_mascaras(mascaras, list(regla["piezas"]))
                base = u if base is None else (base & u)
            ev["mascara"] = ev["mascara"] & base & alfa
            ev["mezcla"] = ev["mezcla"] & ev["mascara"]
            ev["familia"] = ev["familia"] & ev["mascara"]
            ev["piezas"] = [ev["mascara"]]
        ev["regla"] = regla
        evaluadas.append(ev)

    nuevo = rgba.copy()
    mask_total = np.zeros(alfa.shape, bool)
    ya_pintado = np.zeros(alfa.shape, bool)
    reglas_stats = []
    solapes = 0
    pisados = 0
    for ev in evaluadas:
        regla = ev["regla"]
        m = ev["mascara"]
        nombre = regla.get("nombre", regla["tipo"])
        ov = int(np.count_nonzero(m & ya_pintado))
        if ov:
            if not regla.get("pisa"):
                raise SystemExit("regiones solapadas en la receta: %r reclama %d px ya "
                                 "pintados por otra regla; declara 'pisa': true si es "
                                 "una prioridad deliberada" % (nombre, ov))
            pisados += ov
        ya_pintado |= m
        mask_total |= m
        if m.any():
            nuevo[..., :3][m] = np.clip(np.rint(ev["vals"][m]), 0, 255).astype(np.uint8)
        reglas_stats.append({
            "nombre": nombre, "tipo": regla["tipo"],
            "piezas": list(regla.get("piezas") or (["resto"] if regla.get("resto") else [])),
            "pisa": bool(regla.get("pisa")),
            "pixeles": int(m.sum()), "pisados": ov,
            "mezcla": int((ev["mascara"] & ~ev["familia"]).sum()) if regla["tipo"] == "color_a_tono" else 0,
            "familia": int(ev["familia"].sum()) if regla["tipo"] == "color_a_tono" else 0,
            "antes_rgb": ([round(float(x), 1) for x in rgb[m].mean(0, dtype=np.float64)]
                          if m.any() else None),
            "despues_rgb": ([round(float(x), 1) for x in
                             nuevo[..., :3][m].mean(0, dtype=np.float64)] if m.any() else None),
            "h_antes": _hist_tono(rgb[m]),
            "h_despues": _hist_tono(nuevo[..., :3][m].astype(np.float32)),
            "familia_restante": None,
            "verifica_residuo": False,
        })
    info = {"mascara": mask_total, "reglas": reglas_stats, "solapes": solapes,
            "pisados": pisados}
    return nuevo, info


# --------------------------------------------------------------------------- mip / g1t
def repintar_mip(mip: bytes, w: int, h: int, fmt, reglas: list[dict],
                 exige_color: bool = False, mascaras=None,
                 exenciones=()) -> tuple[bytes, dict]:
    """Un nivel de mip BC: clasifica, repinta y recompila solo los bloques tocados.

    `mascaras` (callable (w,h) -> dict o dict ya hecho) son las mascaras de pieza a
    la resolucion de este mip; `exenciones` = piezas donde se permite que queden
    claros frios (p. ej. dientes lavanda) y que los gates de residuo no cuentan.
    """
    np = _np()
    antes = textures.decode_rgba(mip, w, h, fmt)
    if callable(mascaras):
        mascaras = mascaras(w, h)
    nuevo, info = aplicar_reglas(antes, reglas, mascaras)
    mask = info["mascara"]
    # "sin clasificar": texeles opacos que caen dentro de una pieza anatomica y que
    # ninguna regla reclama (se quedarian con el color del dump). Se cuenta antes
    # de recomprimir, por pieza, para que el gate diga cuales fallan.
    sin_clas = 0
    sin_clas_piezas: dict[str, int] = {}
    if mascaras:
        union = None
        for mm in mascaras.values():
            union = mm.copy() if union is None else (union | mm)
        if union is not None:
            sin_mask = union & ~mask & (antes[..., 3] > 0)
            sin_clas = int(sin_mask.sum())
            if sin_clas:
                for nombre, mm in mascaras.items():
                    n = int((mm & sin_mask).sum())
                    if n:
                        sin_clas_piezas[nombre] = n
    stats = {"w": w, "h": h, "pixeles": int(mask.size), "repintados": int(mask.sum()),
             "transparentes": int((antes[..., 3] == 0).sum()),
             "semiopacos": int(((antes[..., 3] > 0) & (antes[..., 3] < 128)).sum()),
             "solapes": int(info["solapes"]), "pisados": int(info.get("pisados", 0)),
             "reglas": info["reglas"], "exige_color": bool(exige_color),
             "sin_clasificar": sin_clas, "sin_clasificar_piezas": sin_clas_piezas}
    if not mask.any():
        stats.update(bloques=0, bloques_reescritos=0, diff_medio_en_mascara=0.0,
                     diff_medio_fuera=0.0, diff_fuera_max=0.0,
                     diff_fuera_visible_max=0.0, diff_fuera_visible_px_gt8=0,
                     diff_fuera_bloques_max=0, alfa_fuera_bloques_max=0,
                     alfa_pixeles_cambiados=0, alfa_diff_max=0,
                     alfa_transparentes_pintados=0, transparentes_con_rgb_cambiado=0,
                     familia_restante=0, verifica_residuo=False,
                     azules_restantes=0, palidos_frios_restantes=0)
        return mip, stats
    enc = textures.encode_rgba(nuevo, w, h, fmt)
    # bloque 4x4 -> que bloques toca la mascara (orden lineal = fila mayor)
    bw, bh = (w + 3) // 4, (h + 3) // 4
    bm = mask.reshape(bh, 4, bw, 4).any(axis=(1, 3)).reshape(-1)
    if fmt.swizzled and w % 4 == 0 and h % 4 == 0:
        tm = g1t.tile_map(w, h, fmt, almacen=len(mip))  # orden lineal -> indice de bloque en fichero
        salida = bytearray(mip)
        nbloques = 0
        bloque = int(fmt.block)           # 8 B en DXT1/BC4, 16 B en BC7/BC5
        for lin in np.nonzero(bm)[0]:
            fi = int(tm[int(lin)])
            salida[fi * bloque:(fi + 1) * bloque] = enc[fi * bloque:(fi + 1) * bloque]
            nbloques += 1
        out = bytes(salida)
        bm_pix = mask.reshape(bh, 4, bw, 4).any(axis=(1, 3))[:, None, :, None] \
            .repeat(4, axis=1).repeat(4, axis=3).reshape(h, w)
    else:
        out = enc
        nbloques = int(bm.sum())
        bm_pix = np.ones_like(mask)
    # relectura del mip resultante: controles de la validacion
    despues = textures.decode_rgba(out, w, h, fmt)
    da = np.abs(despues[..., :3].astype(np.int32) - antes[..., :3].astype(np.int32))
    da_max = da.max(-1)
    fuera = ~mask
    vis = fuera & (antes[..., 3] >= 128)
    no_tocado = ~mask & ~bm_pix
    diff_fuera = float(da[fuera].mean(dtype=np.float64)) if fuera.any() else 0.0
    diff_fuera_max = float(da_max[fuera].max()) if fuera.any() else 0.0
    diff_fuera_vis_max = float(da_max[vis].max()) if vis.any() else 0.0
    diff_fuera_bloques_max = int(da_max[no_tocado].max()) if no_tocado.any() else 0
    alfa_antes = antes[..., 3].astype(np.int32)
    alfa_despues = despues[..., 3].astype(np.int32)
    alfa_diff = np.abs(alfa_despues - alfa_antes)
    alfa_fuera_bloques_max = int(alfa_diff[no_tocado].max()) if no_tocado.any() else 0
    # residual por relectura: tras recomprimir, ningun pixel opaco debe seguir en
    # la familia de origen de una regla de color (se mide sobre el mip decodificado)
    alfa2 = despues[..., 3] > 0
    restantes = []
    rgb2 = despues[..., :3].astype(np.float32)
    h2, s2, _v2 = _hsv(rgb2 / 255.0)
    for regla, st in zip(reglas, info["reglas"]):
        if regla["tipo"] != "color_a_tono":
            continue
        lo, hi = regla["banda_h"]
        tono_dest = float(regla["destino"]["tono"]) % 360.0
        if lo <= tono_dest < hi:      # el destino cae en la banda: no se verifica
            continue
        n = int(np.count_nonzero(alfa2 & (s2 >= float(regla["sat_min"]))
                                 & (h2 >= float(lo)) & (h2 < float(hi))))
        st["familia_restante"] = n
        st["verifica_residuo"] = True
        restantes.append(n)
    # residuo de color tras releer: azules de familia y claros frios (lavanda/gris)
    # que delatarian texeles "sin colorear" en cuerpo/cabeza/cola. Las piezas
    # declaradas en `exenciones` (dientes, ojos) quedan fuera del conteo.
    exento = np.zeros(alfa2.shape, bool)
    for nombre in exenciones or ():
        if mascaras is None or nombre not in mascaras:
            raise SystemExit("exencion %r: la region no calcula esa mascara" % nombre)
        exento |= mascaras[nombre]
    cuenta = alfa2 & ~exento
    azules = int(np.count_nonzero(
        cuenta & (s2 >= 0.12) & (h2 >= 150.0) & (h2 < 255.0) & (_v2 >= 0.10)))
    palidos_frios = int(np.count_nonzero(
        cuenta & (s2 < 0.12) & (_v2 > 0.35) & (rgb2[..., 2] > rgb2[..., 0] + 3.0)))
    stats.update(
        bloques=int(bm.sum()), bloques_reescritos=nbloques,
        diff_medio_en_mascara=round(float(da[mask].mean(dtype=np.float64)), 2),
        diff_medio_fuera=round(diff_fuera, 3),
        diff_fuera_max=round(diff_fuera_max, 1),
        diff_fuera_visible_max=round(diff_fuera_vis_max, 1),
        diff_fuera_visible_px_gt8=int((da_max[vis] > 8).sum()) if vis.any() else 0,
        diff_fuera_bloques_max=diff_fuera_bloques_max,
        alfa_fuera_bloques_max=alfa_fuera_bloques_max,
        alfa_pixeles_cambiados=int((alfa_diff > 0).sum()),
        alfa_diff_max=int(alfa_diff.max()),
        alfa_transparentes_pintados=int((mask & (antes[..., 3] == 0)).sum()),
        transparentes_con_rgb_cambiado=int(
            ((da.sum(-1) > 0) & (antes[..., 3] == 0) & (despues[..., 3] == 0)).sum()),
        familia_restante=(max(restantes) if restantes else 0),
        verifica_residuo=bool(restantes),
        azules_restantes=azules,
        palidos_frios_restantes=palidos_frios,
    )
    return out, stats


def repintar_g1t(datos: bytes, reglas: list[dict], *, formato: str | None = None,
                 ancho: int | None = None, alto: int | None = None,
                 exige_color: bool = False, mascaras=None,
                 exenciones=()) -> tuple[bytes, dict]:
    """Repinta todos los mips de un g1t BC. Devuelve (g1t, medidas)."""
    doc = g1t.parse(datos, source_name="g1t")
    if len(doc.textures) != 1:
        raise SystemExit("se esperaba 1 textura, hay %d" % len(doc.textures))
    tex = doc.textures[0]
    fmt = tex.format
    if formato is not None and fmt.name.lower() != str(formato).lower():
        raise SystemExit("formato inesperado: %s (se esperaba %s)" % (fmt.name, formato))
    if ancho is not None and tex.width != int(ancho):
        raise SystemExit("ancho inesperado: %d (se esperaba %d)" % (tex.width, int(ancho)))
    if alto is not None and tex.height != int(alto):
        raise SystemExit("alto inesperado: %d (se esperaba %d)" % (tex.height, int(alto)))
    payload = bytearray(doc.payload(tex))
    mips = []
    for off, w, h, occ in tex.mip_layout():
        mip, st = repintar_mip(bytes(payload[off:off + occ]), w, h, fmt, reglas,
                               exige_color=exige_color, mascaras=mascaras,
                               exenciones=exenciones)
        payload[off:off + occ] = mip
        st["offset"] = off
        mips.append(st)
    salida = doc.with_payload(0, bytes(payload))
    if len(salida) != len(datos):
        raise SystemExit("el g1t repintado cambio de tamano: %d -> %d" % (len(datos), len(salida)))
    chk = g1t.parse(salida, source_name="relectura")
    t2 = chk.textures[0]
    if (len(chk.textures), t2.width, t2.height, t2.format.name, t2.mip_count) != \
            (len(doc.textures), tex.width, tex.height, fmt.name, tex.mip_count):
        raise SystemExit("la relectura del g1t repintado no cuadra")
    m0 = mips[0]
    return salida, {"mips": mips, "formato": fmt.name, "ancho": tex.width, "alto": tex.height,
                    "mip0_repintados": m0["repintados"], "mip0_pixeles": m0["pixeles"],
                    "mip0_transparentes": m0["transparentes"],
                    "mip0_pct": round(100.0 * m0["repintados"] / m0["pixeles"], 2)}


def regla_para(rgba, reglas: list[dict]):
    """Compatibilidad: mascara (h,w) y rgba nuevo de aplicar reglas a una imagen."""
    nuevo, info = aplicar_reglas(rgba, reglas)
    return info["mascara"], nuevo


# --------------------------------------------------------------------------- validacion (gates)
def comprobar_gates(med: dict, receta: dict, etiqueta: str) -> list[str]:
    """Valida las medidas de un g1t repintado contra los umbrales de la receta."""
    v = umbrales(receta)
    fallos: list[str] = []
    for i, mip in enumerate(med["mips"]):
        pre = "%s mip%d(%dx%d)" % (etiqueta, i, mip["w"], mip["h"])
        if mip["alfa_transparentes_pintados"] > v["alfa_transparentes_pintados_max"]:
            fallos.append("%s: %d transparentes pintados (max %s)"
                          % (pre, mip["alfa_transparentes_pintados"],
                             v["alfa_transparentes_pintados_max"]))
        if mip.get("solapes", 0) > v["solapes_max"]:
            fallos.append("%s: %d solapes entre regiones (max %s)"
                          % (pre, mip["solapes"], v["solapes_max"]))
        if i == 0:
            # umbrales de fidelidad calibrados sobre el mip 0 (el que se ve a
            # resolucion completa); en los mips bajos la recompresion BC de un
            # bloque tocado mueve tambien a sus vecinos dentro del mismo bloque,
            # asi que alli solo se exige invariancia estructural (abajo)
            if mip["diff_fuera_visible_max"] > v["diff_fuera_visible_max"]:
                fallos.append("%s: diff RGB fuera de la mascara (visibles) max %.1f > %s"
                              % (pre, mip["diff_fuera_visible_max"], v["diff_fuera_visible_max"]))
            if mip["diff_medio_fuera"] > v["diff_fuera_medio_max"]:
                fallos.append("%s: diff medio fuera de la mascara %.3f > %s"
                              % (pre, mip["diff_medio_fuera"], v["diff_fuera_medio_max"]))
        if mip["diff_fuera_bloques_max"] != 0:
            fallos.append("%s: %d de ruido RGB max en pixeles fuera de los bloques "
                          "tocados (se exige 0: se copian byte a byte)"
                          % (pre, mip["diff_fuera_bloques_max"]))
        if mip["alfa_fuera_bloques_max"] != 0:
            fallos.append("%s: alfa cambia %d en pixeles fuera de los bloques tocados "
                          "(se exige 0: se copian byte a byte)"
                          % (pre, mip["alfa_fuera_bloques_max"]))
        if mip.get("verifica_residuo") and mip["familia_restante"] > v["familia_restante_max"]:
            fallos.append("%s: %d px siguen en la familia de origen (max %s)"
                          % (pre, mip["familia_restante"], v["familia_restante_max"]))
        if mip.get("exige_color"):
            if mip.get("azules_restantes", 0) > v["azules_restantes_max"]:
                fallos.append("%s: %d px siguen azules tras repintar (max %s)"
                              % (pre, mip["azules_restantes"], v["azules_restantes_max"]))
            if mip.get("palidos_frios_restantes", 0) > v["palidos_frios_max"]:
                fallos.append("%s: %d px claros frios sin colorear (max %s)"
                              % (pre, mip["palidos_frios_restantes"], v["palidos_frios_max"]))
            if i == 0 and mip.get("sin_clasificar", 0) > v["sin_clasificar_max"]:
                det = ", ".join("%s=%d" % (k, n) for k, n in
                                sorted((mip.get("sin_clasificar_piezas") or {}).items(),
                                       key=lambda kv: -kv[1]))
                fallos.append("%s: %d texeles de pieza sin clasificar (max %s)%s"
                              % (pre, mip["sin_clasificar"], v["sin_clasificar_max"],
                                 (" [" + det + "]") if det else ""))
        if i == 0 and mip["repintados"] < v["pixeles_repintados_min"]:
            fallos.append("%s: %d px repintados < minimo %s"
                          % (pre, mip["repintados"], v["pixeles_repintados_min"]))
    return fallos


# --------------------------------------------------------------------------- cadena / seleccion
def resolver(romfs: str, form: int):
    """forma -> modelo -> filas g1t (misma cadena que `personajes.py ruta`)."""
    defs = PJ.tabla_definiciones(romfs)
    if not defs:
        raise SystemExit("tabla de definiciones de personaje NO encontrada")
    pkgtab = PJ.tabla_paquetes(romfs)
    if pkgtab[0] is None:
        raise SystemExit("tabla de nombres de paquete NO encontrada")
    kod = PJ.Kod(romfs)
    kod.tipos()
    cargador = PJ.cargar_cargador_paquetes(kod)
    fmap = PJ.indice_fdata(romfs)
    r = PJ.resolver_forma(romfs, form, defs, pkgtab, kod, cargador)
    if "err" in r:
        raise SystemExit("forma %d: %s" % (form, r["err"]))
    cad = PJ.cadena(romfs, r["model_oid"], kod, fmap, verbose=False)
    return r, cad


def comprobar_cadena(r: dict, cad: dict, receta: dict) -> None:
    """La receta declara la cadena medida: si el dump no casa, se para."""
    esperado = receta["cadena"]
    fallos = []
    if r.get("nombre") != esperado["paquete"]:
        fallos.append("paquete %r != %r" % (r.get("nombre"), esperado["paquete"]))
    for k_cad, k_rec in (("model_oid", "modelo_oid"), ("g1m", "g1m"), ("ktid", "ktid")):
        real = cad.get(k_cad)
        if real is None or _hex8(real) != _hex8(esperado[k_rec]):
            fallos.append("%s %s != %s" % (k_cad, _hex8(real) if real is not None else None,
                                           _hex8(esperado[k_rec])))
    if fallos:
        raise SystemExit("la cadena del dump no coincide con la receta (suministro/base "
                         "equivocado o receta de otra especie): " + "; ".join(fallos))


def seleccionar(cad: dict, seleccion: dict):
    """Filas del ktid que cumplen la seleccion, agrupadas por g1t distinto."""
    elegidas = {}
    for fila in cad.get("g1t", []):
        if (str(fila["formato"]).lower() == str(seleccion["formato"]).lower()
                and fila["ancho"] == int(seleccion["ancho"])
                and fila["alto"] == int(seleccion["alto"])):
            g = elegidas.setdefault(fila["g1t"], {
                "g1t": fila["g1t"], "archivo": fila["archivo"], "offset": fila["offset"],
                "usize": fila["usize"], "slots": [], "formato": fila["formato"],
                "ancho": fila["ancho"], "alto": fila["alto"], "mips": fila["mips"]})
            g["slots"].append(fila["slot"])
    return [elegidas[k] for k in sorted(elegidas)]


def roles_de_receta(receta: dict) -> dict[str, dict]:
    """g1t -> {region, reglas, mascaras, exenciones} segun la receta (hashes enteros)."""
    roles: dict[int, dict] = {}
    for reg in receta["regiones"]:
        for g in reg["g1t"]:
            roles[_hex(g)] = {"region": reg["nombre"], "reglas": reg["reglas"],
                              "mascaras": list(reg.get("mascaras") or []),
                              "exenciones": list(reg.get("exenciones") or [])}
    return roles


def preparar_mascaras(romfs: str, receta: dict, regla: dict):
    """Callable (w,h) -> {pieza: mascara bool} para una region, con cache por tamano.

    Las mascaras salen de la geometria del g1m declarado (`piezas.g1m` o la cadena
    de la receta), leido del mismo bundle `fdata_mundo`, y NO de la textura: son
    la huella UV de las componentes conexas del g1m (ver `piezas.py`).
    """
    nombres = list(regla.get("mascaras") or [])
    if not nombres:
        return None
    pies = receta.get("piezas") or {}
    g1m_hex = pies.get("g1m") or receta["cadena"]["g1m"]
    rel = receta.get("fdata_mundo", REL_FDATA_MUNDO)
    datos = PZ.leer_entrada(romfs, rel, _hex(g1m_hex))
    defs = {n: pies["definiciones"][n] for n in nombres}
    dilatar = int(pies.get("dilatar", 0) or 0)
    cache: dict[tuple[int, int], dict] = {}

    def fn(w: int, h: int) -> dict:
        if (w, h) not in cache:
            cache[(w, h)] = PZ.mascaras_por_pieza(datos, defs, w, h, dilatar=dilatar)
        return cache[(w, h)]

    return fn


def reglas_de_receta(receta: dict, g1t_hash: int) -> dict | None:
    return roles_de_receta(receta).get(g1t_hash)


# --------------------------------------------------------------------------- iconos
def _icono_coincide(nombre: str, nombres: set[str], numeros: list[str]) -> bool:
    if nombre in nombres:
        return True
    for num in numeros:
        if nombre.startswith("icon_poke_%s_" % num) or nombre.startswith("icon_poke_uni_%s_" % num):
            return True
    return False


def descubrir_iconos(romfs: str, receta: dict) -> list[dict]:
    """Descubre los sprites `icon_poke*` de la especie por su tabla `texinfo`.

    Hecho medido (t_865c0001): cada `icon_poke_NNNN_dd_dd_dd` es una tabla
    `texinfo` (tipo 0xF20DE437: `u32 count` + `count x 104 B` = nombre ASCII 64 B +
    page u32 + 8 f32 con las 4 esquinas UV) y su textura es la entrada `g1t`
    (0xAFBEC60C) inmediatamente anterior en el mismo `.fdata`. El recorte se
    deriva de la caja UV x (ancho, alto) del g1t.
    """
    ic = receta.get("iconos")
    if not ic:
        return []
    nombres = set(ic.get("nombres") or [])
    numeros = [str(n) for n in (ic.get("numeros") or [])]
    buscar_en = ic.get("buscar_en") or list(FDATAS_ICONOS)
    formato = str(ic.get("formato", "bc7")).lower()
    hallados: list[dict] = []
    for rel in buscar_en:
        path = os.path.join(romfs, *rel.split("/"))
        if not os.path.isfile(path):
            raise SystemExit("iconos: no existe el bundle %s" % path)
        entradas = list(fdata.iter_entries(path))
        with open(path, "rb", buffering=0) as fh:
            for idx, e in enumerate(entradas):
                if e.type_ktid != TEXINFO_KTID:
                    continue
                datos = fdata.read_entry(fh, e)
                if len(datos) < 4:
                    continue
                count = struct.unpack_from("<I", datos, 0)[0]
                if 4 + count * 104 > len(datos):
                    continue
                for j in range(count):
                    rec = datos[4 + j * 104:4 + (j + 1) * 104]
                    nombre = rec[:64].split(b"\0", 1)[0].decode("ascii", "replace")
                    if not _icono_coincide(nombre, nombres, numeros):
                        continue
                    prev = entradas[idx - 1] if idx > 0 else None
                    if prev is None or prev.type_ktid != T_G1T:
                        raise SystemExit("icono %s (%s): la entrada anterior no es un g1t"
                                         % (nombre, rel))
                    uvs = struct.unpack_from("<8f", rec, 68)
                    us, vs = uvs[0::2], uvs[1::2]
                    gb = fdata.read_entry(fh, prev)
                    gf = g1t.parse(gb, source_name=rel)
                    if len(gf.textures) != 1:
                        raise SystemExit("icono %s: el g1t tiene %d texturas" % (nombre, len(gf.textures)))
                    t = gf.textures[0]
                    if t.format.name.lower() != formato:
                        raise SystemExit("icono %s: formato %s (se esperaba %s)"
                                         % (nombre, t.format.name, formato))
                    rec_w = int(round((max(us) - min(us)) * t.width))
                    rec_h = int(round((max(vs) - min(vs)) * t.height))
                    hallados.append({
                        "nombre": nombre, "fdata": rel, "idx_texinfo": idx,
                        "texinfo_hash": e.name_hash, "g1t": prev.name_hash,
                        "offset": prev.offset, "entry_size": prev.entry_size,
                        "compressed_size": prev.compressed_size,
                        "formato": t.format.name, "ancho": t.width, "alto": t.height,
                        "mips": t.mip_count, "recorte": [rec_w, rec_h],
                        "uv": [round(float(x), 4) for x in uvs],
                    })
    # mismo nombre dos veces = ambiguedad real de la receta
    vistos: dict[str, dict] = {}
    for h in hallados:
        if h["nombre"] in vistos:
            raise SystemExit("icono %s aparece dos veces (%s y %s): la receta debe declarar "
                             "`iconos.nombres` exactos"
                             % (h["nombre"], vistos[h["nombre"]]["fdata"], h["fdata"]))
        vistos[h["nombre"]] = h
    if not hallados:
        raise SystemExit("iconos: ningun sprite icon_poke coincide con numeros=%r nombres=%r"
                         % (numeros, sorted(nombres)))
    return sorted(hallados, key=lambda x: x["nombre"])


# --------------------------------------------------------------------------- mod.toml
def _licencia() -> str:
    import tomllib
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "pyproject.toml")
    try:
        with open(ruta, "rb") as fh:
            lic = tomllib.load(fh).get("project", {}).get("license", "GPL-3.0-or-later")
        if isinstance(lic, dict):
            lic = lic.get("text", "GPL-3.0-or-later")
    except Exception:
        lic = "GPL-3.0-or-later"
    return lic


def construir_mod_toml(receta: dict, grupos: list[dict], bundles: list[dict]) -> str:
    """mod.toml del overlay local. Textos: los de la receta o genericos."""
    mod = receta["mod"]
    fmt = str(receta["seleccion"]["formato"]).upper()
    ancho, alto = receta["seleccion"]["ancho"], receta["seleccion"]["alto"]
    slots = ", ".join("%d" % s for g in grupos for s in g["slots"])
    lineas = []
    if mod.get("cabecera"):
        lineas.extend(mod["cabecera"])
    else:
        lineas.extend([
            "# Shinydex %s - %s (forma %d, modelo g1m %s)."
            % (GAME_VERSION, receta["especie"], receta["forma"], _hex8(receta["cadena"]["g1m"])),
            "# Generado por `tools/modelos/shinificar.py construir`; no contiene texto ni",
            "# assets del juego (solo hashes, tamanos y esta receta).",
        ])
    if mod.get("comentario"):
        for l in mod["comentario"]:
            lineas.append(l if l.startswith("#") else "# " + l)
    else:
        for reg in receta["regiones"]:
            for rl in reg["reglas"]:
                if rl["tipo"] == "color_a_tono":
                    lineas.append("# %s (%s): %s -> tono %.2f conservando S,V; vecinos %s"
                                  % (reg["nombre"], "/".join(reg["g1t"]),
                                     rl.get("nombre", "color"), rl["destino"]["tono"],
                                     rl.get("vecinos", [])))
                else:
                    giro = rl.get("giro", rl["destino"]["tono"] - rl.get("ancla_h", 0.0))
                    lineas.append("# %s (%s): giro de tono %+.2f grados"
                                  % (reg["nombre"], "/".join(reg["g1t"]), giro))
    lineas.append("# Texturas repintadas (g1t %s %dx%d; slots %s): %d g1t distintos."
                  % (fmt, ancho, alto, slots, len(grupos)))
    if receta.get("iconos"):
        ic = receta["iconos"]
        ic_grupos = [b for b in bundles if b.get("tipo") == "iconos"]
        rel_ic = os.path.basename(ic_grupos[0]["rel"]) if ic_grupos else "?"
        eitq = mod.get("etiqueta_iconos", "regla de icono (giro de banda HSV)")
        lineas.append("# Iconos de especie (g1t BC7 1 mip en %s): %s" % (rel_ic, eitq))
        rl = ic["reglas"][0]
        if rl["tipo"] == "giro_banda":
            lineas.append("#   (HSV: saturacion >= %.2f, tono [%.0f, %.0f) -> +%.0f grados)."
                          % (rl["min_sat"], rl["hue_min"], rl["hue_max"], rl["shift"]))
    lineas.append("# Todo lo demas del ktid queda intacto (BC5/BC4/DXT1 256x256/1x1).")
    cabecera = "\n".join(lineas) + "\n"
    cuerpo = [
        'id = "%s"' % mod["id"],
        'version = "%s"' % mod["version"],
        'name = "%s"' % mod["nombre"],
        'authors = ["ContentReForm"]',
        'description = "%s"' % (mod.get("descripcion") or
                                "Shinydex: repinta %s a su shiny" % receta["especie"]),
        'license = "%s"' % _licencia(),
        'game = ["%s"]' % GAME_VERSION,
        "mod_format = 1",
        'title = "pokopia"',
        'contract = "1"',
        'data = "payload"',
        'container_md5 = { "LD_C0_R.BIN" = "%s", "LI_C0_R.IDX" = "%s" }'
        % (CONTAINER_MD5["LD_C0_R.BIN"], CONTAINER_MD5["LI_C0_R.IDX"]),
    ]
    texto = cabecera + "\n".join(cuerpo) + "\n"
    for b in bundles:
        texto += '''
[[romfs]]
path = "%(rel)s"
file = "%(salida_rel)s"
why = "%(why)s"
size = %(size)d
sha256 = "%(sha256)s"
original_sha256 = "%(sha256_original)s"
''' % b
    return texto


# --------------------------------------------------------------------------- validacion en frio
def _rangos_cambiados(esperados: dict[int, int], entradas: list) -> list[tuple[int, int, int]]:
    out = []
    for e in entradas:
        if e.name_hash in esperados:
            out.append((e.offset, e.offset + e.entry_size, e.name_hash))
    return sorted(out)


def _comparar_fuera_de_ranuras(src: str, dst: str, rangos: list[tuple[int, int, int]]) -> tuple[int, int]:
    """Bytes que difieren fuera de las ranuras declaradas; devuelve (dif, fuera)."""
    dif = 0
    fuera = 0
    with open(src, "rb", buffering=0) as fa, open(dst, "rb", buffering=0) as fb:
        tam = os.path.getsize(src)
        if os.path.getsize(dst) != tam:
            return -1, tam
        ma = mmap.mmap(fa.fileno(), 0, access=mmap.ACCESS_READ)
        mb = mmap.mmap(fb.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            pos = 0
            for ini, fin, _h in rangos:
                if ini > pos:
                    fuera += ini - pos
                    a, b = ma[pos:ini], mb[pos:ini]
                    if a != b:
                        dif += sum(1 for x, y in zip(a, b) if x != y)
                pos = max(pos, fin)
            if pos < tam:
                fuera += tam - pos
                a, b = ma[pos:tam], mb[pos:tam]
                if a != b:
                    dif += sum(1 for x, y in zip(a, b) if x != y)
        finally:
            ma.close()
            mb.close()
    return dif, fuera


def validar_construido(romfs: str, moddir: str, informe: dict, receta: dict) -> dict:
    """Validacion en frio del mod ya escrito en disco contra el dump y la receta."""
    import tomllib
    res = {"ok": True, "errores": [], "bundles": []}
    toml_path = os.path.join(moddir, "mod.toml")
    if not os.path.isfile(toml_path):
        return {"ok": False, "errores": ["falta %s" % toml_path], "bundles": []}
    with open(toml_path, "rb") as fh:
        toml = tomllib.load(fh)
    romfs_toml = {e.get("path"): e for e in toml.get("romfs", [])}
    bundles = [informe["fdata"]] + list(informe.get("fdata_iconos") or [])
    if len(romfs_toml) != len(bundles):
        res["errores"].append("mod.toml declara %d [[romfs]] y el informe %d bundles"
                              % (len(romfs_toml), len(bundles)))
    # g1t esperados por bundle (basename del archivo .fdata)
    esperados_por_bundle: dict[str, dict[int, dict]] = {}
    for g in list(informe.get("grupos", [])) + list(informe.get("iconos", [])):
        fn = os.path.basename(g.get("archivo", "")) if g.get("archivo") else None
        if not fn:
            # grupos no llevaban 'archivo': resolver por el bundle de mundo
            fn = os.path.basename(informe["fdata"]["rel"])
        esperados_por_bundle.setdefault(fn, {})[int(g["g1t"])] = g
    for b in bundles:
        rel = b["rel"]
        src = os.path.join(romfs, *rel.split("/"))
        bt = {"rel": rel, "ok": True, "errores": []}
        e_toml = romfs_toml.get(rel)
        if e_toml is None:
            bt["errores"].append("mod.toml no declara [[romfs]] path=%s" % rel)
        else:
            if e_toml.get("file") != b["salida_rel"]:
                bt["errores"].append("file %r != %r" % (e_toml.get("file"), b["salida_rel"]))
            if e_toml.get("size") != b["size"]:
                bt["errores"].append("size toml %r != %r" % (e_toml.get("size"), b["size"]))
            if e_toml.get("sha256") != b["sha256"]:
                bt["errores"].append("sha256 toml != informe")
            if e_toml.get("original_sha256") != b["sha256_original"]:
                bt["errores"].append("original_sha256 toml != informe")
        dst = os.path.join(moddir, *b["salida_rel"].split("/"))
        if not os.path.isfile(dst):
            bt["errores"].append("falta el payload %s" % dst)
            res["ok"] = False
            res["errores"].extend("%s: %s" % (rel, x) for x in bt["errores"])
            res["bundles"].append(bt)
            continue
        tam = os.path.getsize(dst)
        if tam != b["size"]:
            bt["errores"].append("tamano payload %d != informe %d" % (tam, b["size"]))
        sha = _sha256_file(dst)
        if sha != b["sha256"]:
            bt["errores"].append("sha256 payload %s != informe %s" % (sha[:16], b["sha256"][:16]))
        if _sha256_file(src) != b["sha256_original"]:
            bt["errores"].append("el original del dump no tiene el sha256 del informe")
        ent_src = list(fdata.iter_entries(src))
        ent_dst = list(fdata.iter_entries(dst))
        if len(ent_src) != len(ent_dst):
            bt["errores"].append("entradas dump %d != payload %d" % (len(ent_src), len(ent_dst)))
        else:
            malas = 0
            for a, c in zip(ent_src, ent_dst):
                if (a.name_hash, a.entry_type, a.type_ktid, a.offset, a.entry_size,
                        a.compressed_size, a.uncompressed_size, a.flags, a.metadata_size) != \
                   (c.name_hash, c.entry_type, c.type_ktid, c.offset, c.entry_size,
                        c.compressed_size, c.uncompressed_size, c.flags, c.metadata_size):
                    malas += 1
            if malas:
                bt["errores"].append("%d entradas con cabecera distinta al dump (se exige "
                                     "identica: offsets/tamanos son la base de root.rdb)" % malas)
            bt["entradas"] = len(ent_dst)
            bt["cabeceras_identicas"] = len(ent_dst) - malas
        exp_b = esperados_por_bundle.get(os.path.basename(src), {})
        bt["cambiados"] = []
        for gh, g in exp_b.items():
            e = fdata.find_entry(dst, gh)
            datos = fdata.read_entry_from(dst, e)
            sha_g = _sha256_bytes(datos)
            if sha_g != g["g1t_sha256_despues"]:
                bt["errores"].append("g1t 0x%08x: sha256 releido %s != informado %s"
                                     % (gh, sha_g[:16], g["g1t_sha256_despues"][:16]))
            gf = g1t.parse(datos, source_name="relectura")
            t = gf.textures[0]
            bt["cambiados"].append({
                "g1t": "0x%08x" % gh, "sha256": sha_g, "formato": t.format.name,
                "ancho": t.width, "alto": t.height, "mips": t.mip_count,
            })
        rangos = _rangos_cambiados(exp_b, ent_src)
        dif, fuera = _comparar_fuera_de_ranuras(src, dst, rangos)
        bt["bytes_distintos_fuera_de_ranuras"] = dif
        bt["bytes_fuera_de_ranuras"] = fuera
        if dif != 0:
            bt["errores"].append("%d bytes distintos fuera de las ranuras declaradas" % dif)
        if bt["errores"]:
            bt["ok"] = False
            res["ok"] = False
            res["errores"].extend("%s: %s" % (rel, x) for x in bt["errores"])
        res["bundles"].append(bt)
    return res


# --------------------------------------------------------------------------- medir
def _clases_de_color(rgba, min_frac: float = 0.005):
    """Clases de color reales de una textura: cubos de tono (10 grados) por S/V.

    Agrupa por (tono en cubos de 10, S en tramos de 0.2, V en tramos de 0.2) y
    devuelve los grupos con peso >= min_frac: pixeles, pct, RGB medio, H,S,V.
    """
    np = _np()
    a = rgba[..., :3].astype(np.float32)
    alfa = rgba[..., 3] > 0
    h, s, v = _hsv(a / 255.0)
    n = int(alfa.sum())
    if not n:
        return []
    hb = np.mod((h / 10.0).astype(np.int32), 36)
    sb = np.clip((s / 0.2).astype(np.int32), 0, 4)
    vb = np.clip((v / 0.2).astype(np.int32), 0, 4)
    clave = hb * 100 + sb * 10 + vb
    claves, counts = np.unique(clave[alfa], return_counts=True)
    salida = []
    for k, c in zip(claves, counts):
        if c < max(30, int(n * min_frac)):
            continue
        m = alfa & (clave == k)
        hm, sm, vm = float(np.mod(h[m] + 180, 360).mean(dtype=np.float64) - 180) % 360, float(s[m].mean(dtype=np.float64)), float(v[m].mean(dtype=np.float64))
        salida.append({"pixeles": int(c), "pct": round(100.0 * c / n, 2),
                       "rgb": [round(float(x), 1) for x in a[m].mean(0, dtype=np.float64)],
                       "h": round(hm, 1), "s": round(sm, 2), "v": round(vm, 2)})
    salida.sort(key=lambda x: -x["pixeles"])
    return salida[:16]


def _orden_medir(romfs: str, form: int, informe_path: str) -> int:
    r, cad = resolver(romfs, form)
    print("forma %s: pkg %s -> %s ; modelo %s ; g1m %s ; ktid %s"
          % (form, r.get("pkg"), r.get("nombre"), _hex8(cad["model_oid"]),
             _hex8(cad["g1m"]), _hex8(cad["ktid"])))
    print("modelo: %s" % r.get("model_oid"))
    # inventario de filas g1t (todos los formatos)
    filas = cad.get("g1t", [])
    distintos = {}
    for f in filas:
        g = distintos.setdefault(f["g1t"], {"g1t": "0x%08x" % f["g1t"], "archivo": f["archivo"],
                                            "slots": [], "formato": f["formato"],
                                            "ancho": f["ancho"], "alto": f["alto"],
                                            "mips": f["mips"], "usize": f["usize"],
                                            "offset": f["offset"]})
        g["slots"].append(f["slot"])
    print("g1t distintos: %d" % len(distintos))
    for g in sorted(distintos.values(), key=lambda x: x["slots"][0]):
        print("  %s slots %-16s %-5s %4dx%-4d mips=%d  %s"
              % (g["g1t"], ",".join(str(s) for s in g["slots"]), g["formato"],
                 g["ancho"], g["alto"], g["mips"], g["archivo"]))
    resumen = {"forma": form, "pkg": r.get("pkg"), "nombre": r.get("nombre"),
               "model_oid": "0x%08x" % cad["model_oid"], "g1m": "0x%08x" % cad["g1m"],
               "ktid": "0x%08x" % cad["ktid"], "g1t": sorted(distintos.values(),
                                                             key=lambda x: x["slots"][0]),
               "clases": {}}
    # clases de color de los g1t DXT1 1024x1024 (candidatos albedo) y de cualquier
    # DXT1/BC7 opaco grande, para rellenar anclas (requiere backend de texturas)
    est = textures.backend_status()
    faltan = [k for k, v in est.items() if not v]
    if faltan:
        print("AVISO: sin backend de texturas (%s): no se decodifican colores"
              % ", ".join(faltan))
    else:
        src_romfs = romfs
        for g in resumen["g1t"]:
            if not (g["formato"] in ("dxt1", "bc7") and g["ancho"] >= 256 and g["alto"] >= 256):
                continue
            if g["formato"] == "bc7" and g["ancho"] != g["alto"]:
                continue
            path = os.path.join(src_romfs, "**", g["archivo"])
            import glob
            cands = glob.glob(path, recursive=True)
            if not cands:
                continue
            # localizar la entrada por hash en el fichero
            ruta = None
            ent = None
            for p in cands:
                try:
                    e = fdata.find_entry(p, int(g["g1t"], 16))
                except Exception:
                    continue
                if e.offset == g["offset"]:
                    ruta, ent = p, e
                    break
            if ruta is None:
                continue
            datos = fdata.read_entry_from(ruta, ent)
            gf = g1t.parse(datos, source_name=ruta)
            t = gf.textures[0]
            payload = gf.payload(t)
            offs = t.mip_layout()
            w, h, size = offs[0][1], offs[0][2], offs[0][3]
            rgba = textures.decode_rgba(bytes(payload[:size]), w, h, t.format)
            clases = _clases_de_color(rgba)
            resumen["clases"][g["g1t"]] = clases
            print("  colores %s (%s %dx%d) clases>=0.5%%: %d"
                  % (g["g1t"], t.format.name, w, h, len(clases)))
            for c in clases[:8]:
                print("     %6.2f%% %7d px RGB=%s H=%5.1f S=%.2f V=%.2f"
                      % (c["pct"], c["pixeles"], c["rgb"], c["h"], c["s"], c["v"]))
    if informe_path:
        with open(informe_path, "w", encoding="utf-8") as fh:
            json.dump(resumen, fh, indent=1, ensure_ascii=False)
        print("informe: %s" % informe_path)
    return 0


# --------------------------------------------------------------------------- analizar / construir
def _resumen_receta(receta: dict) -> dict:
    return {"id": receta["id"], "ruta": receta.get("_ruta"), "sha256": receta.get("_sha256"),
            "esquema": receta["esquema"], "especie": receta["especie"],
            "forma": receta["forma"], "objetivo": receta["objetivo"],
            "seleccion": receta["seleccion"], "piezas": receta.get("piezas"),
            "regiones": receta["regiones"],
            "iconos": receta.get("iconos"), "validacion": umbrales(receta)}


def _comprobar_cobertura(grupos: list[dict], roles: dict) -> None:
    faltan = [g["g1t"] for g in grupos if g["g1t"] not in roles]
    if faltan:
        raise SystemExit("g1t seleccionados sin region en la receta: %s\n"
                         "  mide con `shinificar.py medir` y anade su region/regla"
                         % ", ".join("0x%08x" % h for h in faltan))
    sobra = [h for h in roles if h not in {g["g1t"] for g in grupos}]
    if sobra:
        raise SystemExit("la receta declara g1t que no estan en la seleccion del ktid: %s"
                         % ", ".join("0x%08x" % h for h in sobra))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("orden", choices=["medir", "analizar", "construir", "validar"])
    ap.add_argument("--romfs", default=os.environ.get("PKP_ROMFS", ""))
    ap.add_argument("--form", type=int, default=0,
                    help="forma del catalogo (por defecto la de la receta)")
    ap.add_argument("--receta", default=RECETA_POR_DEFECTO,
                    help="JSON de receta de la especie (por defecto recetas/gyarados.json)")
    ap.add_argument("--salida", default="build/shinydex-gyarados",
                    help="carpeta del mod a crear (en 'construir')")
    ap.add_argument("--moddir", default="", help="carpeta del mod construido (en 'validar')")
    ap.add_argument("--paquete-dir", default="",
                    help="si se da, empaqueta el .pkmod en esa carpeta")
    ap.add_argument("--informe", default="",
                    help="JSON con la receta y las medidas (por defecto <salida>.json)")
    ap.add_argument("--comprobar-regresion", action="store_true",
                    help="en 'construir': contrasta el payload con los sha256 de regresion "
                         "que declara la receta (si los tiene)")
    a = ap.parse_args(argv)
    if not a.romfs:
        ap.error("falta --romfs (o PKP_ROMFS)")

    if a.orden == "validar":
        receta = cargar_receta(a.receta)
        moddir = os.path.abspath(a.moddir or a.salida)
        inf_path = a.informe or (moddir + ".json")
        if not os.path.isfile(inf_path):
            raise SystemExit("falta el informe de la construccion: %s" % inf_path)
        with open(inf_path, "r", encoding="utf-8") as fh:
            informe = json.load(fh)
        res = validar_construido(a.romfs, moddir, informe, receta)
        for b in res["bundles"]:
            print("%s: %s  entradas %s  cambiados %d  bytes fuera de ranuras %s"
                  % (b["rel"], "OK" if b["ok"] else "FALLO", b.get("entradas", "?"),
                     len(b.get("cambiados", [])), b.get("bytes_distintos_fuera_de_ranuras", "?")))
            for x in b.get("errores", []):
                print("   FALLO: %s" % x)
        print("validacion en frio: %s" % ("OK (0 errores)" if res["ok"] else
                                          "FALLO (%d errores)" % len(res["errores"])))
        return 0 if res["ok"] else 1

    if a.orden == "medir":
        form = a.form or 121
        inf = a.informe or (os.path.join(_AQUI, "..", "..", "build",
                                         "medir-%d.json" % form))
        return _orden_medir(a.romfs, form, inf)

    receta = cargar_receta(a.receta)
    form = a.form or receta["forma"]
    if form != receta["forma"]:
        raise SystemExit("--form %d no es la forma de la receta %s (forma %d)"
                         % (form, receta["id"], receta["forma"]))
    est = textures.backend_status()
    faltan = [k for k, v in est.items() if not v]
    if faltan:
        raise SystemExit("faltan dependencias del backend de texturas: %s "
                         "(uv pip install numpy imagecodecs etcpak)" % ", ".join(faltan))

    r, cad = resolver(a.romfs, form)
    comprobar_cadena(r, cad, receta)
    roles = roles_de_receta(receta)
    grupos = seleccionar(cad, receta["seleccion"])
    if not grupos:
        raise SystemExit("ningun g1t cumple la seleccion %r" % (receta["seleccion"],))
    _comprobar_cobertura(grupos, roles)
    masc_region: dict[str, object] = {}
    for g in grupos:
        regla = roles[g["g1t"]]
        if regla["mascaras"] and regla["region"] not in masc_region:
            masc_region[regla["region"]] = preparar_mascaras(a.romfs, receta, regla)

    rel_mundo = receta.get("fdata_mundo", REL_FDATA_MUNDO)
    src = os.path.join(a.romfs, *rel_mundo.split("/"))
    if not os.path.isfile(src):
        raise SystemExit("no existe %s" % src)
    entradas = list(fdata.iter_entries(src))
    por_hash = {e.name_hash: e for e in entradas}

    iconos = descubrir_iconos(a.romfs, receta)
    iconos_por_bundle: dict[str, list[dict]] = {}
    icon_datos: dict[int, bytes] = {}
    for it in iconos:
        iconos_por_bundle.setdefault(it["fdata"], []).append(it)
    for rel, items in iconos_por_bundle.items():
        p = os.path.join(a.romfs, *rel.split("/"))
        with open(p, "rb", buffering=0) as fh:
            for it in items:
                icon_datos[it["g1t"]] = fdata.read_entry(fh, fdata.find_entry(p, it["g1t"]))

    resumen = {"mod": receta["mod"]["id"], "version": receta["mod"]["version"],
               "forma": form, "pkg": r.get("pkg"), "nombre": r.get("nombre"),
               "model_oid": _hex8(cad["model_oid"]), "g1m": _hex8(cad["g1m"]),
               "ktid": _hex8(cad["ktid"]), "receta": _resumen_receta(receta),
               "seleccion": receta["seleccion"], "grupos": [], "iconos": [],
               "romfs": a.romfs, "moddir": None}

    def _linea_grupo(g):
        return ("0x%08x slots %-16s region=%-7s %7d repintados de %d (%.2f%%)  "
                "fuera_vis_max=%.1f fuera_medio=%.3f restante=%s"
                % (g["g1t"], ",".join(str(s) for s in g["slots"]), g.get("region", "?"),
                   g["repintados"], g["pixeles"], g["pct"],
                   g["mip0"]["diff_fuera_visible_max"], g["mip0"]["diff_medio_fuera"],
                   g["mip0"].get("familia_restante")))

    if a.orden == "analizar":
        fallos_todos = []
        for g in grupos:
            e = por_hash[g["g1t"]]
            regla = roles[g["g1t"]]
            with open(src, "rb", buffering=0) as fh:
                datos = fdata.read_entry(fh, e)
            _, med = repintar_g1t(datos, regla["reglas"], exige_color=True,
                                  mascaras=masc_region.get(regla["region"]),
                                  exenciones=regla["exenciones"])
            fallos = comprobar_gates(med, receta, "0x%08x" % g["g1t"])
            fallos_todos.extend(fallos)
            m0 = med["mips"][0]
            g.update(region=regla["region"], repintados=m0["repintados"],
                     pixeles=m0["pixeles"], pct=round(100.0 * m0["repintados"] / m0["pixeles"], 2),
                     mip0=m0, fallos_gate=fallos)
            resumen["grupos"].append(g)
            print(_linea_grupo(g))
        for it in iconos:
            gh = it["g1t"]
            datos = icon_datos[gh]
            _, med = repintar_g1t(datos, receta["iconos"]["reglas"], formato=it["formato"])
            fallos = comprobar_gates(med, receta, "0x%08x" % gh)
            fallos_todos.extend(fallos)
            fila = dict(it, g1t=gh, pixeles=med["mip0_pixeles"],
                        transparentes=med["mip0_transparentes"],
                        repintados=med["mip0_repintados"], pct=med["mip0_pct"],
                        mip0=med["mips"][0], fallos_gate=fallos,
                        archivo=os.path.basename(it["fdata"]))
            resumen["iconos"].append(fila)
            print("0x%08x %-30s %5d repintados de %d (%.2f%%)  transparentes %d  "
                  "fuera_vis_max=%.1f  alfa cambiada %d px (max %d)"
                  % (gh, it["nombre"], med["mip0_repintados"], med["mip0_pixeles"],
                     med["mip0_pct"], med["mip0_transparentes"],
                     med["mips"][0]["diff_fuera_visible_max"],
                     med["mips"][0]["alfa_pixeles_cambiados"],
                     med["mips"][0]["alfa_diff_max"]))
        resumen["validacion"] = {"ok": not fallos_todos, "fallos": fallos_todos}
        inf = a.informe
        if inf:
            with open(inf, "w", encoding="utf-8") as fh:
                json.dump(resumen, fh, indent=1, ensure_ascii=False)
        print("validacion de pixeles: %s%s"
              % ("OK (0 fallos)" if not fallos_todos else "FALLO (%d)" % len(fallos_todos),
                 "" if not fallos_todos else "\n  - " + "\n  - ".join(fallos_todos)))
        print("total: %d g1t %s %dx%d + %d iconos (sin escribir nada)"
              % (len(grupos), receta["seleccion"]["formato"],
                 receta["seleccion"]["ancho"], receta["seleccion"]["alto"], len(iconos)))
        return 0 if not fallos_todos else 1

    # ------------------------------------------------------------- construir
    moddir = os.path.abspath(a.salida)
    payload = os.path.join(moddir, "payload", *rel_mundo.split("/"))
    os.makedirs(os.path.dirname(payload), exist_ok=True)
    reemplazos = {}
    fallos_todos = []
    for g in grupos:
        e = por_hash[g["g1t"]]
        regla = roles[g["g1t"]]
        with open(src, "rb", buffering=0) as fh:
            datos = fdata.read_entry(fh, e)
        nuevo, med = repintar_g1t(datos, regla["reglas"], exige_color=True,
                                  mascaras=masc_region.get(regla["region"]),
                                  exenciones=regla["exenciones"])
        # GATE antes de empaquetar: si un pixel queda mal, no se escribe nada
        fallos = comprobar_gates(med, receta, "0x%08x" % g["g1t"])
        fallos_todos.extend(fallos)
        # En su misma ranura: comprimido como el original (mismo offset y mismo
        # entry_size), para que root.rdb siga apuntando a donde debe.
        if not fallos:
            blob = fdata.slot_entry(src, e, nuevo,
                                    strategies=(zlib.Z_DEFAULT_STRATEGY, zlib.Z_FILTERED))
            reemplazos[g["g1t"]] = blob
        m0 = med["mips"][0]
        g.update(region=regla["region"], repintados=med["mip0_repintados"],
                 pixeles=med["mip0_pixeles"], pct=med["mip0_pct"], mip0=m0,
                 archivo=os.path.basename(rel_mundo),
                 g1t_sha256_antes=_sha256_bytes(datos),
                 g1t_sha256_despues=_sha256_bytes(nuevo), fallos_gate=fallos,
                 mips=med["mips"])
        resumen["grupos"].append(g)
    if fallos_todos:
        raise SystemExit("GATE de pixeles antes de empaquetar: no se escribe nada\n  - "
                         + "\n  - ".join(fallos_todos))
    original = _sha256_file(src)
    repr_ = fdata.repack(src, payload, reemplazos)
    size = os.path.getsize(payload)
    sha = _sha256_file(payload)
    if repr_.size != size:
        raise SystemExit("repack del fdata de personajes: declara %d B y hay %d"
                         % (repr_.size, size))
    resumen["fdata"] = {"rel": rel_mundo, "origen": src, "salida": payload,
                        "salida_rel": "payload/" + rel_mundo, "forma": "slot",
                        "ruta": "slot", "size_original": os.path.getsize(src), "size": size,
                        "sha256_original": original, "sha256": sha,
                        "reemplazos": len(reemplazos)}

    # iconos: un bundle por .fdata tocado, en su misma ranura
    bundles_iconos = []
    por_bundle = {}
    for it in iconos:
        por_bundle.setdefault(it["fdata"], []).append(it)
    for rel, items in por_bundle.items():
        src_ic = os.path.join(a.romfs, *rel.split("/"))
        payload_ic = os.path.join(moddir, "payload", *rel.split("/"))
        os.makedirs(os.path.dirname(payload_ic), exist_ok=True)
        reemplazos_ic = {}
        for it in items:
            gh = it["g1t"]
            e = fdata.find_entry(src_ic, gh)
            datos = icon_datos[gh]
            nuevo, med = repintar_g1t(datos, receta["iconos"]["reglas"],
                                       formato=it["formato"])
            fallos = comprobar_gates(med, receta, "0x%08x" % gh)
            fallos_todos.extend(fallos)
            if fallos:
                continue
            # el 64x64 solo cabe en su ranura con Z_FILTERED nivel 9 (t_7c2d6e45):
            # slot_blob prueba niveles con estrategia estandar y si no cabe, filtrada
            strategies = (zlib.Z_DEFAULT_STRATEGY, zlib.Z_FILTERED)
            fit = fdata.slot_blob(e, nuevo, strategies=strategies)
            blob = fdata.slot_entry(src_ic, e, nuevo, strategies=strategies)
            reemplazos_ic[gh] = blob
            fila = dict(it, g1t=gh, archivo=os.path.basename(rel),
                        pixeles=med["mip0_pixeles"], transparentes=med["mip0_transparentes"],
                        repintados=med["mip0_repintados"], pct=med["mip0_pct"],
                        mip0=med["mips"][0], mips=med["mips"], fallos_gate=fallos,
                        g1t_sha256_antes=_sha256_bytes(datos),
                        g1t_sha256_despues=_sha256_bytes(nuevo),
                        nivel_zlib=fit.level, estrategia_zlib=fit.strategy,
                        relleno_slot=fit.relleno, blob_comprimido=len(fit.blob) - fit.relleno)
            resumen["iconos"].append(fila)
        if fallos_todos:
            continue
        original_ic = _sha256_file(src_ic)
        repr_ic = fdata.repack(src_ic, payload_ic, reemplazos_ic)
        size_ic = os.path.getsize(payload_ic)
        sha_ic = _sha256_file(payload_ic)
        if repr_ic.size != size_ic or size_ic != os.path.getsize(src_ic):
            raise SystemExit("fdata de iconos %s: dump %d B, payload %d B, repack declara %d B"
                             % (rel, os.path.getsize(src_ic), size_ic, repr_ic.size))
        bundles_iconos.append({
            "rel": rel, "salida_rel": "payload/" + rel, "tipo": "iconos",
            "origen": src_ic, "salida": payload_ic, "forma": "slot", "ruta": "slot",
            "size_original": os.path.getsize(src_ic), "size": size_ic,
            "sha256_original": original_ic, "sha256": sha_ic,
            "reemplazos": len(reemplazos_ic), "iconos": [it["nombre"] for it in items],
        })
    if fallos_todos:
        raise SystemExit("GATE de pixeles de iconos antes de empaquetar: no se escribe nada\n  - "
                         + "\n  - ".join(fallos_todos))
    resumen["fdata_iconos"] = bundles_iconos
    resumen["moddir"] = moddir

    for b in bundles_iconos:
        recortes = " y ".join("%dx%d" % (it["recorte"][0], it["recorte"][1])
                              for it in por_bundle[b["rel"]])
        b["why"] = (receta["mod"].get("why_iconos") or
                    "bundle de iconos %s con los %d g1t %s de %s repintados; "
                    "recortes %s; resto de entradas byte a byte del dump"
                    % (GAME_VERSION, len(b["reemplazos"]), receta["iconos"]["formato"].upper(),
                       receta["especie"], recortes))
    mundo = dict(resumen["fdata"], tipo="mundo",
                 why=(receta["mod"].get("why_mundo") or
                      "bundle de personajes %s con los %d g1t %s %dx%d de %s repintados "
                      "por receta declarativa; resto de entradas byte a byte del dump"
                      % (GAME_VERSION, len(reemplazos), receta["seleccion"]["formato"].upper(),
                         receta["seleccion"]["ancho"], receta["seleccion"]["alto"],
                         receta["especie"])))
    bundles_toml = [mundo] + bundles_iconos
    with open(os.path.join(moddir, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(construir_mod_toml(receta, grupos, bundles_toml))

    if a.paquete_dir:
        from pokopia.mod.overlay import empaquetar
        pdir = os.path.abspath(a.paquete_dir)
        res = empaquetar(moddir, salida=pdir)
        resumen["paquete"] = {"package": res["package"], "sha256": res["sha256"],
                              "size": os.path.getsize(res["package"]),
                              "warnings": res.get("warnings", [])}
    inf = a.informe or (moddir + ".json")
    resumen["validacion_construido"] = None
    with open(inf, "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, indent=1, ensure_ascii=False)

    # GATE en frio: relee lo escrito y lo valida contra dump y receta
    frio = validar_construido(a.romfs, moddir, resumen, receta)
    resumen["validacion_construido"] = frio
    with open(inf, "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, indent=1, ensure_ascii=False)
    if not frio["ok"]:
        raise SystemExit("validacion en frio FALLO:\n  - " + "\n  - ".join(frio["errores"]))

    print("mod: %s   fdata %d -> %d B  sha256 %s"
          % (moddir, os.path.getsize(src), size, sha[:16]))
    for g in grupos:
        print(_linea_grupo(g))
    for b in bundles_iconos:
        print("fdata iconos %s: %d -> %d B  sha256 %s"
              % (b["rel"], b["size_original"], b["size"], b["sha256"][:16]))
    for g in resumen["iconos"]:
        print("  0x%08x %-30s repintados %d/%d (%.2f%%)  transparentes %d  "
              "alfa cambiada %d px (max %d)"
              % (g["g1t"], g["nombre"], g["repintados"], g["pixeles"], g["pct"],
                 g["transparentes"], g["mip0"]["alfa_pixeles_cambiados"],
                 g["mip0"]["alfa_diff_max"]))
    if "paquete" in resumen:
        print("paquete: %s  %d B  sha256 %s"
              % (resumen["paquete"].get("package"), resumen["paquete"].get("size", 0),
                 resumen["paquete"].get("sha256", "")[:16]))
    print("validacion en frio: OK (0 errores)")
    print("informe: %s" % inf)

    if a.comprobar_regresion:
        esperado = (receta.get("regresion") or {}).get("fdata_sha256") or {}
        if not esperado:
            print("regresion: la receta no declara sha256 esperados; nada que contrastar")
            return 0
        real = {b["rel"]: b["sha256"] for b in [mundo] + bundles_iconos}
        orig_esp = (receta.get("regresion") or {}).get("fdata_original_sha256") or {}
        orig_real = {b["rel"]: b["sha256_original"] for b in [mundo] + bundles_iconos}
        mal = []
        for rel, sha in orig_esp.items():
            if orig_real.get(rel) != sha:
                mal.append("%s: original del dump %s != base de la receta %s"
                           % (rel, (orig_real.get(rel) or "?")[:16], sha[:16]))
            else:
                print("regresion base OK: %s %s" % (os.path.basename(rel), sha[:16]))
        for rel, sha in esperado.items():
            if rel not in real:
                mal.append("%s: no construido (esperado %s)" % (rel, sha[:16]))
            elif real[rel] != sha:
                mal.append("%s: construido %s != esperado %s"
                           % (rel, real[rel][:16], sha[:16]))
            else:
                print("regresion fdata OK: %s %s" % (os.path.basename(rel), sha[:16]))
        g1t_esp = (receta.get("regresion") or {}).get("g1t") or {}
        for g in list(resumen["grupos"]) + list(resumen["iconos"]):
            k = "0x%08x" % g["g1t"]
            if k not in g1t_esp:
                continue
            esperado_g = g1t_esp[k]
            if g["g1t_sha256_antes"] != esperado_g["sha256_antes"]:
                mal.append("%s: g1t original distinto al de regresion" % k)
            if g["g1t_sha256_despues"] != esperado_g["sha256_despues"]:
                mal.append("%s: g1t repintado %s != esperado %s"
                           % (k, g["g1t_sha256_despues"][:16],
                              esperado_g["sha256_despues"][:16]))
            if g["repintados"] != esperado_g["repintados"]:
                mal.append("%s: repintados %d != esperado %d"
                           % (k, g["repintados"], esperado_g["repintados"]))
        if mal:
            print("regresion: FALLO\n  - " + "\n  - ".join(mal))
            return 1
        print("regresion: OK (%d bundles y %d g1t con sha256 identicos a la receta)"
              % (len(esperado), len(g1t_esp)))
        resumen["regresion"] = {"ok": True, "fdata": esperado,
                                "g1t": len(g1t_esp)}
        with open(inf, "w", encoding="utf-8") as fh:
            json.dump(resumen, fh, indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
