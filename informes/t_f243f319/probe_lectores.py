#!/usr/bin/env python3
"""t_f243f319 — lectores nuevos aplicados al bucket `otro` (dump solo lectura).

Barre las 5.254 entradas del bucket `otro` (mismo clasificador que
probe_esquemas.py) con los cuatro modulos nuevos del kit:

  - pokopia.tables.poolrel  (tabla de texto con punteros relativos al campo)
  - pokopia.paquete         (marco de paquete de secciones)
  - pokopia.tables.rejilla25 (rejilla `80 80` + 16.384 celdas de 25 B)
  - pokopia.tables.registro8 (254 filas de 8 B (u32, u16, u16) con firma)

Comprueba 'leer' y 'reconstruir' byte a byte contra el payload original y
escribe:
  out/lectores.json   una fila por entrada con lector y round-trip
  out/resumen.json    totales de bucket, lectores, nuevos y sin lector
  out/particion.json  reparto de lo que queda sin lector por categoria
"""
import json, os, struct, sys, time
from collections import defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pokopia.container import ktgl          # noqa: E402
from pokopia import paquete                  # noqa: E402
from pokopia.tables import poolrel           # noqa: E402
from pokopia.tables import rejilla25         # noqa: E402
from pokopia.tables import registro8         # noqa: E402
from probe_texto import classify_schema, fam_of, UNK_LIST, ROMFS  # noqa: E402

OUT = os.path.join(HERE, "out")

#: 9 entradas que el censo §6.3 ya contaba como leidas (6 g1s + 3 g1m):
#: paquetes g1s/g1m que `g1s.parse_package` ya lee. Se descuentan de lo nuevo.
YA_CONTADAS = frozenset({6204, 6205, 6206, 6207, 6209, 6291, 6292, 6294, 6295})


def categoria_sin_lector(blob, fam):
    """Reparto de lo que queda sin lector (reglas de la tabla del INFORME §2)."""
    if fam == "3SPK1000":
        return "3SPK1000"
    if fam == "hex:00000000":
        return "u32 0 (hex:00000000)"
    if fam == "hex:33000000":
        return "u32 0x33 (hex:33000000)"
    if fam == "hex:21000000":
        return "u32 0x21 (hex:21000000)"
    if fam in ("hex:0000803e", "hex:ae47e13d"):
        return "arrays float32"
    if fam == "hex:80800100":
        return "rejilla 25B (hex:80800100)"
    if len(blob) >= 4 and 0x00010000 <= struct.unpack_from("<I", blob, 0)[0] <= 0x0001FFFF:
        return "clase 0x0001xxxx"
    return "otros (familias <= 272 KB)"


def main():
    t0 = time.time()
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
           if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    res = []
    otros = 0
    bucket_bytes = 0
    sin = []          # (raw, fam, blob) de lo que no lee ningun lector
    for i in unk:
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        if not blob or classify_schema(i, blob) != "otro":
            continue
        otros += 1
        bucket_bytes += e.raw_size
        fam = fam_of(blob)
        forma = poolrel.detectar(blob)
        if forma is not None:
            tabla = poolrel.leer(blob, forma)
            ident = poolrel.reconstruir(tabla) == blob
            res.append({"id": i, "fam": fam, "raw": e.raw_size,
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
            res.append({"id": i, "fam": fam, "raw": e.raw_size,
                        "lector": "paquete", "secciones": paq.count,
                        "rehace_identico": ident,
                        "familias_seccion": len(set(partes))})
            continue
        rej = rejilla25.es_rejilla(blob)
        if rej is not None:
            ident = rejilla25.reconstruir(rej.cabecera, rej.celdas) == blob
            res.append({"id": i, "fam": fam, "raw": e.raw_size,
                        "lector": "rejilla25", "cabecera": rej.cabecera.hex(),
                        "celdas": len(rej.celdas),
                        "celdas_distintas": rej.celdas_distintas,
                        "rehace_identico": ident})
            continue
        reg = registro8.es_registro8(blob)
        if reg is not None:
            ident = registro8.reconstruir(reg.filas) == blob
            res.append({"id": i, "fam": fam, "raw": e.raw_size,
                        "lector": "registro8", "filas": len(reg.filas),
                        "firma": "%08x%04x%04x" % reg.filas[0],
                        "distintas": len(set(reg.filas)),
                        "rehace_identico": ident})
            continue
        sin.append((e.raw_size, fam, blob))

    with open(os.path.join(OUT, "lectores.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh)

    # --- resumen -----------------------------------------------------------
    ya = [r for r in res if r["id"] in YA_CONTADAS]
    nuevos = [r for r in res if r["id"] not in YA_CONTADAS]
    resumen = {
        "bucket_n": otros, "bucket_bytes": bucket_bytes,
    }
    for lector in ("poolrel", "paquete", "rejilla25", "registro8"):
        rs = [r for r in res if r["lector"] == lector]
        resumen[lector + "_n"] = len(rs)
        resumen[lector + "_bytes"] = sum(r["raw"] for r in rs)
    resumen.update({
        "ya_n": len(ya), "ya_bytes": sum(r["raw"] for r in ya),
        "nuevos_n": len(nuevos), "nuevos_bytes": sum(r["raw"] for r in nuevos),
        "con_lector_n": len(res), "con_lector_bytes": sum(r["raw"] for r in res),
        "sin_n": len(sin), "sin_bytes": sum(x[0] for x in sin),
    })
    with open(os.path.join(OUT, "resumen.json"), "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, indent=1)

    # --- particion de lo que queda sin lector ------------------------------
    part = defaultdict(lambda: [0, 0])
    for raw, fam, blob in sin:
        k = categoria_sin_lector(blob, fam)
        part[k][0] += 1
        part[k][1] += raw
    particion = {k: {"n": v[0], "bytes": v[1]}
                 for k, v in sorted(part.items(), key=lambda kv: -kv[1][1])}
    with open(os.path.join(OUT, "particion.json"), "w", encoding="utf-8") as fh:
        json.dump(particion, fh, indent=1)

    # --- salida ------------------------------------------------------------
    for lector in ("poolrel", "paquete", "rejilla25", "registro8"):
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
            elif lector == "paquete":
                extra = " N=%s" % sorted(set(x["secciones"] for x in xs))
            print("   %-14s n=%-4d %9d B%s" % (f, len(xs), sum(x["raw"] for x in xs), extra))
    print("total bucket otro:", otros, "| %d B" % bucket_bytes)
    print("con lector nuevo: %d / %d B | ya contadas: %d / %d B | nuevas: %d / %d B" % (
        len(res), sum(r["raw"] for r in res), len(ya), sum(r["raw"] for r in ya),
        len(nuevos), sum(r["raw"] for r in nuevos)))
    print("sin lector: %d / %d B" % (len(sin), sum(x[0] for x in sin)))
    for k, v in particion.items():
        print("  %-28s n=%-5d %9d B" % (k, v["n"], v["bytes"]))
    print("total %.2fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
