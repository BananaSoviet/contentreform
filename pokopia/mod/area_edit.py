"""Lote K — `EditImage`/`EditMap` declarativos sobre formatos ya medidos.

Fuentes: guia oficial de Content Patcher 2.9.0 ``action-editimage.md``
(``FromArea``, ``ToArea``, ``PatchMode`` = Replace/Overlay/Mask) y
``action-editmap.md`` (``MapProperties``, ``FromArea``/``ToArea`` por tiles).
El contrato de este kit esta en ``docs/MOD-FORMAT.md``.

Limites medidos, no supuestos:

* ``g1t.py`` ya lee y reescribe texturas; aqui solo se compone el mip 0 con
  pixeles RGBA y se reencodifica con ``textures.encode_rgba``. BC6H (0x65)
  **no tiene codificador** en ``textures.ENCODABLE_BC``: se rechaza con nombre.
* ``estructuras.py`` ya escribe campos por ``(tabla, fila, offset)`` en #40,
  #41, #43 y #44. Eso es lo que aqui se llama *propiedades de mapa*: campos
  medidos de esas tablas, no tiles.
* ``g1s`` es un **shader**, no una escena (``docs/G1S-Y-G1N.md`` §5.1), y la
  colocacion en el mundo no esta en el contenedor principal. Por eso
  ``FromArea``/``ToArea``/``PatchMode`` sobre ``[[edit_map]]`` se aceptan en el
  manifiesto pero se rechazan al cargar: no hay geometria de mapa medida y
  inventarla seria afirmar algo que el dump no demuestra.
"""
from __future__ import annotations

import io
import os
from dataclasses import dataclass
from typing import Callable

from .. import g1t, tables, textures
from ..estructuras import StructureError, read_property
from . import types as mt
from .errors import ModError

IMAGE_MODES = ("Replace", "Overlay", "Mask")
MAP_MODES = ("ReplaceByLayer", "Overlay", "Replace")
#: Codigo KTGL de BC6H, documentado en `g1t.FORMATS` sin compilador.
BC6H = 0x65


class TextureEditError(ValueError):
    """El area o el formato no permiten una edicion verificable."""


def _np():
    """numpy se carga solo cuando se tocan pixeles (el resto del kit no lo exige)."""
    try:
        import numpy as np
    except ImportError as exc:      # pragma: no cover - el venv del repo puede no tenerlo
        raise TextureEditError("para componer pixeles hace falta numpy") from exc
    return np


@dataclass(frozen=True)
class Area:
    x: int
    y: int
    width: int
    height: int

    @classmethod
    def parse(cls, raw, rep, where: str, key: str) -> "Area | None":
        """Area de pixeles; acepta las claves de CP (X/Y/Width/Height) y las nuestras."""
        if raw is None:
            return None
        if not isinstance(raw, dict):
            rep.error("schema.area", "%s debe ser un objeto" % key, where)
            return None

        def campo(nombre: str):
            for variante in (nombre, nombre.lower(), nombre.upper(), nombre.title()):
                if variante in raw:
                    return raw[variante]
            return None

        values = []
        for nombre in ("x", "y", "width", "height"):
            value = campo(nombre)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                rep.error("schema.area", "%s.%s debe ser un entero >= 0"
                          % (key, nombre), where)
                return None
            values.append(value)
        x, y, width, height = values
        if width == 0 or height == 0:
            rep.error("schema.area", "%s: width y height deben ser > 0" % key, where)
            return None
        return cls(x, y, width, height)


@dataclass(frozen=True)
class ImagePatch:
    target: int                 # indice de la entrada del contenedor
    texture: int                # indice dentro del .g1t
    from_file: str              # PNG relativo al mod
    from_area: Area | None
    to_area: Area | None
    patch_mode: str
    why: str
    index: int

    def where(self) -> str:
        return "edit_image[%d]" % self.index


@dataclass(frozen=True)
class MapProperty:
    row: int
    offset: int
    type: str
    expect: str | None
    value: str
    why: str

    def where(self) -> str:
        return "fila %d +%d" % (self.row, self.offset)


@dataclass(frozen=True)
class MapPatch:
    target: int                 # una de las tablas medidas de `estructuras`
    properties: tuple[MapProperty, ...]
    from_area: Area | None      # se aceptan, pero no se puede aplicar (ver modulo)
    to_area: Area | None
    patch_mode: str | None
    why: str
    index: int

    def where(self) -> str:
        return "edit_map[%d]" % self.index


# ---------------------------------------------------------------------------
# Manifiesto
# ---------------------------------------------------------------------------


