# -*- coding: utf-8 -*-
"""t_07b3758b sonda 6 — anotaciones de tablas en los mapeos de Modtopia.

Lee los comentarios de mappings/{2.0.1,3.0.0}.toml (solo lectura) y extrae
menciones "table N" / "tables N" / "(table N)" con su texto. Para cada id
mencionado comprueba, en el dump 2.0.1a, si la entrada es records64 y su
geometria; y busca en las 2.450 records64 3.0.0 la de mismo payload (sha256).
Deja informes/t_07b3758b/sondas/sonda06_anotaciones.json.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import re
import struct
import sys

RAIZ = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, RAIZ)
from pokopia.container import ktgl  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R2 = "C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs"
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
MAPS = "C:/Proyectos/dev/blocitto/runtime/third_party/modtopia/mappings"

filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
by3 = {f["index"]: f for f in filas}

# --- 1) parseo de menciones
pat = re.compile(r"(?i)\btables?\s+#?(\d{1,5})\b")
pat_tab = re.compile(r"(?i)tables?\s+#?(\d{1,5})")
textos = collections.defaultdict(list)
for fn in ("2.0.1.toml", "3.0.0.toml"):
    ruta = os.path.join(MAPS, fn)
    for ln, line in enumerate(open(ruta, encoding="utf-8"), 1):
        if "#" not in line and "=" not in line:
            continue
        com = line.split("#", 1)[1].strip() if "#" in line else ""
        for m in pat_tab.finditer(com):
            n = int(m.group(1))
            # contexto: 70 chars alrededor
            a = max(0, m.start() - 50)
            textos[n].append("%s:%d %s" % (fn, ln, com[a:m.end() + 60].strip()))
print("ids de tabla mencionados en comentarios: %d" % len(textos))

# --- 2) geometria 2.0.1a para los mencionados
e2 = ktgl.read_index(os.path.join(R2, "LI_C0_R.IDX"))
b2 = ktgl.read_file(os.path.join(R2, "LD_C0_R.BIN"))


def geo(blob):
    if len(blob) < 64 or any(blob[8:64]):
        return None
    c, v = struct.unpack_from("<II", blob, 0)
    if not (1 <= c <= 20000 and v <= 3):
        return None
    hs = [(s, t) for s in range(1, 260) for t in (0, 4) if 64 + c * s + t == len(blob)]
    if not hs:
        return None
    return (c, hs[0][0], v, hs[0][1], hs)


# hashes de las 2.450 (3.0.0) ya estan en filas
sha3 = collections.defaultdict(list)
for f in filas:
    sha3[f["sha"]].append(f["index"])

anot = {}
for n in sorted(textos):
    r = {"id": n, "menciones": textos[n][:4], "r64_201a": None, "c97_300": []}
    if n < len(e2) and e2[n].raw_size:
        blob = ktgl.unpack_entry(b2, e2[n], n)
        g = geo(blob)
        if g:
            r["r64_201a"] = {"count": g[0], "stride": g[1], "version": g[2], "tail": g[3],
                             "len": len(blob), "stride_alt": g[4]}
            h = hashlib.sha256(blob).hexdigest()
            r["c97_300"] = sorted(sha3.get(h, []))
            # si no hay por sha, probar mismo id en 3.0.0 si su geometria casa
            f3 = by3.get(n)
            if not r["c97_300"] and f3 and (f3["count"], f3["stride"], f3["version"], f3["tail"]) == (g[0], g[1], g[2], g[3]):
                r["c97_300_mismo_id"] = [n]
    anot[n] = r

con_r64 = [n for n, r in anot.items() if r["r64_201a"]]
con_300 = [n for n, r in anot.items() if r["c97_300"]]
solo_300 = [n for n, r in anot.items() if r.get("c97_300_mismo_id")]
print("mencionados que son records64 en 2.0.1a: %d de %d" % (len(con_r64), len(anot)))
print("  de ellos, con gemela records64 3.0.0 por sha: %d" % len(con_300))
print("  sin sha pero mismo id con igual geometria en 3.0.0: %d" % len(solo_300))

print("\n== mencionados records64 (2.0.1a) y su gemela 3.0.0 ==")
for n in con_r64:
    r = anot[n]
    g = r["r64_201a"]
    print("#%-5d %-32s 3.0.0 %-12s  %s" % (
        n, "c=%d s=%d v=%d t=%d" % (g["count"], g["stride"], g["version"], g["tail"]),
        r["c97_300"] or r.get("c97_300_mismo_id") or [],
        r["menciones"][0][:110]))

json.dump(anot, open(os.path.join(AQUI, "sonda06_anotaciones.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\nescrito sonda06_anotaciones.json")
