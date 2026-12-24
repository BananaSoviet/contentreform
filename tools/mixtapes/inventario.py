"""GBSound Mixtapes — inventario de discos del dump (solo lectura).

Módulo de apoyo del builder 1.0 (tareta t_eac0e123). Lee, sin escribir en el
dump, lo que el builder necesita para enseñar al usuario:

  * los discos vanilla (fila en `#1097`, ordinal en `#537`, filas de `#23`,
    nombre y Detalle en los textpool `#4914..#4922` / `#4905..#4913`);
  * su **apariencia**: la fila cabeza de familia a la que apunta `+26`
    (`+26 = 11238 + fila_cabeza`), que es la que tiene sprite propio
    `item_<fila_cabeza>` en las tablas texinfo del atlas de iconos
    (`0xb4b1fe49` etc.), con su `g1t` y su página/UV;
  * la **capacidad libre** del dump para discos nuevos (filas plantilla de
    `#1097`, filas vacías de `#537`, filas vacías de `#23`, `nameIndex`
    libres, `cue_id` usados) y el hueco medido del banco `0x3a160928`.

Todo lo que se afirma de cada campo está medido en
`informes/t_eac0e123/INFORME.md`; las marcas `[P]`/`[I]`/`[NP]` de ese
informe son las que valen. Este módulo no inventa semántica: para campos sin
semántica probada devuelve el número crudo.
"""
from __future__ import annotations

import hashlib
import os
import re
import struct
from dataclasses import dataclass, field
from typing import Any

from pokopia import bases, discos, fdata, g1t, reparto
from pokopia.container import read_container, unpack_entry
from pokopia.tables import registry, textpool

LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
NOMBRES0, DESC0 = 4914, 4905
ITEMS, ORDS, CUES = 1097, 537, 23
REPARTO_GRUPOS, REPARTO_SETS = reparto.GRUPOS, reparto.REPARTO   # #69 y #1227 (H3)

FAMILIA_BASE = discos.FAMILIA_BASE   # +26 = 11238 + fila_cabeza (medido, SPEC-ITEM-ROW §15.1)
PLANTILLA = discos.PLANTILLA
FILA_CUE_VACIA = discos.FILA_CUE_VACIA

#: Geometría por base (medida; ver docs/MOD-FORMAT.md y docs/SPEC-ITEM-ROW.md):
#:  3.0.0  items #1097 (56 B), ordinales #537 (24 B = 3 listas A/B/C de 3 u16 + cola 6 B),
#:         cues #23 (12 B), textos #4914../#4905.. (4000 filas)
#:  2.0.1a items #983 (68 B), ordinales #486 (12 B = 1 lista de 3 u16 + cola 6 B),
#:         cues #19 (12 B), textos #4645../#4636.. (3001 filas)
#: La fila de 2.0.1a es la de 3.0.0 con 12 B extra en +44..+55: los campos +12..+42
#: están en el mismo offset; el grupo de la fila de disco va en +42/+45/+48 (3.0.0)
#: o +42/+57/+60 (2.0.1a).
GEOMETRIA: dict[str, dict[str, Any]] = {
    "3.0.0": {
        "items": 1097, "items_stride": 56, "items_count": 6000,
        "ords": 537, "ords_stride": 24, "ords_count": 201,
        "cues": 23, "cues_count": 1001, "cues_stride": 12,
        "nombres0": 4914, "desc0": 4905, "text_count": 4000,
        "plantilla": bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22),
        "grupo": (42, 45, 48),
    },
    "2.0.1a": {
        "items": 983, "items_stride": 68, "items_count": 4600,
        "ords": 486, "ords_stride": 12, "ords_count": 201,
        "cues": 19, "cues_count": 1001, "cues_stride": 12,
        "nombres0": 4645, "desc0": 4636, "text_count": 3001,
        "plantilla": bytes(32) + b"\x0f\x27" + bytes(34),
        "grupo": (42, 57, 60),
    },
}
BASES_SOPORTADAS = tuple(GEOMETRIA)

TEXINFO = 0xF20DE437
G1T = 0xAFBEC60C