def _modo(raw, rep, where: str, permitidos: tuple[str, ...],
          defecto: str) -> str:
    if raw is None:
        return defecto
    if not isinstance(raw, str):
        rep.error("schema.patch_mode", "patch_mode debe ser una cadena", where)
        return defecto
    for nombre in permitidos:
        if raw.casefold() == nombre.casefold():
            return nombre
    rep.error("schema.patch_mode", "patch_mode %r no es uno de %s"
              % (raw, ", ".join(permitidos)), where)
    return defecto


def _entero(raw, rep, where: str, clave: str, *, defecto=None, minimo=0):
    if raw is None:
        return defecto
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < minimo:
        rep.error("schema.%s" % clave,
                  "%s debe ser un entero >= %d" % (clave, minimo), where)
        return defecto
    return raw


def _lector_seguro(raw, rep, where: str) -> str | None:
    if not isinstance(raw, str) or not raw.strip():
        rep.error("schema.from_file", "from_file debe ser una ruta relativa", where)
        return None
    if os.path.isabs(raw) or ".." in raw.replace("\\", "/").split("/"):
        rep.error("schema.from_file", "from_file debe ser relativo al mod", where)
        return None
    return raw.replace("\\", "/")


def parse_image_patches(doc: dict, rep) -> list[ImagePatch]:
    """``[[edit_image]]`` -> patches; errores de esquema en `rep`."""
    raw_list = doc.get("edit_image", [])
    if raw_list is None:
        return []
    if not isinstance(raw_list, list):
        rep.error("schema.edit_image", "'edit_image' debe ser una lista")
        return []
    salida: list[ImagePatch] = []
    for i, raw in enumerate(raw_list):
        where = "edit_image[%d]" % i
        if not isinstance(raw, dict):
            rep.error("schema.edit_image", "debe ser un objeto", where)
            continue
        target = _entero(raw.get("target", raw.get("Target")), rep, where,
                         "target", minimo=0)
        texture = _entero(raw.get("texture", raw.get("Texture")), rep, where,
                          "texture", defecto=0)
        from_file = _lector_seguro(
            raw.get("from_file", raw.get("FromFile")), rep, where)
        from_area = Area.parse(raw.get("from_area", raw.get("FromArea")),
                               rep, where, "from_area")
        to_area = Area.parse(raw.get("to_area", raw.get("ToArea")),
                             rep, where, "to_area")
        if from_area and to_area and \
                (from_area.width, from_area.height) != (to_area.width, to_area.height):
            rep.error("schema.area", "FromArea y ToArea deben tener el mismo "
                      "tamano: no se reescala", where)
        mode = _modo(raw.get("patch_mode", raw.get("PatchMode")), rep, where,
                     IMAGE_MODES, "Replace")
        why = raw.get("why", "")
        if not isinstance(why, str):
            rep.error("schema.why", "'why' debe ser una cadena", where)
            why = ""
        if target is None or from_file is None or texture is None:
            continue
        salida.append(ImagePatch(target, texture, from_file, from_area, to_area,
                                 mode, why, i))
    return salida


