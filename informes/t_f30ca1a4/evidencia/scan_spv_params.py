#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Barre los packs SPIR-V de Recompia buscando modulos que nombren los parametros
de SHADER_PARAMS del g1m (rampRimColorScr, alePMPrms, txMat0...). Solo lectura
del cache del emulador; los modulos hallados se copian a build/t_f30ca1a4/spv/.
Uso: python scan_spv_params.py [pack_inicio] [pack_fin]
"""
import sys, os, io, struct, glob
import zstandard as zs

ARCH = r"C:/games/switch2/Recompia-0.25.5/shader_cache/spirv.archive"
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "build", "t_f30ca1a4", "spv"))
TOKENS = [b"rampRimColorScr", b"alePMPrms", b"txMat0", b"rampRimThres", b"aleNmUV", b"vDithAlp", b"nMtrID", b"rmIndex"]
MAGIC = b"\x03\x02\x23\x07"


def split_modules(blob):
    # posiciones 4-alineadas con magic y palabra siguiente = version SPIR-V (0x00010000|0x00010300...)
    pos = []
    i = blob.find(MAGIC)
    while i >= 0:
        if i % 4 == 0 and i + 8 <= len(blob):
            ver = struct.unpack_from("<I", blob, i + 4)[0]
            if 0x10000 <= ver <= 0x10600 and (ver & 0xff) == 0:
                pos.append(i)
        i = blob.find(MAGIC, i + 4)
    pos.append(len(blob))
    for a, b in zip(pos, pos[1:]):
        yield a, blob[a:b]


def main():
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    b = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    os.makedirs(OUT, exist_ok=True)
    packs = sorted(glob.glob(os.path.join(ARCH, "*.pack")))
    dctx = zs.ZstdDecompressor()
    for p in packs[a - 1:b]:
        pn = int(os.path.basename(p).split(".")[0])
        d = open(p, "rb").read()
        dctx = zs.ZstdDecompressor()
        r = dctx.stream_reader(io.BytesIO(d[32:]))
        parts = []
        try:
            while True:
                ch = r.read(1 << 24)
                if not ch:
                    break
                parts.append(ch)
        except zs.ZstdError:
            pass  # cola con indice no zstd tras el ultimo frame
        blob = b"".join(parts)
        n = 0
        hits = 0
        for off, mod in split_modules(blob):
            n += 1
            toks = [t.decode() for t in TOKENS if t in mod]
            if toks:
                hits += 1
                fn = os.path.join(OUT, "p%02d_%09d.spv" % (pn, off))
                open(fn, "wb").write(mod)
                print("HIT %s len=%d toks=%s" % (os.path.basename(fn), len(mod), toks), flush=True)
        print("pack %s bytes=%d modulos=%d hits=%d" % (os.path.basename(p), len(blob), n, hits), flush=True)


if __name__ == "__main__":
    main()
