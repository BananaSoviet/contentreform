"""Miniaturas reales de las apariencias de disco, decodificadas del dump.

El dump se lee en solo lectura. Para cada apariencia (`Apariencia.sprite_info`)
se localiza su `g1t` en el `.fdata` del atlas, se decodifica la página que
indica el `texinfo` y se recorta el rectángulo `uv` del sprite (icono de disco).

La decodificación BC7 reutiliza el backend de texturas del kit
(`pokopia.textures.decode_rgba`: numpy + imagecodecs, lib `bcdec`), con el orden
GOB de `pokopia.g1t.tile_map` (contrastado con PokoHex, ver
`informes/t_e2e9b03f/INFORME.md`). El programa empaquetado lleva ese backend
dentro; al correr desde el fuente, `dependencias.asegurar_backend()` añade las
carpetas de librerías del usuario. Sin backend no se inventa nada: la función
devuelve `None` y la ventana enseña un marco con la etiqueta de la apariencia.
"""
from __future__ import annotations

import os
from typing import Any

from pokopia import fdata, g1t
from pokopia import textures as texmod

TAM_DEFECTO = 112
#: Caché de páginas decodificadas: (fdata, g1t_hash, página) -> PIL.Image RGBA.
_CACHE_PAGINAS: dict[tuple, Any] = {}


def backend_disponible() -> bool:
    """True si numpy + imagecodecs se pueden importar (backend de texturas)."""
    estado = texmod.backend_status()
    return bool(estado.get("numpy") and estado.get("imagecodecs"))


def _entry_g1t(ruta_fdata: str, name_hash: int):
    for i, en in enumerate(fdata.iter_entries(ruta_fdata)):
        if en.name_hash == name_hash and en.type_ktid == 0xAFBEC60C:
            return en
    return None


def rect_uv(uv, ancho: int, alto: int) -> tuple[int, int, int, int]:
    """Rectángulo (x0, y0, x1, y1) en píxeles a partir de los 8 floats `uv`.

    El `texinfo` guarda 4 esquinas (u0,v0, u1,v0, u0,v1, u1,v1) en fracción de
    la página; se toma el mínimo y el máximo de cada eje.
    """
    if not uv or len(uv) < 8:
        return (0, 0, ancho, alto)
    us = [uv[0], uv[2], uv[4], uv[6]]
    vs = [uv[1], uv[3], uv[5], uv[7]]
    x0 = max(0, min(ancho, int(round(min(us) * ancho))))
    x1 = max(0, min(ancho, int(round(max(us) * ancho))))
    y0 = max(0, min(alto, int(round(min(vs) * alto))))
    y1 = max(0, min(alto, int(round(max(vs) * alto))))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return (0, 0, ancho, alto)
    return (x0, y0, x1, y1)


def _pagina(romfs: str, si: dict):
    """PIL.Image RGBA de la página del atlas que contiene el sprite (o None)."""
    try:
        return _pagina_int(romfs, si)
    except Exception:  # noqa: BLE001 — sin backend o formato no decodificable
        return None, (0, 0)


def pagina_debug(romfs: str, si: dict):
    """Como `_pagina`, pero devuelve el error en vez de tragárselo (diagnóstico)."""
    try:
        img, tam = _pagina_int(romfs, si)
        return {"ok": img is not None, "tam": list(tam)}
    except Exception as exc:  # noqa: BLE001
        import traceback  # noqa: PLC0415
        return {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
                "traza": traceback.format_exc()[-1500:]}


def _pagina_int(romfs: str, si: dict):
    from PIL import Image  # noqa: PLC0415 — solo se necesita al pintar

    fdata_rel = si.get("fdata") or ""
    g = si.get("g1t") or {}
    nh = g.get("name_hash") or ""
    try:
        nh_int = int(nh, 16)
    except (TypeError, ValueError):
        return None, (0, 0)
    ruta = os.path.join(romfs, fdata_rel.replace("/", os.sep))
    if not os.path.isfile(ruta):
        return None, (0, 0)
    clave = (os.path.normcase(ruta), nh_int, int(si.get("page") or 0))
    if clave in _CACHE_PAGINAS:
        return _CACHE_PAGINAS[clave], _CACHE_PAGINAS[clave].size
    en = _entry_g1t(ruta, nh_int)
    if en is None:
        return None, (0, 0)
    gf = g1t.parse(fdata.read_entry_from(ruta, en))
    page = int(si.get("page") or 0)
    if not 0 <= page < len(gf.textures):
        page = 0
    tex = gf.textures[page]
    fmt = tex.format
    pay = gf.payload(tex)
    idx = g1t.tile_map(tex.width, tex.height, fmt, almacen=len(pay)) if fmt.swizzled else None
    if idx is not None:
        necesario = (max(idx) + 1) * fmt.block
        if len(pay) < necesario:
            pay = pay + bytes(necesario - len(pay))
    rgba = texmod.decode_rgba(pay, tex.width, tex.height, fmt)
    if getattr(rgba, "ndim", 0) == 2:
        rgba = rgba[:, :, None]
    if rgba.shape[2] == 1:
        import numpy as np  # noqa: PLC0415
        rgba = np.repeat(rgba, 4, axis=2)
    elif rgba.shape[2] == 3:
        import numpy as np  # noqa: PLC0415
        rgba = np.dstack([rgba, np.full(rgba.shape[:2], 255, rgba.dtype)])
    img = Image.fromarray(rgba.astype("uint8"), "RGBA")
    _CACHE_PAGINAS[clave] = img
    return img, img.size


