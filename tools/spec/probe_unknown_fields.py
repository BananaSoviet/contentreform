# -*- coding: utf-8 -*-
"""Estadistica de los 15 campos `unknown` de la ficha de item (#983).

Uso:
    python tools/spec/probe_unknown_fields.py [ROMFS] [--section all|desc|shape|seq|dep|join|names|save]
                                              [--save <dir>] [--top N]

Solo lee el dump y, si se pide §7, el save (siempre en modo lectura).  No imprime
texto del juego: ni un nombre, ni una descripcion.  Solo offsets, cardinalidades,
recuentos, tasas y probabilidades.

Las secciones y lo que prueban:

  desc   §1  histograma y cardinalidad de cada campo (criterio C1)
  shape  §2  descomposicion en bytes (¿un u16 son dos campos de 8 bits?) y bits
  seq    §3  estructura de rachas y correlacion con el orden de la tabla
  dep    §4  dependencia funcional entre campos (¿b = f(a) en las 4600 filas?)
  join   §5  cruce por contenido con #40/#41/#42/#43/#44/#34 y desplazamientos
  names  §6  ¿es algun campo un indice a la tabla de nombres? (#4650)
  save   §7  contraste con la bolsa del save (ids, cantidades y bits altos)

La tasa de acierto de §5 y §6 se compara con su **probabilidad bajo
independencia** (producto de las marginales empiricas), no con un umbral a ojo:
un valor disperso casi nunca coincide con otro disperso, asi que el azar no es 0.
"""
import argparse
import math
import os
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_spec_names import read_index, unpack          # noqa: E402
from measure_item_row import FIELDS, ROW, HDR             # noqa: E402

EID = 983
DEFAULT_ROMFS = r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
NAME_TABLE = {"jp": 4645, "en": 4646, "es": 4650}
# Tablas destino de 64 B de cabecera: entrada -> (filas, stride, nombre de trabajo)
TARGETS = {
    34: (4096, 8, "T34"),
    40: (4096, 80, "T40"),
    41: (4096, 16, "T41"),
    42: (256, 4, "T42"),
    43: (4096, 8, "T43"),
    44: (4096, 100, "T44"),
    45: (4096, 4, "T45"),
}
# `+26` se resolvio en esta tarjeta (docs/SPEC-ITEM-ROW.md §15.1) y en el mapa de campos de
# measure_item_row.py ya figura como `measured`. Aqui se mantiene dentro del conjunto analizado
# porque el analisis de esta sonda ES el que lo resolvio y porque §8 lo usa como clave de familia:
# la lista de campos que estudia este instrumento no cambia cuando cambia el veredicto.
FIELDS = [(off, w, n, "unknown" if n == "key_26" else c) for off, w, n, c in FIELDS]
UNKNOWN = [name for off, width, name, conf in FIELDS if conf == "unknown"]
NUMERIC = [(off, width, name) for off, width, name, conf in FIELDS
           if conf != "reserved"]


# ---------------------------------------------------------------- estadistica
def load(romfs):
    idx = read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    with open(os.path.join(romfs, "LD_C0_R.BIN"), "rb") as fh:
        data = fh.read()
    blob = unpack(data, idx[EID], EID)
    count = struct.unpack_from("<I", blob, 0)[0]
    rows = [blob[HDR + ROW * r:HDR + ROW * (r + 1)] for r in range(count)]
    tables = {}
    for eid, (nrows, stride, label) in TARGETS.items():
        b = unpack(data, idx[eid], eid)
        got = (len(b) - HDR) // stride
        if got != nrows:
            print("# aviso: #%d tiene %d filas de %d B, se esperaban %d"
                  % (eid, got, stride, nrows))
        tables[eid] = [b[HDR + stride * r:HDR + stride * (r + 1)] for r in range(got)]
    names = {lg: unpack(data, idx[eid], eid) for lg, eid in NAME_TABLE.items()}
    return rows, tables, names


def val(row, off, width):
    if width == 1:
        return row[off]
    return struct.unpack_from("<H", row, off)[0]


def column(rows, off, width):
    return [val(r, off, width) for r in rows]


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        mid = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            out[order[k]] = mid
        i = j + 1
    return out


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    dx = math.sqrt(sum((a - mx) ** 2 for a in xs))
    dy = math.sqrt(sum((b - my) ** 2 for b in ys))
    return num / (dx * dy) if dx and dy else 0.0


def spearman(xs, ys):
    return pearson(ranks(xs), ranks(ys))


