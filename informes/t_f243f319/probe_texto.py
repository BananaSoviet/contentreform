#!/usr/bin/env python3
"""t_f243f319 — buscador de estructura 'tabla con pool de texto' en el bucket 'otro' (3.0.0, solo lectura).

Regla de puntero medida (la misma de textpool y de los registros de 32 B):
    destino = posicion_del_campo_int32 + valor
    pool arranca en 64 + count*stride; cada fila tiene nptrs int32 relativos
    seguidos de campos de flags; las cadenas son UTF-8 terminadas en NUL y
    contiguas en el pool (la unica holgura es la cola final del payload).

Prueba todas las variantes (stride, nptrs) por entrada y escribe:
    out/texto-escaneo.csv   (una fila por entrada con variante valida)
"""
import csv, json, os, struct, sys, time
from collections import defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")
STRIDES = list(range(1, 257))
os.makedirs(OUT, exist_ok=True)


def fam_of(blob):
    h8 = blob[:8]
    if len(h8) >= 8 and all(32 <= c < 127 for c in h8):
        return h8.decode("ascii")
    p4 = h8[:4]
    if len(p4) >= 4 and all(32 <= c < 127 for c in p4):
        return "ascii4:%s" % p4.decode("ascii")
    return "hex:" + p4.hex()


def classify_schema(i, blob):
    """Mismo clasificador de probe_esquemas.py (t_50aebb94); devuelve 'otro' o el esquema."""
    from pokopia.tables import textpool
    n = len(blob)
    if blob[:4] == b"GT1G":
        return "g1t"
    if n <= 4_000_000:
        try:
            if textpool.es_tabla(blob, i) is not None:
                return "textpool"
        except Exception:
            pass
    if n >= 8:
        c0, c1 = struct.unpack_from("<II", blob, 0)
        if c0 == 1 and 8 + 8 * c1 == n:
            return "pares_01000000"
        if n >= 64 and 1 <= c0 <= 20000 and c1 in (0, 1, 2, 3) and not any(blob[8:64]):
            for s in STRIDES:
                if 64 + c0 * s == n or 64 + c0 * s + 4 == n:
                    return "records64"
    return "otro"


def prueba_texto(blob):
    """Devuelve lista de variantes (stride, nptrs, cola, no_vacias, filas_ok) validas.

    Valida sobre TODAS las filas: cada puntero cae en el inicio de una cadena
    contigua (permitiendo cadenas vacias), UTF-8 estricto, y la cola final
    queda sin explicar (se mide).
    """
    n = len(blob)
    if n < 64 or any(blob[8:64]):
        return []
    count, version = struct.unpack_from("<II", blob, 0)
    if not 1 <= count <= 4_000_000 or version not in (0, 1, 2, 3):
        return []
    res = []
    for stride in range(4, 65, 4):
        pool_start = 64 + count * stride
        if pool_start > n:
            break
        maxptrs = min(stride // 4, 8)
        for nptrs in range(1, maxptrs + 1):
            pool = blob[pool_start:]
            ok = True
            pos = 0
            no_vacias = 0
            for r in range(count):
                base = 64 + r * stride
                for j in range(nptrs):
                    v = struct.unpack_from("<I", blob, base + 4 * j)[0]
                    tgt = base + 4 * j + v - pool_start
                    if tgt != pos:
                        ok = False
                        break
                    fin = pool.find(b"\x00", pos)
                    if fin < 0:
                        ok = False
                        break
                    try:
                        pool[pos:fin].decode("utf-8")
                    except UnicodeDecodeError:
                        ok = False
                        break
                    if fin > pos:
                        no_vacias += 1
                    pos = fin + 1
                if not ok:
                    break
            if ok:
                res.append({"stride": stride, "nptrs": nptrs, "count": count,
                            "version": version, "cola": len(pool) - pos,
                            "no_vacias": no_vacias, "pool": len(pool)})
    return res


def main():
    t0 = time.time()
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
        variantes = prueba_texto(blob)
        if variantes:
            # preferir la de mas punteros / mayor no_vacias
            v = sorted(variantes, key=lambda x: (-x["nptrs"], -x["no_vacias"]))[0]
            rows.append({"id": i, "fam": fam_of(blob), "raw": e.raw_size, "flag": e.flag,
                         **v})
    print("bucket otro:", otros, "| con esquema texto:", len(rows),
          "| bytes:", sum(r["raw"] for r in rows),
          "| familias:", len(set(r["fam"] for r in rows)), "| elapsed", round(time.time() - t0, 1))
    with open(os.path.join(OUT, "texto-escaneo.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    fams = defaultdict(list)
    for r in rows:
        fams[r["fam"]].append(r)
    for f, rs in sorted(fams.items(), key=lambda kv: -sum(x["raw"] for x in kv[1]))[:45]:
        g = defaultdict(int)
        for r in rs:
            g[(r["stride"], r["nptrs"], r["version"])] += 1
        print("%-14s n=%-4d bytes=%-9d formas=%s cola_max=%d novac=%d" % (
            f, len(rs), sum(x["raw"] for x in rs), dict(g), max(x["cola"] for x in rs),
            sum(x["no_vacias"] for x in rs)))


if __name__ == "__main__":
    main()
