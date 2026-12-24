"""Lote K — `EditImage`/`EditMap` declarativos sobre formatos ya medidos.

Fuentes: guia oficial de Content Patcher 2.9.0 ``action-editimage.md``
(``FromArea``, ``ToArea``, ``PatchMode`` = Replace/Overlay/Mask) y
``action-editmap.md`` (``MapProperties``, ``FromArea``/``ToArea`` por tiles).
El contrato de este kit esta en ``docs/MOD-FORMAT.md``.

Limites medidos, no supuestos:

* ``g1t.py`` ya lee y reescribe texturas; aqui se compone el mip 0 con
  pixeles RGBA y se reencodifica **solo** lo que toca ``ToArea``: en formatos
  de bloque se sustituyen los bloques 4x4 que corta el area y los demas bytes
  del mip 0 quedan identicos; en crudo se reescribe el rectangulo. La
  relectura se comprueba con la tolerancia medida por formato (``TOLERANCIA``)
  y con que lo no tocado no cambiar un byte. BC6H (0x65) se codifica con el
  helper MIT de ``textures_bc6h`` (``vendor/bc6h_enc``).
* ``[[edit_image]]`` direcciona o bien una entrada del contenedor (``target``)
  o bien un ``g1t`` dentro de un ``.fdata`` del romfs (``fdata`` + ``entry``,
  el ``name_hash``), que es donde viven iconos de especie y texturas de mundo.
* ``estructuras.py`` ya escribe campos por ``(tabla, fila, offset)`` en #40,
  #41, #43 y #44. Eso es lo que aqui se llama *propiedades de mapa*: campos
  medidos de esas tablas, no tiles.
* ``g1s`` es un **shader**, no una escena (``docs/G1S-Y-G1N.md`` §5.1), y la
  colocacion en el mundo no esta en el contenedor principal. Por eso
  ``FromArea``/``ToArea``/``PatchMode`` sobre un ``[[edit_map]]`` con Target
  numerico se rechazan al cargar: no hay geometria de mapa medida en las
  tablas. El ``Target = "STGDATnn"`` (rejilla del save en una copia) vive en
  ``pokopia/mod/editmap_save.py`` con su geometria medida en ``STGDAT``.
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
    #: Indice de la entrada del contenedor; None cuando el destino es un .fdata.
    target: int | None
    texture: int                # indice dentro del .g1t
    from_file: str              # PNG relativo al mod
    from_area: Area | None
    to_area: Area | None
    patch_mode: str
    why: str
    index: int
    #: Ruta relativa al romfs del .fdata que contiene el g1t ("" si `target`).
    fdata: str = ""
    #: `name_hash` de la entrada g1t dentro del .fdata (None si `target`).
    entry: int | None = None

    def where(self) -> str:
        return "edit_image[%d]" % self.index

    def destino(self) -> str:
        """Texto corto del destino: `#entrada tex N` o `ruta 0xHASH tex N`."""
        if self.target is not None:
            return "#%d tex %d" % (self.target, self.texture)
        return "%s 0x%08x tex %d" % (self.fdata, self.entry or 0, self.texture)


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


def _fdata_seguro(raw, rep, where: str) -> str | None:
    """Ruta romfs de un `.fdata` (relativa, sin `..`, terminada en `.fdata`)."""
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.strip():
        rep.error("schema.fdata", "'fdata' debe ser la ruta relativa al romfs de un .fdata", where)
        return None
    rel = raw.replace("\\", "/").strip()
    if rel.startswith("/") or os.path.isabs(raw) or ".." in rel.split("/"):
        rep.error("schema.fdata", "fdata debe ser relativa al romfs (sin .. ni ruta absoluta)", where)
        return None
    if not rel.lower().endswith(".fdata"):
        rep.error("schema.fdata", "fdata debe apuntar a un fichero .fdata: %r" % raw, where)
        return None
    return rel


def _hash(raw, rep, where: str) -> int | None:
    """`name_hash` de 32 bits: entero o cadena `0x...` (o decimal)."""
    if raw is None:
        return None
    if isinstance(raw, str):
        texto = raw.strip().lower()
        try:
            valor = int(texto, 16) if texto.startswith("0x") else int(texto, 10)
        except ValueError:
            valor = None
    elif isinstance(raw, bool) or not isinstance(raw, int):
        valor = None
    else:
        valor = raw
    if valor is None or not 0 <= valor <= 0xFFFFFFFF:
        rep.error("schema.entry", "'entry' debe ser un name_hash de 32 bits (entero o \"0x…\")", where)
        return None
    return valor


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
        fdata_rel = _fdata_seguro(raw.get("fdata", raw.get("Fdata")), rep, where)
        entry = _hash(raw.get("entry", raw.get("Entry")), rep, where)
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
        if fdata_rel is not None:
            if target is not None:
                rep.error("schema.edit_image",
                          "target y fdata son excluyentes: entrada del contenedor o "
                          "g1t de un .fdata", where)
                continue
            if entry is None:
                rep.error("schema.edit_image",
                          "con fdata hace falta 'entry': el name_hash de la entrada g1t "
                          "(p. ej. \"0x593712c0\")", where)
                continue
        else:
            if entry is not None:
                rep.error("schema.edit_image", "'entry' solo tiene sentido con 'fdata'", where)
            if target is None:
                continue
        if from_file is None or texture is None:
            continue
        salida.append(ImagePatch(target, texture, from_file, from_area, to_area,
                                 mode, why, i,
                                 fdata=fdata_rel or "", entry=entry))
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
        crudo_target = raw.get("target", raw.get("Target"))
        if isinstance(crudo_target, str):
            # `Target = "STGDATnn"` es la rejilla del save: lo parsea
            # `editmap_save.parse_grid_patches`, no este parser de tablas.
            continue
        target = _entero(crudo_target, rep, where,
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


#: Error admitido al releer el mip 0 recien compuesto: (max, media) de |diff|
#: en los canales que guarda el formato (``Format.channels``), 0..255, **dentro
#: de ToArea**; en BC tambien en el borde de los bloques que corta el area.
#: Lo que de verdad vigila la escritura es la igualdad exacta byte a byte de los
#: bloques tocados con la recodificacion de lo compuesto y la de lo no tocado con
#: la base; esta cota solo acota la perdida propia del codec.
#: Medida con texturas reales del dump 3.0.0 (BC7/DXT1/DXT5/BC6H/BC4/BC5
#: 64x64..512x512 con parches de ruido, plano y degradado en un area
#: desalineada): informes/t_e2e9b03f/evidencia/tolerancia.txt. BC4/BC5 se
#: midieron con reales de 0x738d2a35.fdata (512x512 y 256x256, 5-10 mips; el
#: mip 0 es lo que se parchea): peor caso max 31 / media 8.78 -> cota (34, 10).
#: Los formatos crudos son exactos (0,0); los flotantes pasan por uint8 (1, 1.0).
TOLERANCIA = {
    0x60: (175, 40), 0x10: (175, 40), 0x3C: (175, 40), 0x3D: (175, 40),
    0x59: (175, 40),
    0x62: (175, 40), 0x12: (175, 40), 0x5B: (175, 40),
    0x63: (34, 10), 0x64: (34, 10),
    0x65: (215, 40),
    0x66: (240, 30), 0x5F: (240, 30),
    0x01: (0, 0), 0x0A: (0, 0), 0x0C: (0, 0),
    0x0B: (1, 1.0), 0x0D: (1, 1.0),
}

#: `type_ktid` de las entradas g1t dentro de un `.fdata` (`fdata.KTID_TYPES`).
T_G1T = 0xAFBEC60C


def ruta_fdata(romfs_dir: str, rel: str) -> str:
    """Ruta en disco de un `.fdata` declarado relativo al romfs."""
    return os.path.join(romfs_dir, *rel.replace("\\", "/").split("/"))


def resolver_entrada_fdata(romfs_dir: str, patch: "ImagePatch"):
    """(ruta, Entry) del g1t que direcciona un patch de `.fdata`. Solo lectura."""
    from .. import fdata
    ruta = ruta_fdata(romfs_dir, patch.fdata)
    if patch.entry is None:
        raise TextureEditError("%s: falta 'entry' para %s" % (patch.where(), patch.fdata))
    if not os.path.isfile(ruta):
        raise TextureEditError(
            "%s: no existe %s dentro del romfs %s" % (patch.where(), patch.fdata, romfs_dir))
    try:
        entry = fdata.find_entry(ruta, patch.entry)
    except fdata.FdataError as exc:
        raise TextureEditError("%s: %s" % (patch.where(), exc)) from exc
    if entry.type_ktid != T_G1T:
        raise TextureEditError(
            "%s: 0x%08x en %s es %s, no un g1t"
            % (patch.where(), patch.entry, patch.fdata,
               fdata.type_name(entry.type_ktid)))
    return ruta, entry


def comprobar_textura(doc, patch: "ImagePatch") -> None:
    """El indice y el formato de la textura se pueden editar con el backend actual."""
    if not 0 <= patch.texture < len(doc.textures):
        raise TextureEditError("%s: textura %d fuera de rango (%d texturas)"
                               % (patch.where(), patch.texture, len(doc.textures)))
    tex = doc.textures[patch.texture]
    fmt = tex.format
    if tex.nb_frames != 1:
        raise TextureEditError(
            "%s: textura %d es un array de %d fotogramas; edit_image solo edita "
            "texturas sueltas" % (patch.where(), patch.texture, tex.nb_frames))
    if tex.mip_count < 1 or tex.truncated:
        raise TextureEditError("%s: textura %d truncada o sin mip 0"
                               % (patch.where(), patch.texture))
    if not textures.decodable(fmt.code):
        raise TextureEditError("%s: formato %s (0x%02x) sin decodificador"
                               % (patch.where(), fmt.name, fmt.code))
    if fmt.code == BC6H:
        from .. import textures_bc6h
        if not textures_bc6h.available():
            estado = textures_bc6h.status()
            raise TextureEditError("%s: BC6H (0x65): %s"
                                   % (patch.where(), estado.get("reason", "helper no disponible")))
    elif not textures.encodable(fmt.code):
        raise TextureEditError("%s: formato %s (0x%02x) sin codificador"
                               % (patch.where(), fmt.name, fmt.code))


def leer_g1t_fdata(romfs_dir: str, patch: "ImagePatch") -> bytes:
    """Payload g1t de la entrada que direcciona un patch de `.fdata`, ya comprobado."""
    from .. import fdata
    ruta, entry = resolver_entrada_fdata(romfs_dir, patch)
    with open(ruta, "rb", buffering=0) as fh:
        datos = fdata.read_entry(fh, entry)
    try:
        doc = g1t.parse(datos, source_name="%s 0x%08x" % (patch.fdata, patch.entry))
    except g1t.G1TError as exc:
        raise TextureEditError("%s: %s" % (patch.where(), exc)) from exc
    comprobar_textura(doc, patch)
    return datos


def _bloques_del_area(area: Area, ancho: int, alto: int,
                      fmt) -> tuple[int, int, int, int]:
    """Rango de bloques que corta un area: 4x4 px en BC, 1 px en crudo."""
    paso = 4 if fmt.compressed else 1
    bw = max(1, (ancho + paso - 1) // paso)
    bh = max(1, (alto + paso - 1) // paso)
    bx0 = max(0, area.x // paso)
    by0 = max(0, area.y // paso)
    bx1 = min(bw - 1, (area.x + area.width - 1) // paso)
    by1 = min(bh - 1, (area.y + area.height - 1) // paso)
    return bx0, by0, bx1, by1


def apply_image_patch(payload: bytes, texture: int, source: bytes,
                      from_area: Area | None, to_area: Area | None,
                      patch_mode: str) -> bytes:
    """Reemplaza el mip 0 de una textura del payload; el resto queda igual.

    En formatos de bloque solo se sustituyen los bloques 4x4 que corta
    ``ToArea``; en crudo, los pixeles del rectangulo. En ambos casos el orden de
    fichero (tiles) sale de ``g1t.tile_map`` y lo no tocado queda byte a byte.
    La relectura se comprueba con ``TOLERANCIA`` dentro del area y con igualdad
    exacta fuera de lo tocado.
    """
    np = _np()
    doc = g1t.parse(payload)
    _np()   # numpy es obligatorio para tocar pixeles; falta = error declarado
    if not 0 <= texture < len(doc.textures):
        raise TextureEditError("textura %d fuera de rango (%d texturas)"
                               % (texture, len(doc.textures)))
    tex = doc.textures[texture]
    fmt = tex.format
    # Un patch sin `where()` propio (se llama desde mod/image) reutiliza el texto.
    pseudo = ImagePatch(None, texture, "", None, None, patch_mode, "", 0)
    comprobar_textura(doc, pseudo)
    if fmt.code == BC6H:
        from .. import textures_bc6h
        if not textures_bc6h.available():
            raise TextureEditError("BC6H (0x65): %s"
                                   % textures_bc6h.status().get("reason", "helper no disponible"))
    elif not textures.encodable(fmt.code):
        raise TextureEditError("formato %s (0x%02x) sin codificador"
                               % (fmt.name, fmt.code))
    original = doc.payload(tex)
    if tex.mip0_size != fmt.size(tex.width, tex.height):
        raise TextureEditError("mip 0 de %d B no cuadra con %dx%d %s"
                               % (tex.mip0_size, tex.width, tex.height, fmt.name))
    almacen = tex.mip0_store_size
    if tex.data_size < almacen:
        raise TextureEditError(
            "textura %d truncada: el hueco del mip 0 mide %d B y el nivel %dx%d "
            "%s ocupa %d B en el fichero" % (texture, tex.data_size, tex.width,
                                             tex.height, fmt.name, almacen))
    base = textures.decode_rgba(original[:almacen],
                                tex.width, tex.height, fmt)
    src = _png_rgba(source)
    frm = from_area or Area(0, 0, tex.width, tex.height)
    to = to_area or Area(0, 0, frm.width, frm.height)
    esperado = composite_rgba(base, src, frm, to, patch_mode)
    mip0 = bytearray(original[:almacen])
    paso = 4 if fmt.compressed else 1
    b = fmt.block
    bw = max(1, (tex.width + paso - 1) // paso)
    bx0, by0, bx1, by1 = _bloques_del_area(to, tex.width, tex.height, fmt)
    mapa = (g1t.tile_map(tex.width, tex.height, fmt, almacen=almacen)
            if fmt.swizzled else None)
    if fmt.compressed or fmt.swizzled:
        completo = textures.encode_rgba(esperado, tex.width, tex.height, fmt)
    else:
        # Crudo sin tiles: basta con codificar el rectangulo (mismo resultado).
        trozo = np.ascontiguousarray(esperado[to.y:to.y + to.height,
                                              to.x:to.x + to.width])
        codificado = textures.encode_rgba(trozo, to.width, to.height, fmt)
        fila = to.width * b
        for r in range(to.height):
            off = ((to.y + r) * tex.width + to.x) * b
            mip0[off:off + fila] = codificado[r * fila:(r + 1) * fila]
        completo = None
    if completo is not None:
        for by in range(by0, by1 + 1):
            for bx in range(bx0, bx1 + 1):
                i = by * bw + bx
                f = mapa[i] if mapa is not None else i
                mip0[f * b:(f + 1) * b] = completo[f * b:(f + 1) * b]
    if bytes(mip0) == original[:almacen]:
        raise TextureEditError(
            "el parche no cambia ningun byte de la textura %d: revisa "
            "from_area/to_area/patch_mode" % texture)
    salida = doc.with_payload(texture, bytes(mip0) + original[almacen:])
    if len(salida) != len(payload):
        raise TextureEditError("el .g1t cambia de longitud: %d -> %d B"
                               % (len(payload), len(salida)))
    releido_doc = g1t.parse(salida)
    releido = releido_doc.textures[texture]
    comprobado = textures.decode_rgba(
        releido_doc.payload(releido)[:almacen], releido.width,
        releido.height, releido.format)
    tolerancia = TOLERANCIA.get(fmt.code)
    if tolerancia is None:
        raise TextureEditError("formato %s (0x%02x) sin tolerancia de relectura medida"
                               % (fmt.name, fmt.code))
    # Vista de pixeles: los bloques que no corta ToArea no pueden cambiar.
    mask = np.zeros((tex.height, tex.width), dtype=bool)
    for by in range(by0, by1 + 1):
        for bx in range(bx0, bx1 + 1):
            mask[by * paso:by * paso + paso, bx * paso:bx * paso + paso] = True
    if not np.array_equal(comprobado[~mask], base[~mask]):
        raise TextureEditError(
            "la relectura cambia pixeles fuera de los bloques que corta ToArea")
    # Guardia exacto: lo que se lee en los bloques tocados es la decodificacion
    # de recodificar `esperado` entero (los bytes escritos son los suyos).
    if completo is not None:
        esperado_dec = textures.decode_rgba(completo, tex.width, tex.height, fmt)
        if not np.array_equal(comprobado[mask], esperado_dec[mask]):
            raise TextureEditError(
                "la relectura de %s no coincide con la recodificacion de lo "
                "compuesto en los bloques que corta ToArea" % fmt.name)
    # Cota de perdida del codec: solo en los canales que guarda el formato.
    canales = fmt.channels
    ref = esperado.astype(np.int32)[..., :canales]
    got = comprobado.astype(np.int32)[..., :canales]
    dentro_ref = ref[to.y:to.y + to.height, to.x:to.x + to.width]
    dentro_got = got[to.y:to.y + to.height, to.x:to.x + to.width]
    diff = np.abs(dentro_got - dentro_ref)
    maxd, meand = int(diff.max()), float(diff.mean())
    if maxd > tolerancia[0] or meand > tolerancia[1]:
        raise TextureEditError(
            "la relectura de %s dentro de ToArea se separa de lo compuesto: "
            "max %d (admitido %d), media %.2f (admitida %s)"
            % (fmt.name, maxd, tolerancia[0], meand, tolerancia[1]))
    if fmt.compressed:
        # En BC los bloques tocados incluyen pixeles fuera del area: el
        # reencodeo de esos pixeles tampoco puede separarse de la base.
        fuera_area = mask.copy()
        fuera_area[to.y:to.y + to.height, to.x:to.x + to.width] = False
        if fuera_area.any():
            base_c = base.astype(np.int32)[..., :canales]
            d2 = np.abs(got[fuera_area] - base_c[fuera_area])
            if int(d2.max()) > tolerancia[0] or float(d2.mean()) > tolerancia[1]:
                raise TextureEditError(
                    "la relectura de %s en el borde de los bloques tocados se "
                    "separa de la base: max %d, media %.2f"
                    % (fmt.name, int(d2.max()), float(d2.mean())))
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
