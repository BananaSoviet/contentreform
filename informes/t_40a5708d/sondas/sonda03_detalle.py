# -*- coding: utf-8 -*-
"""t_40a5708d — sonda 3: semantica de duracion_s, bucle_s y flags de #23/#19.

Cruza cada fila no nula de #23 (3.0.0) y #19 (2.0.1a) con la cabecera del
stream cuyo `sound_id` es su `cue_id` (mapas de sonda02) y comprueba:
  * duracion_s frente a num_samples/hz (round/ceil/floor)
  * bucle_s frente a loop_start/hz, region/hz y (loop_start+region)/hz
  * reparto de flags por lista A/B/C de #537 y por grupo +42 del disco
  * filas con cue_id cero y flags no estandar, y fila 594
Solo lectura. Imprime tablas y deja `cruce23.json` junto a la sonda.
"""
from __future__ import annotations

import collections
import json
import math
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import read_container, unpack_entry  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
R2 = "C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs"


def g(romfs, entry):
    idx, bin_data = read_container(os.path.join(romfs, "LI_C0_R.IDX"),
                                   os.path.join(romfs, "LD_C0_R.BIN"))
    return unpack_entry(bin_data, idx[entry], index=entry)


def filas(blob, stride, count, off=64):
    return [blob[off + stride * i:off + stride * (i + 1)] for i in range(count)]


def u16(r, o):
    return struct.unpack_from("<H", r, o)[0]


def u32(r, o):
    return struct.unpack_from("<I", r, o)[0]


def u8(r, o):
    return r[o]


