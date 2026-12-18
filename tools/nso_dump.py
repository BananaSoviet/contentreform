#!/usr/bin/env python3
"""nso_dump.py - descomprime un ejecutable NSO0 de Switch y escribe sus tres segmentos.

Formato (cabecera de 0x100 B, todo little endian):

    0x00  magic "NSO0" | 0x04 version | 0x08 reserved | 0x0C flags
    0x10  seg[0] text   : offset(u32) location(u32) size(u32) bss/align(u32)
    0x20  seg[1] rodata : idem
    0x30  seg[2] data   : idem
    0x40  build id (0x20 B)
    0x60  segmentos comprimidos: 3 x u32 (tamano real del bloque en el fichero)
    0x88  api_info / 0x90 dynstr / 0x98 dynsym: offset+size
    0xA0  sha256 de los tres segmentos YA descomprimidos

`offset` es la posicion en el fichero, `location` la direccion dentro del modulo
(el NSO no guarda una base absoluta: la elige el cargador), `size` el tamano
descomprimido. Los bloques van comprimidos en **LZ4 formato bloque** (no frame),
que es lo que hace el cargador del emulador:

    src/core/loader/nso.cpp:108-176 -> Common::Compression::DecompressDataLZ4
    (yuzu/Eden, GPL-2.0-or-later; aqui se reimplementa el decodificador, no se copia)

Uso:

    PKP_NSO=<...>/exefs/main python tools/nso_dump.py --out build/nso
    python tools/nso_dump.py --nso <ruta> --out build/nso --force

Sale con 2 si el md5 del origen no es el esperado: el fichero no se toca y no se
escribe nada. Con los tamano y sha256 correctos imprime la tabla de segmentos y
deja `segmentos.json` con las direcciones base que hay que meter en Ghidra.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
import time

#: md5 del `main` del build 655360 (juego 2.0.1a). Cualquier otro fichero se rechaza.
EXPECTED_MD5 = "216dd93e934fe47abaa44de4323788f0"

#: tamanos descomprimidos esperados, en orden text/rodata/data (criterio C1).
EXPECTED_SIZES = (41194624, 11402740, 2760384)

SEGMENTS = ("text", "rodata", "data")

HEADER_SIZE = 0x100


class NsoError(Exception):
    """El fichero no es el NSO0 esperado o no cuadra con su propia cabecera."""

    exit_code = 2


def md5_of(path: str, chunk: int = 1 << 20) -> str:
    h = hashlib.md5()  # noqa: S324 - identificador de fichero, no criptografia
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def lz4_block_decompress(src: bytes, expected_size: int) -> bytes:
    """Decodifica un bloque LZ4 (formato bloque, sin cabecera de frame).

    Estructura por secuencia: token(u8) [longitud_literal alta | longitud_match baja]
    literales, offset(u16 le), match. Las longitudes de 15 se extienden sumando
    bytes 255 hasta que uno sea menor. El match puede solaparse consigo mismo, de
    ahi la copia por tramos del tamano del desplazamiento.
    """
    out = bytearray()
    i = 0
    n = len(src)
    while i < n:
        token = src[i]
        i += 1

        lit = token >> 4
        if lit == 15:
            while True:
                b = src[i]
                i += 1
                lit += b
                if b != 255:
                    break
        if lit:
            out += src[i:i + lit]
            i += lit
            if i >= n:  # ultima secuencia: solo literales
                break

        off = src[i] | (src[i + 1] << 8)
        i += 2
        if off == 0 or off > len(out):
            raise NsoError("bloque LZ4 corrupto: desplazamiento %d con %d bytes en la salida" % (off, len(out)))

        mlen = token & 0x0F
        if mlen == 15:
            while True:
                b = src[i]
                i += 1
                mlen += b
                if b != 255:
                    break
        mlen += 4

        start = len(out) - off
        copied = 0
        while copied < mlen:
            take = off if mlen - copied > off else mlen - copied
            out += out[start + copied:start + copied + take]
            copied += take

    if len(out) != expected_size:
        raise NsoError("bloque LZ4 de %d B: la cabecera dice %d B" % (len(out), expected_size))
    return bytes(out)


def read_header(raw: bytes) -> dict:
    if raw[:4] != b"NSO0":
        raise NsoError("no empieza por NSO0 (primeros 4 B: %s)" % raw[:4].hex())
    _magic, version, _reserved, flags = struct.unpack_from("<IIII", raw, 0)
    segs = []
    for i, name in enumerate(SEGMENTS):
        offset, location, size, extra = struct.unpack_from("<IIII", raw, 0x10 + i * 0x10)
        packed = struct.unpack_from("<I", raw, 0x60 + i * 4)[0]
        sha = raw[0xA0 + i * 0x20:0xC0 + i * 0x20].hex()
        segs.append({
            "name": name,
            "header_offset": 0x10 + i * 0x10,
            "file_offset": offset,
            "location": location,
            "size": size,
            "packed_size": packed,
            "extra": extra,
            "compressed": bool(flags & (1 << i)),
            "sha256_in_header": sha,
        })
    return {
        "version": version,
        "flags": flags,
        "build_id": raw[0x40:0x60].hex(),
        "segments": segs,
    }


def parse_expected(value: str) -> tuple[int, ...]:
    parts = [int(p, 0) for p in value.split(",")]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("hacen falta tres tamanos: text,rodata,data")
    return tuple(parts)  # type: ignore[return-value]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Descomprime un NSO0 de Switch en sus tres segmentos.")
    ap.add_argument("--nso", default=os.environ.get("PKP_NSO"),
                    help="ejecutable NSO0 (por defecto: variable de entorno PKP_NSO)")
    ap.add_argument("--out", default=os.path.join("build", "nso"),
                    help="carpeta de salida (por defecto: build/nso)")
    ap.add_argument("--force", action="store_true", help="rehace la salida aunque ya exista")
    ap.add_argument("--expect-md5", default=EXPECTED_MD5,
                    help="md5 esperado del origen (por defecto el del build 655360)")
    ap.add_argument("--expect-sizes", type=parse_expected, default=EXPECTED_SIZES,
                    help="tamanos descomprimidos esperados text,rodata,data")
    args = ap.parse_args(argv)

    if not args.nso:
        print("falta el ejecutable: pasa --nso <ruta> o define PKP_NSO", file=sys.stderr)
        return 2
    if not os.path.isfile(args.nso):
        print("no existe %s" % args.nso, file=sys.stderr)
        return 2

    t0 = time.time()
    digest = md5_of(args.nso)
    print("origen : %s" % args.nso)
    print("tamano : %d B" % os.path.getsize(args.nso))
    print("md5     : %s" % digest)
    if digest != args.expect_md5:
        print("RECHAZADO: md5 %s != esperado %s (no se escribe nada)" % (digest, args.expect_md5),
              file=sys.stderr)
        return 2

    with open(args.nso, "rb") as fh:
        header = read_header(fh.read(HEADER_SIZE))

    print("flags   : %#06x  comprimido text/rodata/data = %s"
          % (header["flags"], [s["compressed"] for s in header["segments"]]))
    print("build id: %s" % header["build_id"])
    print()
    print("seg    dir. base    tamano        comprimido   offset fichero")
    for seg in header["segments"]:
        print("%-6s %#012x %11d B %11d B   %#010x"
              % (seg["name"], seg["location"], seg["size"], seg["packed_size"], seg["file_offset"]))
    print()

    os.makedirs(args.out, exist_ok=True)
    report = {"source_md5": digest, "source_size": os.path.getsize(args.nso),
              "flags": header["flags"], "build_id": header["build_id"], "segments": []}

    with open(args.nso, "rb") as fh:
        for seg, expected in zip(header["segments"], args.expect_sizes):
            if seg["size"] != expected:
                print("FALLO: %s descomprimido %d B != esperado %d B"
                      % (seg["name"], seg["size"], expected), file=sys.stderr)
                return 1
            dest = os.path.join(args.out, seg["name"] + ".bin")
            if (not args.force and os.path.isfile(dest)
                    and os.path.getsize(dest) == seg["size"]):
                data = open(dest, "rb").read()
                origen = "reutilizado"
            else:
                fh.seek(seg["file_offset"])
                packed = fh.read(seg["packed_size"])
                if seg["compressed"]:
                    data = lz4_block_decompress(packed, seg["size"])
                else:
                    data = packed
                with open(dest, "wb") as out:
                    out.write(data)
                origen = "escrito"
            sha = hashlib.sha256(data).hexdigest()
            completo = sha == seg["sha256_in_header"].lower()
            print("%-6s %11d B  sha256 %s  cabecera %s  (%s)"
                  % (seg["name"], len(data), sha[:16], "OK" if completo else "DISTINTO", origen))
            report["segments"].append({
                "name": seg["name"],
                "base": hex(seg["location"]),
                "index": len(report["segments"]),
                "size": len(data),
                "packed_size": seg["packed_size"],
                "file_offset": hex(seg["file_offset"]),
                "header_offset": hex(seg["header_offset"]),
                "header_location_offset": hex(seg["header_offset"] + 4),
                "sha256": sha,
                "sha256_matches_header": completo,
                "path": dest,
            })
            if not completo:
                print("  aviso: el sha256 no casa con la cabecera del NSO", file=sys.stderr)

    report["elapsed_s"] = round(time.time() - t0, 2)
    json_path = os.path.join(args.out, "segmentos.json")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print()
    print("json: %s" % json_path)
    print("total: %.2f s" % report["elapsed_s"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
