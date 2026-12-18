# -*- coding: utf-8 -*-
"""Medicion de la ficha de item (#983): fuente unica de las cifras de SPEC-ITEM-ROW.md.

Uso:
    python tools/spec/measure_item_row.py [ROMFS]

Solo lee el dump.  No imprime ni un byte de texto del juego: solo offsets, tipos,
rangos, cardinalidades y recuentos.  Salida pensada para citarse literalmente.
"""
import hashlib
import os
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_spec_names import read_index, unpack            # noqa: E402

DEFAULT_ROMFS = r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
EID, ROW, HDR = 983, 68, 64
MD5 = {"LD_C0_R.BIN": "358a672d506ce2b0399149ede64a6760",
       "LI_C0_R.IDX": "7e056a097f28a62f002ad961a611edf8"}

# (offset, ancho, nombre de trabajo, confianza)
FIELDS = [
    (0, 8, "reserved_00", "measured"),
    (8, 2, "value_tier", "inferred"),
    (10, 2, "reserved_10", "measured"),
    (12, 2, "ref_a", "measured"),
    (14, 2, "reserved_14", "measured"),
    (16, 2, "key_16", "unknown"),
    (18, 2, "key_18", "unknown"),
    (20, 2, "key_20", "unknown"),
    (22, 2, "ref_e", "unknown"),
    (24, 2, "enum_24", "inferred"),
    (26, 2, "key_26", "measured"),
    (28, 2, "enum_28", "inferred"),
    (30, 2, "enum_30", "unknown"),
    (32, 2, "marker_32", "measured"),
    (34, 2, "name_index", "measured"),
    (36, 2, "ref_j", "unknown"),
    (38, 2, "key_38", "unknown"),
    (40, 2, "ref_l", "unknown"),
    (42, 1, "class_major", "measured"),
    (43, 1, "class_minor", "measured"),
    (44, 1, "flag_44", "measured"),
    (45, 1, "flag_45", "measured"),
    (46, 1, "reserved_46", "measured"),
    (47, 1, "flag_47", "measured"),
    (48, 1, "flag_48", "measured"),
    (49, 1, "flag_49", "measured"),
    (50, 1, "flag_50", "measured"),
    (51, 1, "flag_51", "measured"),
    (52, 1, "flag_52", "measured"),
    (53, 1, "reserved_53", "measured"),
    (54, 1, "flag_54", "measured"),
    (55, 1, "enum_55", "unknown"),
    (56, 2, "key_56", "unknown"),
    (58, 2, "key_58", "unknown"),
    (60, 1, "flag_60", "measured"),
    (61, 1, "reserved_61", "measured"),
    (62, 1, "reserved_62", "measured"),
    (63, 1, "enum_63", "unknown"),
    (64, 2, "mask_64", "unknown"),
    (66, 1, "enum_66", "unknown"),
    (67, 1, "reserved_67", "measured"),
]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def val(row, off, width):
    if width == 1:
        return row[off]
    if width == 2:
        return struct.unpack_from("<H", row, off)[0]
    return int.from_bytes(row[off:off + width], "little")


