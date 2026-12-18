#!/usr/bin/env python3
"""H0 · Medición 1 — censo de atributos del disco. SOLO LECTURA.

Lee el contenedor por su ruta (PKP_ROMFS) y enumera, para cada fila de disco de
#983, sus atributos y la cadena completa hasta el audio:

  #983[fila] +34 u16 nameIndex -> id_texto = nameIndex+3 -> #4650 (ES, slot 6*(id-4))
  #983[fila] +39 u8  ordinal   -> #486[ordinal] (3 ids de version)
  #19[id_version]              -> cue_id / duracion_s / bucle_s / flags

No imprime texto del juego: solo sha256 (12 hex) y longitud. Escribe un JSON con
digests en --json (fuera del repo, p. ej. build/t_H0-PRUEBA-D/).

Uso: python censo_atributos.py [--romfs PKP_ROMFS] [--json RUTA]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys

ALIGN = 128
LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
# 10 discos estaticos, nombres en ingles de la fuente web (ya publicada en el repo)
ESTATICOS_WEB = (
    "Pokemon Center", "Title Screen", "Rocket Hideout", "The S.S. Anne",
    "Vermilion City Theme", "Caves of Mt. Moon", "Pewter City Theme",
    "Game Corner", "Pokemon Gym", "Silph Co.",
)


def read_index(path):
    raw = open(path, "rb").read()
    return [struct.unpack_from("<qqqq", raw, i * 32) for i in range(len(raw) // 32)]


def unpack(data, rec, eid=-1):
    off, raw_size, packed_size, flag = rec
    if packed_size == 0:
        return b""
    slot = data[off:off + packed_size]
    if flag == 0:
        return slot
    block_size, n_blocks, hdr_raw = struct.unpack_from("<III", slot, 0)
    assert hdr_raw == raw_size and n_blocks == -(-raw_size // block_size), eid
    pos = (12 + 4 * n_blocks + ALIGN - 1) & ~(ALIGN - 1)
    out = []
    for b in range(n_blocks):
        size = struct.unpack_from("<I", slot, 12 + 4 * b)[0]
        want = min(block_size, raw_size - b * block_size)
        chunk = slot[pos:pos + size]
        payload = None
        import zlib
        if len(chunk) >= 4 and struct.unpack_from("<I", chunk, 0)[0] == len(chunk) - 4:
            obj = zlib.decompressobj()
            try:
                payload = obj.decompress(chunk[4:]) + obj.flush()
            except zlib.error:
                payload = None
        if payload is None and len(chunk) == want:
            payload = chunk
        assert payload is not None and len(payload) == want, (eid, b)
        out.append(payload)
        pos = (pos + size + ALIGN - 1) & ~(ALIGN - 1)
    return b"".join(out)


def dig(val: bytes) -> str:
    return hashlib.sha256(val).hexdigest()[:12]


def pool_slots(blob: bytes, count: int, stride: int, sep: int, terminated: bool):
    """Devuelve la lista de cadenas del pool (terminadas en NUL o contiguas)."""
    pool = 64 + stride * count + sep
    if terminated:
        while pool < len(blob) and blob[pool] == 0:
            pool += 1
        out = []
        p = pool
        while p < len(blob):
            q = blob.find(0, p)
            if q < 0:
                break
            out.append(blob[p:q])
            p = q + 1
        return out, pool
    # descripciones: count cadenas contiguas, sin terminated
    out = []
    p = pool
    for _ in range(count):
        q = blob.find(0, p)
        if q < 0:
            break
        out.append(blob[p:q])
        p = q + 1
    return out, pool


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", default=None)
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    rom = args.romfs or os.environ.get("PKP_ROMFS", "")
    if not rom:
        print("falta PKP_ROMFS")
        return 2
    idx = read_index(os.path.join(rom, "LI_C0_R.IDX"))
    with open(os.path.join(rom, "LD_C0_R.BIN"), "rb") as fh:
        data = fh.read()
    blob = lambda e: unpack(data, idx[e], e)

    items = blob(983)
    icount, iver = struct.unpack_from("<II", items, 0)
    link = blob(486)
    lcount, lver = struct.unpack_from("<II", link, 0)
    cue = blob(19)
    ccount, cver = struct.unpack_from("<II", cue, 0)

    print("=== CENSO DE ATRIBUTOS DEL DISCO (solo lectura) ===")
    print("index entradas: %d ; bin bytes: %d" % (len(idx), len(data)))
    print("#983   : %d B = 64 + %d x 68 + %d ; count=%d version=%d"
          % (len(items), icount, len(items) - 64 - icount * 68, icount, iver))
    print("#486   : %d B = 64 + %d x 12 + %d ; count=%d version=%d"
          % (len(link), lcount, len(link) - 64 - lcount * 12, lcount, lver))
    print("#19    : %d B = 64 + %d x 12 + %d ; count=%d version=%d"
          % (len(cue), ccount, len(cue) - 64 - ccount * 12, ccount, cver))

    names_es = blob(4650)
    ncount, nver = struct.unpack_from("<II", names_es, 0)
    nslots, npool = pool_slots(names_es, ncount, 32, 6, True)
    print("#4650  : count=%d version=%d pool_start=%d slots=%d (ES)"
          % (ncount, nver, npool, len(nslots)))
    desc_idx = 4636 + LANGS.index("es")
    desc_es = blob(desc_idx)
    dcount, dver = struct.unpack_from("<II", desc_es, 0)
    dslots, dpool = pool_slots(desc_es, dcount, 8, 0, False)
    print("#%d  : count=%d version=%d pool_start=%d cadenas=%d (ES descripciones, 8 B/fila)"
          % (desc_idx, dcount, dver, dpool, len(dslots)))

    def name_of(text_id):
        k = 6 * (text_id - 4)
        return nslots[k] if 0 <= k < len(nslots) else b""

    def desc_of(text_id):
        # candidato: mismo id de texto; el mapeo objeto->descripcion NO esta demostrado
        return dslots[text_id] if 0 <= text_id < len(dslots) else b""

    discos = []
    libres = []
    for r in range(icount):
        row = items[64 + 68 * r:64 + (r + 1) * 68]
        ni = struct.unpack_from("<H", row, 34)[0]
        tid = ni + 3
        nm = name_of(tid)
        if b"\xe2\x99\xaa" in nm:  # U+266A
            ordv = row[39]
            link_row = link[64 + 12 * ordv:64 + 12 * (ordv + 1)] if ordv < lcount else b""
            ids = struct.unpack_from("<HHH", link_row, 0) if len(link_row) == 12 else (0, 0, 0)
            pistas = []
            for v in ids:
                if 0 < v < ccount:
                    cid, dur, loop, flags = struct.unpack_from("<IHHI", cue, 64 + 12 * v)
                    pistas.append({"fila19": v, "cue_sha12": dig(struct.pack("<I", cid)),
                                   "dur_s": dur, "bucle_s": loop, "flags": flags})
            discos.append({
                "fila": r, "nameIndex": ni, "id_texto": tid,
                "nombre_sha12": dig(nm), "nombre_len": len(nm),
                "desc_sha12": dig(desc_of(tid)), "desc_len": len(desc_of(tid)),
                "ord": ordv, "p38": struct.unpack_from("<H", row, 38)[0],
                "clase": [row[42], row[43]],
                "ref_a": struct.unpack_from("<H", row, 12)[0],
                "row_sha12": dig(row),
                "versiones": list(ids), "pistas": pistas,
            })
        if row[42] == 0:
            libres.append(r)

    print()
    print("discos con U+266A en #4650 ES: %d" % len(discos))
    print("filas libres en #983 (+42==0): %d ; primeras: %s" % (len(libres), libres[:8]))
    ords = sorted(d["ord"] for d in discos)
    filas = sorted(d["fila"] for d in discos)
    print("ordinales #486: %s ... %s (distintos %d)" % (ords[0], ords[-1], len(set(ords))))
    print("filas #983   : %s ... %s" % (filas[0], filas[-1]))
    nv = {}
    for d in discos:
        nv[len([v for v in d["versiones"] if v])] = nv.get(len([v for v in d["versiones"] if v]), 0) + 1
    print("numero de versiones (cuantos u16 no nulos en #486): %s" % sorted(nv.items()))
    ids19 = sorted({p["fila19"] for d in discos for p in d["pistas"]})
    print("filas de #19 referenciadas por discos: %d ; rango %d..%d ; contiguas=%s"
          % (len(ids19), ids19[0], ids19[-1], ids19 == list(range(ids19[0], ids19[-1] + 1))))

    print()
    print("--- censo por disco (sin texto del juego) ---")
    print("fila  nameIdx idTexto ord  +38   clase  nSHA12(len)  dSHA12(len)  versiones        dur/bucle/flags")
    for d in discos:
        ver = ",".join(str(v) for v in d["versiones"] if v) or "-"
        pist = ";".join("%d:%d/%d/%d" % (p["fila19"], p["dur_s"], p["bucle_s"], p["flags"])
                        for p in d["pistas"]) or "-"
        print("%-5d %-7d %-6d %-3d  %-4d  %s  %s(%d)  %s(%d)  %-15s %s"
              % (d["fila"], d["nameIndex"], d["id_texto"], d["ord"], d["p38"],
                 "/".join(str(x) for x in d["clase"]),
                 d["nombre_sha12"], d["nombre_len"],
                 d["desc_sha12"], d["desc_len"], ver, pist))

    # --- los 10 discos estaticos (fuente web) contra #4646 EN -------------
    print()
    print("--- 10 discos estaticos (fuente web) buscados en #4646 EN ---")
    names_en = blob(4646)
    ec, _ = struct.unpack_from("<II", names_en, 0)
    eslots, _ = pool_slots(names_en, ec, 32, 6, True)
    by_name = {}
    for tid in range(4, ec + 4):
        s = eslots[6 * (tid - 4)] if 6 * (tid - 4) < len(eslots) else b""
        if s:
            by_name.setdefault(s.lower(), []).append(tid)
    disc_ids = {d["id_texto"]: d["fila"] for d in discos}
    est = []
    for label in ESTATICOS_WEB:
        key = label.replace(".", "").lower().encode()
        hits = set()
        for s, tids in by_name.items():
            if key in s:
                hits.update(tids)
        en = sorted(hits)
        filas = sorted(disc_ids[t] for t in hits if t in disc_ids)
        est.append({"fuente_web": label, "ids_texto_EN": en,
                    "filas_983": filas,
                    "row_sha12": [next(d["row_sha12"] for d in discos if d["fila"] == f)
                                  for f in filas]})
        print("%-24s -> ids EN %-14s -> filas #983 %s" %
              (label, en or "NINGUNO", filas or "NINGUNO"))

    out = {
        "censo": {"983": [len(items), icount, iver], "486": [len(link), lcount, lver],
                  "19": [len(cue), ccount, cver], "4650": [ncount, nver, npool],
                  str(desc_idx): [dcount, dver, dpool]},
        "discos": discos, "filas_libres": libres, "estaticos_web": est,
    }
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)) or ".", exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
        print("\nJSON -> %s" % args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
