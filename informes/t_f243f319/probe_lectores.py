#!/usr/bin/env python3
"""t_f243f319 — lectores nuevos aplicados al bucket `otro` (dump solo lectura).

Barre las 5.254 entradas del bucket `otro` (mismo clasificador que
probe_esquemas.py) con los dos modulos nuevos del kit:

  - pokopia.tables.poolrel  (tabla de texto con punteros relativos al campo)
  - pokopia.paquete         (marco de paquete de secciones)

Comprueba 'leer' y 'reconstruir' byte a byte contra el payload original y
escribe out/lectores.json + resumen por familia.
"""
import json, os, sys, time
from collections import defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pokopia.container import ktgl          # noqa: E402
from pokopia import paquete                  # noqa: E402
from pokopia.tables import poolrel           # noqa: E402
from probe_texto import classify_schema, fam_of, UNK_LIST, ROMFS  # noqa: E402

OUT = os.path.join(HERE, "out")


def main():
    t0 = time.time()
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
           if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    res = []
    otros = 0
    for i in unk:
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        if not blob or classify_schema(i, blob) != "otro":
            continue
        otros += 1
        forma = poolrel.detectar(blob)
        if forma is not None:
            tabla = poolrel.leer(blob, forma)
            ident = poolrel.reconstruir(tabla) == blob
            res.append({"id": i, "fam": fam_of(blob), "raw": e.raw_size,
                        "lector": "poolrel", "stride": forma.stride,
                        "nptrs": forma.nptrs, "version": forma.version,
                        "count": forma.count, "cola": forma.cola,
                        "ranuras": forma.count * forma.nptrs,
                        "no_vacias": sum(1 for s in tabla.textos() if s),
                        "rehace_identico": ident})
            continue
        paq = paquete.es_paquete(blob)
        if paq is not None:
            partes = paquete.secciones(blob, paq)
            ident = paquete.reconstruir(partes) == blob
            res.append({"id": i, "fam": fam_of(blob), "raw": e.raw_size,
                        "lector": "paquete", "secciones": paq.count,
                        "rehace_identico": ident,
                        "familias_seccion": len(set(partes))})
    with open(os.path.join(OUT, "lectores.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh)
    for lector in ("poolrel", "paquete"):
        rs = [r for r in res if r["lector"] == lector]
        print("== %s: %d entradas / %d B / %d familias | rehace identico %d/%d" % (
            lector, len(rs), sum(r["raw"] for r in rs),
            len(set(r["fam"] for r in rs)),
            sum(1 for r in rs if r["rehace_identico"]), len(rs)))
        fams = defaultdict(list)
        for r in rs:
            fams[r["fam"]].append(r)
        for f, xs in sorted(fams.items(), key=lambda kv: -sum(x["raw"] for x in kv[1])):
            extra = ""
            if lector == "poolrel":
                extra = " formas=%s" % sorted(set((x["stride"], x["nptrs"], x["version"]) for x in xs))
            else:
                extra = " N=%s" % sorted(set(x["secciones"] for x in xs))
            print("   %-14s n=%-4d %9d B%s" % (f, len(xs), sum(x["raw"] for x in xs), extra))
    print("total bucket otro:", otros, "| con lector nuevo: %d / %d B" % (
        len(res), sum(r["raw"] for r in res)), "| %.2fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
