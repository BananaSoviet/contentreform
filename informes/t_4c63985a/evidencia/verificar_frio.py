#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""t_4c63985a: verificacion en frio del paquete - aplicar a copia, md5, roundtrip.

No toca el dump ni el save. Todo ocurre en build/t_4c63985a/copia_<variante>/.
  1. Copia el .fdata del dump a la copia (md5 antes).
  2. Aplica el overlay del .pkmod desempaquetado sobre la copia (sustituye el
     fichero, igual que hace el cargador de mods) y anota md5 despues.
  3. Comprueba que el .pkmod es coherente: sha256 del payload = mod.toml, y que
     el fichero aplicado es byte a byte el payload.
  4. Roundtrip: repack de la copia aplicada sin cambios = identica; cada entrada
     se relee; la estructura del g1m parcheado valida; del dump solo difieren
     0x709613eb y los 5 g1t repintados del v7, dentro de sus ranuras; los g1t
     del modelo son los del v7.
  5. El dump sigue intacto (sha256 = d7103a51...).

Uso: .venv/Scripts/python.exe informes/t_4c63985a/evidencia/verificar_frio.py --variante a|b
"""
import os
import sys
import json
import shutil
import struct
import hashlib
import argparse

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pokopia import fdata  # noqa: E402
import g1m as G            # noqa: E402
import patch_g1m as PG     # noqa: E402
import build_mod as BM     # noqa: E402

REL = BM.REL
G1M = BM.G1M
DUMP = BM.DUMP
REPINT = {0x68f55f96, 0x255da9c0, 0xfd33cf35, 0xb99c195f, 0xb25fcecf}
ESPERADO = {
    "a": {"pares": [(1, 1), (1, 1), (1, 1), (2, 2), (3, 3), (1, 1)],
          "mat0_ids": [5, 10, 8, 9, 6, 7]},
    "b": {"pares": [(0, 0), (1, 1), (0, 0), (2, 2), (3, 3), (1, 1)],
          "mat0_ids": [0, 10, 8, 9, 1, 2]},
}


def md5_file(path, buf=1 << 22):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variante", choices=("a", "b"), default="a")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    v = BM.VARIANTES[a.variante]
    pkmod = os.path.join(KIT, "build", "pkmod", "%s-0.1.0.pkmod" % v["id"])
    base = os.path.join(KIT, "build", "t_4c63985a")
    copa = os.path.join(base, "copia_%s" % a.variante)
    unpack = os.path.join(copa, "unpack")
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "verificar_frio_%s.json" % a.variante)

    # 0. desempaquetar el .pkmod (rehacer siempre: manda el paquete)
    if os.path.isdir(unpack):
        shutil.rmtree(unpack)
    os.makedirs(unpack, exist_ok=True)
    import zipfile
    with zipfile.ZipFile(pkmod) as z:
        z.extractall(unpack)

    # 1. copia del dump
    copia_fdata = os.path.join(copa, "romfs", *REL.split("/"))
    os.makedirs(os.path.dirname(copia_fdata), exist_ok=True)
    shutil.copyfile(DUMP, copia_fdata)
    md5_antes = md5_file(copia_fdata)
    sha_antes = BM.sha256_file(copia_fdata)
    print("copia (antes de aplicar)   md5 %s  sha256 %s" % (md5_antes, sha_antes[:16]))
    if sha_antes != BM.DUMP_SHA:
        raise SystemExit("la copia no es el dump esperado")

    # 2. overlay desde el .pkmod desempaquetado
    payload = os.path.join(unpack, "payload", *REL.split("/"))
    mod_payload = os.path.join(base, v["id"], "payload", *REL.split("/"))
    if not os.path.isfile(payload):
        raise SystemExit("falta el payload desempaquetado: %s" % payload)
    sha_payload = BM.sha256_file(payload)
    sha_payload_build = BM.sha256_file(mod_payload)
    if sha_payload != sha_payload_build:
        raise SystemExit("el payload del .pkmod no es el construido")
    toml = open(os.path.join(unpack, "mod.toml"), encoding="utf-8").read()
    tam = os.path.getsize(payload)
    if ('sha256 = "%s"' % sha_payload) not in toml or ("size = %d" % tam) not in toml:
        raise SystemExit("mod.toml desempaquetado no declara el sha/tamano del payload")
    if ('id = "%s"' % v["id"]) not in toml:
        raise SystemExit("mod.toml desempaquetado no tiene el id esperado")
    shutil.copyfile(payload, copia_fdata)      # overlay sobrescribe (romfs_mod)
    md5_despues = md5_file(copia_fdata)
    sha_despues = BM.sha256_file(copia_fdata)
    print("copia (tras aplicar)      md5 %s  sha256 %s" % (md5_despues, sha_despues))
    print("payload del .pkmod        %d B  sha256 %s" % (tam, sha_payload))
    print("md5 cambia: %s -> %s  (%s)" % (md5_antes, md5_despues,
                                          "si" if md5_antes != md5_despues else "NO"))

    # 3. roundtrip de repack sobre la copia aplicada
    rec = os.path.join(copa, "recompuesto.fdata")
    fdata.repack(copia_fdata, rec, None)
    sha_rec = BM.sha256_file(rec)
    ident = sha_rec == sha_despues
    print("roundtrip repack sin cambios: %s (sha %s)" % (
        "byte a byte identico" if ident else "DISTINTO", sha_rec[:16]))
    if not ident:
        raise SystemExit("el roundtrip de repack no es identico")
    os.remove(rec)

    # 4. estructura del g1m y diff contra el dump
    g1m_new = fdata.read_entry_from(copia_fdata, fdata.find_entry(copia_fdata, G1M))
    g1m_dump = fdata.read_entry_from(DUMP, fdata.find_entry(DUMP, G1M))
    doc_d = G.parse_g1m(g1m_dump, 0)
    doc_n = G.parse_g1m(g1m_new, 0)
    if doc_n["problemas"]:
        raise SystemExit("g1m aplicado con problemas: %s" % doc_n["problemas"])
    gd = {k: v2 for k, v2 in G.geometria(doc_d).items() if k != "secciones"}
    gn = {k: v2 for k, v2 in G.geometria(doc_n).items() if k != "secciones"}
    if gd != gn:
        raise SystemExit("la geometria aplicada difiere de la del dump")
    gm = G.chunk(doc_n, "GM1G")["datos"]
    mg = G.parse_g1mg(gm)
    sm = next(s for s in mg["secciones"] if s["tipo"] == "MATERIALS")
    mats = PG.parse_materiales(gm[sm["offset"] + 12:sm["offset"] + sm["tamano"]])
    ss = next(s for s in mg["secciones"] if s["tipo"] == "SUBMESH")
    subs = [list(struct.unpack_from("<14I", gm, ss["offset"] + 12 + i * 56))
            for i in range(ss["count"])]
    pares = [(s[5], s[6]) for s in subs]
    ids = [[t["id"] for t in m["tex"]] for m in mats]
    print("g1m aplicado: %d B, %d chunks, GM1G %d secciones, problemas %s"
          % (len(g1m_new), len(doc_n["chunks"]), len(mg["secciones"]), doc_n["problemas"]))
    print("materiales (n_tex, ids): %s" % [([len(m["tex"]), i]) for m, i in zip(mats, ids)])
    print("submesh (shaderParamIndex, materialIndex): %s" % pares)
    print("geometria identica al dump: %s (v=%d idx=%d tris=%d)"
          % (gd == gn, gn["vertices"], gn["indices"], gn["triangulos"]))
    if pares != ESPERADO[a.variante]["pares"]:
        raise SystemExit("submesh inesperado: %s" % pares)
    if ids[0] != ESPERADO[a.variante]["mat0_ids"]:
        raise SystemExit("mat0 inesperado: %s" % ids[0])
    if ids[1] != [5, 10, 8, 9, 6, 7] or ids[2] != [11, 16, 14, 15, 12, 13] \
            or ids[3] != [17, 22, 20, 21, 18, 19]:
        raise SystemExit("mat1/2/3 inesperados: %s" % ids[1:])

    ent_d = list(fdata.iter_entries(DUMP))
    ent_c = list(fdata.iter_entries(copia_fdata))
    if [e.name_hash for e in ent_d] != [e.name_hash for e in ent_c]:
        raise SystemExit("la lista de entradas difiere del dump")
    distintas = []
    with open(DUMP, "rb") as fd, open(copia_fdata, "rb") as fc:
        for ed, ec in zip(ent_d, ent_c):
            fd.seek(ed.offset)
            fc.seek(ec.offset)
            if fd.read(ed.entry_size) != fc.read(ec.entry_size):
                distintas.append(ec.name_hash)
    esperadas = sorted([G1M] + list(REPINT))
    print("entradas distintas del dump: %s (%d de %d)"
          % (["0x%08x" % h for h in distintas], len(distintas), len(ent_c)))
    if sorted(distintas) != esperadas:
        raise SystemExit("entradas distintas inesperadas: %s" % ["0x%08x" % h for h in distintas])
    tramos = BM.diff_ranges(DUMP, copia_fdata)
    ranuras = [(fdata.find_entry(copia_fdata, h).offset,
                fdata.find_entry(copia_fdata, h).offset
                + fdata.find_entry(copia_fdata, h).entry_size) for h in esperadas]
    fuera = [(x, y) for x, y in tramos if not any(r0 <= x and y <= r1 for r0, r1 in ranuras)]
    print("tramos distintos dump->aplicado: %d; fuera de las ranuras del g1m y los 5 g1t: %d"
          % (len(tramos), len(fuera)))
    if fuera:
        raise SystemExit("hay diferencias fuera de las ranuras esperadas: %s" % fuera[:3])

    # g1t: los 5 repintados del v7 siguen; el resto iguales al dump
    for h in BM.G1T_KEYS:
        bc = fdata.read_entry_from(copia_fdata, fdata.find_entry(copia_fdata, h))
        bd = fdata.read_entry_from(DUMP, fdata.find_entry(DUMP, h))
        if (bc != bd) != (h in REPINT):
            raise SystemExit("g1t 0x%08x: cambio inesperado" % h)
    print("g1t: los 5 repintados del v7 difieren del dump; los otros 9 son identicos")

    # 5. dump intacto
    sha_dump_ahora = BM.sha256_file(DUMP)
    print("dump intacto tras la prueba: %s (sha256 %s)"
          % (sha_dump_ahora == BM.DUMP_SHA, sha_dump_ahora))
    if sha_dump_ahora != BM.DUMP_SHA:
        raise SystemExit("el dump cambio")

    inf = {"variante": a.variante, "pkmod": pkmod, "md5_antes": md5_antes,
           "md5_despues": md5_despues, "sha256_antes": sha_antes,
           "sha256_despues": sha_despues, "payload_sha256": sha_payload,
           "payload_bytes": tam, "roundtrip_identico": ident, "entradas": len(ent_c),
           "entradas_distintas": ["0x%08x" % h for h in distintas],
           "tramos_distintos": len(tramos), "tramos_fuera_ranuras": len(fuera),
           "materiales_ids": ids, "submesh_shader_material": pares,
           "geometria_igual_dump": gd == gn, "dump_intacto": sha_dump_ahora == BM.DUMP_SHA}
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(inf, fh, indent=1, ensure_ascii=False)
    print("escrito", out)


if __name__ == "__main__":
    main()
