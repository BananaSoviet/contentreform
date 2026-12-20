#!/usr/bin/env python3
"""Censos auxiliares 3.0.0: pool de texto 8B (todo el contenedor), blobs >=604 B, magics de no identificadas."""
import json, os, struct, sys, time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"; sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import bases, tables
from pokopia.tables import registry, textpool

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.dirname(os.path.abspath(__file__))

def main():
    t0 = time.time()
    idx = os.path.join(ROMFS, "LI_C0_R.IDX"); binp = os.path.join(ROMFS, "LD_C0_R.BIN")
    entries = ktgl.read_index(idx); bindata = ktgl.read_file(binp)
    base = bases.identify(idx, binp, check_md5=True)
    tables.activate(base.name)
    specs = {s.index: s for s in registry.known(base.name)}

    # 1) texto pool 8B en todo el contenedor (criterio textpool.es_tabla)
    text_tables = []
    blob604 = 0; blob604_bytes = 0
    total_raw = 0
    magic_groups = Counter(); magic_bytes = Counter()
    unknown_counts = Counter()
    for i, e in enumerate(entries):
        total_raw += e.raw_size
        if e.raw_size >= 604:
            blob604 += 1; blob604_bytes += e.raw_size
        blob = ktgl.unpack_entry(bindata, e, i)
        if blob:
            tp = textpool.es_tabla(blob, i)
            if tp is not None:
                starts = tp.starts(blob)
                slots = tp.slots(blob)
                nonempty = [s for s in slots if s]
                text_tables.append((i, tp.count, len(slots), len(nonempty),
                                    sum(len(s) for s in slots),
                                    sum(len(s) + 1 for s in slots)))
        if i not in specs:
            if blob:
                head = blob[:4]
                if len(head) == 4 and all(32 <= c < 127 for c in head):
                    key = repr(head.decode("ascii"))
                else:
                    key = "hex:" + blob[:8].hex()
                magic_groups[key] += 1
                magic_bytes[key] += e.raw_size
                unknown_counts["nonempty"] += 1
                unknown_counts["bytes"] += e.raw_size
            else:
                unknown_counts["empty"] += 1

    t_summary = {
        "tables": len(text_tables),
        "records": sum(x[1] for x in text_tables),
        "slots": sum(x[2] for x in text_tables),
        "nonempty": sum(x[3] for x in text_tables),
        "bytes_no_nul": sum(x[4] for x in text_tables),
        "bytes_with_nul": sum(x[5] for x in text_tables),
        "ids_first": [x[0] for x in text_tables[:20]],
        "includes_desc_ids": sorted(set(range(4905, 4914)) & {x[0] for x in text_tables}),
    }
    result = {
        "texto_pool_8b": t_summary,
        "blobs_ge_604": {"count": blob604, "bytes": blob604_bytes, "total_raw": total_raw},
        "unknown_magic_groups": [
            {"magic": k, "entries": n, "bytes": magic_bytes[k]}
            for k, n in magic_groups.most_common(40)
        ],
        "unknown_totals": dict(unknown_counts),
    }
    with open(os.path.join(OUT, "misc-summary.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print("== texto pool 8B ==")
    print(json.dumps(t_summary, ensure_ascii=False, indent=2))
    print("== blobs >=604 B ==")
    print(result["blobs_ge_604"])
    print("== magics de no identificadas (top 40) ==")
    for row in result["unknown_magic_groups"]:
        print(row)
    print("unknown_totals", result["unknown_totals"])
    print("elapsed", round(time.time() - t0, 1))

if __name__ == "__main__":
    main()
