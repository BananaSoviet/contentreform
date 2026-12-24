#!/usr/bin/env python3
"""t_edf6ef56 sonda 5 — barrido del contenedor buscando otras tablas enlazadas a los discos,
#983 en 3.0.0, densidad de #47/#48 y bloques de #23. Solo lectura."""
from __future__ import annotations
import json, os, struct, sys
from collections import Counter, defaultdict

import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import read_container, unpack_entry

ROMFS = os.environ.get("ROMFS", "<romfs>")  # export ROMFS=<ruta al romfs de la base 3.0.0>
WS = os.path.dirname(os.path.abspath(__file__))


def u16(d, o): return struct.unpack_from("<H", d, o)[0]
def u32(d, o): return struct.unpack_from("<I", d, o)[0]


def main():
    bases.set_active("3.0.0")
    J = json.load(open(os.path.join(WS, "discos.json"), encoding="utf-8"))
    discos = J["discos"]
    e, d = read_container(os.path.join(ROMFS, "LI_C0_R.IDX"), os.path.join(ROMFS, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)
    items, ords, cues = g(1097), g(537), g(23)

    print("== #983 en 3.0.0 ==")
    for t in (983, 986, 537, 23, 1097):
        ent = e[t]
        b = g(t) if ent.raw_size else b""
        print("  #%d raw=%d packed=%d flag=%d primeros=%s" % (t, ent.raw_size, ent.packed_size, ent.flag, b[:16].hex()))

    print("\n== #47 (4096x8) y #48 (4096x100): densidad ==")
    t47, t48 = g(47), g(48)
    nz47 = sum(1 for r in range(4096) if any(t47[64 + 8 * r:64 + 8 * (r + 1)]))
    nz48 = sum(1 for r in range(4096) if any(t48[64 + 100 * r:64 + 100 * (r + 1)]))
    print("  #47 filas no nulas:", nz47, "/4096 ; #48:", nz48, "/4096")
    print("  #47 top-8 primeros bytes:", Counter(t47[64 + 8 * r:64 + 8 * r + 2].hex() for r in range(4096)).most_common(6))
    for x in discos[:4]:
        r = x["u16_16"]
        print("  +16=%d #47[%d]=%s #48[%d]=%s" % (r, r, t47[64 + 8 * r:64 + 8 * (r + 1)].hex(), r, t48[64 + 100 * r:64 + 100 * (r + 1)].hex()[:60]))
    print("  #47 en cabezas:", [t47[64 + 8 * h:64 + 8 * (h + 1)].hex() for h in (3674, 3748)])
    # hipotesis de indice: cuantas filas de #47/#48 no nulas para cada espacio
    heads = sorted({x["u16_26"] - 11238 for x in discos})
    for nm, key in (("+16", "u16_16"), ("+32", "u16_32"), ("fila", "row"), ("ord", "ord")):
        idx = [x[key] for x in discos]
        print("  indice %-4s -> #47 no nulas %d/58, #48 no nulas %d/58" % (
            nm, sum(1 for r in idx if any(t47[64 + 8 * r:64 + 8 * (r + 1)])),
            sum(1 for r in idx if any(t48[64 + 100 * r:64 + 100 * (r + 1)]))))

    print("\n== #23 bloques ==")
    flags = Counter()
    blocks = {"0..299": range(0, 300), "300..618": range(300, 619), "619..1000": range(619, 1001)}
    for nm, rr in blocks.items():
        c = Counter()
        for r in rr:
            cid, dur, loop, fl = struct.unpack("<IHHI", cues[64 + 12 * r:64 + 12 * (r + 1)])
            if (cid, dur, loop, fl) == (0, 0, 0, 256):
                c["placeholder"] += 1
            else:
                c["otras:0x%X" % fl] += 1
        print("  %s: %s" % (nm, dict(c)))
    # fila 594
    print("  fila 594:", cues[64 + 12 * 594:64 + 12 * 595].hex())

    # ---- barrido del contenedor
    print("\n== barrido del contenedor (12.897 entradas) ==")
    V32 = np.array(sorted({x["u16_32"] for x in discos}), dtype="<u2")
    VNI = np.array(sorted({x["nameIndex"] + 3 for x in discos}), dtype="<u2")
    V16 = np.array(sorted({x["u16_16"] for x in discos}), dtype="<u2")
    VCUE = np.array(sorted({c["cue_id"] for x in discos for c in x["cues"].values()}), dtype="<u4")
    VS_CUE = np.array(sorted({v for x in discos for v in x["trip"][:9] if v}), dtype="<u2")
    print("patrones: +32 %d  idsTexto %d  +16 %d  cue_id %d  filas#23 %d" % (len(V32), len(VNI), len(V16), len(VCUE), len(VS_CUE)))

    def hits(arr, pats):
        if len(arr) == 0:
            return 0
        pos = np.searchsorted(pats, arr)
        m = (pos < len(pats))
        m &= pats[np.minimum(pos, len(pats) - 1)] == arr
        return int(m.sum())

    res = defaultdict(lambda: Counter())
    for i in range(len(e)):
        if e[i].raw_size == 0:
            continue
        blob = g(i)
        if len(blob) < 64:
            continue
        a16 = np.frombuffer(blob[:len(blob) // 2 * 2], dtype="<u2")
        # buscar patrones raros primero (cue_id u32)
        a32 = np.frombuffer(blob[:len(blob) // 4 * 4], dtype="<u4") if len(blob) >= 4 else np.zeros(0, dtype="<u4")
        hc = hits(a32, VCUE)
        if hc:
            res[i]["cue32"] = hc
        h32 = hits(a16, V32)
        if h32:
            res[i]["v32_u16"] = h32
        hni = hits(a16, VNI)
        if hni >= 3:
            res[i]["ni_u16"] = hni
    # resumen: entradas que contienen >=5 aciertos de algun patron raro
    print("entradas con acierto de cue_id(u32 alineado):", [(k, v["cue32"]) for k, v in sorted(res.items()) if v.get("cue32")][:20])
    print("entradas con >=2 aciertos de +32(u16):", [(k, v["v32_u16"]) for k, v in sorted(res.items()) if v.get("v32_u16", 0) >= 2][:25])
    print("entradas con >=8 aciertos de ids de nombre(u16):", [(k, v["ni_u16"]) for k, v in sorted(res.items()) if v.get("ni_u16", 0) >= 8][:25])
    print("entradas con cualquier +32:", len([1 for v in res.values() if v.get("v32_u16")]),
          "con >=6:", len([1 for v in res.values() if v.get("v32_u16", 0) >= 6]))
    with open(os.path.join(WS, "barrido.json"), "w", encoding="utf-8") as fh:
        json.dump({str(k): dict(v) for k, v in res.items()}, fh)


if __name__ == "__main__":
    main()
