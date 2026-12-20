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

from pokopia import bases, fdata, g1t
from pokopia.container import read_container, unpack_entry
from pokopia.tables import registry, textpool

LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
NOMBRES0, DESC0 = 4914, 4905
ITEMS, ORDS, CUES = 1097, 537, 23

FAMILIA_BASE = 11238          # +26 = 11238 + fila_cabeza (medido, SPEC-ITEM-ROW §15.1)
PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
FILA_CUE_VACIA = struct.pack("<IHHI", 0, 0, 0, 256)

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
MAX_VERSIONES = 25            # streams nuevos que caben en el hueco del banco 0x3a160928 (medido)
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


class Inventario:
    def __init__(self, romfs: str):
        self.romfs = os.path.abspath(romfs)
        for f in ("LD_C0_R.BIN", "LI_C0_R.IDX"):
            if not os.path.exists(os.path.join(self.romfs, f)):
                raise FileNotFoundError("no parece el romfs de Pokopia: falta %s" % f)
        self.base = bases.detect_romfs(self.romfs)
        if self.base is None or self.base.name != "3.0.0":
            raise ValueError("el dump no es la base 3.0.0 conocida (detectado: %s)"
                             % (self.base.name if self.base else "desconocida"))
        bases.set_active("3.0.0")
        self.md5 = {"LD_C0_R.BIN": _md5(os.path.join(self.romfs, "LD_C0_R.BIN")),
                    "LI_C0_R.IDX": _md5(os.path.join(self.romfs, "LI_C0_R.IDX"))}
        e, d = read_container(os.path.join(self.romfs, "LI_C0_R.IDX"),
                              os.path.join(self.romfs, "LD_C0_R.BIN"))
        g = lambda i: unpack_entry(d, e[i], index=i)  # noqa: E731
        self.blobs = {t: g(t) for t in (ITEMS, ORDS, CUES,
                                        *range(NOMBRES0, NOMBRES0 + 9),
                                        *range(DESC0, DESC0 + 9))}
        self._cargar()

    # -- lectura base -----------------------------------------------------
    def _cargar(self):
        items, ords, cues = self.blobs[ITEMS], self.blobs[ORDS], self.blobs[CUES]
        if u32(items, 0) != 6000 or len(items) != 336064:
            raise ValueError("geometría de #1097 inesperada (%d B)" % len(items))
        if u32(ords, 0) != 201 or len(ords) != 4888:
            raise ValueError("geometría de #537 inesperada (%d B)" % len(ords))
        if u32(cues, 0) != 1001 or len(cues) != 12080:
            raise ValueError("geometría de #23 inesperada (%d B)" % len(cues))

        self.ord_rows = {r: ords[64 + 24 * r:64 + 24 * (r + 1)]
                         for r in range(201)
                         if ords[64 + 24 * r:64 + 24 * (r + 1)] != bytes(24)}

        def slots_nombre(lang):
            idx = LANGS.index(lang)
            sp = registry.get(NOMBRES0 + idx, "3.0.0")
            return self.blobs[NOMBRES0 + idx][sp.pool_start:].split(b"\0")

        sl_es = slots_nombre("es")
        sl_en = slots_nombre("en")
        tp = {lg: textpool.parse(DESC0 + i, self.blobs[DESC0 + i])
              for i, lg in enumerate(LANGS)}
        desc_slots = {lg: tp[lg].slots(self.blobs[DESC0 + i])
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
        for r in range(6000):
            f = items[64 + 56 * r:64 + 56 * (r + 1)]
            o = f[39]
            if o not in self.ord_rows:
                continue
            trip = struct.unpack("<12H", self.ord_rows[o])
            cue_rows = sorted({x for x in trip[:9] if x})
            cinfo = []
            for cr in cue_rows:
                c = cues[64 + 12 * cr:64 + 12 * (cr + 1)]
                cid, dur, loop, flags = struct.unpack("<IHHI", c)
                cinfo.append({"row": cr, "cue_id": cid, "cue_id_hex": "0x%08X" % cid,
                              "dur_s": dur, "loop_s": loop, "flags": "0x%X" % flags})
            ni = u16(f, 34)
            head = u16(f, 26) - FAMILIA_BASE
            discs.append(Disco(
                row=r, ordinal=o, name_index=ni, text_id=ni + 3,
                nombre_es=nombre(sl_es, ni), nombre_en=nombre(sl_en, ni),
                desc_es=desc("es", ni), desc_en=desc("en", ni),
                cue_rows=cue_rows, cues=cinfo, tail=list(trip[9:]),
                head_row=head, apariencia="item_%04d" % head))
        self.discs = discs

        # apariencias = cabezas de familia de los discos + cabezas "CD visual"
        cabezas = {d.head_row for d in discs}
        self.cd_visual = []
        for r in range(6000):
            f = items[64 + 56 * r:64 + 56 * (r + 1)]
            if (u16(f, 26) == FAMILIA_BASE + r and u16(f, 16) == 9900
                    and u32(f, 20) == 0 and u16(f, 12) == 0 and u16(f, 32) == 9900
                    and f[42] in (1, 10) and f[45] == 0):
                self.cd_visual.append(r)
        buscados = {"item_%04d" % r for r in set(cabezas) | set(self.cd_visual)}
        buscados.add("item_%04d" % 3751)  # unico disco con sprite propio
        self.sprites = _mapa_sprites(self.romfs, buscados)
        self.apariencias = {}
        for h in sorted(set(cabezas) | set(self.cd_visual)):
            spr = "item_%04d" % h
            self.apariencias[h] = Apariencia(
                head_row=h, sprite=spr if spr in self.sprites else None,
                sprite_info=self.sprites.get(spr))
        for d in self.discs:
            a = self.apariencias.setdefault(d.head_row, Apariencia(head_row=d.head_row))
            a.discos.append(d.row)

    # -- cosulta ----------------------------------------------------------
    def discos(self):
        return list(self.discs)

    def apariencias_usadas(self):
        out = []
        for d in self.discs:
            a = self.apariencias.setdefault(d.head_row, Apariencia(head_row=d.head_row))
            if d.row not in a.discos:
                a.discos.append(d.row)
            spr = "item_%04d" % d.head_row
            if a.sprite is None and spr in self.sprites:
                a.sprite, a.sprite_info = spr, self.sprites[spr]
        return [a for a in self.apariencias.values() if a.discos]

    def capacidad(self):
        """Recursos libres del dump para discos nuevos (medido)."""
        items, ords, cues = self.blobs[ITEMS], self.blobs[ORDS], self.blobs[CUES]
        free_items = [r for r in range(6000)
                      if items[64 + 56 * r:64 + 56 * (r + 1)] == PLANTILLA]
        free_ords = [r for r in range(201) if r not in self.ord_rows]
        free_cues = [r for r in range(1001)
                     if cues[64 + 12 * r:64 + 12 * (r + 1)] == FILA_CUE_VACIA]
        usados_ni = {u16(items, 64 + 56 * r + 34) for r in range(6000)}
        cue_ids = {u32(cues, 64 + 12 * r) for r in range(1001)}
        # nameIndex libre: bloque de nombre (9 idiomas, slots 6*(ni+3-4)..+5)
        # vacío, fila de descripción vacía en 9 idiomas y +34 sin usar.
        nombres = []
        descs = []
        for i in range(9):
            sp = registry.get(NOMBRES0 + i, "3.0.0")
            nombres.append(self.blobs[NOMBRES0 + i][sp.pool_start:].split(b"\0"))
            descs.append(textpool.parse(DESC0 + i, self.blobs[DESC0 + i]).slots(
                self.blobs[DESC0 + i]))
        libres_ni = []
        for ni in range(4000):
            if ni in usados_ni:
                continue
            k = 6 * ((ni + 3) - 4)
            if any(k + j >= len(s) or s[k + j] != b"" for s in nombres for j in range(6)):
                continue
            if any(ni >= len(s) or s[ni] != b"" for s in descs):
                continue
            libres_ni.append(ni)
        return {
            "filas_libres_1097": len(free_items),
            "primeras_filas_1097": free_items[:10],
            "ordinales_libres_537": len(free_ords),
            "primeros_ordinales_537": free_ords[:10],
            "filas_libres_23": len(free_cues),
            "primeras_filas_23": free_cues[:10],
            "nameindex_libres": len(libres_ni),
            "nameindex_libres_muestra": libres_ni[:20],
            "cue_ids_usados_23": len(cue_ids),
            "max_streams_banco": MAX_VERSIONES,
            "dur_max_s": DUR_MAX_S,
        }

    def resumen(self):
        usadas = self.apariencias_usadas()
        return {
            "romfs": self.romfs,
            "container_md5": self.md5,
            "discos": len(self.discs),
            "apariencias_usadas": len(usadas),
            "cd_visual": self.cd_visual,
            "capacidad": self.capacidad(),
        }


def cargar(romfs: str) -> Inventario:
    return Inventario(romfs)


if __name__ == "__main__":
    import json
    import sys
    inv = cargar(sys.argv[1])
    print(json.dumps(inv.resumen(), indent=2, ensure_ascii=False))
