#!/usr/bin/env python3
"""t_540631d4 — lo que queda SIN lector en el censo 3.0.0 (dump solo lectura).

Reconstruye el bucket `otro` con el mismo clasificador de t_f243f319
(`probe_texto.classify_schema`), le aplica los cuatro lectores de esa tarjeta
(poolrel, paquete, rejilla25, registro8) para quedarse con las entradas que
ninguno lee, y las reparte por categoria con `categoria_sin_lector`.

Escribe:
  out/resto-entradas.csv   una fila por entrada sin lector (id, cat, fam, raw,
                           n, w0..w3, hex64)
  out/resto-familias.json  familias por categoria con n/B/ids
  out/resto-categorias.json totales por categoria
"""
import csv, json, os, struct, sys, time
from collections import defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

from pokopia.container import ktgl                      # noqa: E402
from pokopia import paquete                              # noqa: E402
from pokopia.tables import poolrel, rejilla25, registro8  # noqa: E402
from probe_texto import classify_schema, fam_of, UNK_LIST, ROMFS  # noqa: E402
from probe_lectores import categoria_sin_lector          # noqa: E402


def lector(blob):
    if poolrel.detectar(blob) is not None:
        return "poolrel"
    if paquete.es_paquete(blob) is not None:
        return "paquete"
    if rejilla25.es_rejilla(blob) is not None:
        return "rejilla25"
    if registro8.es_registro8(blob) is not None:
        return "registro8"
    return None


def w(blob, off):
    return struct.unpack_from("<I", blob, off)[0] if len(blob) >= off + 4 else None


def main():
    t0 = time.time()
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
           if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    filas = []
    for i in unk:
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        if not blob or classify_schema(i, blob) != "otro":
            continue
        if lector(blob) is not None:
            continue
        fam = fam_of(blob)
        cat = categoria_sin_lector(blob, fam)
        filas.append((i, cat, fam, e.raw_size, blob))

    with open(os.path.join(OUT, "resto-entradas.csv"), "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["id", "cat", "fam", "raw", "n", "w0", "w1", "w2", "w3", "hex64"])
        for i, cat, fam, raw, blob in filas:
            wr.writerow([i, cat, fam, raw, len(blob),
                         w(blob, 0), w(blob, 4), w(blob, 8), w(blob, 12), blob[:64].hex()])

    cats = defaultdict(lambda: [0, 0])
    fams = defaultdict(lambda: defaultdict(lambda: [0, 0, []]))
    for i, cat, fam, raw, blob in filas:
        cats[cat][0] += 1
        cats[cat][1] += raw
        f = fams[cat][fam]
        f[0] += 1
        f[1] += raw
        f[2].append(i)
    out_c = {k: {"n": v[0], "bytes": v[1]} for k, v in sorted(cats.items(), key=lambda kv: -kv[1][1])}
    json.dump(out_c, open(os.path.join(OUT, "resto-categorias.json"), "w", encoding="utf-8"),
              indent=1)
    out_f = {}
    for cat, dd in fams.items():
        out_f[cat] = sorted(
            ({"fam": k, "n": v[0], "bytes": v[1], "id_min": min(v[2]), "id_max": max(v[2])}
             for k, v in dd.items()),
            key=lambda r: -r["bytes"])
    json.dump(out_f, open(os.path.join(OUT, "resto-familias.json"), "w", encoding="utf-8"),
              indent=1)
    print("sin lector: %d entradas / %d B | %.1fs" % (
        len(filas), sum(f[3] for f in filas), time.time() - t0))
    for k, v in out_c.items():
        print("  %-30s n=%-5d %9d B  familias=%d  top=%s" % (
            k, v["n"], v["bytes"], len(out_f[k]),
            ", ".join("%s(%d/%d)" % (r["fam"], r["n"], r["bytes"]) for r in out_f[k][:4])))


if __name__ == "__main__":
    main()
