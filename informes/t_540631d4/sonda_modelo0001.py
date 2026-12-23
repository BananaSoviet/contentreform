#!/usr/bin/env python3
"""t_540631d4 — comprueba el modelo [u16 c1][u16 ver] + c1*10B + N*u32 + M + M*6B.

Sobre todas las entradas sin lector de las categorias clase 0x0001xxxx y
u32 0x33 (hex:33000000). Escribe out/modelo0001.json y resume.
"""
import csv, json, os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import ROMFS

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))


def intentar(b):
    """Devuelve dict con el parseo si cuadra exacto, o motivo de fallo."""
    n = len(b)
    if n < 4:
        return {"ok": False, "motivo": "corto"}
    c1, ver = struct.unpack_from("<HH", b, 0)
    base = 4 + 10 * c1
    if base > n:
        return {"ok": False, "motivo": "c1=%d no cabe" % c1}
    # registros de 10 B: (u8 a, u8 b, u16 c, u32 d, u16 e)
    reg10 = [struct.unpack_from("<BBHIH", b, 4 + 10 * k) for k in range(c1)]
    e_nz = sum(1 for r in reg10 if r[4] != 0)
    # N u32 + M (u32) + M*6 = n - base  -> busca k = n\u00ba de u32 del array
    resto = n - base
    # k tal que (resto - 4*k) % 6 == 0 y M = v[k-1] == (resto-4*k)/6
    cands = []
    for k in range(1, resto // 4 + 1):
        r2 = resto - 4 * k
        if r2 < 0:
            break
        if r2 % 6:
            continue
        M = r2 // 6
        if M <= 0:
            continue
        v = struct.unpack_from("<I", b, base + 4 * (k - 1))[0]
        if v == M:
            cands.append((k, M))
    if len(cands) != 1:
        return {"ok": False, "motivo": "candidatos=%d" % len(cands)}
    k, M = cands[0]
    arr = [struct.unpack_from("<I", b, base + 4 * j)[0] for j in range(k - 1)]
    creciente = all(arr[j] < arr[j + 1] for j in range(len(arr) - 1)) if len(arr) > 1 else True
    if arr and not (arr[0] == 0):
        creciente = False
    recs6 = [struct.unpack_from("<HHH", b, base + 4 * k + 6 * j) for j in range(M)]
    return {
        "ok": True, "c1": c1, "ver": ver, "e_nz": e_nz, "k": k, "M": M,
        "arr_creciente": creciente, "arr": arr if k < 40 else None,
    }


def main():
    for cat in ("clase 0x0001xxxx", "u32 0x33 (hex:33000000)"):
        ids = [int(r["id"]) for r in filas if r["cat"] == cat]
        blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}
        ok = 0
        fallos = Counter()
        versiones = Counter()
        e_nz = 0
        crec = 0
        res = {}
        for i in ids:
            r = intentar(blobs[i])
            if r["ok"]:
                ok += 1
                versiones[r["ver"]] += 1
                if r["e_nz"]:
                    e_nz += 1
                if r["arr_creciente"]:
                    crec += 1
                res[i] = {kk: r[kk] for kk in ("c1", "ver", "k", "M", "e_nz", "arr_creciente")}
            else:
                fallos[r["motivo"].split("=")[0]] += 1
        print("== %s: %d / %d cuadran | versiones=%s | e_nz=%d | array creciente=%d | fallos=%s" % (
            cat, ok, len(ids), dict(versiones), e_nz, crec, dict(fallos.most_common(8))))
        json.dump(res, open(os.path.join(OUT, "modelo0001-%s.json" % cat.split()[0]), "w"), indent=0)


if __name__ == "__main__":
    main()
