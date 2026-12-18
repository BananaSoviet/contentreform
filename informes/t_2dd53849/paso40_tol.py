#!/usr/bin/env python3
"""paso40: lector tolerante de `kidsobjdb` con ancho de valor por `kind`.

El lector del repo exige 4 B por valor y se para en la base
`0x2943e4da.fdata[19]` (registro 752, size 141). Aqui se infiere el ancho de
cada `kind` de la propia aritmetica del registro y se recorre entero, para ver
donde caen los name_hash de `g1m`/`mtl` que el barrido en crudo encontro.

Solo lectura. Uso: PKP_ROMFS=<romfs> python informes/t_2dd53849/paso40_tol.py
"""
from __future__ import annotations

import json
import os
import struct
import sys
from collections import Counter

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)

from pokopia import fdata, objdb  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
_HDR = struct.Struct("<8sIIII")
_PAR = struct.Struct("<III")
ANCHOS = (1, 2, 4, 8)


def recorrer(blob: bytes, anchos: dict,
             reanudar: bool = False) -> tuple[list, dict, str | None]:
    """Devuelve (registros, anchos_aprendidos, error_o_None).

    Cada registro: (offset, size, id, type_hash, pares) con pares
    (kind, n_values, hash, valores). Con `reanudar=True`, cuando un registro no
    cuadra se salta a la siguiente firma `IDOK0000` y sigue (para no perder el
    resto de la base); el error se devuelve igualmente.
    """
    anchos = dict(anchos)
    total = len(blob)
    magic, header_size, rec_hdr, declared = objdb._HEADER.unpack_from(blob, 0)
    if magic != objdb.FILE_MAGIC:
        return [], anchos, "no es _DOK0000"
    pos = header_size
    hechos = 0
    registros = []
    avisos = []
    while pos < total:
        if pos + rec_hdr > total:
            aviso = "cabera cortada en 0x%x" % pos
            if not reanudar:
                return registros, anchos, aviso
            avisos.append(aviso)
            break
        m, size, ident, th, np = _HDR.unpack_from(blob, pos)
        if m != objdb.RECORD_MAGIC:
            aviso = "registro %d en 0x%x: magica %r" % (hechos, pos, bytes(m))
            if not reanudar:
                return registros, anchos, aviso
            nxt = blob.find(objdb.RECORD_MAGIC, pos + 1)
            if nxt == -1:
                avisos.append(aviso)
                break
            avisos.append(aviso)
            pos = nxt
            continue
        if size < rec_hdr or pos + size > total:
            aviso = "registro %d en 0x%x: size %d" % (hechos, pos, size)
            if not reanudar:
                return registros, anchos, aviso
            nxt = blob.find(objdb.RECORD_MAGIC, pos + 1)
            if nxt == -1:
                avisos.append(aviso)
                break
            avisos.append(aviso)
            pos = nxt
            continue
        pares = []
        base = pos + rec_hdr
        for i in range(np):
            k, nv, h = _PAR.unpack_from(blob, base + 12 * i)
            pares.append([k, nv, h])
        cola = size - rec_hdr - 12 * np
        if cola < 0:
            aviso = "registro %d: %d pares no caben" % (hechos, np)
            if not reanudar:
                return registros, anchos, aviso
            nxt = blob.find(objdb.RECORD_MAGIC, pos + 1)
            avisos.append(aviso)
            pos = nxt if nxt != -1 else total
            continue
        # ancho por kind: conocido, o se infiere si solo falta uno
        pendientes = [k for k, nv, _ in pares if k not in anchos and nv > 0]
        conocido = sum(nv * anchos[k] for k, nv, _ in pares if k in anchos)
        if pendientes:
            if len(set(pendientes)) != 1:
                aviso = "registro %d: kinds sin ancho %s" % (
                    hechos, sorted(set(pendientes)))
                if not reanudar:
                    return registros, anchos, aviso
                nxt = blob.find(objdb.RECORD_MAGIC, pos + 1)
                avisos.append(aviso)
                pos = nxt if nxt != -1 else total
                continue
            k = pendientes[0]
            nv = sum(n for kk, n, _ in pares if kk == k)
            if (cola - conocido) % nv or (cola - conocido) // nv not in ANCHOS:
                aviso = "registro %d: no cierra kind %d" % (hechos, k)
                if not reanudar:
                    return registros, anchos, aviso
                nxt = blob.find(objdb.RECORD_MAGIC, pos + 1)
                avisos.append(aviso)
                pos = nxt if nxt != -1 else total
                continue
            anchos[k] = (cola - conocido) // nv
        elif conocido != cola and not any(nv == 0 and k not in anchos
                                          for k, nv, _ in pares):
            aviso = ("registro %d (id %d): cola %d != %d con anchos %s" % (
                hechos, ident, cola, conocido, anchos))
            if not reanudar:
                return registros, anchos, aviso
            nxt = blob.find(objdb.RECORD_MAGIC, pos + 1)
            avisos.append(aviso)
            pos = nxt if nxt != -1 else total
            continue
        # leer valores
        carga = pos + rec_hdr + 12 * np
        for par in pares:
            k, nv, _ = par
            if nv == 0:
                par.append(())
                continue
            ancho = anchos[k]
            fmt = {1: "B", 2: "H", 4: "I", 8: "Q"}[ancho]
            par.append(struct.unpack_from("<%d%s" % (nv, fmt), blob, carga)
                       if nv else ())
            carga += nv * ancho
        registros.append((pos, size, ident, th, [tuple(p) for p in pares]))
        pos += size
        hechos += 1
    if hechos != declared:
        aviso = "declara %d y hay %d" % (declared, hechos)
        if not reanudar:
            return registros, anchos, aviso
        avisos.append(aviso)
    if avisos:
        return registros, anchos, "%d saltos: %s" % (len(avisos), avisos[0])
    return registros, anchos, None


