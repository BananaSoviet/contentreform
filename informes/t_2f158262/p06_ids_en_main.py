"""Busca en los segmentos de main 3.0.0 los ids de escena de itemcolor y otros."""
import os
import struct

NSO = os.environ.get("PKP_NSO_OUT", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
segs = {n: open(os.path.join(NSO, n + ".bin"), "rb").read() for n in ("text", "rodata", "data")}
VALS = {
    "rec_itemcolor_base 0x3b6a4a42": 0x3B6A4A42,
    "rec_itemcolor_win 0x8e97a64d": 0x8E97A64D,
    "rec_itemcolor_other 0xe38e17c7": 0xE38E17C7,
    "kscl_base 0x63fbda46": 0x63FBDA46,
    "kscl_win 0xbaa3f21b": 0xBAA3F21B,
    "kscl_other 0xd0dd82e1": 0xD0DD82E1,
    "tipo_escena 0x63336873": 0x63336873,
    "par_c6e534d4 0xab4636fe": 0xAB4636FE,
}
for name, v in VALS.items():
    needle = struct.pack("<I", v)
    res = {}
    for n, d in segs.items():
        pos = []
        p = 0
        while True:
            p = d.find(needle, p)
            if p < 0:
                break
            pos.append(p)
            p += 1
            if len(pos) > 20:
                break
        res[n] = pos
    print("%-32s text=%s rodata=%s data=%s" % (name, [hex(x) for x in res["text"][:6]],
                                               [hex(x) for x in res["rodata"][:6]], [hex(x) for x in res["data"][:6]]))
