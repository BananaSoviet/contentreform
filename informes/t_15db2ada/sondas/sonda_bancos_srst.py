#!/usr/bin/env python3
"""t_15db2ada sonda 2 — que hueco hay en TODOS los bancos srsa y que srst casa con cada uno.

Para cada srst de data/*.file: pistas, payload, bytes; para cada srsa de
0x05d525ae.fdata (y de los demas .fdata): streams, cuantos sound_id comparte con
cada srst, hueco a nivel 6 y 9 de su ranura. Solo lectura.
"""
from __future__ import annotations

import collections
import glob
import os
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata, snd, srst  # noqa: E402

ROMFS = os.environ.get("ROMFS", r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
BASE = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE")
SRST_DIR = os.path.join(BASE, "data")


def main():
    srsts = {}
    print("== srst de data/*.file ==")
    for ruta in sorted(glob.glob(os.path.join(SRST_DIR, "*.file"))):
        try:
            s, datos = srst.read(ruta)
        except Exception as exc:  # noqa: BLE001
            print("  %s: no es srst (%s)" % (os.path.basename(ruta), exc))
            continue
        h = srst.entry_name_hash(datos)
        srsts[h] = {t.sound_id for t in s.tracks}
        print("  0x%08x %-18s %12d B  pistas %4d  payload %d  audio_id 0x%08x  modo %s hz %s ch %s"
              % (h, os.path.basename(ruta), len(datos), len(s.tracks), s.payload_size, s.audio_id,
                 dict(collections.Counter(t.bitrate_mode for t in s.tracks)),
                 dict(collections.Counter(t.sample_rate for t in s.tracks)),
                 dict(collections.Counter(t.channels for t in s.tracks))))

    print("\n== bancos srsa de 0x05d525ae.fdata (430) ==")
    fd = os.path.join(BASE, "0x05d525ae.fdata")
    ents = [e for e in fdata.iter_entries(fd) if e.type_name == "srsa"]
    filas = []
    for e in ents:
        payload = fdata.read_entry_from(fd, e)
        b = snd.parse(payload)
        ids = {s.sound_id for s in b.streams}
        s6 = fdata.chunked_size(payload, level=6)
        s9 = fdata.chunked_size(payload, level=9)
        mejor = max(((len(ids & v), h) for h, v in srsts.items()), default=(0, 0))
        filas.append((e.name_hash, len(b.streams), e.compressed_size,
                      e.compressed_size - s6, e.compressed_size - s9,
                      mejor[1], mejor[0], len(ids)))
    filas.sort(key=lambda t: -t[4])
    print("hueco nivel 9 > 0:")
    for nh, ns, cs, h6, h9, sh, inter, nids in filas:
        if h9 > 0:
            print("   0x%08x streams %4d csize %7d hueco6 %+6d hueco9 %+6d  srst 0x%08x (%d/%d ids en comun)"
                  % (nh, ns, cs, h6, h9, sh, inter, nids))
    con9 = [f for f in filas if f[4] > 0]
    print("  total srsa: %d; con hueco9>0: %d; suma huecos9: %d B"
          % (len(filas), len(con9), sum(f[4] for f in con9)))
    print("\nlos 8 bancos con mas ids en comun con algun srst:")
    for nh, ns, cs, h6, h9, sh, inter, nids in sorted(filas, key=lambda t: -t[6])[:8]:
        print("   0x%08x streams %4d csize %7d hueco9 %+6d  srst 0x%08x  %d/%d ids"
              % (nh, ns, cs, h9, sh, inter, nids))

    print("\n== los otros .fdata: cuantos srsa y con hueco (nivel 9) ==")
    for ruta in sorted(glob.glob(os.path.join(BASE, "*.fdata"))):
        if os.path.basename(ruta) == "0x05d525ae.fdata":
            continue
        try:
            es = [e for e in fdata.iter_entries(ruta) if e.type_name == "srsa"]
        except Exception as exc:  # noqa: BLE001
            print("  %s: %s" % (os.path.basename(ruta), exc))
            continue
        if not es:
            continue
        con = 0
        suma = 0
        for e in es:
            p = fdata.read_entry_from(ruta, e)
            h9 = e.compressed_size - fdata.chunked_size(p, level=9)
            if h9 > 0:
                con += 1
                suma += h9
        print("  %s: %d srsa, con hueco9>0: %d (suma %d B)" % (os.path.basename(ruta), len(es), con, suma))


if __name__ == "__main__":
    main()
