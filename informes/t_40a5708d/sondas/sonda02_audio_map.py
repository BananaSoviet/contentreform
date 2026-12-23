# -*- coding: utf-8 -*-
"""t_40a5708d — sonda 2: ¿es `cue_id` de #23/#19 un `sound_id` de banco/srst?

Solo lectura. Para cada base (3.0.0 y 2.0.1a) recorre:
  * los `.srst` de `motor_asset_re/KIDS_PLATFORM_OUNCE/data/*.file`
  * todos los `.fdata` de `motor_asset_re/KIDS_PLATFORM_OUNCE/` con entradas `srsa`
y anota cada `sound_id` con su origen y su cabecera (codec, canales, hz, muestras,
bucle, modo). Luego cruza con las filas no nulas de #23 (3.0.0) / #19 (2.0.1a).
Deja `audio_map_<base>.json` junto a la sonda.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata, snd, srst  # noqa: E402
from pokopia.container import read_container, unpack_entry  # noqa: E402
from pokopia.srst import entry_name_hash  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))

BASES = {
    "300": (r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs", 23),
    "201a": (r"C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs", 19),
}


def tabla(romfs, entry):
    idx, bin_data = read_container(os.path.join(romfs, "LI_C0_R.IDX"),
                                   os.path.join(romfs, "LD_C0_R.BIN"))
    blob = unpack_entry(bin_data, idx[entry], index=entry)
    count, version = struct.unpack_from("<II", blob, 0)
    filas = []
    for i in range(count):
        cid, dur, buc, fl = struct.unpack_from("<IHHI", blob, 64 + 12 * i)
        filas.append({"fila": i, "cue_id": cid, "dur": dur, "bucle": buc, "flags": fl})
    return filas


def indexar(romfs):
    mapa = {}
    carpeta = os.path.join(romfs, "motor_asset_re", "KIDS_PLATFORM_OUNCE")
    print("   srst de data/*.file:")
    for ruta in sorted(glob.glob(os.path.join(carpeta, "data", "*.file"))):
        try:
            s, data = srst.read(ruta)
            h = entry_name_hash(data)
        except Exception as exc:  # noqa: BLE001
            print("     %s: no es srst (%s)" % (os.path.basename(ruta), exc))
            continue
        print("     0x%08x pistas %4d payload %10d" % (h, len(s.tracks), s.payload_size))
        for t in s.tracks:
            mapa.setdefault(t.sound_id, []).append({
                "origen": "srst", "hash": "0x%08x" % h, "fichero": os.path.basename(ruta),
                "codec": t.codec, "ch": t.channels, "hz": t.sample_rate,
                "muestras": t.num_samples, "bucle": t.loop_start,
                "region": t.loop_region, "modo": t.bitrate_mode,
                "dur_exacta": t.num_samples / t.sample_rate if t.sample_rate else 0.0,
                "bucle_s_exacto": t.loop_region / t.sample_rate if t.sample_rate else 0.0,
            })
        del data
    print("   bancos srsa por .fdata:")
    for ruta in sorted(glob.glob(os.path.join(carpeta, "*.fdata"))):
        ents = [e for e in fdata.iter_entries(ruta) if e.type_name == "srsa"]
        if not ents:
            continue
        print("     %s: %d srsa" % (os.path.basename(ruta), len(ents)))
        for e in ents:
            payload = fdata.read_entry_from(ruta, e)
            b = snd.parse(payload)
            for s in b.streams:
                mapa.setdefault(s.sound_id, []).append({
                    "origen": "srsa", "hash": "0x%08x" % e.name_hash,
                    "fichero": os.path.basename(ruta),
                    "codec": s.codec, "ch": s.channels, "hz": s.sample_rate,
                    "muestras": s.num_samples, "bucle": s.loop_start,
                    "region": -1, "modo": snd.ka1a_bitrate_mode(payload, s) if s.codec == "ka1a" else None,
                    "codec_stream": s.codec,
                    "dur_exacta": s.num_samples / s.sample_rate if s.sample_rate else 0.0,
                    "bucle_s_exacto": ((s.num_samples - s.loop_start) / s.sample_rate
                                       if s.loop_start >= 0 and s.sample_rate else 0.0),
                })
            del payload
    return mapa


def cruzar(base, filas, mapa):
    nn = [f for f in filas if f["cue_id"] != 0]
    en_banco = [f for f in nn if f["cue_id"] in mapa]
    fuera = [f for f in nn if f["cue_id"] not in mapa]
    print("\n== base %s: filas no nulas %d, cue_id distintos %d"
          % (base, len(nn), len({f["cue_id"] for f in nn})))
    print("   cue_id hallados como sound_id: %d filas (%d ids) ; NO hallados: %d filas (%d ids)"
          % (len(en_banco), len({f["cue_id"] for f in en_banco}),
             len(fuera), len({f["cue_id"] for f in fuera})))
    orig = collections.Counter()
    for f in en_banco:
        for hit in mapa[f["cue_id"]]:
            orig[(hit["origen"], hit["hash"])] += 1
    print("   origenes (origen, hash) de los hallados:", dict(orig))
    # cobertura por rango de fila
    for nombre, lo, hi in (("0..299", 0, 300), ("300..618", 300, 619), ("619..1000", 619, 1001)):
        sub = [f for f in nn if lo <= f["fila"] < hi]
        hit = [f for f in sub if f["cue_id"] in mapa]
        print("   filas %-9s no nulas %3d  halladas %3d" % (nombre, len(sub), len(hit)))
    # comparativa dur/bucle contra la cabecera del stream (solo si hay 1 hit)
    print("   -- comparativa dur_s / bucle_s contra el stream (id con 1 solo origen) --")
    est_dur = collections.Counter()
    est_buc = collections.Counter()
    fallos = []
    import math
    for f in en_banco:
        hits = mapa[f["cue_id"]]
        if len(hits) != 1:
            continue
        h = hits[0]
        real = h["dur_exacta"]
        d = f["dur"]
        if d == 0:
            est_dur["tabla=0 (real %.1f s)" % real if False else "tabla=0"] += 1
        else:
            marcas = [n for n, v in (("round", round(real)), ("ceil", math.ceil(real)),
                                     ("floor", math.floor(real))) if d == v]
            if marcas:
                est_dur["+".join(marcas)] += 1
            else:
                est_dur["ninguno"] += 1
                fallos.append((f, h))
        b = f["bucle"]
        if h["bucle"] < 0:
            est_buc["stream_sin_bucle(tabla=%d)" % b] += 1
        else:
            bs = h["bucle_s_exacto"]
            marcas = [n for n, v in (("round", round(bs)), ("ceil", math.ceil(bs)),
                                     ("floor", math.floor(bs))) if b == v]
            if b == 0:
                est_buc["tabla=0 con stream_bucle>=0"] += 1
            elif marcas:
                est_buc["+".join(marcas)] += 1
            else:
                est_buc["ninguno"] += 1
                fallos.append((f, h))
    print("   dur:", dict(est_dur))
    print("   bucle:", dict(est_buc))
    print("   ejemplos de fallo dur/bucle (%d):" % len(fallos))
    for f, h in fallos[:16]:
        print("     fila %4d cue 0x%08x tabla dur %3d buc %3d flags 0x%05x | %s 0x%08x %s muestras %d hz %d dur %.3f bucle_start %d region %d modo %s"
              % (f["fila"], f["cue_id"], f["dur"], f["bucle"], f["flags"],
                 h["origen"], int(h["hash"], 16), h["codec"], h["muestras"], h["hz"],
                 h["dur_exacta"], h["bucle"], h["region"], h["modo"]))
    # reparto de flags por origen
    rep = collections.Counter()
    for f in en_banco:
        ors = tuple(sorted({(h["origen"], h["hash"]) for h in mapa[f["cue_id"]]}))
        rep[(f["flags"], ors)] += 1
    print("   flags x origen (top 12):")
    for k, v in rep.most_common(12):
        print("     %s -> %d" % (k, v))
    # filas no halladas por flags
    print("   no halladas: flags", dict(collections.Counter(f["flags"] for f in fuera)),
          " filas", [f["fila"] for f in fuera[:20]])
    return en_banco, fuera


def main():
    for base, (romfs, entry) in BASES.items():
        print("############ base", base)
        filas = tabla(romfs, entry)
        cache = os.path.join(AQUI, "audio_map_%s.json" % base)
        if os.path.exists(cache):
            mapa = {int(k): v for k, v in json.load(open(cache)).items()}
            print("   (mapa cacheado: %d sound_ids)" % len(mapa))
        else:
            mapa = indexar(romfs)
            json.dump({str(k): v for k, v in mapa.items()}, open(cache, "w"))
        cruzar(base, filas, mapa)


if __name__ == "__main__":
    main()
