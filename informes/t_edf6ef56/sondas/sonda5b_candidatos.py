#!/usr/bin/env python3
"""t_edf6ef56 sonda 5b — candidatos del barrido: tablas que contengan la secuencia de catalogos +32."""
from __future__ import annotations
import json, os, struct, sys
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import read_container, unpack_entry

ROMFS = os.environ.get("ROMFS", "<romfs>")  # export ROMFS=<ruta al romfs de la base 3.0.0>
WS = os.path.dirname(os.path.abspath(__file__))


def main():
    bases.set_active("3.0.0")
    discos = json.load(open(os.path.join(WS, "discos.json"), encoding="utf-8"))["discos"]
    V32 = sorted({x["u16_32"] for x in discos})
    bar = json.load(open(os.path.join(WS, "barrido.json"), encoding="utf-8"))
    top = sorted(((v.get("v32_u16", 0), int(k)) for k, v in bar.items() if v.get("v32_u16")), reverse=True)[:25]
    print("top +32:", top)
    e, d = read_container(os.path.join(ROMFS, "LI_C0_R.IDX"), os.path.join(ROMFS, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)
    for n, i in top[:12]:
        blob = g(i)
        a = np.frombuffer(blob[:len(blob) // 2 * 2], dtype="<u2")
        # buscar rachas de V32 consecutivos en a
        idx = {}
        pos = np.searchsorted(np.array(V32), a)
        m = (pos < len(V32))
        m &= np.array(V32)[np.minimum(pos, len(V32) - 1)] == a
        run = best = 0
        for j, f in enumerate(m):
            if f:
                run += 1
                best = max(best, run)
            else:
                run = 0
        print("  #%d raw=%d aciertos=%d racha_max=%d primeros=%s" % (i, e[i].raw_size, n, best, blob[:16].hex()))
    # y en las tablas conocidas
    for i in (1097, 537, 23, 44, 45, 47, 48):
        blob = g(i)
        a = np.frombuffer(blob[:len(blob) // 2 * 2], dtype="<u2")
        pos = np.searchsorted(np.array(V32), a)
        m = (pos < len(V32)); m &= np.array(V32)[np.minimum(pos, len(V32) - 1)] == a
        print("  conocida #%d aciertos=%d" % (i, int(m.sum())))


if __name__ == "__main__":
    main()