def normal_two_sided(z):
    """P(|Z| > |z|) con la aproximacion de Abramowitz-Stegun 7.1.26 (|err| < 1.5e-7)."""
    z = abs(z)
    t = 1.0 / (1.0 + 0.2316419 * z)
    poly = t * (0.319381530 + t * (-0.356563782 + t * (1.781477937
                + t * (-1.821255978 + t * 1.330274429))))
    tail = poly * math.exp(-z * z / 2.0) / math.sqrt(2.0 * math.pi)
    return 2.0 * tail


def independence_baseline(a_vals, b_vals):
    """P(a == b) si las dos columnas fuesen independientes: suma_v P(a=v)P(b=v)."""
    ca, cb, n = Counter(a_vals), Counter(b_vals), len(a_vals)
    if not n:
        return 0.0
    return sum((ca[v] / n) * (cb[v] / n) for v in ca)


# ------------------------------------------------------------------ secciones
def sec_desc(rows, live, top):
    print("\n## 1. Descriptiva de los %d campos `unknown` (4600 filas, %d en uso)"
          % (len(UNKNOWN), len(live)))
    print("campo          off  an.  dist  dist_uso   min     max    ceros  no_cero  constante  top valores (valor×filas)")
    for off, width, name, conf in FIELDS:
        if conf != "unknown":
            continue
        col = column(rows, off, width)
        used = [col[r] for r in live]
        distinct = len(set(col))
        c = Counter(col)
        shown = sorted(c.items()) if len(c) <= top else c.most_common(top)
        if len(c) <= top:
            shown.sort()
        print("%-13s %4d %4d %5d %9d %5d %7d %7d %8d %10s  %s"
              % (name, off, width, distinct, len(set(used)), min(col), max(col),
                 col.count(0), sum(1 for v in col if v),
                 "SI" if distinct == 1 else "no",
                 " ".join("%d×%d" % (v, n) for v, n in shown)))
    print("\n# constantes en TODO el fichero (relleno con otro nombre): %s"
          % ([n for o, w, n, c in FIELDS
              if c == "unknown" and len({val(r, o, w) for r in rows}) == 1] or "ninguno"))
    print("# constantes solo en filas en uso: %s"
          % ([n for o, w, n, c in FIELDS if c == "unknown"
              and len({val(rows[r], o, w) for r in live}) == 1] or "ninguno"))


def sec_shape(rows, live):
    print("\n## 2. Forma: descomposicion en bytes y bits")
    print("# un u16 con valores multiples de 256 puede ser dos campos de 8 bits;")
    print("# un u8 de pocos valores puede ser un campo de bits. Se mide, no se supone.")
    for off, width, name, conf in FIELDS:
        if conf != "unknown":
            continue
        col = column(rows, off, width)
        used = [col[r] for r in live]
        if width == 2:
            lo = [v & 0xFF for v in col]
            hi = [v >> 8 for v in col]
            mult256 = sum(1 for v in col if v % 256 == 0)
            pairs = len({(a, b) for a, b in zip(lo, hi)})
            print("%-13s u16: distintos bajo=%d alto=%d pares=%d (max %dx%d)  "
                  "multiplos de 256: %d/%d = %.1f%%"
                  % (name, len(set(lo)), len(set(hi)), pairs,
                     len(set(hi)), len(set(lo)), mult256, len(col),
                     100.0 * mult256 / len(col)))
            print("              alto distintos: %s"
                  % sorted(set(hi)))
            if len(set(hi)) <= 8:
                print("              bajo distintos: %s" % sorted(set(lo)))
            # ¿el bajo cambia de rango cuando el alto es != 0?
            lo_hi0 = sorted({a for a, b in zip(lo, hi) if b == 0})
            lo_hiN = sorted({a for a, b in zip(lo, hi) if b != 0})
            print("              bajo con alto=0: %s | bajo con alto!=0: %s"
                  % (lo_hi0[:20], lo_hiN[:20]))
            n_hi0 = sum(1 for b in hi if b == 0)
            print("              filas con alto=0: %d ; con alto!=0: %d"
                  % (n_hi0, len(hi) - n_hi0))
        else:
            bits = Counter()
            for v in col:
                for b in range(8):
                    if v >> b & 1:
                        bits[b] += 1
            print("%-13s u8 : valores %s  bits seteados (bit:filas) %s"
                  % (name, sorted(set(col)),
                     " ".join("%d:%d" % (b, bits[b]) for b in sorted(bits))))
            nonnull = [v for v in col if v]
            if nonnull:
                common = 0xFF
                for v in nonnull:
                    common &= v
                print("              bits presentes en TODOS los valores no nulos: %s"
                      % [b for b in range(8) if common >> b & 1])