def analizar(base, tabla_entry, mapfile, cuesfile):
    print("\n################ base", base)
    m = {int(k): v for k, v in json.load(open(os.path.join(AQUI, mapfile))).items()}
    cs = json.load(open(os.path.join(AQUI, cuesfile)))
    romfs = R3 if base == "300" else R2

    def stream(cid):
        """Devuelve la cabecera real del stream (srst si existe, si no srsa con hz)."""
        hs = m.get(cid) or []
        srst = [h for h in hs if h["origen"] == "srst"]
        if srst:
            return srst[0]
        for h in hs:
            if h["hz"]:
                return h
        return None

    print("== duracion_s / bucle_s contra la cabecera del stream ==")
    dur_c = collections.Counter()
    buc_c = collections.Counter()
    buc_c0 = collections.Counter()
    ejemplos = []
    por_flag = collections.defaultdict(lambda: {"n": 0, "hallados": 0, "dur_ok": 0,
                                                 "buc_ok": 0, "sin_bucle": 0, "bucle0": 0})
    for f in cs:
        if f["cue_id"] == 0:
            continue
        h = stream(f["cue_id"])
        fl = f["flags"]
        st = por_flag[fl]
        st["n"] += 1
        if not h:
            continue
        st["hallados"] += 1
        hz = h["hz"]
        real = h["muestras"] / hz
        if f["dur"] == round(real):
            dur_c["round"] += 1
            st["dur_ok"] += 1
        elif f["dur"] == math.ceil(real):
            dur_c["ceil"] += 1
        elif f["dur"] == math.floor(real):
            dur_c["floor"] += 1
        else:
            dur_c["NINGUNO"] += 1
            if len(ejemplos) < 12:
                ejemplos.append(("dur", f, h, real))
        if h["bucle"] < 0:
            buc_c0["stream_sin_bucle(tabla=%d)" % f["bucle"]] += 1
            st["sin_bucle"] += 1
            continue
        bs = h["bucle"] / hz
        reg = h["region"] / hz if h["region"] is not None and h["region"] >= 0 else None
        fin = (h["bucle"] + h["region"]) / hz if reg is not None else None
        if f["bucle"] == 0:
            buc_c0["tabla=0"] += 1
            st["bucle0"] += 1
        if f["bucle"] == round(bs):
            buc_c["loop_start round"] += 1
            st["buc_ok"] += 1
        elif f["bucle"] == math.floor(bs):
            buc_c["loop_start floor"] += 1
        elif f["bucle"] == math.ceil(bs):
            buc_c["loop_start ceil"] += 1
        else:
            if reg is not None and f["bucle"] == round(reg):
                buc_c["region round"] += 1
            elif fin is not None and f["bucle"] == round(fin):
                buc_c["(start+region) round"] += 1
            else:
                buc_c["NINGUNO (start=%.2f reg=%s)" % (bs, reg)] += 1
                if len(ejemplos) < 24:
                    ejemplos.append(("buc", f, h, bs))
    print("   dur_s :", dict(dur_c))
    print("   bucle_s:", dict(buc_c))
    print("   bucle_s=0 / sin bucle:", dict(buc_c0))
    print("   por flags (n, hallados, dur_ok, buc_ok, sin_bucle, bucle0):")
    for fl, st in sorted(por_flag.items(), key=lambda kv: -kv[1]["n"])[:14]:
        print("     0x%05x: %s" % (fl, st))
    for e in ejemplos:
        tipo, f, h, x = e
        print("     [%s] fila %4d cue 0x%08x dur %3d buc %3d flags 0x%05x | %s %s hz %d muestras %d bucle %d region %s modo %s x=%.3f"
              % (tipo, f["fila"], f["cue_id"], f["dur"], f["bucle"], f["flags"],
                 h["origen"], h["hash"], h["hz"], h["muestras"], h["bucle"], h["region"],
                 h["modo"], x))

    # ---- referencias desde #537 (3.0.0) / #486 (2.0.1a)
    t537 = g(romfs, 537 if base == "300" else 486)
    stride = 24 if base == "300" else 12
    count = 201
    r537 = filas(t537, stride, count)
    r1097 = filas(g(romfs, 1097 if base == "300" else 983), 56, 6000 if base == "300" else 4600)
    disc = {i for i, r in enumerate(r1097) if u32(r, 20) == 48}
    grupo = {u8(r1097[i], 39): u8(r1097[i], 42) for i in disc}
    offs = [("A", 0), ("B", 6), ("C", 12)] if base == "300" else [("B", 0)]
    refs = collections.defaultdict(list)   # fila #23 -> [(ord, lista, ver)]
    usadas = collections.defaultdict(set)
    for i, r in enumerate(r537):
        if not any(r):
            continue
        for n, o in offs:
            for j in range(3):
                v = u16(r, o + 2 * j)
                if v:
                    refs[v].append((i, n, j))
                    usadas[(n, grupo.get(i))].add(v)
                    usadas[("_fila_" + n)].add(v)
    print("== referencias #%d -> #%s ==" % (537 if base == "300" else 486,
                                           23 if base == "300" else 19))
    print("   filas #23 referenciadas: %d ; total referencias: %d"
          % (len(refs), sum(len(v) for v in refs.values())))
    print("   por (lista, grupo del disco) -> filas distintas:",
          {k: len(v) for k, v in sorted(usadas.items(), key=lambda kv: str(kv[0]))})
    # flags de las filas referenciadas por (lista, grupo)
    tab = collections.defaultdict(collections.Counter)
    for v, lst in refs.items():
        f = cs[v]
        for i, n, j in lst:
            tab[(n, grupo.get(i))][f["flags"]] += 1
    print("   flags de la fila apuntada, por (lista, grupo):")
    for k in sorted(tab, key=lambda x: str(x)):
        print("     %-12s %s" % (str(k), dict(tab[k])))
    # filas no referenciadas
    no_ref = [f for f in cs if f["fila"] not in refs]
    print("   filas NO referenciadas: %d (cue_id=0: %d ; cue_id!=0: %d)"
          % (len(no_ref), sum(1 for f in no_ref if f["cue_id"] == 0),
             sum(1 for f in no_ref if f["cue_id"] != 0)))
    # filas con cue_id cero y flags != 0x100
    raras0 = [f for f in cs if f["cue_id"] == 0 and f["flags"] != 0x100]
    print("   filas cue_id=0 con flags != 0x100: %d -> %s"
          % (len(raras0), [(f["fila"], hex(f["flags"])) for f in raras0]))
    # fila 594 / analogas: filas referenciadas con dur 0
    zref = [v for v in sorted(refs) if cs[v]["dur"] == 0]
    print("   filas referenciadas con dur_s=0: %d -> %s"
          % (len(zref), [(v, hex(cs[v]["cue_id"]), hex(cs[v]["flags"]),
                          [h["hash"] + ":" + str(h["muestras"]) for h in (m.get(cs[v]["cue_id"]) or [])])
                         for v in zref[:10]]))
    # 22 ids no hallados en audio
    nohall = sorted({f["cue_id"] for f in cs if f["cue_id"] and f["cue_id"] not in m})
    print("   cue_id no hallados en audio: %d ids -> %s" % (len(nohall), [hex(x) for x in nohall]))
    json.dump({"refs": {str(k): v for k, v in refs.items()}},
              open(os.path.join(AQUI, "cruce_%s.json" % base), "w"))


def main():
    analizar("300", 23, "audio_map_300.json", "cues23.json")
    analizar("201a", 19, "audio_map_201a.json", "cues19.json")


if __name__ == "__main__":
    main()