# Ficheros del paquete de audio (medidos en H0, 19-dic-2026)
FDATA_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata"
RDB_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb"
DATA_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/data/"
BANCO = 0x3A160928
SRST = 0x272C6EFB
DONANTE_SID = 0x0EF35FB0

NUM_DISCOS_VANILLA = 58       # medido en 3.0.0 (t_eac0e123)
MAX_VERSIONES = 25            # streams que caben en la ranura del banco SIN ampliarla (ver informes/t_15db2ada)
# Tope real de pistas nuevas de un pack: filas libres de `#23` (una por pista) y
# u16 de duracion. El banco 0x3a160928 ya no limita: `fdata.inject(route="grow")`
# amplia su ranura y desplaza las 29 entradas que tiene detras en el .fdata
# (con sus fdata_offset de root.rdb al dia). `capacidad()` lo mide.
DUR_MAX_S = 65535             # columna dur de #23 es u16


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def parse_texinfo(blob):
    """Tabla texinfo: u32 count + count*(nombre ASCII 64 + u32 page + 8f UV + u32)."""
    if len(blob) < 4:
        return None
    n = u32(blob, 0)
    if n == 0 or 4 + n * 104 != len(blob):
        return None
    out = []
    for i in range(n):
        rec = blob[4 + 104 * i:4 + 104 * (i + 1)]
        nm = rec[:64].split(b"\0", 1)[0].decode("ascii", "replace")
        page = u32(rec, 64)
        uv = [round(x, 4) for x in struct.unpack_from("<8f", rec, 68)]
        out.append((nm, page, uv))
    return out


def _mapa_sprites(romfs, buscados):
    """{nombre_sprite: {tabla, idx, page, uv, fdata, g1t:{...}}} para los nombres pedidos.

    Recorre los .fdata del dump (solo lectura) y solo descomprime las tablas
    texinfo; del g1t anterior a cada tabla con acierto saca dimensiones/formato.
    """
    busc = set(buscados)
    salida = {}
    for ruta in fdata.find_fdata(romfs):
        rel = os.path.relpath(ruta, romfs).replace("\\", "/")
        ents = list(fdata.iter_entries(ruta))
        for i, en in enumerate(ents):
            if en.type_ktid != TEXINFO:
                continue
            if en.uncompressed_size < 4 + 104:
                continue
            try:
                blob = fdata.read_entry_from(ruta, en)
            except Exception:  # noqa: BLE001 — tabla ilegible: no es del atlas
                continue
            rows = parse_texinfo(blob)
            if rows is None:
                continue
            hits = [(nm, page, uv) for nm, page, uv in rows if nm in busc]
            if not hits:
                continue
            prev = ents[i - 1] if i > 0 else None
            infogt = None
            if prev is not None and prev.type_ktid == G1T:
                infogt = {"name_hash": "0x%08x" % prev.name_hash,
                          "bytes": prev.uncompressed_size, "texturas": []}
                try:
                    gf = g1t.parse(fdata.read_entry_from(ruta, prev))
                    infogt["texturas"] = [
                        {"width": t.width, "height": t.height,
                         "formato": t.format.name, "mips": t.mip_count}
                        for t in gf.textures]
                except Exception as exc:  # noqa: BLE001
                    infogt["error"] = str(exc)
            for nm, page, uv in hits:
                salida[nm] = {"tabla": "0x%08x" % en.name_hash, "idx": i,
                              "page": page, "uv": uv, "fdata": rel,
                              "g1t": infogt}
    return salida


@dataclass
class Apariencia:
    head_row: int
    sprite: str | None = None
    discos: list[int] = field(default_factory=list)
    sprite_info: dict | None = None

    @property
    def usada(self):
        return bool(self.discos)


@dataclass
class Disco:
    row: int
    ordinal: int
    name_index: int
    text_id: int
    nombre_es: str | None
    nombre_en: str | None
    desc_es: str | None
    desc_en: str | None
    cue_rows: list[int]
    cues: list[dict]
    tail: list[int]
    head_row: int
    apariencia: str | None
    estatico: bool = False
    grupos_69: list[int] = field(default_factory=list)