def sec_seq(rows, live):
    print("\n## 3. Secuencia: rachas y orden de la tabla")
    print("# runs = numero de tramos de valor constante; el +1 mide si el valor")
    print("# avanza de uno en uno con la fila (reserva/contador) o no.")
    print("campo          runs  racha_max  +0%%    +1%%   otros_delta  rho_orden  rho_orden_uso")
    for off, width, name, conf in FIELDS:
        if conf != "unknown":
            continue
        col = column(rows, off, width)
        runs, longest, cur = 1, 1, 1
        for a, b in zip(col, col[1:]):
            if a == b:
                cur += 1
                longest = max(longest, cur)
            else:
                runs += 1
                cur = 1
        d = Counter(b - a for a, b in zip(col, col[1:]))
        n = len(col) - 1
        used = [col[r] for r in live]
        print("%-13s %5d %9d %6.1f %6.1f  %-14s %8.2f %10.2f"
              % (name, runs, longest, 100.0 * d[0] / n, 100.0 * d[1] / n,
                 str(sorted((k, v) for k, v in d.items() if k not in (0, 1))[:3]),
                 spearman(list(range(len(col))), col),
                 spearman(list(range(len(used))), used)))


def sec_dep(rows):
    print("\n## 4. Dependencia funcional entre campos (b = f(a))")
    print("# determinismo(a->b) = fraccion de filas cuyo b esta determinado por a,")
    print("# tomando para cada valor de a el b mas frecuente. 1.000 = b es copia de a")
    print("# o derivado de el; 0.5 = independiente. Solo se listan >= 0.999 con a no constante.")
    cols = {name: column(rows, off, width) for off, width, name in NUMERIC}
    pairs = []
    for a in cols:
        if len(set(cols[a])) < 2:
            continue
        for b in cols:
            if a == b:
                continue
            best = defaultdict(Counter)
            for va, vb in zip(cols[a], cols[b]):
                best[va][vb] += 1
            hit = sum(c.most_common(1)[0][1] for c in best.values())
            det = hit / len(rows)
            if det >= 0.999:
                pairs.append((det, a, b, len(best)))
    pairs.sort(reverse=True)
    for det, a, b, k in pairs:
        print("  %-13s -> %-13s  determinismo %.4f  (%d valores de origen)" % (a, b, det, k))
    if not pairs:
        print("  ninguna pareja con determinismo >= 0.999")
    print("\n# determinismo de cada campo dado el par de clase (+42,+43):")
    cls = [(r[42], r[43]) for r in rows]
    for off, width, name, conf in FIELDS:
        if conf == "reserved":
            continue
        col = column(rows, off, width)
        best = defaultdict(Counter)
        for k, v in zip(cls, col):
            best[k][v] += 1
        det = sum(c.most_common(1)[0][1] for c in best.values()) / len(rows)
        print("  %-13s %.4f" % (name, det))