def miniatura(romfs: str, si: dict | None, tam: int = TAM_DEFECTO):
    """PIL.Image RGBA (tamaño `tam`) del icono de una apariencia, o None.

    `si` es `Apariencia.sprite_info` (fdata, page, uv, g1t.name_hash).
    """
    if not si or not backend_disponible():
        return None
    img, tam_pag = _pagina(romfs, si)
    if img is None:
        return None
    from PIL import Image  # noqa: PLC0415

    ancho, alto = img.size
    x0, y0, x1, y1 = rect_uv(si.get("uv"), ancho, alto)
    recorte = img.crop((x0, y0, x1, y1))
    resample = getattr(Image, "BICUBIC", 2)
    recorte = recorte.resize((tam, tam), resample)
    lienzo = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    lienzo.paste(recorte, (0, 0), recorte)
    return lienzo


#: Umbrales medidos del icono de disco (t_db6b111a; 21 discos reales:
#: 3674..3683 + 3748 usados y 3684..3693 propios, iguales en 3.0.0 y 2.0.1a):
#:   aspecto 0,951..0,982; relleno 0,707..0,756; simetría H 0,825..0,975;
#:   simetría V 0,883..0,997; dentro del círculo 0,954..0,993.
#: Los dos que no son disco: item_3694 (tienda con rayo) aspecto 0,841,
#: relleno 0,642, simetría H/V 0,574, en círculo 0,803; item_3700 (cloche)
#: aspecto 1,545, relleno 0,599, simetría V 0,458, en círculo 0,736.
DISCO_ASPECTO = (0.90, 1.10)
DISCO_RELLENO_MIN = 0.65
DISCO_SIMETRIA_H_MIN = 0.75
DISCO_SIMETRIA_V_MIN = 0.85
DISCO_EN_CIRCULO_MIN = 0.90


def medida_icono(romfs: str, si: dict | None) -> dict | None:
    """Medidas de la silueta del sprite (máscara alfa) para saber si es un disco."""
    if not si or not backend_disponible():
        return None
    img, _ = _pagina(romfs, si)
    if img is None:
        return None
    import numpy as np  # noqa: PLC0415

    ancho, alto = img.size
    x0, y0, x1, y1 = rect_uv(si.get("uv"), ancho, alto)
    rgba = np.asarray(img.crop((x0, y0, x1, y1)).convert("RGBA"))
    mask = rgba[:, :, 3] > 127
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    m = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    hh, ww = m.shape

    def iou(a, b):
        u = (a | b).sum()
        return float((a & b).sum() / u) if u else 0.0

    yy, xx = np.mgrid[0:hh, 0:ww]
    rad = min(ww, hh) / 2.0
    circulo = ((xx - (ww - 1) / 2.0) ** 2 + (yy - (hh - 1) / 2.0) ** 2) <= rad * rad
    return {
        "aspecto": round(float(ww) / float(hh), 3),
        "relleno": round(float(m.mean()), 3),
        "simetria_h": round(iou(m, m[:, ::-1]), 3),
        "simetria_v": round(iou(m, m[::-1, :]), 3),
        "en_circulo": round(float((m & circulo).sum()) / max(1, int(m.sum())), 3),
    }


def es_icono_de_disco(romfs: str, si: dict | None) -> bool:
    """True si el sprite tiene silueta de disco (redonda y simétrica).

    Medido en t_db6b111a: los 21 iconos de disco del dump lo cumplen con margen
    y los dos que se colaron (3694 tienda con rayo, 3700 cloche) no. Sin
    decodificador de texturas devuelve False: sin ver el icono no hay prueba.
    """
    try:
        m = medida_icono(romfs, si)
    except Exception:  # noqa: BLE001 — sprite ilegible: no se ofrece
        return False
    if not m:
        return False
    a0, a1 = DISCO_ASPECTO
    return (a0 <= m["aspecto"] <= a1 and m["relleno"] >= DISCO_RELLENO_MIN
            and m["simetria_h"] >= DISCO_SIMETRIA_H_MIN
            and m["simetria_v"] >= DISCO_SIMETRIA_V_MIN
            and m["en_circulo"] >= DISCO_EN_CIRCULO_MIN)


def limpiar_cache() -> None:
    _CACHE_PAGINAS.clear()
