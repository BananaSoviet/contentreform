#!/usr/bin/env python3
"""t_f243f319 — 'contenedor de secciones': u32 N, u32 hdr=4+8N, N-1 pares (tam, fin),
u32 tam_N; secciones contiguas desde hdr hasta n (solo lectura del dump).

Escaneo de las 5.254 entradas del bucket 'otro'. Salida: out/secciones-escaneo.csv
"""
import csv, json, os, struct, sys
from collections import defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")

sys.path.insert(0, HERE)
from probe_texto import classify_schema, fam_of  # noqa: E402


def parse_secciones(blob):
    """Devuelve dict con N, tapas, secciones [(ini, fin)] o None si no cuadra."""
    n = len(blob)
    if n < 12:
        return None
    N, hdr = struct.unpack_from("<II", blob, 0)
    if hdr != 4 + 8 * N or N < 1 or hdr + 4 > n:
        return None
    tam = []
    fin = []
    for k in range(N - 1):
        s_, e_ = struct.unpack_from("<II", blob, 8 + 8 * k)
        tam.append(s_)
        fin.append(e_)
    tam.append(struct.unpack_from("<I", blob, 8 + 8 * (N - 1))[0])
    # base: los fines tienen que ser hdr + suma acumulada
    acc = hdr
    for k in range(N - 1):
        acc += tam[k]
        if acc != fin[k]:
            return None
    acc += tam[-1]
    if acc != n:
        return None
    secs = []
    p = hdr
    for t in tam:
        secs.append((p, p + t))
        p += t
    return {"N": N, "hdr": hdr, "secciones": secs}


def main():
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
           if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    rows = []
    otros = 0
    for i in unk:
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        if not blob:
            continue
        if classify_schema(i, blob) != "otro":
            continue
        otros += 1
        sec = parse_secciones(blob)
        if sec is not None:
            rows.append({"id": i, "fam": fam_of(blob), "raw": e.raw_size, "flag": e.flag,
                         "N": sec["N"], "hdr": sec["hdr"],
                         "secciones": ";".join("%d" % (b - a) for a, b in sec["secciones"])})
    print("bucket otro:", otros, "| contenedor de secciones:", len(rows),
          "| bytes:", sum(r["raw"] for r in rows),
          "| familias:", len(set(r["fam"] for r in rows)))
    with open(os.path.join(OUT, "secciones-escaneo.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    fams = defaultdict(list)
    for r in rows:
        fams[r["fam"]].append(r)
    for f, rs in sorted(fams.items(), key=lambda kv: -sum(x["raw"] for x in kv[1]))[:40]:
        Ns = sorted(set(r["N"] for r in rs))
        print("%-14s n=%-4d bytes=%-9d N=%s..%s" % (f, len(rs), sum(x["raw"] for x in rs),
                                                   Ns[0], Ns[-1]))


if __name__ == "__main__":
    main()