def sec_join(rows, tables, live):
    print("\n## 5. Cruce por contenido con otras tablas")
    print("# Para cada (campo, tabla, referencia) se compara el valor del campo con cada")
    print("# columna u8/u16 de la fila destino. Un candidato a referencia de verdad tiene")
    print("# que acertar MUCHO, no un poco mas que el azar: se exige tasa >= 0.25 y razon")
    print("# observado/azar >= 2.0. Prefiltro: si el 75% o mas de la masa del campo cae en")
    print("# valores que esa columna no tiene, la columna se descarta sin recorrer filas.")
    print("# Se imprime solo el mejor offset de cada (campo, tabla, referencia).")
    refs = [("fila", None), ("+12", 12), ("+16", 16), ("+20", 20), ("+22", 22),
            ("+26", 26), ("+36", 36), ("+38", 38), ("+40", 40), ("+56", 56)]
    # valores de cada columna destino, una sola vez (independiente del campo)
    cols = {}
    for eid, (nrows, stride, label) in TARGETS.items():
        trows = tables[eid]
        for toff in range(0, stride):
            for tw in (1, 2):
                if toff + tw > stride:
                    continue
                vals = [int.from_bytes(d[toff:toff + tw], "little") for d in trows]
                identity = all(v == i for i, v in enumerate(vals))
                if identity:
                    continue          # columna identidad de la tabla: acertar no dice nada
                cols[(eid, toff, tw)] = (vals, set(vals))
    print("# columnas identidad descartadas (valor == indice de fila): %s"
          % sum(1 for eid, (n, s, l) in TARGETS.items()
                for toff in range(s) for tw in (1, 2)
                if toff + tw <= s
                and all(int.from_bytes(tables[eid][i][toff:toff + tw], "little") == i
                        for i in range(len(tables[eid])))))
    best_per = []
    n_tests = 0
    for off, width, name, conf in FIELDS:
        if conf != "unknown":
            continue
        col = column(rows, off, width)
        for refname, refoff in refs:
            keys = list(range(len(rows))) if refoff is None else column(rows, refoff, 2)
            pair = [(r, t) for r, t in zip(range(len(rows)), keys) if 0 <= t < 4096]
            if len(pair) < 50:
                continue
            av = [col[r] for r, _t in pair]
            acount = Counter(av)
            best = None
            for eid, (nrows, stride, label) in TARGETS.items():
                trows = tables[eid]
                pair_t = [(r, t) for r, t in pair if t < len(trows)]
                if len(pair_t) < 50:
                    continue
                av_t = [col[r] for r, _t in pair_t]
                for (eid2, toff, tw), (vals, vset) in cols.items():
                    if eid2 != eid:
                        continue
                    mass = sum(c for v, c in acount.items() if v in vset) / len(av)
                    if mass < 0.25:
                        continue
                    for shift in (0, -1, 1, -2, 2):
                        if shift == 0:
                            cmp_vals = [vals[t] for _r, t in pair_t]
                        else:
                            cmp_vals = [vals[t + shift] if 0 <= t + shift < len(vals) else -1
                                        for _r, t in pair_t]
                        base = independence_baseline(av_t, cmp_vals)
                        if not 0.0 < base < 1.0:
                            continue
                        n_tests += 1
                        hit = sum(1 for a, b in zip(av_t, cmp_vals) if a == b)
                        rate = hit / len(pair_t)
                        if rate < 0.25:
                            continue
                        ratio = rate / base
                        if ratio < 2.0:
                            continue
                        distinct_hit = len({a for a, b in zip(av_t, cmp_vals) if a == b})
                        if distinct_hit < 3:
                            continue
                        z = (rate - base) / math.sqrt(base * (1 - base) / len(pair_t))
                        cand = (rate, ratio, z, label, 8 * tw, toff, refname, shift,
                                len(pair_t), distinct_hit)
                        if best is None or cand[:3] > best[:3]:
                            best = cand
            if best is not None:
                best_per.append((best[0], best[1], name, best))
    best_per.sort(reverse=True)
    print("# comparaciones realizadas: %d (campo x tabla x columna x referencia x desplazamiento)"
          % n_tests)
    print("# candidatos (tasa >= 0.25 y x2 el azar): %d" % len(best_per))
    print("campo          tabla  col       via    desp  tasa    azar      razon  z       n     distintos")
    for rate, ratio, name, (_r, _ra, z, label, bits, toff, refname, shift, n, dv) in best_per:
        base = rate / ratio
        print("%-13s %-6s u%-2d@%-4d %-6s %+d   %.3f  %.5f  x%5.2f  %6.1f  %5d  %d"
              % (name, label, bits, toff, refname, shift, rate, base, ratio, z, n, dv))
    exact = [b for b in best_per if b[0] >= 0.95]
    print("\n# de ellos, con tasa >= 0.95 (el campo ES esa columna o casi): %d" % len(exact))
    for rate, ratio, name, (_r, _ra, z, label, bits, toff, refname, shift, n, dv) in exact:
        print("  %-13s == %s u%-2d@%-4d via %-5s desp%+d  %.3f de %d filas  (%d valores distintos)"
              % (name, label, bits, toff, refname, shift, rate, n, dv))


def sec_names(rows, names, live):
    print("\n## 6. ¿Es algun campo un indice a la tabla de nombres? (#4650)")
    print("# Se prueba `slot 6*(v+3-4)` de la tabla de nombres, la misma formula que")
    print("# name_index. Base: 3001 registros, huecos vacios entre ellos.")
    blob = names["es"]
    count = struct.unpack_from("<I", blob, 0)[0]
    slots = []
    pool = 64 + 32 * count
    while pool < len(blob) and blob[pool] == 0:
        pool += 1
    p = pool
    while p < len(blob):
        q = blob.index(0, p)
        slots.append(blob[p:q])
        p = q + 1

    def has_text(r):
        return 0 <= r < count and 0 <= 6 * (r - 4) < len(slots) and bool(slots[6 * (r - 4)])

    total_text = sum(1 for r in range(4, 3001) if has_text(r))
    print("# registros con texto en el slot singular: %d de 2997 (%.1f%%)"
          % (total_text, 100.0 * total_text / 2997))
    base = total_text / 2997.0
    for off, width, name, conf in FIELDS:
        if conf != "unknown" or width != 2:
            continue
        col = column(rows, off, width)
        hits = n = 0
        for r in live:
            v = col[r]
            if v:
                n += 1
                hits += 1 if has_text(v + 3) else 0
        if n < 30:
            continue
        rate = hits / n
        z = (rate - base) / math.sqrt(base * (1 - base) / n)
        print("  %-13s no nulos %4d  acierto %.3f  azar %.3f  z=%+.1f  %s"
              % (name, n, rate, base, z, "SOSPECHOSO" if rate >= 0.9 else ""))


