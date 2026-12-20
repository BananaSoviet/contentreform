#!/usr/bin/env python3
"""Censo del contenedor KTGL 3.0.0 (solo lectura). Salidas en el workspace."""
import csv, hashlib, json, os, struct, sys, time
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)

from pokopia.container import ktgl
from pokopia import bases, tables
from pokopia.tables import registry

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.dirname(os.path.abspath(__file__))

def magic_of(blob: bytes) -> str:
    if not blob:
        return ""
    # printable 4..8 bytes prefix, otherwise hex
    head = blob[:8]
    def printable(b):
        return all(32 <= c < 127 for c in b)
    for n in (8, 4):
        if len(head) >= n and printable(head[:n]):
            return repr(head[:n].decode("ascii"))
    return "hex:" + blob[:8].hex()

def main():
    t0 = time.time()
    idx_path = os.path.join(ROMFS, "LI_C0_R.IDX")
    bin_path = os.path.join(ROMFS, "LD_C0_R.BIN")
    entries = ktgl.read_index(idx_path)
    bin_data = ktgl.read_file(bin_path)
    print("entradas", len(entries), "bin", len(bin_data), "md5idx", ktgl.__name__)

    # identify base
    base = bases.identify(idx_path, bin_path, check_md5=True)
    print("base", base.name if base else None)
    if base:
        tables.activate(base.name)

    flags = Counter(e.flag for e in entries)
    raw0 = [i for i, e in enumerate(entries) if e.raw_size == 0]
    pack0 = [i for i, e in enumerate(entries) if e.packed_size == 0]
    both = [i for i, e in enumerate(entries) if e.raw_size == 0 and e.packed_size == 0]
    raw0_packpos = [i for i, e in enumerate(entries) if e.raw_size == 0 and e.packed_size != 0]
    pack0_rawpos = [i for i, e in enumerate(entries) if e.packed_size == 0 and e.raw_size != 0]
    total_raw = sum(e.raw_size for e in entries)
    total_packed = sum(e.packed_size for e in entries)
    empty_summary = {
        "entries": len(entries),
        "flags": dict(sorted(flags.items())),
        "raw_size_0": len(raw0),
        "packed_size_0": len(pack0),
        "both_0": len(both),
        "raw0_packed_pos": [(i, entries[i].packed_size, entries[i].flag) for i in raw0_packpos],
        "packed0_raw_pos": len(pack0_rawpos),
        "total_raw": total_raw,
        "total_packed": total_packed,
        "bin_size": len(bin_data),
        "idx_size": os.path.getsize(idx_path),
    }
    print(json.dumps(empty_summary, ensure_ascii=False, indent=2))

    # unpack every entry, collect stats
    stats = {}
    payloads = {}
    errors = []
    sha_done = 0
    for i, e in enumerate(entries):
        try:
            blob = ktgl.unpack_entry(bin_data, e, i, stats)
        except Exception as exc:
            errors.append((i, repr(exc)))
            blob = b""
        payloads[i] = blob
        if not blob:
            continue
    print("unpack errors", len(errors), "elapsed", round(time.time() - t0, 1))
    print("stats", json.dumps({k: (dict(v) if isinstance(v, dict) else v) for k, v in stats.items()}, ensure_ascii=False))

    # registry specs for 3.0.0
    specs = {s.index: s for s in registry.known("3.0.0")}
    rows = []
    known_checks = []
    for i, e in enumerate(entries):
        blob = payloads[i]
        spec = specs.get(i)
        geometry = "?"
        check = ""
        kind = ""
        confidence = ""
        count_hdr = version_hdr = None
        magic = magic_of(blob) if blob else ""
        if spec is not None:
            kind = spec.kind
            confidence = spec.confidence
            if spec.kind == "text":
                geometry = "64+%d*%d+pool@%s" % (spec.count, spec.stride, spec.pool_start)
            else:
                geometry = "64+%d*%d" % (spec.count, spec.stride)
            try:
                c, v = registry.check_header(spec, blob)
                count_hdr, version_hdr = c, v
                expected_records = spec.header + spec.count * spec.stride
                exact_len = (len(blob) == expected_records) if spec.kind == "records" else (len(blob) >= (spec.pool_start or 0))
                same_count = (c == spec.count)
                same_ver = (spec.version is None or v == spec.version)
                check = "ok" if (exact_len and same_count and same_ver) else "mismatch"
                if spec.kind == "text" and len(blob) < (spec.pool_start or 0):
                    check = "short"
            except Exception as exc:
                check = "fail: %s" % exc
                if len(blob) >= 8:
                    count_hdr, version_hdr = struct.unpack_from("<II", blob, 0)
        rows.append({
            "id": i, "raw_size": e.raw_size, "packed_size": e.packed_size,
            "flag": e.flag, "registry": "si" if spec else "no",
            "kind": kind, "confidence": confidence,
            "geometry": geometry, "check": check,
            "count_hdr": "" if count_hdr is None else count_hdr,
            "version_hdr": "" if version_hdr is None else version_hdr,
            "magic": magic,
        })
        if spec is not None:
            known_checks.append((i, spec.kind, confidence, check, len(blob), e.raw_size, spec.count, spec.stride, spec.version))

    # CSV complete index
    csv_path = os.path.join(OUT, "indice-tablas-3.0.0.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # unknown analysis
    known_rows = [r for r in rows if r["registry"] == "si"]
    unk_rows = [r for r in rows if r["registry"] == "no"]
    unk_nonempty = [r for r in unk_rows if r["raw_size"] > 0]
    unk_empty = [r for r in unk_rows if r["raw_size"] == 0]
    known_bytes = sum(r["raw_size"] for r in known_rows)
    unk_bytes = sum(r["raw_size"] for r in unk_rows)
    unk_nonempty_bytes = sum(r["raw_size"] for r in unk_nonempty)
    summary = {
        "entries": len(entries),
        "registry_specs": len(specs),
        "known_ids_present": len(known_rows),
        "known_ok": sum(1 for r in known_rows if r["check"] == "ok"),
        "known_fail": [(r["id"], r["check"], r["count_hdr"], r["version_hdr"], r["raw_size"]) for r in known_rows if r["check"] != "ok"],
        "known_bytes": known_bytes,
        "unknown_entries": len(unk_rows),
        "unknown_nonempty": len(unk_nonempty),
        "unknown_empty": len(unk_empty),
        "unknown_bytes": unk_bytes,
        "unknown_nonempty_bytes": unk_nonempty_bytes,
        "unknown_magic_top": Counter(r["magic"] for r in unk_rows if r["magic"]).most_common(30),
        "known_checks": known_checks,
    }
    with open(os.path.join(OUT, "container-summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"empty": empty_summary, "stats": {k: (dict(v) if isinstance(v, dict) else v) for k, v in stats.items()}, "errors": errors, "summary": summary}, fh, ensure_ascii=False, indent=2, default=str)

    print("== known checks ==")
    for row in known_checks:
        print(row)
    print("== summary ==")
    for k, v in summary.items():
        if k != "known_checks":
            print(k, "=", v)
    print("== top unknown by bytes ==")
    for r in sorted(unk_rows, key=lambda r: -r["raw_size"])[:30]:
        print(r["id"], r["raw_size"], "flag", r["flag"], "magic", r["magic"])
    print("== unknown nonempty all ==")
    for r in unk_nonempty:
        print(r["id"], r["raw_size"], "packed", r["packed_size"], "flag", r["flag"], "magic", r["magic"])
    print("elapsed", round(time.time() - t0, 1))

if __name__ == "__main__":
    main()
