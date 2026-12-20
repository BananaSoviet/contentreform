"""09 — Que es un kscl (LCSK) en 3.0.0: layout de UI/escena, no bytecode.

Solo lectura. Aplica la cabecera+secciones de RDBExplorer (MIT,
Core/Formats/KSCL/*.cs) a los 374 kscl del dump 3.0.0 y mide:
  A) recuento, firmas, invariantes de layout (mosaico, total=28+dict+tabla)
  B) histograma de tipos de seccion (enum SectionType de RDBExplorer)
  C) marcas de codigo ejecutable dentro de los kscl (fecha del bytecode del VM,
     `kids::`, `mud::`, seccion TextData/Animation/FCurve)
  D) los kscl que llevan `itemcolor`: composicion, itemcount, strings propios
"""
import collections
import re
import struct
import sys

from probe_util import KIT
from pokopia import fdata

KSCL_KTID = 0x5599AA51
SECTION_TYPES = {
    0x00: "TextureStage", 0x01: "Pane", 0x02: "Group", 0x03: "ViewInfo",
    0x04: "TextureStageDict", 0x05: "Unknown5", 0x06: "TextData",
    0x07: "Animation", 0x08: "FCurve", 0x09: "AnimTag", 0x0A: "AnimTagEx",
    0x0B: "FreeShape1", 0x0C: "FreeShape2", 0x0D: "Hierarchy",
    0x11: "PaneVtxControl",
}
SECTION_HDR = struct.Struct("<IIIIHHII")
CABECERA = 0x4C
FECHA_VM = b"2011-04-29T14:26:48+0900"
CADENA = re.compile(rb"[\x20-\x7e]{4,}")


def secciones(datos):
    """Cadena de secciones segun RDBExplorer; None si no encaja."""
    if len(datos) < CABECERA or datos[:4] != b"LCSK":
        return None
    n = struct.unpack_from("<I", datos, 12)[0]
    pos = CABECERA
    out = []
    for _ in range(n):
        if pos + SECTION_HDR.size > len(datos):
            return None
        (tipo, total, dsz, tsz, flags, items, unk, ptr) = SECTION_HDR.unpack_from(
            datos, pos)
        if total < SECTION_HDR.size or pos + total > len(datos):
            return None
        out.append({"pos": pos, "tipo": tipo, "total": total, "dict": dsz,
                    "tabla": tsz, "flags": flags, "items": items, "unk": unk,
                    "ptr": ptr,
                    "dict_data": datos[pos + 28:pos + 28 + dsz],
                    "tabla_data": datos[pos + 28 + dsz:pos + total]})
        pos += total
    return out, pos == len(datos)


def main(romfs: str) -> int:
    kscl = []
    for ruta in fdata.find_fdata(romfs):
        for ent in fdata.iter_entries(ruta):
            if ent.type_ktid != KSCL_KTID:
                continue
            kscl.append((ruta, ent, fdata.read_entry_from(ruta, ent)))
    print("kscl (ktid 0x5599aa51): %d" % len(kscl))

    firmas = collections.Counter()
    ok_mosaico = 0
    ok_total = 0
    tipos = collections.Counter()
    items_por_tipo = collections.Counter()
    con_textdata = 0
    con_fecha = 0
    con_kids = 0
    con_mud = 0
    con_fcurv = 0
    itemcolor = []
    for ruta, ent, datos in kscl:
        firmas[datos[:8].decode("latin1")] += 1
        r = secciones(datos)
        if r is None:
            continue
        secs, mosaico = r
        ok_mosaico += int(mosaico)
        ok_total += int(all(s["total"] == 28 + s["dict"] + s["tabla"] for s in secs))
        for s in secs:
            tipos[s["tipo"]] += 1
            items_por_tipo[s["tipo"]] += s["items"]
            if s["tipo"] == 0x06:
                con_textdata += 1
            if s["tipo"] == 0x08:
                con_fcurv += 1
        if FECHA_VM in datos:
            con_fecha += 1
        if b"kids::" in datos:
            con_kids += 1
        if b"mud::" in datos:
            con_mud += 1
        if b"itemcolor" in datos:
            itemcolor.append((ruta, ent, datos, secs))

    print("A) firmas:", dict(firmas))
    print("   invariantes: mosaico_hasta_el_fin=%d/%d  total=28+dict+tabla=%d/%d"
          % (ok_mosaico, len(kscl), ok_total, len(kscl)))
    print("B) secciones por tipo (n, itemcount):")
    for t in sorted(tipos):
        print("   0x%02x %-16s secciones=%-4d items=%d"
              % (t, SECTION_TYPES.get(t, "?"), tipos[t], items_por_tipo[t]))
    print("C) marcas de codigo ejecutable en los %d kscl:" % len(kscl))
    print("   fecha bytecode VM %r presente en: %d" % (FECHA_VM.decode(), con_fecha))
    print("   'kids::' en: %d   'mud::' en: %d" % (con_kids, con_mud))
    print("   seccion TextData (0x06): %d   seccion FCurve (0x08): %d"
          % (con_textdata, con_fcurv))
    print("D) kscl con cadena 'itemcolor': %d" % len(itemcolor))
    for ruta, ent, datos, secs in itemcolor:
        print("   %s name_hash=0x%08x bytes=%d secciones=%s"
              % (ruta.split("motor_asset_re")[-1], ent.name_hash, len(datos),
                 [(SECTION_TYPES.get(s["tipo"]), s["items"]) for s in secs]))
        strs = [m.group().decode() for m in CADENA.finditer(datos)]
        rel = [s for s in strs if any(k in s.lower() for k in
                                      ("itemcolor", "color", "paint", "sticker",
                                       "pattern"))]
        print("     cadenas totales=%d  relacionadas=%d" % (len(strs), len(rel)))
        for s in rel[:25]:
            print("       %r" % s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