def sec_family(rows, live):
    """+26 como puntero: barrido de base, puntos fijos y que campos son de familia."""
    print("\n## 8. `key_26`: puntero con base fija y campos constantes dentro de la familia")
    print("# Si +26 fuese `base + fila_destino`, entonces la base se delata sola: para la base")
    print("# correcta, las filas destino se apuntan a si mismas (key_26[t] == t + base).")
    print("# Se barre la base y se cuenta cuantos destinos son punto fijo con cada una.")
    k26 = column(rows, 26, 2)
    n = len(rows)
    d = Counter(k26[r] - r for r in live if k26[r])
    base, count = d.most_common(1)[0]
    print("valores de (key_26 - fila) mas comunes: %s" % d.most_common(5))
    print("base elegida: %d (%d filas cumplen key_26 == fila + base)" % (base, count))
    print("barrido de bases vecinas (puntos fijos):")
    for b in range(base - 4, base + 5):
        inside = {k26[r] - b for r in live if k26[r]}
        fx = sum(1 for t in inside if 0 <= t < n and k26[t] == t + b)
        print("   base %d -> %d destinos en rango, %d punto fijo" % (b, len(inside), fx))
    tg = {r: k26[r] - base for r in live if k26[r]}
    inside = {r: t for r, t in tg.items() if 0 <= t < n}
    print("\nfilas con puntero: %d ; dentro de la tabla: %d ; key_26 = 0 (nulo): %d"
          % (len(tg), len(inside), sum(1 for r in live if k26[r] == 0)))
    print("destinos distintos: %d ; se apuntan a si mismas: %d"
          % (len(set(inside.values())), sum(1 for r, t in inside.items() if r == t)))
    group = defaultdict(list)
    for r, t in inside.items():
        group[t].append(r)
    sizes = Counter(len(v) for v in group.values())
    print("tamanos de familia: %s" % sorted(sizes.items())[:8])
    print("familias cuyo destino es la fila menor del grupo: %d de %d"
          % (sum(1 for t, rs in group.items() if min(rs) == t), len(group)))
    print("\n# campos constantes dentro de la familia (solo familias de >= 2 filas):")
    big = [rs for rs in group.values() if len(rs) >= 2]
    print("# familias de >= 2 filas: %d" % len(big))
    for off, width, name, conf in FIELDS:
        if conf == "reserved":
            continue
        const = sum(1 for rs in big
                    if len({val(rows[r], off, width) for r in rs}) == 1)
        print("  %-13s constante en %4d de %4d familias (%.1f%%)"
              % (name, const, len(big), 100.0 * const / len(big)))


def sec_names2(rows, names, live):
    print("\n## 9. Tabla de nombres: ¿los indices de cada campo pisan el mismo registro?")
    print("# Un campo que apunta a nombres distintos de los del item no es un name_index:")
    print("# seria un nombre de otra cosa (categoria, tipo) que vive en la misma tabla.")
    blob = names["es"]
    count = struct.unpack_from("<I", blob, 0)[0]
    pool = 64 + 32 * count
    while pool < len(blob) and blob[pool] == 0:
        pool += 1
    slots, p = [], pool
    while p < len(blob):
        q = blob.index(0, p)
        slots.append(blob[p:q])
        p = q + 1

    def slot(r, k=0):
        i = 6 * (r - 4) + k
        return slots[i] if 0 <= i < len(slots) else b""

    def txt(r, k=0):
        return bool(slot(r, k))

    def plural_rate(recs):
        recs = [r for r in recs if 4 <= r <= 3000]
        return (sum(1 for r in recs if txt(r, 2)) / len(recs)) if recs else 0.0

    def singular_rate(recs):
        recs = [r for r in recs if 4 <= r <= 3000]
        return (sum(1 for r in recs if txt(r)) / len(recs)) if recs else 0.0

    nm = column(rows, 34, 2)
    item_recs = {nm[r] + 3 for r in live if nm[r]}
    print("registros referenciados por name_index: %d" % len(item_recs))
    print("  texto singular %.3f ; texto plural %.3f"
          % (singular_rate(item_recs), plural_rate(item_recs)))
    for off, width, name, conf in FIELDS:
        if conf != "unknown" or width != 2:
            continue
        col = column(rows, off, width)
        recs = {col[r] + 3 for r in live if col[r]}
        if len(recs) < 10:
            continue
        shared = len(recs & item_recs)
        print("  %-13s %4d registros distintos, %d tambien usados como nombre de item "
              "(%.1f%%), singular %.3f, plural %.3f"
              % (name, len(recs), shared, 100.0 * shared / len(recs),
                 singular_rate(recs), plural_rate(recs)))


