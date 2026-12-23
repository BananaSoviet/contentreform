#!/usr/bin/env python3
"""sonda04_semantica_final.py - cierre de la semantica de #23 (3.0.0) y #19 (2.0.1a).

Lee los JSON ya volcados por sonda01/sonda02/sonda03 (no toca los dumps):
  cues23.json / cues19.json  filas de la tabla de cues (fila, cue_id, dur, bucle, flags, hex)
  audio_map_300.json / audio_map_201a.json  sound_id -> cabeceras de stream (srst + srsa)
  cruce_300.json / cruce_201a.json  fila de #23/#19 -> [(ordinal, lista, version)]
  nombres_streams_300.json  sound_id -> [banco, nombre del stream] (solo 3.0.0)

Imprime y deja en stdout (redirigido a evidencia/sonda04.txt):
  1. cue_id: fila -> stream hallado / no hallado, por banco(srst) y por familia (byte 1 de flags).
  2. duracion_s frente a num_samples/hz; bucle_s frente a loop_start/hz.
  3. flags: bytes b0..b3, reparto y relacion con el banco.
  4. filas referenciadas / ceros.
"""
from __future__ import annotations

import collections
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(os.path.dirname(HERE), "sondas")


def load(name):
    with open(os.path.join(S, name), encoding="utf-8") as fh:
        return json.load(fh)


def srst_of(amap, cid):
    hits = [h for h in amap.get(str(cid), amap.get(cid, [])) if h["origen"] == "srst" and h.get("hz")]
    return hits[0] if hits else None


def bytes_flags(v):
    return v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF, (v >> 24) & 0xFF


