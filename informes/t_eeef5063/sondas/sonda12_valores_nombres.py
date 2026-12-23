# -*- coding: utf-8 -*-
"""Para cada byte de #44: valores -> cuantos, bolsillo/uso dominante, 4 nombres de ejemplo."""
from comun_ee import p3, u16, rows3, N, viva, f3, nombre
from collections import Counter, defaultdict

info = {}
for r in range(4096):
    it = u16(p3[r], 6)
    if 0 < it < N and viva(it):
        row = rows3[it]
        info[r] = dict(name=nombre(it), pocket=row[38], use=row[46], cls=row[42],
                       type=f3(row, 30), npc=f3(row, 20))
    else:
        info[r] = dict(name="(sin item)", pocket=-1, use=-1, cls=-1, type=-1, npc=-1)

def show(off, size="u8"):
    if size == "u8":
        vals = [p3[r][off] for r in range(4096)]
    else:
        vals = [int.from_bytes(p3[r][off:off + 2], "little") for r in range(4096)]
    c = Counter(vals)
    print("\n+%02d %s : %d valores" % (off, size, len(c)))
    for v, n in c.most_common(9):
        rows = [r for r in range(4096) if vals[r] == v]
        pk = Counter(info[r]["pocket"] for r in rows).most_common(2)
        uk = Counter(info[r]["use"] for r in rows).most_common(2)
        nm = []
        for r in rows:
            s = info[r]["name"]
            if s and s not in nm and s != "(sin item)":
                nm.append(s)
            if len(nm) == 5: break
        print("  v=%-5d n=%-4d pocket=%s use=%s  %s" % (v, n, pk, uk, " | ".join(nm)))

for off, sz in ((2, "u16"), (4, "u16"), (8, "u16"), (10, "u16"), (12, "u16"), (14, "u16"),
                (16, "u16"), (22, "u16"), (25, "u8"), (26, "u16"), (27, "u8"), (30, "u16"),
                (32, "u8"), (34, "u16"), (36, "u16"), (37, "u8"), (38, "u8"), (39, "u8"),
                (40, "u8"), (41, "u8"), (42, "u8"), (43, "u8"), (44, "u8"), (45, "u8"),
                (46, "u8"), (47, "u8"), (48, "u8"), (49, "u8"), (50, "u8"), (51, "u8"),
                (52, "u8"), (53, "u8"), (54, "u8"), (55, "u8"), (58, "u16"), (59, "u8"),
                (60, "u8"), (61, "u8"), (62, "u8"), (63, "u8"), (64, "u8"), (66, "u8"),
                (67, "u8"), (68, "u8"), (69, "u8"), (70, "u8"), (71, "u8"), (72, "u8"),
                (73, "u8"), (76, "u8"), (80, "u8"), (81, "u8"), (82, "u8")):
    show(off, sz)