def sec_pred(rows):
    """P1-P4 de informes/t_a809f6ef/HIPOTESIS-PREVIAS.md (escritas antes de medir)."""
    print("\n## 10. Predicciones P1-P4 (escritas en HIPOTESIS-PREVIAS.md antes de medir)")
    cm = [r[42] for r in rows]
    print("\n# P1: +66 con bit 3 puesto -> clase mayor 10 (se exige diferencia >= 0,30)")
    b3 = [i for i, r in enumerate(rows) if r[66] & 8]
    no3 = [i for i, r in enumerate(rows) if not r[66] & 8]
    p3 = sum(1 for i in b3 if cm[i] == 10) / len(b3)
    p0 = sum(1 for i in no3 if cm[i] == 10) / len(no3)
    print("   con bit 3: %d filas, P(clase 10) = %.3f" % (len(b3), p3))
    print("   sin bit 3: %d filas, P(clase 10) = %.3f" % (len(no3), p0))
    print("   diferencia = %+.3f -> %s" % (p3 - p0, "CUMPLE" if p3 - p0 >= 0.30 else "REFUTADA"))
    print("   reparto de clases con bit 3: %s" % Counter(cm[i] for i in b3).most_common())

    print("\n# P2: +20 como codigo de categoria -> clase constante en >= 90% de sus valores")
    k20 = column(rows, 20, 2)
    by = defaultdict(list)
    for i, v in enumerate(k20):
        if v:
            by[v].append(i)
    big = [v for v, rs in by.items() if len(rs) >= 10]
    const = sum(1 for v in big
                if len({(rows[i][42], rows[i][43]) for i in by[v]}) == 1)
    print("   valores de +20 con >= 10 filas: %d ; con clase constante: %d (%.1f%%)"
          % (len(big), const, 100.0 * const / len(big)))
    print("   -> %s" % ("CUMPLE" if const / len(big) >= 0.90 else "REFUTADA"))

    print("\n# P3 y P4: bytes altos +39 y +57 constantes dentro de la familia (+26)")
    k26 = column(rows, 26, 2)
    base = Counter(k26[r] - r for r in range(len(rows)) if k26[r]).most_common(1)[0][0]
    group = defaultdict(list)
    for r in range(len(rows)):
        t = k26[r] - base
        if k26[r] and 0 <= t < len(rows):
            group[t].append(r)
    fams = [rs for rs in group.values() if len(rs) >= 2]
    for name, off in (("+39", 39), ("+57", 57), ("+59", 59), ("+65", 65)):
        c = sum(1 for rs in fams if len({rows[r][off] for r in rs}) == 1)
        # base de azar: producto de las marginales (probabilidad de coincidir por azar)
        col = [rows[r][off] for r in range(len(rows))]
        n = len(col)
        chance = sum((col.count(v) / n) ** 2 for v in set(col))
        print("   %s constante en %d de %d familias (%.1f%%) ; azar %.1f%% -> %s"
              % (name, c, len(fams), 100.0 * c / len(fams), 100.0 * chance,
                 "CUMPLE" if c / len(fams) >= 0.80 else "REFUTADA"))


