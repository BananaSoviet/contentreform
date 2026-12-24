#!/usr/bin/env python3
"""q10 (solo lectura, 3.0.0): barrido de terminos de peinados, recetas, tutoriales y
mecanicas sobre TODAS las tablas textpool del contenedor (2.693 detectadas por
textpool.es_tabla: 2.684 de §6.3 + las 9 de descripciones #4905-#4913) y las 9 tablas
de nombres #4914-#4922 (stride 32, fuera de es_tabla).

Para cada termino: numero de slots (cadenas) y de tablas con coincidencia, id de cada
tabla duena, y el join con el grupo de #1097 cuando la tabla lo permite:
  - nombres (9 idiomas, #4914..#4922): slot k -> nameIndex = k//6 + 1 -> filas de #1097
  - descripciones (9 idiomas, #4905..#4913): slot k -> nameIndex = k -> filas de #1097
  - nombres de especie ES #5216: fila r -> #1654 fila r, byte +8 (grupo)
Ninguna tabla textpool tiene columna u8 de grupo propia (filas de 8 B o 32 B + pool,
§4 del censo): el reparto {10,11} se mide por esos joins.

No escribe nada. Solo lectura. Sin texto del juego en la salida salvo muestras cortas.
"""
from __future__ import annotations
import os, re, struct, sys, time
from collections import Counter, defaultdict

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import ktgl
from pokopia.tables import registry, textpool

ROM = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")

