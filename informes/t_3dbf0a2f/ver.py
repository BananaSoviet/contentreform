#!/usr/bin/env python3
"""t_3dbf0a2f — volcado de las 34 entradas del residuo: cabecera, ceros, u32, strings."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BLOBS = r"C:/Proyectos/dev/contentreform-kit/build/t_3dbf0a2f/blobs"


def hx(b, off, n):
    out = []
    for i in range(0, n, 16):
        ch = b[off + i:off + i + 16]
        if not ch:
            break
        out.append("%06x  %-48s %s" % (off + i, " ".join("%02x" % c for c in ch),
                                       "".join(chr(c) if 32 <= c < 127 else "." for c in ch)))
    return "\n".join(out)


def main():
    ids = json.load(open(os.path.join(OUT, "residuo34.json")))
    sel = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else None
    for f in ids:
        if sel and f["id"] not in sel:
            continue
        if len(sel or []) == 0 and f["bytes"] > 60000:
            continue
        b = open(os.path.join(BLOBS, "%05d.bin" % f["id"]), "rb").read()
        u = struct.unpack_from("<%dI" % (min(len(b), 256) // 4), b, 0)
        print("=" * 78)
        print("#%d  %d B  %s" % (f["id"], len(b), f["fam"]))
        print(hx(b, 0, min(160, len(b))))
        print("u32:", u[:32])
        print("ceros: %.1f %%" % (100.0 * b.count(0) / len(b)))


if __name__ == "__main__":
    main()