def analiza(base, cues_f, map_f, cruce_f, nombres_f=None):
    cues = load(cues_f)
    amap = {int(k): v for k, v in load(map_f).items()}
    refs = {int(k): v for k, v in load(cruce_f)["refs"].items()}
    nom = {int(k): v for k, v in load(nombres_f).items()} if nombres_f else {}
    print("=" * 78)
    print("BASE %s  filas %d  refs %d" % (base, len(cues), len(refs)))

    # ---------- 1. cue_id ----------
    print("\n## 1. cue_id -> stream")
    stats = collections.Counter()
    bank = collections.Counter()
    fam = collections.Counter()
    fam_by_bank = collections.defaultdict(collections.Counter)
    nom_ej = collections.defaultdict(list)
    nohall = []
    for r in cues:
        cid = r["cue_id"]; fl = r["flags"]
        if cid == 0:
            stats["cue_id=0"] += 1
            continue
        h = srst_of(amap, cid)
        if not h:
            stats["cue_id!=0 sin stream"] += 1
            nohall.append(r)
            continue
        stats["cue_id!=0 con stream"] += 1
        bank[h["hash"]] += 1
        b0, b1, b2, b3 = bytes_flags(fl)
        fam[b1] += 1
        fam_by_bank[h["hash"]][b1] += 1
        if cid in nom and len(nom_ej[nom[cid][1].split("_")[0]]) < 3:
            nom_ej[nom[cid][1].split("_")[0]].append(nom[cid][1])
    print(" estatus:", dict(stats))
    print(" por banco(srst):", {k: v for k, v in sorted(bank.items())})
    print(" por byte1(flags):", {hex(k): v for k, v in sorted(fam.items())})
    for h, c in sorted(fam_by_bank.items()):
        print("   banco %s -> byte1 %s" % (h, {hex(k): v for k, v in c.items()}))
    if nom:
        print(" nombres de stream por prefijo:", {k: v for k, v in nom_ej.items()})
    print(" sin stream: %d filas, %d ids" % (len(nohall), len({r['cue_id'] for r in nohall})))
    # bytes de flags de las filas sin stream
    nf = collections.Counter(bytes_flags(r["flags"])[:3] for r in nohall)
    print("   (b0,b1,b2) de las sin stream: %s" % (
        ", ".join("%s x%d" % (str(k), v) for k, v in sorted(nf.items())[:14]) + " ..."))

    # ---------- 2. duracion_s / bucle_s ----------
    print("\n## 2. duracion_s y bucle_s frente a la cabecera del stream (srst)")
    dcnt = collections.Counter()
    bcnt = collections.Counter()
    bzero = collections.Counter()
    texc = collections.defaultdict(list)
    for r in cues:
        cid = r["cue_id"]
        if cid == 0:
            continue
        h = srst_of(amap, cid)
        if not h:
            continue
        real = h["muestras"] / h["hz"]
        bs = h["bucle"] / h["hz"]
        d = r["dur"]; b = r["bucle"]
        # duracion_s
        if d == 0:
            dcnt["dur=0"] += 1
        elif d == round(real):
            dcnt["dur==round"] += 1
        elif d == math.floor(real):
            dcnt["dur==floor"] += 1
            texc["dur floor"].append((r["fila"], d, round(real, 2)))
        elif d == math.ceil(real):
            dcnt["dur==ceil"] += 1
            texc["dur ceil"].append((r["fila"], d, round(real, 2)))
        else:
            dcnt["dur otro"] += 1
            texc["dur otro"].append((r["fila"], d, round(real, 2)))
        # bucle_s
        if d == 0:
            if b != 0:
                bzero["dur=0 bucle!=0"] += 1
            elif bs < 0.5:
                bzero["dur=0 bucle=0 loop_start<0.5"] += 1
            else:
                bzero["dur=0 bucle=0 loop_start>=0.5"] += 1
            continue
        if b == round(bs):
            bcnt["bucle==round"] += 1
        elif b == math.floor(bs):
            bcnt["bucle==floor"] += 1
            texc["bucle floor"].append((r["fila"], b, round(bs, 2)))
        elif b == math.ceil(bs):
            bcnt["bucle==ceil"] += 1
            texc["bucle ceil"].append((r["fila"], b, round(bs, 2)))
        else:
            bcnt["bucle otro"] += 1
            texc["bucle otro"].append((r["fila"], b, round(bs, 2), r["flags"]))
    print(" dur (%d con stream):" % sum(dcnt.values()), dict(dcnt))
    print(" bucle (%d con dur>0):" % sum(bcnt.values()), dict(bcnt))
    print(" bucle en dur=0 (%d):" % sum(bzero.values()), dict(bzero))
    for k, v in texc.items():
        print("  exc %-10s n=%d: %s" % (k, len(v), v))

    # ---------- 3. flags ----------
    print("\n## 3. flags: bytes y reparto")
    fb = collections.Counter()
    for r in cues:
        if r["flags"]:
            fb[bytes_flags(r["flags"])] += 1
    print(" (b0,b1,b2,b3):", ", ".join("%s x%d" % (str(k), v) for k, v in sorted(fb.items())))
    print(" b3 != 0:", sum(v for k, v in fb.items() if k[3]))
    # flags por lista y grupo de disco (filas referenciadas)
    tg = collections.Counter()
    for fila, rr in refs.items():
        r = cues[fila]
        for ordinal, lista, ver in rr:
            tg[(lista, r["flags"], r["flags"] >> 8 & 0xFF)] += 1
    print(" (lista, flags, byte1) x filas referenciadas:")
    for k, v in sorted(tg.items()):
        print("   %s x%d" % (str(k), v))

    # ---------- 4. referencias ----------
    print("\n## 4. filas referenciadas / ceros")
    rcnt = collections.Counter()
    for r in cues:
        f = r["fila"]
        if r["cue_id"] == 0:
            rcnt["cero"] += 1
        elif f in refs:
            rcnt["referenciada"] += 1
        else:
            rcnt["no referenciada"] += 1
    print(" ", dict(rcnt))

    # ---------- 5. nombre del stream vs lista / version ----------
    if nom:
        import re
        print("\n## 5. nombre del stream frente a lista y version")
        cn = collections.Counter()
        vok = collections.Counter()
        for fila, rr in refs.items():
            n = nom.get(cues[fila]["cue_id"])
            if not n:
                continue
            for ordinal, lista, j in rr:
                nm = n[1]
                mm = re.search(r"_(\d\d)$", nm)
                vok[(lista, int(mm.group(1)) == j if mm else None)] += 1
                cn[(lista, re.sub(r"\d+", "N", nm))] += 1
        for k, v in sorted(cn.items()):
            print("  ", k, v)
        print("  sufijo _vv == version j:", dict(vok))
    return


def main():
    analiza("3.0.0", "cues23.json", "audio_map_300.json", "cruce_300.json", "nombres_streams_300.json")
    analiza("2.0.1a", "cues19.json", "audio_map_201a.json", "cruce_201a.json")


if __name__ == "__main__":
    main()