def sec_refs(rows, tables):
    """Referencia a `#40`: masa, valores distintos y densidad local (expectativa honesta)."""
    print("\n## 11. `#40` como destino: masa frente a valores distintos frente a densidad local")
    print("# `#40` (4096 filas x 80 B) lleva en +0 su propio indice en 1257 filas y 0 en 2546.")
    print("# Tres formas de contar el acierto de un campo como indice de esas filas:")
    print("#   masa      -> pondera por filas; la falsean dos valores dominantes (ver key_20)")
    print("#   distintos -> pondera por valor; la falsean 1.800 valores que se agolpan donde la")
    print("#                densidad de #40 es alta")
    print("#   densidad local -> para cada valor observado se compara con la densidad de #40 en su")
    print("#                entorno (+-48): es la unica que no premia ni agolpar ni repetir")
    print("# z = (observado - esperado) / desv. tip.; la referencia real da z >> 4, el ruido |z| < 2.")

    def local(mask, v, w=48):
        lo, hi = max(0, v - w), min(len(mask) - 1, v + w)
        seg = mask[lo:hi + 1]
        return sum(seg) / len(seg)

    def score(mask, col):
        cnt = Counter(v for v in col if v)
        inr = [v for v in cnt if v < len(mask)]
        if not inr:
            return None
        obs = sum(1 for v in inr if mask[v])
        ps = [local(mask, v) for v in inr]
        exp = sum(ps)
        var = sum(p * (1 - p) for p in ps)
        mass = sum(cnt[v] for v in inr if mask[v]) / sum(cnt.values())
        return obs, len(inr), exp, (obs - exp) / math.sqrt(var) if var else 0.0, mass

    self40 = [int.from_bytes(r[0:2], "little") == i for i, r in enumerate(tables[40])]
    print("\n# #40: filas con id propio %d de %d" % (sum(self40), len(self40)))
    print("campo          obs/dist   esperado   z      masa")
    for off, width, name, conf in FIELDS:
        if conf == "reserved" or width != 2:
            continue
        r = score(self40, column(rows, off, width))
        if r:
            print("  %-13s %4d/%-5d %8.1f %+6.2f %8.3f"
                  % (name, r[0], r[1], r[2], r[3], r[4]))
    print("\n# controles del metodo:")
    pop41 = [any(r) for r in tables[41]]
    a = score(pop41, column(rows, 12, 2))
    b = score(pop41, column(rows, 34, 2))
    print("  ref_a   -> #41 (positivo conocido, 0.888 de acierto): z = %+.2f" % a[3])
    print("  name_index -> #41 (negativo conocido):                  z = %+.2f" % b[3])


