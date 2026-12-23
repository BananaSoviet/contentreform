#!/usr/bin/env python3
"""Sonda de geometria de las entradas textpool y records64 de 3.0.0 (solo lectura).

Mismos criterios que informes/t_3b6193d7/audit.py::classify. Mide por id:
- textpool: count (version 2, stride 8, header 64, pool 64 + 8*count);
- records64: count, stride, version, cola (+0/+4), y si la descomposicion
  en stride es unica.
Salida literal por stdout + out/geom.json (sin texto del juego).
"""
import json
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)

from pokopia import bases, tables  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
STRIDES = list(range(1, 257))


def main():
    os.makedirs(OUT, exist_ok=True)
    idx_path = os.path.join(ROMFS, "LI_C0_R.IDX")
    bin_path = os.path.join(ROMFS, "LD_C0_R.BIN")
    base = bases.identify(idx_path, bin_path)
    assert base is not None and base.name == "3.0.0", base
    entries = ktgl.read_index(idx_path)
    bin_data = ktgl.read_file(bin_path)
    known = {s.index for s in registry.known("3.0.0")}
    nonempty = [i for i, e in enumerate(entries) if e.raw_size > 0]

    tp = []
    rec = []
    amb = []
    rec_near = []
    for i in nonempty:
        if i in known:
            continue
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        n = len(blob)
        if blob[:4] == b"GT1G":
            continue
        if n <= 4_000_000:
            try:
                t = textpool.es_tabla(blob, i)
            except Exception:
                t = None
            if t is not None:
                probs = textpool.validar(t, blob)
                assert probs == [], (i, probs)
                tp.append({"index": i, "count": t.count, "version": t.version,
                           "stride": t.stride, "header": t.header,
                           "pool_start": t.pool_start, "bytes": n})
                continue
        if n >= 8:
            c0, c1 = struct.unpack_from("<II", blob, 0)
            if c0 == 1 and 8 + 8 * c1 == n:
                continue  # pares_01000000
            if n >= 64 and 1 <= c0 <= 20000 and c1 in (0, 1, 2, 3) and not any(blob[8:64]):
                # todas las descomposiciones validas en strides 1..256
                hits = []
                for s in STRIDES:
                    if 64 + c0 * s == n:
                        hits.append((s, 0))
                    if 64 + c0 * s + 4 == n:
                        hits.append((s, 4))
                if not hits:
                    continue
                if len(hits) > 1:
                    amb.append({"index": i, "count": c0, "version": c1,
                                "bytes": n, "hits": hits})
                    rec_near.append({"index": i, "count": c0, "version": c1,
                                     "bytes": n, "hits": hits})
                    continue
                s, tail = hits[0]
                rec.append({"index": i, "count": c0, "stride": s, "version": c1,
                            "tail": tail, "bytes": n})
            else:
                # casi-records64: cabecera/version que no cuadran (para el informe)
                if not any(blob[8:64]):
                    rec_near.append({"index": i, "c0": c0, "c1": c1, "bytes": n,
                                     "head": blob[:16].hex()})
    data = {"textpool": tp, "records64": rec, "ambiguos": amb,
            "near": rec_near}
    with open(os.path.join(OUT, "geom.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=0)
    print("textpool %d  bytes %d" % (len(tp), sum(x["bytes"] for x in tp)))
    print("records64 %d  bytes %d" % (len(rec), sum(x["bytes"] for x in rec)))
    print("records64 ambiguos %d" % len(amb))
    for a in amb[:20]:
        print("  amb #%d count=%d version=%d bytes=%d hits=%s"
              % (a["index"], a["count"], a["version"], a["bytes"], a["hits"]))
    from collections import Counter
    print("records64 version x tail: %s"
          % dict(sorted(Counter((x["version"], x["tail"]) for x in rec).items())))
    print("records64 strides: %d distintos, top %s"
          % (len(set(x["stride"] for x in rec)),
             Counter(x["stride"] for x in rec).most_common(8)))
    print("records64 count: min %d max %d distintos %d"
          % (min(x["count"] for x in rec), max(x["count"] for x in rec),
             len(set(x["count"] for x in rec))))
    print("textpool count: min %d max %d distintos %d"
          % (min(x["count"] for x in tp), max(x["count"] for x in tp),
             len(set(x["count"] for x in tp))))
    print("textpool bytes: min %d max %d"
          % (min(x["bytes"] for x in tp), max(x["bytes"] for x in tp)))


if __name__ == "__main__":
    main()