def parse_map_patches(doc: dict, rep) -> list[MapPatch]:
    """``[[edit_map]]`` -> patches con propiedades medidas por offset."""
    raw_list = doc.get("edit_map", [])
    if raw_list is None:
        return []
    if not isinstance(raw_list, list):
        rep.error("schema.edit_map", "'edit_map' debe ser una lista")
        return []
    salida: list[MapPatch] = []
    for i, raw in enumerate(raw_list):
        where = "edit_map[%d]" % i
        if not isinstance(raw, dict):
            rep.error("schema.edit_map", "debe ser un objeto", where)
            continue
        target = _entero(raw.get("target", raw.get("Target")), rep, where,
                         "target", minimo=0)
        from .. import bases as _bases
        alcance = _bases.current().lote_tables
        if target is not None and target not in alcance:
            rep.error("schema.map.table", "tabla #%d fuera del alcance medido (%s)"
                      % (target, ", ".join("#%d" % t for t in alcance)), where)
            target = None
        areas = [Area.parse(raw.get("from_area", raw.get("FromArea")),
                            rep, where, "from_area"),
                 Area.parse(raw.get("to_area", raw.get("ToArea")),
                            rep, where, "to_area")]
        modo = raw.get("patch_mode", raw.get("PatchMode"))
        patch_mode = _modo(modo, rep, where, MAP_MODES, "ReplaceByLayer")
        if any(areas) or modo is not None:
            rep.error("schema.map.area", "FromArea/ToArea/PatchMode de mapa: sin "
                      "geometria de mapa medida en el contenedor (g1s es shader, "
                      "no escena): no se inventan tiles", where)
        props: list[MapProperty] = []
        crudos = raw.get("properties", raw.get("MapProperties", []))
        if isinstance(crudos, dict):
            crudos = [dict(key=key, value=valor) for key, valor in crudos.items()]
        if not isinstance(crudos, list):
            rep.error("schema.map.properties", "'properties' debe ser una lista", where)
            crudos = []
        for j, prop in enumerate(crudos):
            pwhere = "%s.properties[%d]" % (where, j)
            if not isinstance(prop, dict):
                rep.error("schema.map.properties", "debe ser un objeto", pwhere)
                continue
            row = _entero(prop.get("row"), rep, pwhere, "row")
            offset = _entero(prop.get("offset"), rep, pwhere, "offset")
            typ = prop.get("type", "u16")
            if typ not in mt.TYPES or mt.type_size(typ) is None:
                rep.error("schema.map.type", "tipo %r no es de tamaño fijo" % typ, pwhere)
                continue
            if "value" not in prop:
                rep.error("schema.map.value", "falta 'value'", pwhere)
                continue
            expect = prop.get("expect")
            try:
                mt.encode(typ, prop["value"])
                if expect is not None:
                    mt.encode(typ, expect)
            except mt.TypeError_ as exc:
                rep.error("schema.map.value", str(exc), pwhere)
                continue
            why_p = prop.get("why", "")
            if not isinstance(why_p, str):
                rep.error("schema.why", "'why' debe ser una cadena", pwhere)
                why_p = ""
            if row is None or offset is None:
                continue
            props.append(MapProperty(row, offset, typ,
                                     None if expect is None else str(expect),
                                     str(prop["value"]), why_p))
        why = raw.get("why", "")
        if not isinstance(why, str):
            rep.error("schema.why", "'why' debe ser una cadena", where)
            why = ""
        if target is not None:
            salida.append(MapPatch(target, tuple(props), areas[0], areas[1],
                                   patch_mode if modo is not None else None,
                                   why, i))
    return salida


# ---------------------------------------------------------------------------
# Composicion de pixeles (semantica de la guia oficial)
# ---------------------------------------------------------------------------


def _modo_image(mode: str) -> str:
    for nombre in IMAGE_MODES:
        if isinstance(mode, str) and mode.casefold() == nombre.casefold():
            return nombre
    raise TextureEditError("PatchMode %r desconocido: usa %s"
                           % (mode, ", ".join(IMAGE_MODES)))


def _comprobar_area(array: np.ndarray, area: Area, nombre: str) -> None:
    alto, ancho = array.shape[:2]
    if (area.x < 0 or area.y < 0 or area.x + area.width > ancho
            or area.y + area.height > alto):
        raise TextureEditError("%s (%d,%d %dx%d) fuera de la imagen %dx%d"
                               % (nombre, area.x, area.y, area.width, area.height,
                                  ancho, alto))


def composite_rgba(base, source, from_area: Area, to_area: Area,
                   patch_mode: str):
    """Devuelve una copia de `base` con el area compuesta segun CP 2.9.0."""
    modo = _modo_image(patch_mode)
    np = _np()
    salida = np.array(base, dtype=np.uint8, copy=True)
    src = np.asarray(source, dtype=np.uint8)
    if salida.ndim != 3 or salida.shape[2] != 4 or src.ndim != 3 or src.shape[2] != 4:
        raise TextureEditError("las imagenes deben ser arrays (alto, ancho, 4)")
    _comprobar_area(src, from_area, "FromArea")
    _comprobar_area(salida, to_area, "ToArea")
    if (from_area.width, from_area.height) != (to_area.width, to_area.height):
        raise TextureEditError("FromArea y ToArea deben tener el mismo tamano")
    if not isinstance(from_area, Area) or not isinstance(to_area, Area):
        raise TextureEditError("las areas deben declararse con x/y/width/height")
    orig = src[from_area.y:from_area.y + from_area.height,
               from_area.x:from_area.x + from_area.width]
    dst = salida[to_area.y:to_area.y + to_area.height,
                 to_area.x:to_area.x + to_area.width]
    if modo == "Replace":
        dst[:] = orig
    elif modo == "Overlay":
        a = orig[..., 3:4].astype(np.float64) / 255.0
        b = dst[..., 3:4].astype(np.float64) / 255.0
        rgb = np.rint(orig[..., :3] * a + dst[..., :3] * (1.0 - a))
        alpha = np.rint(255.0 * (a + b * (1.0 - a)))
        dst[:] = np.concatenate((np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)),
                                axis=2).astype(np.uint8)
    else:  # Mask: los colores se ignoran; solo resta opacidad
        dst_alpha = np.maximum(0, dst[..., 3].astype(np.int16)
                              - orig[..., 3].astype(np.int16))
        dst[..., 3] = dst_alpha.astype(np.uint8)
    return salida


