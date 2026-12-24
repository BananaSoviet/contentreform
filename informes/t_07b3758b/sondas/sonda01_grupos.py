# -*- coding: utf-8 -*-
"""t_07b3758b sonda 1 — censo de las 2.450 records64 sin campos de 3.0.0.

Solo lectura del dump. Agrupa por (count, stride, version, tail), por payload
identico (sha256) y por bytes totales; imprime los 20 mayores.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)

from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import censo300, registry  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
ROMFS = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
IDX = os.path.join(ROMFS, "LI_C0_R.IDX")
BIN = os.path.join(ROMFS, "LD_C0_R.BIN")

entries = ktgl.read_index(IDX)
bin_data = ktgl.read_file(BIN)
print("entradas IDX: %d   BIN: %d B" % (len(entries), len(bin_data)))

# que dice el censo
rec = censo300.RECORDS64
print("RECORDS64 en censo300: %d  bytes suma 64+count*stride+tail = %d"
      % (len(rec), sum(64 + c * s + t for _, c, s, _, t in rec)))
ids_con_spec = {s.index for s in registry.known("3.0.0") if s.kind == "records" and s.fields}
print("specs 'records' con fields en registry:", len(ids_con_spec), sorted(ids_con_spec))
inter = [r for r in rec if r[0] in ids_con_spec]
print("de RECORDS64 con spec:", [(r[0], r) for r in inter])

filas = []
for index, count, stride, version, tail in rec:
    e = entries[index]
    blob = ktgl.unpack_entry(bin_data, e, index)
    calc = 64 + count * stride + tail
    h = hashlib.sha256(blob).hexdigest()
    filas.append({
        "index": index, "count": count, "stride": stride, "version": version,
        "tail": tail, "len": len(blob), "calc": calc, "ok": len(blob) == calc,
        "flag": e.flag, "raw": e.raw_size, "sha": h,
        "zeros": blob.count(0), "zero_pct": round(100.0 * blob.count(0) / len(blob), 1),
        "head64": blob[:64].hex(),
    })

print("tablas: %d   bytes: %d   geometria exacta: %d/%d"
      % (len(filas), sum(f["len"] for f in filas),
         sum(1 for f in filas if f["ok"]), len(filas)))
print("flag:", dict(collections.Counter(f["flag"] for f in filas)))
print("tail:", dict(collections.Counter(f["tail"] for f in filas)))
print("version:", dict(collections.Counter(f["version"] for f in filas)))
print("count distintos: %d   stride distintos: %d   pares (count,stride): %d"
      % (len({f["count"] for f in filas}), len({f["stride"] for f in filas}),
         len({(f["count"], f["stride"]) for f in filas})))

# agrupacion por (count,stride,version,tail)
g = collections.defaultdict(list)
for f in filas:
    g[(f["count"], f["stride"], f["version"], f["tail"])].append(f)
orden = sorted(g.items(), key=lambda kv: (-sum(x["len"] for x in kv[1]), -len(kv[1]), kv[0]))
print("\n-- grupos por (count,stride,version,tail): %d --" % len(orden))
for k, v in orden[:40]:
    print("  count=%-5d stride=%-3d version=%d tail=%d : tablas %4d  bytes %9d  payloads unicos %4d"
          % (k[0], k[1], k[2], k[3], len(v), sum(x["len"] for x in v),
             len({x["sha"] for x in v})))
print("  ... (total %d grupos)" % len(orden))

# payloads identicos
por_sha = collections.defaultdict(list)
for f in filas:
    por_sha[f["sha"]].append(f)
print("\npayloads distintos: %d de %d tablas" % (len(por_sha), len(filas)))
mult = sorted(((s, len(v), v[0]["len"]) for s, v in por_sha.items() if len(v) > 1),
              key=lambda x: (-x[2] * x[1], -x[1]))
print("sha256 repetidos: %d grupos, %d tablas; los 10 mayores por bytes totales:"
      % (len(mult), sum(m[1] for m in mult)))
for s, n, l in mult[:10]:
    v = por_sha[s]
    print("  %s x%-3d len=%-6d bytes_tot=%-8d ids=%s"
          % (s[:12], n, l, n * l, [x["index"] for x in v[:12]]))

# 20 mayores por bytes
print("\n-- 20 mayores por bytes --")
for f in sorted(filas, key=lambda x: (-x["len"], x["index"]))[:20]:
    print("  #%-5d len=%-7d count=%-5d stride=%-3d version=%d tail=%d zeros=%5.1f%% sha=%s"
          % (f["index"], f["len"], f["count"], f["stride"], f["version"], f["tail"],
             f["zero_pct"], f["sha"][:12]))

# distribucion por stride (tablas y bytes)
print("\n-- reparto por stride (top 15 por bytes) --")
bs = collections.defaultdict(lambda: [0, 0])
for f in filas:
    bs[f["stride"]][0] += 1
    bs[f["stride"]][1] += f["len"]
for s, (n, b) in sorted(bs.items(), key=lambda kv: (-kv[1][1], kv[0]))[:15]:
    print("  stride=%-3d tablas=%4d bytes=%8d" % (s, n, b))

with open(os.path.join(AQUI, "sonda01_filas.json"), "w", encoding="utf-8") as fh:
    json.dump(filas, fh)
