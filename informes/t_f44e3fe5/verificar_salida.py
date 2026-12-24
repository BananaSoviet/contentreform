#!/usr/bin/env python3
"""Invariantes de layout de un mod de disco H0/builder (solo lectura).

Uso: python verificar_salida.py <carpeta_mod>
Comprueba contra el dump 3.0.0:
  * root.rdb: mismas 65017 entradas; solo cambian 0x272c6efb y 0x3a160928;
  * 0x05d525ae.fdata: mismo tamaño que el dump; los bytes distintos caen
    dentro de la entrada del banco 0x3a160928; el banco leído tiene los
    streams nuevos (y sus nombres cifrados) y el resto de streams intacto;
  * srst 0x272c6efb: las pistas vanilla intactas (mismo prefijo de bytes) y
    las pistas nuevas en modo de bitrate +5, 2 canales, 48 kHz, bucle 0.
"""
from __future__ import annotations

import hashlib
import os
import struct
import sys

KIT = "C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata, snd, srst  # noqa: E402
from tools import rdb_names  # noqa: E402

ROMFS = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
RDB = "motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb"
FDATA = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata"
SRST = "motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x272c6efb.file"
BANCO = 0x3A160928


def sha12(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:12]


def main(mod_dir):
    fallos = 0
    # --- root.rdb ---------------------------------------------------------
    rd = os.path.join(ROMFS, RDB)
    rm = os.path.join(mod_dir, "audio", "root.rdb")
    dd, dm = open(rd, "rb").read(), open(rm, "rb").read()
    ed = list(rdb_names.iter_entries(rd))
    em = list(rdb_names.iter_entries(rm))
    difs = []
    for a, b in zip(ed, em):
        if dd[a.offset:a.offset + a.entry_size] != dm[b.offset:b.offset + b.entry_size]:
            difs.append(a.name_hash)
    ok = len(ed) == len(em) == 65017 and set(difs) == {0x272C6EFB, BANCO} and len(difs) == 2
    print("root.rdb: %d -> %d B, entradas %d/%d, difieren %s: %s"
          % (len(dd), len(dm), len(ed), len(em),
             [("0x%08X" % h) for h in difs], "OK" if ok else "FALLO"))
    fallos += 0 if ok else 1

    # --- fdata -------------------------------------------------------------
    fd_dump = os.path.join(ROMFS, FDATA)
    fd_mod = os.path.join(mod_dir, "audio", "0x05d525ae.fdata")
    t_d, t_m = os.path.getsize(fd_dump), os.path.getsize(fd_mod)
    ent = fdata.find_entry(fd_dump, BANCO)
    a = open(fd_dump, "rb").read()
    b = open(fd_mod, "rb").read()
    # primer y último byte distinto
    ini = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), None)
    fin = next((len(a) - 1 - i for i in range(min(len(a), len(b)))
                if a[-1 - i] != b[-1 - i]), None)
    dentro = (ini is not None and fin is not None
              and ent.offset <= ini and fin < ent.offset + ent.entry_size)
    banco = fdata.read_entry_from(fd_mod, fdata.find_entry(fd_mod, BANCO))
    banco_dump = fdata.read_entry_from(fd_dump, ent)
    sb, sd = snd.parse(banco), snd.parse(banco_dump)
    nuevos = [s for s in sb.streams if s.sound_id not in {x.sound_id for x in sd.streams}]
    ok = (t_d == t_m and dentro and len(sb.streams) == len(sd.streams) + len(nuevos)
          and all(s.external for s in nuevos) and len(nuevos) >= 1)
    print("fdata: %d -> %d B (igual=%s), bytes distintos %d..%d dentro del banco "
          "[0x%x..0x%x): %s" % (t_d, t_m, t_d == t_m, ini, fin, ent.offset,
                                ent.offset + ent.entry_size, "OK" if dentro else "FALLO"))
    print("  banco 0x%08X: dump %d B/%d streams -> mod %d B/%d streams; nuevos %d: %s"
          % (BANCO, len(banco_dump), len(sd.streams), len(banco), len(sb.streams),
             len(nuevos), [("0x%08X:%s" % (s.sound_id, s.name)) for s in nuevos]))
    fallos += 0 if ok else 1

    # --- srst --------------------------------------------------------------
    sr_dump = os.path.join(ROMFS, SRST)
    sr_mod = os.path.join(mod_dir, "audio", "0x272c6efb.file")
    s0, d0 = srst.read(sr_dump)
    s1, d1 = srst.read(sr_mod)
    h0 = s0.prefix + s0.tracks[0].chunk_offset
    prefijo_ok = d1[h0:h0 + len(d0) - h0] == d0[h0:]
    ids0 = [t.sound_id for t in s0.tracks]
    ids1 = [t.sound_id for t in s1.tracks]
    nuevas = [t for t in s1.tracks if t.sound_id not in set(ids0)]
    ok = (len(ids1) == len(ids0) + len(nuevas) and ids1[:len(ids0)] == ids0
          and prefijo_ok and all(t.bitrate_mode == 5 and t.channels == 2
                                 and t.sample_rate == 48000 and t.loop_start == 0
                                 for t in nuevas) and len(nuevas) >= 1)
    print("srst: %d -> %d B, pistas %d -> %d, prefijo vanilla intacto=%s"
          % (len(d0), len(d1), len(ids0), len(ids1), prefijo_ok))
    for t in nuevas:
        print("  pista nueva idx %d sound_id=0x%08X mode=%+d ch=%d rate=%d muestras=%d "
              "dur=%.3f s loop_start=%d doff=0x%x dsize=%d"
              % (t.index, t.sound_id, t.bitrate_mode, t.channels, t.sample_rate,
                 t.num_samples, t.num_samples / float(t.sample_rate), t.loop_start,
                 t.data_offset, t.data_size))
    fallos += 0 if ok else 1

    print("RESULTADO: %s (%d fallo(s))" % ("OK" if fallos == 0 else "FALLO", fallos))
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
