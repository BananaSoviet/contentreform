#!/usr/bin/env python3
"""U3 · vara de medir del campo de clima (save cargado de Pokopia 2.0.1a).

No abre el juego, no escribe en el save y no publica nada. Solo lee.

El campo NO es una entrada del contenedor ni un offset directo de `CMNDAT.BIN`:
es un byte del bloque `stage` del save **cargado en memoria** (`SaveRoot`).
Dos fuentes publicas independientes coinciden en el mismo byte:

* Recompia/Modtopia `runtime/third_party/modtopia/mappings/2.0.1.toml` (MIT):
  `Save.weather = { offset = 0x13d3a56, size = 1 }`, `Weather::Set` en
  `main+0x1f8604` con id 1 despejado / 2 nublado / 3 lluvia.
* `Community Achievements` (MIT), `mod.c`: `STAGE(o) = o + 0x7419b0` y
  `root + STAGE(0xc920a6)` leido como `weather == 3` para el logro de lluvia.
  `0x7419b0 + 0xc920a6 == 0x13d3a56`.

Uso (todas las rutas se pasan por argumento o variable de entorno; el fichero
no contiene ninguna ruta de maquina):

    python tools/sonda_clima.py --selftest
    python tools/sonda_clima.py --mapping <2.0.1.toml>
    python tools/sonda_clima.py --saveroot <volcado.bin> [--saveroot-base 0x0]
    python tools/sonda_clima.py --save <carpeta con G00/ y B00/> --romfs <carpeta>
"""
from __future__ import annotations

import argparse
import hashlib
import os
import struct
import sys
from typing import Any

from pokopia import paths  # noqa: E402  (kit: rutas y contenedor)

# --- hechos publicados, con cita; son datos, no codigo copiado ------------
BUILD_ID = "76a489f3bd3642fa5e18bd83d32c98ba"
SAVE_WEATHER_OFFSET = 0x13D3A56
SAVE_WEATHER_SIZE = 1
STAGE_BASE = 0x7419B0
STAGE_WEATHER_OFFSET = 0xC920A6
CLOCK_FLAGS_OFFSET = 0x13D3630
TIME_OF_DAY_OFFSET = 0x13D363C
WEATHER_SET_AT = "main+0x1f8604"
WEATHER_SET_WORD = 0xD503237F
ENV_MGR_AT = "main+0x35616f8"
SAVE_ROOT_AT = "main+0x3561930"
WEATHER_IDS = {0: "ninguno", 1: "despejado", 2: "nublado", 3: "lluvia"}
SOURCE_MAPPINGS = "Recompia/Modtopia mappings/2.0.1.toml (MIT)"
SOURCE_ACHIEVEMENTS = "Modtopia Community Achievements mod.c (MIT)"
# Entradas del contenedor medidas por Edu (26-nov) como audio/dialogo, no estado.
AUDIO_DIALOGUE_IDS = (22, 527, 528, 1131, 1919)


def decode_weather(value: int) -> str:
    """Nombre del id de clima; los ids fuera del enum se marcan como desconocidos."""
    return WEATHER_IDS.get(value, "id desconocido (%d)" % value)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_mapping(path: str) -> dict[str, Any]:
    """Parsea el TOML publico de mappings sin dependencias nuevas (tomllib)."""
    import tomllib

    with open(path, "rb") as fh:
        return tomllib.load(fh)


def check_mapping(path: str) -> int:
    m = read_mapping(path)
    fields = m.get("fields", {})
    funcs = m.get("functions", {})
    globs = m.get("globals", {})
    checks = [
        ("build_id", m.get("build_id"), BUILD_ID),
        ("Save.weather.offset", fields.get("Save.weather", {}).get("offset"), SAVE_WEATHER_OFFSET),
        ("Save.weather.size", fields.get("Save.weather", {}).get("size"), SAVE_WEATHER_SIZE),
        ("Save.clock_flags.offset", fields.get("Save.clock_flags", {}).get("offset"), CLOCK_FLAGS_OFFSET),
        ("Weather::Set.at", funcs.get("Weather::Set", {}).get("at"), WEATHER_SET_AT),
        ("Weather::Set.word", funcs.get("Weather::Set", {}).get("word"), WEATHER_SET_WORD),
        ("SaveRoot", globs.get("SaveRoot"), SAVE_ROOT_AT),
        ("EnvMgr", globs.get("EnvMgr"), ENV_MGR_AT),
    ]
    ok = True
    print("[MEDIDO] mapping=%s sha256=%s" % (path, sha256_file(path)))
    for name, got, want in checks:
        good = got == want
        ok &= good
        print("  %-24s %-22s esperado %-22s %s" % (name, repr(got), repr(want), "OK" if good else "DIFIERE"))
    print("[%s] mapping contra constantes de la sonda" % ("MEDIDO" if ok else "FALLO"))
    return 0 if ok else 1


def read_weather(dump: bytes, base: int = 0) -> tuple[int, str]:
    """Lee el byte de clima de un volcado que empieza en SaveRoot + `base`."""
    pos = base + SAVE_WEATHER_OFFSET
    if pos >= len(dump):
        raise ValueError("volcado de %d B no alcanza +%#x" % (len(dump), pos))
    value = dump[pos]
    return value, decode_weather(value)


