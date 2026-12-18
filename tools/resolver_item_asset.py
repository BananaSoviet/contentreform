#!/usr/bin/env python3
"""Resolvedor item -> entidad -> modelo -> texturas, sobre el dump de Pokopia.

Cadena verificada (cada salto lleva su comando y su salida en el informe):

  #983[fila].+34 (u16 nameIndex) -> id de texto -> nombre en 9 idiomas
  #983[fila].+12 (u16 ref_a)     -> #41[fila].+4 (u16 partId) -> #40[fila]
  nombre en ingles -> entidad del catalogo (regla documentada en `regla_entidad`)
  R_<EXT>［entidad］  -> hash KT  -> entrada de .fdata (g1m / mtl / ktid)
  ktid = tabla (u32 slot, u32 id de objeto de textura)
  objeto 0xFF7DBFD4 -> propiedad 0x6C7321D2 (P_G1T) -> hash KT -> entrada .g1t

Los numeros de tipo/propiedad y la forma `R_<EXT>［...］` vienen de NupExplorer
(`build/refs/NupExplorer/nupx/katana.py`, MIT). El lector tolerante de kidsobjdb
viene de `informes/t_2dd53849/paso40_tol.py` (mismo repo).

Solo lectura: no escribe en el dump ni en el save. Uso:

  PKP_ROMFS=<romfs> PYTHONPATH=. python tools/resolver_item_asset.py --item 1002
  PKP_ROMFS=<romfs> PYTHONPATH=. python tools/resolver_item_asset.py --json \
      --item 1002 --item 1510 --item 1586
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "informes" / "t_2dd53849"))
sys.path.insert(0, str(RAIZ / "tools"))

from paso40_tol import recorrer  # noqa: E402
from pokopia import catalog, fdata, nombres, objdb, paths, tables  # noqa: E402
from pokopia.mod.manifest import ContainerView  # noqa: E402
from rdb_names import Rdx, iter_entries as iter_rdb, mapa_bundles  # noqa: E402

TIPO_TEXTURA = 0xFF7DBFD4
P_G1T = 0x6C7321D2

#: Modificadores genericos del nombre de inventario que no aparecen en el nombre
#: de la entidad (p. ej. "field grass" -> GRASS00). Documentado, no adivinado.
STOPLIST = {"FIELD", "THE", "OF", "AND", "WITH", "SET", "TYPE"}

IDIOMAS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")


def hex32(value: int) -> str:
    return "0x%08x" % (value & 0xFFFFFFFF)


def _tokens(texto: str) -> set[str]:
    return {t for t in re.findall(r"[A-Za-z]{3,}", texto.upper()) if t not in STOPLIST}


class Resolvedor:
    """Indice de solo lectura, reutilizable para varios items en una ejecucion."""

    def __init__(self, romfs: str):
        self.romfs = romfs
        self.pokohex = os.environ.get("PKP_POKOHEX")
        cont = paths.resolve_container(romfs)
        self.vista = ContainerView(cont)
        self.cat = catalog.load(romfs)
        self.t41_spec = tables.get(41)
        self.t40_spec = tables.get(40)
        self.t983_spec = tables.get(983)
        self.t41 = self.vista.payload(41)
        self.t40 = self.vista.payload(40)
        self.f983 = self.vista.payload(983)
        self._entradas: dict[int, list[tuple[str, fdata.Entry]]] = defaultdict(list)
        self.indice: dict[int, list[dict]] = defaultdict(list)
        for ruta in fdata.find_fdata(romfs):
            for e in fdata.iter_entries(ruta):
                self._entradas[e.name_hash].append((ruta, e))
                self.indice[e.name_hash].append({
                    "fdata": os.path.basename(ruta), "offset": hex(e.offset),
                    "type": e.type_name, "bytes": e.uncompressed_size,
                })
        self._texturas: dict[int, list[int]] | None = None
        self._rdb: dict[int, list[dict]] | None = None
        self._nombres: dict[str, nombres.NameIndex] = {}

    # -- indice de objetos de textura -----------------------------------
    @property
    def texturas(self) -> dict[int, list[int]]:
        """id de objeto -> valores KTID de su propiedad P_G1T."""
        if self._texturas is None:
            Tex: dict[int, list[int]] = {}
            for ruta in fdata.find_fdata(self.romfs):
                for e in fdata.iter_entries(ruta):
                    if e.type_ktid != objdb.KIDSOBJDB_KTID:
                        continue
                    try:
                        blob = fdata.read_entry_from(ruta, e)
                    except Exception:
                        continue
                    regs, _anchos, _error = recorrer(blob, {5: 4}, reanudar=True)
                    for _pos, _size, ident, th, pares in regs:
                        if th == TIPO_TEXTURA:
                            Tex[ident] = [v for _k, _nv, h, vals in pares
                                          if h == P_G1T for v in vals]
            self._texturas = Tex
        return self._texturas

    # -- root.rdb / root.rdx -------------------------------------------
    @property
    def rdb(self) -> dict[int, list[dict]]:
        if self._rdb is None:
            base = Path(self.romfs) / "motor_asset_re" / "KIDS_PLATFORM_OUNCE"
            rdx = Rdx.leer(str(base / "root.rdx"))
            bundles = mapa_bundles(str(base))
            por_hash: dict[int, list[dict]] = defaultdict(list)
            for e in iter_rdb(str(base / "root.rdb")):
                bundle = rdx.bundle(e.fdata_index)
                por_hash[e.name_hash].append({
                    "bundle": hex32(bundle) if bundle is not None else None,
                    "bundle_path": os.path.basename(bundles.get(bundle, ""))
                    if bundle in bundles else None,
                    "fdata_offset": hex(e.fdata_offset),
                    "entry_off": hex(e.entry_off),
                    "tipo": e.tipo,
                })
            self._rdb = por_hash
        return self._rdb

    # -- nombre del item -------------------------------------------------
    def nombres(self, item_id: int) -> dict[str, str]:
        salida: dict[str, str] = {}
        for lang in IDIOMAS:
            idx = self._nombres.get(lang)
            if idx is None:
                idx = nombres.NameIndex(self.f983,
                                        self.vista.payload(nombres.TEXT_TABLES[lang]),
                                        item_table=nombres.ITEM_TABLE,
                                        text_table=nombres.TEXT_TABLES[lang])
                self._nombres[lang] = idx
            salida[lang] = idx.nombre(item_id)
        return salida

    # -- icono (tabla publicada por PokoHex, GPL-3.0) --------------------
    def icono(self, item_id: int) -> dict:
        """`item_menuicon.bin` de PokoHex: id de inventario -> id de icono.

        La ruta NO va en el codigo: se pasa por `PKP_POKOHEX`. Si no esta, se
        dice explicitamente en vez de inventar un icono.
        """
        if not self.pokohex or not os.path.isdir(self.pokohex):
            return {"disponible": False, "razon": "PKP_POKOHEX no definido"}
        import hashlib
        tabla = os.path.join(self.pokohex, "PokoHex.Core", "Resources", "byte",
                             "item_menuicon.bin")
        if not os.path.isfile(tabla):
            return {"disponible": False, "razon": "item_menuicon.bin no encontrado"}
        crudo = open(tabla, "rb").read()
        valores = struct.unpack("<%dH" % (len(crudo) // 2), crudo)
        icon_id = valores[item_id] if 0 <= item_id < len(valores) else 0
        png = os.path.join(self.pokohex, "PokoHex", "Resources", "MenuIcon",
                           "item_%04d.png" % icon_id)
        if not icon_id or not os.path.isfile(png):
            return {"disponible": False, "id": icon_id, "razon": "sin PNG para ese id"}
        return {"disponible": True, "id": icon_id, "png": os.path.basename(png),
                "sha256": hashlib.sha256(open(png, "rb").read()).hexdigest(),
                "fuente": "PokoHex item_menuicon.bin + MenuIcon (GPL-3.0)"}

    # -- regla de entidad ------------------------------------------------
    def regla_entidad(self, nombre_en: str) -> tuple[str | None, list[str]]:
        """Nombre -> entidad del catalogo. Regla determinista, documentada.

        1) todos los tokens significativos del nombre del item (>=3 letras, sin
           STOPLIST) tienen que aparecer como token del nombre de la entidad;
        2) gana el que tiene menos segmentos separados por `_`;
        3) desempate lexicografico (para que el resultado sea reproducible).
        """
        tokens = _tokens(nombre_en)
        encontrados: list[tuple[int, int, str]] = []
        if tokens:
            for entity in self.cat.names:
                et = _tokens(entity)
                if tokens <= et:
                    encontrados.append((len(entity.split("_")), len(et - tokens), entity))
        encontrados.sort()
        return (encontrados[0][2] if encontrados else None,
                [e[2] for e in encontrados[:20]])

    # -- resolucion completa --------------------------------------------
    def resolver(self, item_id: int) -> dict:
        fila = tables.read_row(self.t983_spec, self.f983, item_id)
        campos = list(struct.unpack("<17I", fila))
        nombres9 = self.nombres(item_id)
        icono = self.icono(item_id)
        text_id = struct.unpack_from("<H", fila, 34)[0] + 3
        ref_a = struct.unpack_from("<H", fila, 12)[0]
        v41 = (tables.read_row(self.t41_spec, self.t41, ref_a)
               if ref_a < self.t41_spec.count else b"")
        part_id = struct.unpack_from("<H", v41, 4)[0] if len(v41) == 16 else None
        v40 = (tables.read_row(self.t40_spec, self.t40, part_id)
               if part_id is not None and part_id < self.t40_spec.count else b"")
        entidad, candidatos = self.regla_entidad(nombres9.get("en", ""))
        fallos: list[str] = []
        assets: dict[str, dict] = {}
        slots: list[dict] = []
        cadenas: list[str] = []
        cadenas.append("#983[%d] +34 nameIndex=%d -> texto %d -> %s"
                       % (item_id, text_id - 3, text_id, nombres9.get("en", "")))
        cadenas.append("item_menuicon.bin[%d] -> icono %s"
                       % (item_id, ("%d -> %s sha256 %s" % (icono["id"], icono["png"],
                                                           icono["sha256"][:16]))
                          if icono.get("disponible") else icono.get("razon", "no disponible")))
        cadenas.append("#983[%d] +12 ref_a=%d -> #41[%d] +4 partId=%s -> #40[%s]"
                       % (item_id, ref_a, ref_a, part_id, part_id))
        if not entidad:
            fallos.append("sin entidad de catalogo para %r" % nombres9.get("en", ""))
        else:
            ent_hash = self.cat.hash_for(entidad)
            cadenas.append("nombre %s -> entidad %s (hash %s)"
                           % (nombres9.get("en", ""), entidad, hex32(ent_hash)))
            for ext in ("G1M", "MTL", "KTID"):
                expr = "R_%s［%s］" % (ext, entidad)
                h = catalog.kt_hash(expr)
                entradas = self.indice.get(h, [])
                assets[ext.lower()] = {
                    "expresion": expr, "hash": hex32(h), "entradas": entradas,
                    "rdb": self.rdb.get(h, [])[:3],
                }
                cadenas.append("%s = %s -> %s"
                               % (expr, hex32(h),
                                  ", ".join("%s@%s" % (x["fdata"], x["offset"])
                                            for x in entradas) or "SIN ENTRADA"))
                if not entradas:
                    fallos.append("sin entrada .fdata para %s" % expr)
            ktid_file = assets.get("ktid", {}).get("entradas", [])
            if ktid_file:
                khash = int(assets["ktid"]["hash"], 16)
                ruta, e = self._entradas[khash][0]
                raw = fdata.read_entry_from(ruta, e)
                pares = struct.unpack("<%dI" % (len(raw) // 4), raw[:len(raw) // 4 * 4])
                for slot, texobj in zip(pares[::2], pares[1::2]):
                    for g in self.texturas.get(texobj, []):
                        entradas = self.indice.get(g, [])
                        slots.append({
                            "slot": slot, "objeto_textura": hex32(texobj),
                            "g1t": hex32(g), "entradas": entradas,
                            "rdb": self.rdb.get(g, [])[:3],
                        })
                        cadenas.append("slot %d -> texobj %s -> P_G1T %s -> %s"
                                       % (slot, hex32(texobj), hex32(g),
                                          ", ".join("%s@%s" % (x["fdata"], x["offset"])
                                                    for x in entradas) or "SIN ENTRADA"))
                        if not entradas:
                            fallos.append("sin .g1t para texobj %s" % hex32(texobj))
                if not slots:
                    fallos.append("ktid sin pares (slot, textura) resueltos")
        return {
            "item_id": item_id,
            "fila_983_hex": fila.hex(),
            "campos_u32": campos,
            "name_index": text_id - 3,
            "text_id": text_id,
            "nombres": nombres9,
            "icono": icono,
            "ref_a": ref_a,
            "part_id": part_id,
            "fila_41_hex": v41.hex(),
            "fila_40_hex": v40.hex(),
            "entidad": entidad,
            "entidad_hash": hex32(self.cat.hash_for(entidad)) if entidad else None,
            "regla_entidad": "tokens completos + minimos segmentos '_' + orden lexicografico",
            "candidatos": candidatos,
            "assets": assets,
            "slots_textura": slots,
            "cadenas": cadenas,
            "fallos": fallos,
        }


def formato(res: dict) -> str:
    out = ["item %d · %s / %s" % (res["item_id"], res["nombres"].get("es"),
                                  res["nombres"].get("en"))]
    out += ["  " + c for c in res["cadenas"]]
    out.append("  entidad: %s (%s) · %d slots de textura · FALLOS: %d"
               % (res["entidad"], res["entidad_hash"], len(res["slots_textura"]),
                  len(res["fallos"])))
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--item", type=int, action="append", default=None,
                    help="id de #983 (repetible; por defecto 1002, 1510 y 1586)")
    ap.add_argument("--romfs", default=None, help="carpeta romfs (o PKP_ROMFS)")
    ap.add_argument("--json", action="store_true", help="salida JSON")
    args = ap.parse_args(argv)
    romfs = args.romfs or os.environ.get("PKP_ROMFS")
    if not romfs:
        print("Falta PKP_ROMFS o --romfs", file=sys.stderr)
        return 2
    items = args.item or [1002, 1510, 1586]
    resolvedor = Resolvedor(romfs)
    resultados = [resolvedor.resolver(i) for i in items]
    total = sum(len(r["fallos"]) for r in resultados)
    if args.json:
        documento = resultados if len(resultados) != 1 else resultados[0]
        if isinstance(documento, list):
            documento = {"resultados": documento, "fallos_totales": total}
        else:
            documento = dict(documento, fallos_totales=total)
        print(json.dumps(documento, indent=1, ensure_ascii=False))
    else:
        print("\n".join(formato(r) for r in resultados))
    if not args.json:
        print("TOTAL FALLOS: %d" % total)
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
