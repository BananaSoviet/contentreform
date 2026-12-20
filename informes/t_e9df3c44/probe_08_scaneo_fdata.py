"""08 — Barrido de las entradas .fdata (3.0.0) buscando la capa de codigo y los
enlaces a la pantalla de pintar.

Solo lectura. Descomprime cada entrada en memoria (una a una) y busca:
  A) firma de version del bytecode KTGL `2011-04-29T14:26:48+0900` (scripts mud)
  B) cadenas `itemcolor` / `paint` / `speciality`
  C) los u32 name_hash de los kscl itemcolor (0x63fbda46, 0xbaa3f21b, 0xd0dd82e1)
     y de los ficheros que los llevan (0x00184b41, 0x00176283)
  D) recuento de entradas kscl por fichero y de entradas con la firma LCSK

Uso: python probe_08_scaneo_fdata.py <romfs> [cache.json]
Sin cache.json hace el barrido completo (~2-4 min) y guarda resultados en JSON
(barrido_fdata.json junto a las salidas si se pasa la ruta).
"""
import json
import os
import struct
import sys

from probe_util import KIT
from pokopia import fdata

FECHA = b"2011-04-29T14:26:48+0900"
HASHES = {0x63FBDA46: "kscl itemcolor base (0x184b41)",
          0xBAA3F21B: "kscl itemcolor (0x184b41)",
          0xD0DD82E1: "itemcolor (0x176283)",
          0x00184B41: "fichero 0x184b41",
          0x00176283: "fichero 0x176283"}


def main(romfs: str, out_json: str | None) -> int:
    res = {"entradas": 0, "bytecode": [], "itemcolor": [], "hashes": {},
           "kscl_por_fichero": {}, "lcsK_firma": 0}
    hashes = {k: [] for k in HASHES}
    for ruta in fdata.find_fdata(romfs):
        base = os.path.basename(os.path.dirname(ruta)) + "/" + os.path.basename(ruta)
        for ent in fdata.iter_entries(ruta):
            res["entradas"] += 1
            blob = fdata.read_entry_from(ruta, ent)
            if ent.type_ktid == 0x5599AA51:
                res["kscl_por_fichero"][base] = res["kscl_por_fichero"].get(base, 0) + 1
            if blob.count(b"LCSK") and ent.type_ktid == 0x5599AA51:
                res["lcsK_firma"] += 1
            p = blob.find(FECHA)
            if p >= 0:
                res["bytecode"].append({
                    "fdata": base, "name_hash": "0x%08x" % ent.name_hash,
                    "tipo": ent.type_name, "bytes": len(blob), "offset": p,
                    "len_previo": blob[p - 1] if p else None})
            for tok in (b"itemcolor", b"ItemColor", b"item_color"):
                q = blob.find(tok)
                if q >= 0:
                    res["itemcolor"].append({
                        "fdata": base, "name_hash": "0x%08x" % ent.name_hash,
                        "tipo": ent.type_name, "offset": q})
                    break
            for k in HASHES:
                pat = struct.pack("<I", k)
                q = blob.find(pat)
                if q >= 0:
                    hashes[k].append({
                        "fdata": base, "name_hash": "0x%08x" % ent.name_hash,
                        "tipo": ent.type_name, "offset": q})
    for k, v in hashes.items():
        res["hashes"]["0x%08x" % k] = {"que": HASHES[k], "hits": v[:20], "total": len(v)}
    print("entradas .fdata recorridas: %d" % res["entradas"])
    print("A) entradas con la fecha del bytecode: %d" % len(res["bytecode"]))
    for h in res["bytecode"]:
        print("   %s %s tipo=%s bytes=%d offset=%d len_previo=%s" % (
            h["fdata"], h["name_hash"], h["tipo"], h["bytes"], h["offset"],
            h["len_previo"]))
    print("B) entradas con cadena itemcolor: %d" % len(res["itemcolor"]))
    for h in res["itemcolor"][:20]:
        print("   %s %s tipo=%s offset=%d" % (
            h["fdata"], h["name_hash"], h["tipo"], h["offset"]))
    print("C) u32 name_hash buscados:")
    for k in HASHES:
        key = "0x%08x" % k
        print("   %s (%s): %d aciertos" % (key, HASHES[k], res["hashes"][key]["total"]))
        for h in res["hashes"][key]["hits"][:10]:
            print("      %s %s tipo=%s offset=%d" % (
                h["fdata"], h["name_hash"], h["tipo"], h["offset"]))
    print("D) kscl por fichero:")
    for k in sorted(res["kscl_por_fichero"]):
        print("   %s: %d" % (k, res["kscl_por_fichero"][k]))
    print("   total kscl con firma LCSK: %d" % res["lcsK_firma"])
    if out_json:
        with open(out_json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