def check_saveroot(path: str, base: int) -> int:
    with open(path, "rb") as fh:
        blob = fh.read()
    value, name = read_weather(blob, base)
    print("[MEDIDO] saveroot=%s bytes=%d base=%#x byte(+%#x)=%d (%s)"
          % (path, len(blob), base, SAVE_WEATHER_OFFSET, value, name))
    print("  clock_flags(+%#x)=%#x  time_of_day(+%#x)=%s"
          % (CLOCK_FLAGS_OFFSET,
             struct.unpack_from("<I", blob, base + CLOCK_FLAGS_OFFSET)[0] if base + CLOCK_FLAGS_OFFSET + 4 <= len(blob) else -1,
             TIME_OF_DAY_OFFSET,
             struct.unpack_from("<f", blob, base + TIME_OF_DAY_OFFSET)[0] if base + TIME_OF_DAY_OFFSET + 4 <= len(blob) else "fuera"))
    return 0


def check_save(save_dir: str) -> int:
    """Usa el kit para acotar: el offset de memoria no es un offset de fichero."""
    from pokopia.save.page import SavePage, page_path
    from pokopia.save import zones

    for page in ("G00", "B00"):
        p = SavePage.open(page_path(save_dir, page), page)
        print("[MEDIDO] save %s md5=%s payload=%d B version=%#010x"
              % (page, p.md5, len(p.payload), p.version))
        within = SAVE_WEATHER_OFFSET < len(p.payload)
        print("  +%#x dentro de CMNDAT payload: %s" % (SAVE_WEATHER_OFFSET, within))
        zf = zones.zone_files(save_dir, page)
        print("  zonas STGDATnn.BIN: %d indices=%s" % (len(zf), [z.index for z in zf]))
    print("[NO PROBADO] offset de fichero de `Save.weather`: el byte medido vive en el save cargado (SaveRoot), ")
    print("             no en un offset directo de CMNDAT/STGDAT verificado con dos estados observados.")
    return 0


def check_romfs(root: str) -> int:
    """Usa el kit para confirmar que las entradas 'weather' medidas son audio/dialogo."""
    cont = paths.resolve_container(root)
    entries = paths_mod_read_index(cont.idx)
    print("[MEDIDO] contenedor idx=%s entries=%d" % (os.path.basename(cont.idx), len(entries)))
    for i in AUDIO_DIALOGUE_IDS:
        e = entries[i]
        print("  #%-5d raw=%-8d packed=%-8d flag=%d" % (i, e.raw_size, e.packed_size, e.flag))
    print("[FUENTE] esas entradas son audio/dialogo segun el censo de Edu (26-nov); ninguna guarda estado.")
    return 0


def paths_mod_read_index(idx: str):
    from pokopia.container import ktgl

    return ktgl.read_index(idx)


def selftest() -> int:
    ok = True
    relation = STAGE_BASE + STAGE_WEATHER_OFFSET == SAVE_WEATHER_OFFSET
    ok &= relation
    print("[MEDIDO] STAGE_BASE(%#x) + STAGE_weather(%#x) = %#x == Save.weather(%#x): %s"
          % (STAGE_BASE, STAGE_WEATHER_OFFSET, STAGE_BASE + STAGE_WEATHER_OFFSET,
             SAVE_WEATHER_OFFSET, "OK" if relation else "FALLO"))
    for value in (0, 1, 2, 3):
        got = decode_weather(value)
        good = got == WEATHER_IDS[value]
        ok &= good
        print("  id=%d -> %-10s %s" % (value, got, "OK" if good else "FALLO"))
    got = read_weather(bytes([0] * SAVE_WEATHER_OFFSET + [3] + [0]))
    good = got == (3, "lluvia")
    ok &= good
    print("  volcado sintetico con lluvia -> %s %s" % (got, "OK" if good else "FALLO"))
    print("[%s] selftest" % ("MEDIDO" if ok else "FALLO"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true", help="comprueba las constantes y el decode")
    ap.add_argument("--mapping", help="TOML publico de mappings a validar")
    ap.add_argument("--saveroot", help="volcado que empieza en SaveRoot (solo lectura)")
    ap.add_argument("--saveroot-base", default="0x0", help="desplazamiento dentro del volcado hasta SaveRoot")
    ap.add_argument("--save", help="carpeta con G00/ y B00/ (usa el kit, solo lectura)")
    ap.add_argument("--romfs", help="carpeta con LI_C0_R.IDX y LD_C0_R.BIN (usa el kit)")
    args = ap.parse_args(argv)
    # Las variables de entorno son la otra via documentada; el codigo no fija rutas.
    args.mapping = args.mapping or os.environ.get("PKP_MAPPINGS")
    args.saveroot = args.saveroot or os.environ.get("PKP_SAVEROOT_DUMP")
    args.save = args.save or os.environ.get("PKP_SAVE")
    args.romfs = args.romfs or os.environ.get("PKP_ROMFS")
    rc = 0
    if args.selftest or not any((args.mapping, args.saveroot, args.save, args.romfs)):
        rc |= selftest()
    if args.mapping:
        rc |= check_mapping(args.mapping)
    if args.saveroot:
        rc |= check_saveroot(args.saveroot, int(args.saveroot_base, 0))
    if args.save:
        rc |= check_save(args.save)
    if args.romfs:
        rc |= check_romfs(args.romfs)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