def _png_rgba(datos: bytes):
    """PNG -> RGBA. Usa el backend del kit y, si falta, Pillow (ya instalado)."""
    np = _np()
    try:
        return np.ascontiguousarray(textures.png_decode(datos), dtype=np.uint8)
    except textures.TextureBackendMissing:
        try:
            from PIL import Image
        except ImportError as exc:      # pragma: no cover - Pillow esta instalado
            raise TextureEditError("para leer PNG falta imagecodecs o Pillow") from exc
        with io.BytesIO(datos) as fh:
            imagen = Image.open(fh).convert("RGBA")
            return np.ascontiguousarray(np.asarray(imagen), dtype=np.uint8)


def apply_image_patch(payload: bytes, texture: int, source: bytes,
                      from_area: Area | None, to_area: Area | None,
                      patch_mode: str) -> bytes:
    """Reemplaza el mip 0 de una textura del payload; el resto queda igual."""
    doc = g1t.parse(payload)
    _np()   # numpy es obligatorio para tocar pixeles; falta = error declarado
    if not 0 <= texture < len(doc.textures):
        raise TextureEditError("textura %d fuera de rango (%d texturas)"
                               % (texture, len(doc.textures)))
    tex = doc.textures[texture]
    fmt = tex.format
    if fmt.code == BC6H:
        raise TextureEditError("BC6H (0x65): sin codificador disponible en este kit")
    if not textures.encodable(fmt.code) or not textures.decodable(fmt.code):
        raise TextureEditError("formato %s (0x%02x) sin codificador/decodificador"
                               % (fmt.name, fmt.code))
    original = doc.payload(tex)
    if tex.mip0_size != fmt.size(tex.width, tex.height):
        raise TextureEditError("mip 0 de %d B no cuadra con %dx%d %s"
                               % (tex.mip0_size, tex.width, tex.height, fmt.name))
    base = textures.decode_rgba(original[:tex.mip0_size],
                                tex.width, tex.height, fmt)
    src = _png_rgba(source)
    frm = from_area or Area(0, 0, tex.width, tex.height)
    to = to_area or Area(0, 0, frm.width, frm.height)
    esperado = composite_rgba(base, src, frm, to, patch_mode)
    mip0 = textures.encode_rgba(esperado, tex.width, tex.height, fmt)
    if len(mip0) != tex.mip0_size:
        raise TextureEditError("el mip reencodificado mide %d B y el original %d B"
                               % (len(mip0), tex.mip0_size))
    salida = doc.with_payload(texture, mip0 + original[tex.mip0_size:])
    if len(salida) != len(payload):
        raise TextureEditError("el .g1t cambia de longitud: %d -> %d B"
                               % (len(payload), len(salida)))
    releido_doc = g1t.parse(salida)
    releido = releido_doc.textures[texture]
    comprobado = textures.decode_rgba(
        releido_doc.payload(releido)[:releido.mip0_size], releido.width,
        releido.height, releido.format)
    if not _np().array_equal(comprobado, esperado):
        raise TextureEditError("la relectura no coincide: el formato %s no es "
                               "verificable pixel a pixel" % fmt.name)
    return salida


def property_offset(table: int, row: int, offset: int) -> int:
    """Offset absoluto en el payload de una propiedad declarada."""
    spec = tables.get(table)
    if spec is None or spec.kind != "records":
        raise TextureEditError("tabla #%d sin geometria de registros" % table)
    try:
        return spec.row_offset(row) + offset
    except IndexError as exc:
        raise TextureEditError(str(exc)) from exc


def apply_map_patch(blob: bytes, patch: MapPatch) -> bytes:
    """Aplica las propiedades declaradas de una tabla de estructuras."""
    if patch.from_area or patch.to_area or patch.patch_mode:
        raise TextureEditError("%s: FromArea/ToArea/PatchMode de mapa sin "
                               "geometria medida" % patch.where())
    work = bytearray(blob)
    for prop in patch.properties:
        at = property_offset(patch.target, prop.row, prop.offset)
        size = mt.type_size(prop.type)
        if at + size > len(work):
            raise TextureEditError("%s: +%d fuera del payload de #%d"
                                   % (prop.where(), prop.offset, patch.target))
        if prop.expect is not None:
            viejo = mt.decode(prop.type, bytes(work[at:at + size]))
            esperado = mt.decode(prop.type, mt.encode(prop.type, prop.expect))
            if viejo != esperado:
                raise TextureEditError("%s: esperaba %s y encontre %s"
                                       % (prop.where(), esperado, viejo))
        work[at:at + size] = mt.encode(prop.type, prop.value)
    return bytes(work)