def sec_save(rows, live, save_dir):
    print("\n## 7. Contraste con el save (bolsa del jugador)")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from measure_save_items import page, records, ITEM_ID_MASK
    bag = {}
    for sub in ("G00", "B00"):
        if not os.path.isfile(os.path.join(save_dir, sub, "CMNDAT.BIN")):
            print("# sin %s/CMNDAT.BIN en %s" % (sub, save_dir))
            continue
        _raw, payload = page(save_dir, sub)
        for k, raw, eid, word, cnt in records(payload):
            if eid:
                bag.setdefault(eid, []).append((word >> 13, cnt, sub, k))
    ids = sorted(bag)
    print("# ids distintos en la bolsa: %d ; registros ocupados: %d"
          % (len(ids), sum(len(v) for v in bag.values())))
    print("# de ellos, %d caen en fila en uso de #983 y %d en fila vacia"
          % (sum(1 for i in ids if i in set(live)),
             sum(1 for i in ids if i not in set(live))))
    print("\n# 7.1 ¿alguna columna de la fila es el id del save? (id == fila por construccion)")
    for off, width, name, conf in FIELDS:
        if conf != "unknown":
            continue
        col = column(rows, off, width)
        same = sum(1 for i in ids if col[i] == i)
        print("  %-13s coincide con el id de la fila en %d de %d ids de la bolsa"
              % (name, same, len(ids)))
    print("\n# 7.2 ¿alguna columna correlaciona con la cantidad del stack?")
    print("# Solo con >= 20 ids distintos con un unico stack; rho de Spearman.")
    pairs = [(i, v[0][1]) for i, v in bag.items() if len({x[1] for x in v}) == 1]
    print("# ids con cantidad unica: %d" % len(pairs))
    for off, width, name, conf in FIELDS:
        if conf != "unknown":
            continue
        col = column(rows, off, width)
        xs = [col[i] for i, _c in pairs]
        ys = [c for _i, c in pairs]
        if len(set(xs)) < 2:
            continue
        print("  %-13s rho=%+.3f  (distintos del campo en la bolsa: %d)"
              % (name, spearman(xs, ys), len(set(xs))))
    print("\n# 7.3 bits altos del id en el save (raw >> 13) frente a los campos")
    print("# (word >> 13) es un valor de 19 bits; se compara con cada campo entero y con")
    print("# cada byte de los campos u16. Tambien se prueba la equivalencia")
    print("# (mask_64 != 0) <=> (hay bits altos en el save), que es lo unico que un u16")
    print("# puede expresar de un campo de 19 bits.")
    hi_all = [(i, w >> 13) for i, recs in bag.items() for (hi, _c, _s, _k) in recs for w in
              [(hi << 13) | i]]
    for off, width, name, conf in FIELDS:
        if conf != "unknown":
            continue
        col = column(rows, off, width)
        same = sum(1 for i, hi in hi_all if col[i] == hi)
        hi_byte = sum(1 for i, hi in hi_all if (col[i] >> 8) == hi)
        lo_byte = sum(1 for i, hi in hi_all if (col[i] & 0xFF) == hi)
        print("  %-13s == (raw>>13): %d | byte alto: %d | byte bajo: %d  (de %d registros)"
              % (name, same, hi_byte, lo_byte, len(hi_all)))
    print("\n# 2x2 (mask_64 != 0) x (raw >> 13 != 0):")
    m64 = column(rows, 64, 2)
    a = sum(1 for i, hi in hi_all if m64[i] and hi)
    b = sum(1 for i, hi in hi_all if m64[i] and not hi)
    c = sum(1 for i, hi in hi_all if not m64[i] and hi)
    d_ = sum(1 for i, hi in hi_all if not m64[i] and not hi)
    print("              mask!=0 y hi!=0: %d ; mask!=0 y hi==0: %d" % (a, b))
    print("              mask==0 y hi!=0: %d ; mask==0 y hi==0: %d" % (c, d_))
    print("\n# 7.4 ¿alguna columna es el limite de pila? (count del save <= campo en todos")
    print("# los registros, y con al menos un registro que lo alcanza)")
    for off, width, name, conf in FIELDS:
        if conf != "unknown":
            continue
        col = column(rows, off, width)
        viol = sum(1 for i, v in bag.items() for x in v if x[1] > col[i])
        reach = sum(1 for i, v in bag.items() for x in v if x[1] == col[i] and x[1] > 0)
        if viol == 0 and reach > 0:
            print("  %-13s CANDIDATO: 0 violaciones, %d registros en el limite" % (name, reach))
        else:
            print("  %-13s %d violaciones (count > campo), %d registros en el limite"
                  % (name, viol, reach))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("romfs", nargs="?", default=os.environ.get("ROMFS", DEFAULT_ROMFS))
    ap.add_argument("--section", default="all",
                    choices=["all", "desc", "shape", "seq", "dep", "join", "names",
                             "names2", "fam", "pred", "refs", "save"])
    ap.add_argument("--save", default=None,
                    help="slot del save; por defecto el vivo de Eden")
    ap.add_argument("--top", type=int, default=14,
                    help="cuantos valores por campo se listan en §1 (14 = todos si son <=14)")
    args = ap.parse_args()
    default_save = os.path.expandvars(
        r"%APPDATA%\eden\nand\user\save\0000000000000000"
        r"\F10E468CB820AC187BC31F0843C1398B\0400A3A01EE4C000")
    save_dir = args.save or os.environ.get("SAVE_SLOT", default_save)

    rows, tables, names = load(args.romfs)
    live = [r for r in range(len(rows))
            if not (not any(rows[r][:32]) and struct.unpack_from("<H", rows[r], 32)[0] == 9999
                    and not any(rows[r][34:]))]
    print("# Estadistica de los campos unknown de #%d — tools/spec/probe_unknown_fields.py" % EID)
    print("# ROMFS: %s" % args.romfs)
    print("# filas: %d ; en uso: %d ; vacias: %d ; campos unknown: %d"
          % (len(rows), len(live), len(rows) - len(live), len(UNKNOWN)))
    print("# campos unknown: %s" % ", ".join(UNKNOWN))

    want = args.section
    if want in ("all", "desc"):
        sec_desc(rows, live, args.top)
    if want in ("all", "shape"):
        sec_shape(rows, live)
    if want in ("all", "seq"):
        sec_seq(rows, live)
    if want in ("all", "dep"):
        sec_dep(rows)
    if want in ("all", "join"):
        sec_join(rows, tables, live)
    if want in ("all", "names"):
        sec_names(rows, names, live)
    if want in ("all", "names2"):
        sec_names2(rows, names, live)
    if want in ("all", "fam"):
        sec_family(rows, live)
    if want in ("all", "pred"):
        sec_pred(rows)
    if want in ("all", "refs"):
        sec_refs(rows, tables)
    if want in ("all", "save"):
        if os.path.isdir(save_dir):
            sec_save(rows, live, save_dir)
        else:
            print("\n## 7. Save: no encontrado en %s  (usa --save)" % save_dir)


if __name__ == "__main__":
    main()