TERMS = [
    ("peinados", "ES peinado", "peinad", r"\bpeinad[oa]s?\b"),
    ("peinados", "ES peluqueria", "peluquer", r"\bpeluquer[ií]a\b"),
    ("peinados", "ES corte de pelo", "corte de pelo", r"\bcorte de pelo\b"),
    ("peinados", "ES barberia", "barber", r"\bbarber[ií]a\b"),
    ("peinados", "ES estilismo", "estilismo", r"\bestilismo\b"),
    ("peinados", "EN hair", "hair", r"\bhair\w*\b"),
    ("peinados", "EN barber", "barber", r"\bbarber\w*\b"),
    ("recetas", "ES receta", "recet", r"\brecetas?\b"),
    ("recetas", "ES cocina", "cocina", r"\bcocin\w*\b"),
    ("recetas", "ES ingrediente", "ingrediente", r"\bingredientes?\b"),
    ("recetas", "EN recipe", "recipe", r"\brecipes?\b"),
    ("recetas", "EN cooking", "cook", r"\bcook\w*\b"),
    ("recetas", "EN ingredient", "ingredient", r"\bingredients?\b"),
    ("tutoriales", "ES tutorial", "tutorial", r"\btutorial(es)?\b"),
    ("tutoriales", "ES manual", "manual", r"\bmanual(es)?\b"),
    ("tutoriales", "ES guia", "gu\u00eda", r"\bgu[ií]as?\b"),
    ("tutoriales", "EN tutorial", "tutorial", r"\btutorial(s)?\b"),
    ("tutoriales", "EN guide", "guide", r"\bguides?\b"),
    ("mecanicas", "ES mecanica", "mec\u00e1nic", r"\bmec[aá]nic[ao]s?\b"),
    ("mecanicas", "ES buceo", "buce", r"\bbuce[oa]r?\b"),
    ("mecanicas", "ES foto", "foto", r"\bfotos?\b"),
    ("mecanicas", "ES fiesta", "fiesta", r"\bfiesta\w*\b"),
    ("mecanicas", "EN dive", "dive", r"\bdive\w*\b"),
    ("mecanicas", "EN photo", "photo", r"\bphoto\w*\b"),
    ("mecanicas", "EN party", "party", r"\bparty\w*\b"),
]
NAMES = range(4914, 4923)
DESCS = range(4905, 4914)


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def main():
    t0 = time.time()
    registry.activate("3.0.0")
    b = bases.by_name("3.0.0")
    ents = ktgl.read_index(os.path.join(ROM, "LI_C0_R.IDX"))
    data = ktgl.read_file(os.path.join(ROM, "LD_C0_R.BIN"))
    print("== q10 barrido de terminos en textpool (3.0.0, solo lectura) ==")
    print("romfs:", ROM, "| entradas:", len(ents))

    # --- 1) detectar tablas textpool
    tp = {}
    n_vacias = 0
    n_grandes = 0
    bytes_tp = 0
    for i in range(len(ents)):
        e = ents[i]
        if e.raw_size == 0:
            n_vacias += 1
            continue
        blob = ktgl.unpack_entry(data, e, i)
        t = textpool.es_tabla(blob, i)
        if t is not None:
            tp[i] = (t, blob.lower())
            bytes_tp += len(blob)
        elif e.raw_size > 2_000_000:
            n_grandes += 1
    print("entradas con payload 0: %d; con payload >2 MB y no textpool (g1t/pares, §6.3): %d"
          % (n_vacias, n_grandes))
    print("tablas textpool detectadas (es_tabla): %d; bytes: %d" % (len(tp), bytes_tp))
    print("tablas de nombres por idioma #4914..#4922 (stride 32, fuera de es_tabla): 9")
    print("total de tablas barridas: %d (bytes textpool + nombres: %d)"
          % (len(tp) + 9, bytes_tp + sum(len(ktgl.unpack_entry(data, ents[i], i)) for i in NAMES)))

    # --- 2) joins con grupo
    names_blob = ktgl.unpack_entry(data, ents[4919], 4919)
    sp = registry.get(4919, "3.0.0")
    names_es = names_blob[sp.pool_start:].split(b"\0")
    desc_blob = ktgl.unpack_entry(data, ents[4910], 4910)
    desc_es = textpool.parse(4910, desc_blob).slots(desc_blob)
    item_blob = ktgl.unpack_entry(data, ents[b.item_table], b.item_table)
    by_ni = defaultdict(list)
    for r in range(b.item_count):
        f = item_blob[64 + b.item_stride * r:64 + b.item_stride * (r + 1)]
        by_ni[u16(f, 34)].append((r, f[42]))
    b1654 = ktgl.unpack_entry(data, ents[1654], 1654)
    c1654, _ = struct.unpack_from("<II", b1654, 0)
    grp_esp = [b1654[64 + r * 20 + 8] for r in range(c1654)]

    def nom_es(ni):
        k = 6 * (ni - 1)
        return names_es[k].decode("utf-8", "replace") if 0 <= k < len(names_es) and names_es[k] else ""

    def desc_e(ni):
        return desc_es[ni].decode("utf-8", "replace")[:80] if 0 <= ni < len(desc_es) and desc_es[ni] else ""

    # --- 3) barrido
    res = {}
    for grp, label, pre, rx in TERMS:
        R = re.compile(rx.encode("utf-8"))
        pb = pre.lower().encode("utf-8")
        tab_hits = {}
        slots_n = 0
        for tid, (t, low) in tp.items():
            if pb not in low:
                continue
            blob = ktgl.unpack_entry(data, ents[tid], tid)
            pool = blob[t.pool_start:]
            hs = []
            for r, a in enumerate(t.raw_offsets(blob)):
                ini = a - t.stride * (t.count - r)
                if not (0 <= ini < len(pool)):
                    continue
                fin = pool.find(b"\0", ini)
                if fin < 0:
                    continue
                if R.search(pool[ini:fin].lower()):
                    hs.append(r)
            if hs:
                tab_hits[tid] = hs
                slots_n += len(hs)
        for tid in NAMES:
            blob = ktgl.unpack_entry(data, ents[tid], tid)
            s2 = registry.get(tid, "3.0.0")
            ss = blob[s2.pool_start:].split(b"\0")
            hs = [k for k, x in enumerate(ss) if x and R.search(x.lower())]
            if hs:
                tab_hits[tid] = hs
                slots_n += len(hs)
        # joins con #1097 (nombres y desc, 9 idiomas cada familia) y con #1654 (#5216)
        jn, jd = [], []
        for tid in NAMES:
            for k in tab_hits.get(tid, []):
                ni = k // 6 + 1
                if ni in by_ni:
                    jn.append((tid, ni, nom_es(ni)))
        for tid in DESCS:
            for ni in tab_hits.get(tid, []):
                if ni in by_ni:
                    jd.append((tid, ni, desc_e(ni)))
        rows_n = [(r, g, tid, txt) for tid, ni, txt in jn for r, g in by_ni[ni]]
        rows_d = [(r, g, tid, txt) for tid, ni, txt in jd for r, g in by_ni[ni]]
        je = [(r, grp_esp[r] if r < len(grp_esp) else None) for r in tab_hits.get(5216, [])]
        res[(grp, label)] = dict(slots=slots_n, tabs=tab_hits, rows_n=rows_n, rows_d=rows_d, je=je)

    # --- 4) salida
    for grp in ("peinados", "recetas", "tutoriales", "mecanicas"):
        print("\n### GRUPO %s" % grp.upper())
        for g_, label, pre, rx in TERMS:
            if g_ != grp:
                continue
            d = res[(g_, label)]
            top = sorted(d["tabs"].items(), key=lambda kv: (-len(kv[1]), kv[0]))
            tt = " ".join("#%d:%d" % (tid, len(h)) for tid, h in top[:12])
            extra = "" if len(top) <= 12 else " (+%d tablas)" % (len(top) - 12)
            print("  %-16s slots=%-5d tablas=%-3d  %s%s" % (label, d["slots"], len(top), tt, extra))
            for nm, rows in (("nombres->#1097", d["rows_n"]), ("desc->#1097", d["rows_d"])):
                if rows:
                    cg = Counter(g for _, g, *_ in rows)
                    g1011 = sorted({(r, g) for r, g, *_ in rows if g in (10, 11)})
                    print("      join %-14s filas=%d grupos=%s g10/g11=%d %s"
                          % (nm, len(rows), dict(sorted(cg.items())), len(g1011),
                             [(r, g, next((x[3] for x in rows if x[0] == r), "")[:40]) for r, g in g1011[:8]]))
            if d["je"]:
                cg = Counter(g for _, g in d["je"])
                print("      join #5216->#1654  filas=%d grupos=%s g10/g11=%d"
                      % (len(d["je"]), dict(sorted(cg.items())), sum(1 for _, g in d["je"] if g in (10, 11))))

    # --- 5) resumen por grupo
    print("\n-- resumen: coincidencias que tocan filas del DLC 1 (g10) o del bloque nuevo 3.0.0 (g11)")
    for grp in ("peinados", "recetas", "tutoriales", "mecanicas"):
        rows = set()
        nslots = 0
        for (g_, label), d in res.items():
            if g_ != grp:
                continue
            nslots += d["slots"]
            for r, g, *_ in d["rows_n"] + d["rows_d"]:
                if g in (10, 11):
                    rows.add((r, g))
        print("  %-10s slots=%d  filas distintas g10/g11=%d %s"
              % (grp, nslots, len(rows), sorted(rows)))

    # --- 6) detalle de las tablas con coincidencias que NO tienen join
    print("\n-- detalle de tablas sin join (id(filas) r[...] muestra[:64]):")
    cache = {}

    def slots_of(tid):
        if tid not in cache:
            blob = ktgl.unpack_entry(data, ents[tid], tid)
            if tid in NAMES:
                s2 = registry.get(tid, "3.0.0")
                ss = blob[s2.pool_start:].split(b"\0")
            else:
                t = tp[tid][0]
                ss = []
                pool = blob[t.pool_start:]
                for r, a in enumerate(t.raw_offsets(blob)):
                    ini = a - t.stride * (t.count - r)
                    if 0 <= ini < len(pool):
                        fin = pool.find(b"\0", ini)
                        ss.append(pool[ini:fin] if fin >= 0 else b"")
                    else:
                        ss.append(b"")
            cache[tid] = ss
        return cache[tid]

    for grp, label, pre, rx in TERMS:
        d = res[(grp, label)]
        otros = [(tid, h) for tid, h in d["tabs"].items() if tid not in NAMES and tid not in DESCS and tid != 5216]
        if not otros:
            continue
        otros.sort(key=lambda kv: (-len(kv[1]), kv[0]))
        m = []
        for tid, h in otros[:5]:
            ss = slots_of(tid)
            txt = " | ".join(ss[r].decode("utf-8", "replace")[:64] for r in h[:2] if r < len(ss))
            m.append("#%d(%d) r%s %r" % (tid, len(h), h[:4], txt))
        print("  %-16s %s" % (label, "  ".join(m)))

    print("== fin q10 (%.1f s) ==" % (time.time() - t0))


if __name__ == "__main__":
    main()