def main() -> int:
    raiz = os.environ["PKP_ROMFS"]
    with open(os.path.join(AQUI, "indice.json"), encoding="utf-8") as fh:
        indice = json.load(fh)
    g1m = {int(h, 16) for h in indice["g1m"]["hashes"]}
    mtl = {int(h, 16) for h in indice["mtl"]["hashes"]}

    ruta = None
    for cand in fdata.find_fdata(raiz):
        if os.path.basename(cand) == "0x2943e4da.fdata":
            ruta = cand
            break
    assert ruta is not None, "no encontrado 0x2943e4da.fdata"
    entrada = None
    for i, e in enumerate(fdata.iter_entries(ruta)):
        if i == 19 and e.type_ktid == objdb.KIDSOBJDB_KTID:
            entrada = e
    assert entrada is not None
    blob = fdata.read_entry_from(ruta, entrada)
    print("payload %d B" % len(blob))

    regs, anchos, err = recorrer(blob, {5: 4})
    print("registros leidos: %d / error: %s" % (len(regs), err))
    print("anchos por kind: %s" % anchos)
    kinds = Counter(p[0] for r in regs for p in r[4])
    print("pares por kind: %s" % dict(kinds))
    print("type_hash distintos: %d" % len({r[3] for r in regs}))

    # donde caen los hashes g1m/mtl
    hits = []
    for pos, size, ident, th, pares in regs:
        if th in g1m or th in mtl:
            hits.append(("type_hash", pos, ident, th))
        if ident in g1m or ident in mtl:
            hits.append(("id", pos, ident, th))
        for p in pares:
            k, nv, h, vals = p
            if h in g1m or h in mtl:
                hits.append(("par.hash", pos, ident, h))
            for v in vals:
                if v in g1m or v in mtl:
                    hits.append(("valor", pos, ident, v))
    print("hits g1m/mtl dentro de registros: %d" % len(hits))
    for h in hits[:15]:
        print("   %s registro en 0x%x id %d valor 0x%08x" % h)

    # ¿siguen habiendo hits en crudo fuera de los registros leidos?
    cubierto = (sum(r[1] for r in regs)
                + objdb._HEADER.unpack_from(blob, 0)[1] if regs else 0)
    print("bytes cubiertos: %d / %d" % (cubierto, len(blob)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