class Inventario:
    def __init__(self, romfs: str):
        self.romfs = os.path.abspath(romfs)
        for f in ("LD_C0_R.BIN", "LI_C0_R.IDX"):
            if not os.path.exists(os.path.join(self.romfs, f)):
                raise FileNotFoundError("no parece el romfs de Pokopia: falta %s" % f)
        self.base = bases.detect_romfs(self.romfs)
        if self.base is None or self.base.name not in GEOMETRIA:
            raise ValueError("este dump no es de Pokopia 2.0.1 ni 3.0.0 (detectado: %s)"
                             % (self.base.name if self.base else "desconocido"))
        self.base_name = self.base.name
        self.geo: dict[str, Any] = GEOMETRIA[self.base_name]
        bases.set_active(self.base_name)
        registry.activate(self.base_name)
        self.md5 = {"LD_C0_R.BIN": _md5(os.path.join(self.romfs, "LD_C0_R.BIN")),
                    "LI_C0_R.IDX": _md5(os.path.join(self.romfs, "LI_C0_R.IDX"))}
        e, d = read_container(os.path.join(self.romfs, "LI_C0_R.IDX"),
                              os.path.join(self.romfs, "LD_C0_R.BIN"))
        g = lambda i: unpack_entry(d, e[i], index=i)  # noqa: E731
        b = self.geo
        ids = [b["items"], b["ords"], b["cues"],
               *range(b["nombres0"], b["nombres0"] + 9),
               *range(b["desc0"], b["desc0"] + 9)]
        if self.base_name == "3.0.0":
            ids += [REPARTO_GRUPOS, REPARTO_SETS]
        self.blobs = {t: g(t) for t in ids}
        self._cargar()

    # -- lectura base -----------------------------------------------------
    def _cargar(self):
        g = self.geo
        items, ords, cues = self.blobs[g["items"]], self.blobs[g["ords"]], self.blobs[g["cues"]]
        if u32(items, 0) != g["items_count"] or len(items) != 64 + g["items_stride"] * g["items_count"]:
            raise ValueError("geometría de #%d inesperada (%d B)" % (g["items"], len(items)))
        if u32(ords, 0) != g["ords_count"] or len(ords) < 64 + g["ords_stride"] * g["ords_count"]:
            raise ValueError("geometría de #%d inesperada (%d B)" % (g["ords"], len(ords)))
        if u32(cues, 0) != g["cues_count"] or len(cues) < 64 + g["cues_stride"] * g["cues_count"]:
            raise ValueError("geometría de #%d inesperada (%d B)" % (g["cues"], len(cues)))
        self.item_stride = g["items_stride"]
        self.ords_stride = g["ords_stride"]
        self.cues_stride = g["cues_stride"]
        self.item_count = g["items_count"]
        self.ords_count = g["ords_count"]
        self.cues_count = g["cues_count"]
        self.items_id, self.ords_id, self.cues_id = g["items"], g["ords"], g["cues"]
        self.nombres0, self.desc0 = g["nombres0"], g["desc0"]
        self.text_count = g["text_count"]
        self.plantilla = g["plantilla"]
        #: listas de filas de cue por ordinal: 3 (A/B/C) en 3.0.0, 1 en 2.0.1a.
        self.n_listas = 3 if g["ords_stride"] >= 24 else 1

        self.ord_rows = {r: ords[64 + self.ords_stride * r:64 + self.ords_stride * (r + 1)]
                         for r in range(self.ords_count)
                         if ords[64 + self.ords_stride * r:64 + self.ords_stride * (r + 1)]
                         != bytes(self.ords_stride)}

        n_u16 = self.ords_stride // 2

        def slots_nombre(lang):
            idx = LANGS.index(lang)
            sp = registry.get(self.nombres0 + idx, self.base_name)
            return self.blobs[self.nombres0 + idx][sp.pool_start:].split(b"\0")

        sl_es = slots_nombre("es")
        sl_en = slots_nombre("en")
        tp = {lg: textpool.parse(self.desc0 + i, self.blobs[self.desc0 + i])
              for i, lg in enumerate(LANGS)}
        desc_slots = {lg: tp[lg].slots(self.blobs[self.desc0 + i])
                      for i, lg in enumerate(LANGS)}

        def nombre(slots, ni):
            k = 6 * ((ni + 3) - 4)
            if k < 0 or k >= len(slots):
                return None
            return slots[k].decode("utf-8", "replace")

        def desc(lg, ni):
            arr = desc_slots[lg]
            if ni < 0 or ni >= len(arr):
                return None
            return arr[ni].decode("utf-8", "replace")

        discs = []
        for r in range(self.item_count):
            stride = self.item_stride
            f = items[64 + stride * r:64 + stride * (r + 1)]
            o = f[39]
            if o not in self.ord_rows:
                continue
            trip = struct.unpack("<%dH" % n_u16, self.ord_rows[o])
            cue_rows = sorted({x for x in trip[:3 * self.n_listas] if x})
            cinfo = []
            for cr in cue_rows:
                c = cues[64 + self.cues_stride * cr:64 + self.cues_stride * (cr + 1)]
                cid, dur, loop, flags = struct.unpack("<IHHI", c)
                cinfo.append({"row": cr, "cue_id": cid, "cue_id_hex": "0x%08X" % cid,
                              "dur_s": dur, "loop_s": loop, "flags": "0x%X" % flags})
            ni = u16(f, 34)
            head = u16(f, 26) - FAMILIA_BASE
            discs.append(Disco(
                row=r, ordinal=o, name_index=ni, text_id=ni + 3,
                nombre_es=nombre(sl_es, ni), nombre_en=nombre(sl_en, ni),
                desc_es=desc("es", ni), desc_en=desc("en", ni),
                cue_rows=cue_rows, cues=cinfo, tail=list(trip[3 * self.n_listas:]),
                head_row=head, apariencia="item_%04d" % head))
        self.discos = discs

        # Reparto de tesoros (H3, informes/t_c4abc095 §2.2, §2.3 y §5.1):
        # #1227 da los sets de disco y la lista de estáticos; #69 da el grupo de
        # cada disco. La semántica de motor (grupo=zona, peso=0 retira) es [H].
        # Las tablas del reparto solo están medidas en la base 3.0.0: en 2.0.1a
        # el catálogo se lee igual, pero el reparto queda sin datos.
        self.celdas_69 = []
        self.sets_1227 = []
        self.estaticos_filas = ()
        if self.base_name == "3.0.0":
            self.celdas_69 = reparto.leer_celdas(self.blobs[REPARTO_GRUPOS])
            self.sets_1227 = reparto.leer_sets(self.blobs[REPARTO_SETS])
            est = reparto.estaticos_desde_reparto(self.sets_1227)
            if est != reparto.ESTATICOS_FILAS:
                raise ValueError("estáticos leídos en #1227 %s != lista medida %s"
                                 % (est, reparto.ESTATICOS_FILAS))
            self.estaticos_filas = est
            por_item = reparto.grupos_por_item(self.celdas_69)
            filas_disco = {d.row for d in discs}
            huerfanos = sorted(set(por_item) - filas_disco)
            if huerfanos:
                raise ValueError("#69 tiene items que no son discos de #1097: %s" % huerfanos[:10])
            for d in discs:
                d.estatico = d.row in est
                d.grupos_69 = por_item.get(d.row, [])

        # apariencias = cabezas de familia de los discos + cabezas "CD visual"
        # La cabeza CD visual es ANÓNIMA (ni@34 == 0): 3700 tiene ni=2831
        # ("(?)/???") y no es una cabeza de disco (t_db6b111a).
        cabezas = {d.head_row for d in discs}
        self.cd_visual = []
        stride = self.item_stride
        for r in range(self.item_count):
            f = items[64 + stride * r:64 + stride * (r + 1)]
            if (u16(f, 26) == FAMILIA_BASE + r and u16(f, 16) == 9900
                    and u32(f, 20) == 0 and u16(f, 12) == 0 and u16(f, 32) == 9900
                    and u16(f, 34) == 0 and f[42] in (1, 10) and f[45] == 0):
                self.cd_visual.append(r)
        self._propias = None
        buscados = {"item_%04d" % r for r in set(cabezas) | set(self.cd_visual)}
        buscados.add("item_%04d" % 3751)  # unico disco con sprite propio
        self.sprites = _mapa_sprites(self.romfs, buscados)
        self.apariencias = {}
        for h in sorted(set(cabezas) | set(self.cd_visual)):
            spr = "item_%04d" % h
            self.apariencias[h] = Apariencia(
                head_row=h, sprite=spr if spr in self.sprites else None,
                sprite_info=self.sprites.get(spr))
        for d in self.discos:
            a = self.apariencias.setdefault(d.head_row, Apariencia(head_row=d.head_row))
            a.discos.append(d.row)

    # -- cosulta ----------------------------------------------------------
    def apariencias_usadas(self):
        out = []
        for d in self.discos:
            a = self.apariencias.setdefault(d.head_row, Apariencia(head_row=d.head_row))
            if d.row not in a.discos:
                a.discos.append(d.row)
            spr = "item_%04d" % d.head_row
            if a.sprite is None and spr in self.sprites:
                a.sprite, a.sprite_info = spr, self.sprites[spr]
        return [a for a in self.apariencias.values() if a.discos]

    def grupos_69(self):
        """Grupos con disco de #69 (medido: 0x0009, 0x0100..0x0500, 0x0C00, 0x1100)."""
        return reparto.grupos_no_vacios(self.celdas_69)

    def celdas_vacias_69(self):
        """Filas con la casilla vacía medida en #69 (223 en 3.0.0)."""
        return reparto.celdas_vacias(self.celdas_69)

    def filas_libres_1227(self):
        """Filas vacías de #1227 con id válido (1..5498), de mayor a menor."""
        return reparto.filas_libres_reparto(self.sets_1227)

    def estaticos(self):
        """Los 10 discos estáticos (sus filas de #1097): nunca se ofrecen para retirar."""
        return [d for d in self.discos if d.estatico]

    def retirables(self):
        """Discos vanilla que se pueden ofrecer en la lista de retirada: los 48
        no estáticos con celdas en #69."""
        return [d for d in self.discos if not d.estatico and d.grupos_69]

    def apariencias_propias(self):
        """Cabezas cd_visual anónimas SIN discos cuyo sprite es un icono de disco.

        [P] (t_db6b111a): antes bastaba «cd_visual con sprite» y entraban 12
        cabezas; dos no son discos — 3694 (icono de una tienda con rayo) y 3700
        (una cloche; además su fila no es anónima: ni@34=2831 "(?)/???") —.
        Ahora solo entra la cabeza cuyo sprite tiene silueta de disco medida
        (`iconos.es_icono_de_disco`: redonda y simétrica): 3684..3693 en 3.0.0 y
        2.0.1a (10 iconos dorados). Sin decodificador no se ofrece ninguna: no
        hay prueba de que el icono sea un disco. El modelo no cambia (no hay
        cadena de modelo por fila medida).
        """
        if self._propias is not None:
            return self._propias
        from tools.mixtapes import iconos as iconos_mod  # noqa: PLC0415
        out = []
        for h in sorted(self.apariencias):
            a = self.apariencias[h]
            if a.discos or not a.sprite or not a.sprite_info:
                continue
            if iconos_mod.es_icono_de_disco(self.romfs, a.sprite_info):
                out.append(a)
        self._propias = out
        return out

    def capacidad(self):
        """Recursos libres del dump para discos nuevos (medido).

        En 3.0.0 no cuentan la fila 0 de #1097 (id 0 = hueco vacío del
        guardado), ni la fila 0 de #537 (ordinal 0 = sin disco), ni la fila 0
        de #23 (en las listas de #537 el 0 es «sin fila»), ni las celdas del
        disco H0 del banco único firmado (`discos.BANCO_H0_*`): son las que el
        builder no puede asignar.
        """
        g = self.geo
        items = self.blobs[g["items"]]
        cues = self.blobs[g["cues"]]
        es_300 = self.base_name == "3.0.0"
        h0_fila = discos.BANCO_H0_FILA if es_300 else -1
        h0_ord = discos.BANCO_H0_ORDINAL if es_300 else -1
        h0_ni = discos.BANCO_H0_NAME_INDEX if es_300 else -1
        h0_cues = discos.BANCO_H0_CUE_ROWS if es_300 else ()
        h0_cids = discos.BANCO_H0_CUE_IDS if es_300 else ()
        primero = 1 if es_300 else 0
        free_items = [r for r in range(primero, self.item_count)
                      if items[64 + self.item_stride * r:64 + self.item_stride * (r + 1)] == self.plantilla
                      and r != h0_fila]
        free_ords = [r for r in range(primero, self.ords_count)
                     if r not in self.ord_rows and r != h0_ord]
        free_cues = [r for r in range(primero, self.cues_count)
                     if cues[64 + self.cues_stride * r:64 + self.cues_stride * (r + 1)] == FILA_CUE_VACIA
                     and r not in h0_cues]
        usados_ni = {u16(items, 64 + self.item_stride * r + 34) for r in range(self.item_count)}
        cue_ids = {u32(cues, 64 + self.cues_stride * r) for r in range(self.cues_count)} | set(h0_cids)
        # nameIndex libre: bloque de nombre (9 idiomas, slots 6*(ni+3-4)..+5)
        # vacío, fila de descripción vacía en 9 idiomas y +34 sin usar.
        nombres = []
        descs = []
        for i in range(9):
            sp = registry.get(self.nombres0 + i, self.base_name)
            nombres.append(self.blobs[self.nombres0 + i][sp.pool_start:].split(b"\0"))
            descs.append(textpool.parse(self.desc0 + i, self.blobs[self.desc0 + i]).slots(
                self.blobs[self.desc0 + i]))
        libres_ni = []
        for ni in range(self.text_count):
            if ni in usados_ni or ni == h0_ni:
                continue
            k = 6 * ((ni + 3) - 4)
            if any(k + j >= len(s) or s[k + j] != b"" for s in nombres for j in range(6)):
                continue
            if any(ni >= len(s) or s[ni] != b"" for s in descs):
                continue
            libres_ni.append(ni)
        return {
            "base": self.base_name,
            "filas_libres_items": len(free_items),
            "primeras_filas_items": free_items[:10],
            "ordinales_libres": len(free_ords),
            "primeros_ordinales": free_ords[:10],
            "filas_libres_cues": len(free_cues),
            "primeras_filas_cues": free_cues[:10],
            "nameindex_libres": len(libres_ni),
            "nameindex_libres_muestra": libres_ni[:20],
            "cue_ids_usados": len(cue_ids),
            "pistas_max_por_filas_cues": len(free_cues),
            "pistas_ranura_sin_ampliar": MAX_VERSIONES,
            "dur_max_s": DUR_MAX_S,
            # alias con los nombres de tabla de 3.0.0 (compatibilidad)
            "filas_libres_1097": len(free_items),
            "primeras_filas_1097": free_items[:10],
            "ordinales_libres_537": len(free_ords),
            "primeros_ordinales_537": free_ords[:10],
            "filas_libres_23": len(free_cues),
            "primeras_filas_23": free_cues[:10],
            "cue_ids_usados_23": len(cue_ids),
            "pistas_max_por_filas_23": len(free_cues),
            # reparto H3 (solo base 3.0.0; en 2.0.1a no hay datos de reparto)
            "grupos_69": self.grupos_69(),
            "celdas_libres_69": len(self.celdas_vacias_69()),
            "filas_libres_1227": len(self.filas_libres_1227()),
            "estaticos_filas": list(self.estaticos_filas),
            "discos_retirables": len(self.retirables()),
        }

    def resumen(self):
        usadas = self.apariencias_usadas()
        return {
            "romfs": self.romfs,
            "base": self.base_name,
            "container_md5": self.md5,
            "discos": len(self.discos),
            "apariencias_usadas": len(usadas),
            "cd_visual": self.cd_visual,
            "estaticos": len(self.estaticos()),
            "retirables": len(self.retirables()),
            "grupos_69": self.grupos_69(),
            "capacidad": self.capacidad(),
        }


def cargar(romfs: str) -> Inventario:
    return Inventario(romfs)


if __name__ == "__main__":
    import json
    import sys
    inv = cargar(sys.argv[1])
    print(json.dumps(inv.resumen(), indent=2, ensure_ascii=False))