def main():
    romfs = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ROMFS
    print("# Medicion de la ficha de item (#%d) — tools/spec/measure_item_row.py" % EID)
    print("# ROMFS: %s" % romfs)
    for name in ("LD_C0_R.BIN", "LI_C0_R.IDX"):
        p = os.path.join(romfs, name)
        got = md5(p)
        print("md5 %-11s %s  %s  (%d B)"
              % (name, got, "OK" if got == MD5[name] else "DISTINTO", os.path.getsize(p)))

    idx = read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    data = open(os.path.join(romfs, "LD_C0_R.BIN"), "rb").read()
    blob = unpack(data, idx[EID], EID)
    count = struct.unpack_from("<I", blob, 0)[0]
    version = struct.unpack_from("<I", blob, 4)[0]
    print("\n## 1. Cabecera")
    print("bytes totales %d ; count %d ; version %d ; 64 + %d*%d = %d"
          % (len(blob), count, version, count, ROW, HDR + count * ROW))
    print("cabecera no nula salvo count/version: %s"
          % (not any(blob[8:HDR])))
    rows = [blob[HDR + ROW * r:HDR + ROW * (r + 1)] for r in range(count)]

    def is_empty(row):
        return (not any(row[:32]) and struct.unpack_from("<H", row, 32)[0] == 0x270F
                and not any(row[34:]))

    empty = {r for r in range(count) if is_empty(rows[r])}
    live = [r for r in range(count) if r not in empty]
    print("\n## 2. Poblacion")
    print("filas vacias %d ; filas en uso %d ; nameIndex != 0 %d ; +42 == 0 %d"
          % (len(empty), len(live),
             sum(1 for r in range(count)
                 if struct.unpack_from("<H", rows[r], 34)[0]),
             sum(1 for r in range(count) if rows[r][42] == 0)))
    print("marcador 9999 en +32: %d de las cuales vacias: %d"
          % (sum(1 for r in range(count)
                 if struct.unpack_from("<H", rows[r], 32)[0] == 0x270F),
             len(empty)))
    print("(vacia por contenido) == (+42 == 0): %s"
          % ({r for r in range(count) if rows[r][42] == 0} == empty))

    print("\n## 3. Campo a campo (4600 filas)")
    print("off  ancho  campo          distintos  min      max     ceros  no_cero  clases")
    total = 0
    for off, width, name, conf in FIELDS:
        col = [val(r, off, width) for r in rows]
        vals = sorted(set(col))
        total += width
        kind = ("reservado" if not any(col) else
                "flag" if set(vals) <= {0, 1} and width == 1 else
                "escala" if len(vals) > 200 else "enum")
        print("+%-3d %5d  %-13s %9d %8d %8d %7d %8d  %s/%s"
              % (off, width, name, len(vals), min(col), max(col),
                 col.count(0), sum(1 for v in col if v), kind, conf))
        if width == 1 and len(vals) <= 12:
            print("      valores: %s" % Counter(col).most_common())
    print("cobertura de la tiling: %d de %d bytes" % (total, ROW))
    gaps = []
    pos = 0
    for off, width, _n, _c in FIELDS:
        if off != pos:
            gaps.append((pos, off))
        pos = off + width
    print("huecos o solapes: %s" % (gaps or "ninguno"))

    print("\n## 4. Grupos por (class_major, class_minor) = (+42, +43)")
    groups = defaultdict(list)
    for r in range(count):
        groups[(rows[r][42], rows[r][43])].append(r)
    for k in sorted(groups, key=lambda k: -len(groups[k])):
        rs = groups[k]
        nlive = sum(1 for r in rs if r not in empty)
        price = Counter(val(rows[r], 8, 2) for r in rs)
        q58 = Counter(val(rows[r], 58, 2) for r in rs)
        mark = Counter(val(rows[r], 32, 2) for r in rs)
        print("\n grupo (+42=%d, +43=%d): %d filas (%d en uso)"
              % (k[0], k[1], len(rs), nlive))
        print("   valor +8  : %s" % sorted(price.items()))
        print("   clave +58 : %s" % sorted(q58.items())[:8])
        print("   +12 != 0  : %d ; +22 != 0 : %d ; +40 != 0 : %d"
              % (sum(1 for r in rs if val(rows[r], 12, 2)),
                 sum(1 for r in rs if val(rows[r], 22, 2)),
                 sum(1 for r in rs if val(rows[r], 40, 2))))
        print("   +32 top   : %s" % mark.most_common(3))
        print("   +32 = 9999: %d" % sum(1 for r in rs if val(rows[r], 32, 2) == 0x270F))

    print("\n## 5. Varianza dentro / entre grupos (solo filas en uso)")
    live_groups = [rs for k, rs in groups.items() if len(rs) > 40 and k[0] != 0]
    print("campo          global  media_dentro  ratio")
    for off, width, name, _conf in FIELDS:
        if not any(val(rows[r], off, width) for r in live):
            continue
        g = len({val(rows[r], off, width) for r in live})
        inner = sum(len({val(rows[r], off, width) for r in rs}) for rs in live_groups)
        mean_inner = inner / len(live_groups)
        print("%-13s %7d %13.1f %6.1f" % (name, g, mean_inner,
                                          g / mean_inner if mean_inner else 0))

    print("\n## 6. Candidatos a indice (rango y destino)")
    targets = {}
    for eid, stride in ((40, 80), (41, 16), (44, 100)):
        b = unpack(data, idx[eid], eid)
        trows = [b[HDR + stride * r:HDR + stride * (r + 1)]
                 for r in range((len(b) - HDR) // stride)]
        targets[eid] = (len(trows), sum(1 for t in trows if not any(t)))
    print("tablas destino: %s" % {k: "%d filas (%d vacias)" % v
                                 for k, v in targets.items()})
    print("campo          max   <4096  <4600  <3001  destino no vacio (valores distintos)")
    for off, width, name, _conf in FIELDS:
        if width != 2:
            continue
        vals = {val(rows[r], off, 2) for r in live} - {0}
        if not vals:
            continue
        mx = max(vals)
        hits = []
        for eid, (n, nem) in targets.items():
            if mx < n:
                b = unpack(data, idx[eid], eid)
                stride = {40: 80, 41: 16, 44: 100}[eid]
                ok = sum(1 for v in vals
                         if any(b[HDR + stride * v:HDR + stride * v + stride]))
                hits.append("#%d %d%%" % (eid, 100 * ok // len(vals)))
        nonempty983 = sum(1 for v in vals if v < count and v not in empty)
        hits.append("#983 %d%%" % (100 * nonempty983 // len(vals)))
        print("+%-3d %-8s %8d %6s %6s %6s  %s"
              % (off, name, mx, mx < 4096, mx < 4600, mx < 3001, " ".join(hits)))

    print("\n## 7. Secuencialidad de +12 (ref_a)")
    v = [val(rows[r], 12, 2) for r in live]
    print("pares consecutivos con +1: %d de %d ; = 0: %d"
          % (sum(1 for a, b in zip(v, v[1:]) if b == a + 1), len(v) - 1,
             v.count(0)))

    print("\n## 8. Valores distintos por campo (maximo 20; el resto se resume)")
    for off, width, name, _conf in FIELDS:
        c = Counter(val(r, off, width) for r in rows)
        items = sorted(c.items())
        shown = items if len(items) <= 20 else items[:20]
        print("+%-3d %-13s %4d distintos: %s%s"
              % (off, name, len(items),
                 " ".join("%d×%d" % (v, n) for v, n in shown),
                 "" if len(items) <= 20 else "  … y %d mas" % (len(items) - 20)))


if __name__ == "__main__":
    main()
