#!/usr/bin/env python3
"""Verifica invariantes del banco único 3.0.0 ronda 2 (solo lectura).

- root.rdb: mismas entradas (declaradas = leídas) en dump y derivado; solo cambian
  los dos tamanos de audio del H0 (banco 0x3a160928 y srst 0x272c6efb).
- 0x738d2a35.fdata del payload: 7.711 entradas y 7.711/7.711 coinciden con
  root.rdb (fdata_offset, entry_size, name_hash, tkid, file_size).
- 0x00011c54.fdata del payload: 7.872 entradas y 7.872/7.872 coinciden.
- tamanos de los derivados = dump en los que no crecen (0x738d2a35, 0x00011c54,
  0x05d525ae, root.rdb); el srst 0x272c6efb crece con las 2 pistas.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import struct
import sys

RAIZ = "C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, RAIZ)
spec = importlib.util.spec_from_file_location("rdb_names", RAIZ + "/tools/rdb_names.py")
rdb_names = importlib.util.module_from_spec(spec)
sys.modules["rdb_names"] = rdb_names
spec.loader.exec_module(rdb_names)

from pokopia import fdata  # noqa: E402

ROMFS = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
MOD = RAIZ + "/build/banco-unico-3.0.0"
RDB_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb"


def sha12(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:12]


def main() -> int:
    fallos = 0
    rdb_dump = os.path.join(ROMFS, RDB_REL)
    rdb_mod = os.path.join(MOD, "audio", "root.rdb")
    rdx = rdb_names.Rdx.leer(os.path.join(ROMFS, "motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdx"))
    por_bundle = {h: i for i, h in rdx.por_indice.items()}

    # 1) root.rdb: dump vs derivado
    dd, dm = open(rdb_dump, "rb").read(), open(rdb_mod, "rb").read()
    decl_d = struct.unpack_from("<I", dd, 16)[0]
    decl_m = struct.unpack_from("<I", dm, 16)[0]
    ents_d = list(rdb_names.iter_entries(rdb_dump))
    ents_m = list(rdb_names.iter_entries(rdb_mod))
    print("root.rdb dump    : %d B sha %s declaradas=%d leidas=%d"
          % (len(dd), sha12(rdb_dump), decl_d, len(ents_d)))
    print("root.rdb derivado: %d B sha %s declaradas=%d leidas=%d"
          % (len(dm), sha12(rdb_mod), decl_m, len(ents_m)))
    ok = (len(dd) == len(dm) and decl_d == len(ents_d) == decl_m == len(ents_m)
          and len(ents_d) == len(ents_m))
    print("  entradas iguales dump/derivado: %s (%d/%d)" % ("OK" if ok else "FALLO",
                                                            len(ents_d), len(ents_m)))
    fallos += 0 if ok else 1
    # entradas cuyo contenido difiere (comparar por entrada, alineada)
    difs = []
    for a, b in zip(ents_d, ents_m):
        ba = dd[a.offset:a.offset + a.entry_size]
        bb = dm[b.offset:b.offset + b.entry_size]
        if ba != bb:
            difs.append((a.name_hash, a.offset, a.entry_size, a.tkida if hasattr(a, "tkida") else a.tkid))
    print("  entradas con bytes distintos: %d %s" % (len(difs),
                                                     [(hex(h), o, t) for h, o, _e, t in difs]))
    esperados = {0x272C6EFB, 0x3A160928}
    ok = {d[0] for d in difs} == esperados and len(difs) == 2
    print("  solo cambian 0x272c6efb y 0x3a160928: %s" % ("OK" if ok else "FALLO"))
    fallos += 0 if ok else 1

    # 2) fdata payload vs root.rdb (7.711 y 7.872)
    for nombre, esperado in (("0x738d2a35.fdata", 7711), ("0x00011c54.fdata", 7872)):
        h = int(nombre[2:10], 16)
        p = os.path.join(MOD, "gyarados", nombre)
        ents = list(fdata.iter_entries(p))
        idx = por_bundle.get(h)
        rdbe = [e for e in ents_m if e.fdata_index == idx] if idx is not None else []
        # indice por offset de entrada dentro del bundle
        mapa = {e.offset: e for e in ents}
        match = 0
        for e in rdbe:
            fe = mapa.get(e.fdata_offset)
            if fe is None:
                continue
            if (fe.entry_size == e.entry_off and fe.name_hash == e.name_hash
                    and fe.type_ktid == e.tkid and fe.uncompressed_size == e.file_size):
                match += 1
        tam_dump = os.path.getsize(os.path.join(ROMFS, "motor_asset_re/KIDS_PLATFORM_OUNCE", nombre))
        tam_mod = os.path.getsize(p)
        print("%s: %d B (dump %d B, igual=%s) sha %s; entradas=%d; root.rdb idx=%s con %d entradas; coinciden %d/%d"
              % (nombre, tam_mod, tam_dump, tam_mod == tam_dump, sha12(p),
                 len(ents), idx, len(rdbe), match, len(rdbe)))
        ok = (tam_mod == tam_dump and len(ents) == esperado and len(rdbe) == esperado
              and match == esperado == len(rdbe))
        print("  invariante %d/%d: %s" % (esperado, esperado, "OK" if ok else "FALLO"))
        fallos += 0 if ok else 1

    # 3) otros derivados que no crecen: 0x05d525ae.fdata y root.rdb
    for rel, src in (("motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata",
                      "audio/0x05d525ae.fdata"),
                     (RDB_REL, "audio/root.rdb")):
        td = os.path.getsize(os.path.join(ROMFS, rel))
        tm = os.path.getsize(os.path.join(MOD, src))
        print("%s: mod %d B, dump %d B, igual=%s, sha %s"
              % (src, tm, td, tm == td, sha12(os.path.join(MOD, src))))
        fallos += 0 if tm == td else 1

    # 4) srst: crece con las 2 pistas (no es igual al dump)
    rel = "motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x272c6efb.file"
    td = os.path.getsize(os.path.join(ROMFS, rel))
    tm = os.path.getsize(os.path.join(MOD, "audio/0x272c6efb.file"))
    print("audio/0x272c6efb.file: mod %d B, dump %d B, delta %+d (crece; esperado)"
          % (tm, td, tm - td))
    fallos += 0 if tm > td else 1

    print("RESULTADO: %s (%d fallo(s))" % ("OK" if fallos == 0 else "FALLO", fallos))
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
