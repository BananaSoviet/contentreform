#!/usr/bin/env python3
"""Censo de textos 3.0.0 con la geometria medida: desc 8 B/pool 32.064; names 32 B/pool 128.070."""
import json, os, struct, sys, time
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"; sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import bases

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.dirname(os.path.abspath(__file__))
LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")

def script_stats(slots):
    c = Counter(); nchars = 0; bad = 0
    for s in slots:
        if not s:
            continue
        try:
            t = s.decode("utf-8")
        except UnicodeDecodeError:
            bad += 1
            continue
        for ch in t:
            nchars += 1
            o = ord(ch)
            if 0x3040 <= o <= 0x309F: c["hiragana"] += 1
            elif 0x30A0 <= o <= 0x30FF: c["katakana"] += 1
            elif 0xAC00 <= o <= 0xD7AF: c["hangul"] += 1
            elif 0x4E00 <= o <= 0x9FFF: c["cjk"] += 1
            elif o > 0x7F: c["latin_nonascii"] += 1
            else: c["ascii"] += 1
            if ch in "ñÑ¿¡": c["es_marca"] += 1
            if ch in "çœÇŒ": c["fr_marca"] += 1
            if ch in "äöüßÄÖÜ": c["de_marca"] += 1
    return nchars, bad, dict(c)

def analyze_desc(blob):
    count, version = struct.unpack_from("<II", blob, 0)
    stride = 8
    pool_start = 64 + stride * count
    pool = blob[pool_start:]
    # formula a - stride*(count-r), contiguidad y b
    starts = []
    bvals = Counter()
    ok_before_nul = 0
    for r in range(count):
        a, b = struct.unpack_from("<II", blob, 64 + r * stride)
        bvals[b] += 1
        ini = a - stride * (count - r)
        starts.append(ini)
        if 0 <= ini < len(pool) and (ini == 0 or pool[ini - 1] == 0):
            ok_before_nul += 1
    # cadenas contiguas y NUL
    slots = []
    contiguous = 0
    prev_end = -1
    for ini in starts:
        if not (0 <= ini < len(pool)):
            slots.append(None); continue
        fin = pool.find(b"\x00", ini)
        if fin < 0:
            slots.append(None); continue
        if ini == prev_end + 1:
            contiguous += 1
        prev_end = fin
        slots.append(pool[ini:fin])
    nonempty = [s for s in slots if s]
    tail = len(pool) - (prev_end + 1) if prev_end >= 0 else None
    nchars, bad, stats = script_stats(nonempty)
    return {
        "count_hdr": count, "version_hdr": version, "stride_medido": stride,
        "pool_start_medido": pool_start, "pool_bytes": len(pool),
        "ok_before_nul": ok_before_nul, "contiguas": contiguous,
        "slots": len(slots), "none_slots": sum(1 for s in slots if s is None),
        "nonempty": len(nonempty),
        "bytes_nonempty_no_nul": sum(len(s) for s in nonempty),
        "bytes_nonempty_with_nul": sum(len(s) + 1 for s in nonempty),
        "tail_bytes": tail, "b_dist": dict(bvals.most_common()),
        "chars": nchars, "bad_utf8_slots": bad, "scripts": stats,
    }

def analyze_names(blob):
    count, version = struct.unpack_from("<II", blob, 0)
    stride = 32
    base_pool = 64 + stride * count
    gap = blob[base_pool:base_pool + 6]
    pool_start = base_pool + 6
    pool = blob[pool_start:]
    slots = pool.split(b"\x00")
    terminated = slots and slots[-1] == b""
    if terminated:
        slots = slots[:-1]
    else:
        slots = slots
    nonempty = [s for s in slots if s]
    nchars, bad, stats = script_stats(nonempty)
    return {
        "count_hdr": count, "version_hdr": version, "stride_medido": stride,
        "records_end": base_pool, "gap_6_zeros": all(x == 0 for x in gap),
        "pool_start_medido": pool_start, "pool_bytes": len(pool),
        "slots": len(slots), "nonempty": len(nonempty),
        "bytes_nonempty_no_nul": sum(len(s) for s in nonempty),
        "bytes_nonempty_with_nul": sum(len(s) + 1 for s in nonempty),
        "tail_bytes": 0 if terminated else len(slots[-1]) if slots else None,
        "chars": nchars, "bad_utf8_slots": bad, "scripts": stats,
    }

def main():
    t0 = time.time()
    idx = os.path.join(ROMFS, "LI_C0_R.IDX"); binp = os.path.join(ROMFS, "LD_C0_R.BIN")
    entries = ktgl.read_index(idx); bindata = ktgl.read_file(binp)
    base = bases.identify(idx, binp, check_md5=True)
    spec = bases.by_name(base.name)
    print("base", base.name, "bases.py desc_start", spec.text_desc_start, "names_start", spec.text_names_start,
          "count", spec.text_count, "pool_desc_declarado", spec.text_pool_desc, "pool_names_declarado", spec.text_pool_names)
    print("es index en NAMES_LANGS =", LANGS.index("es"))
    out = {"base": base.name, "desc": [], "names": [], "familias": {}}
    for fam, start, fn in (("desc", spec.text_desc_start, analyze_desc),
                           ("names", spec.text_names_start, analyze_names)):
        ids = list(range(start, start + len(LANGS)))
        agg = {"start": start, "ids": ids, "tables": 0, "records": 0, "slots": 0,
               "nonempty": 0, "bytes_nonempty_no_nul": 0, "bytes_nonempty_with_nul": 0,
               "pool_bytes": 0, "pool_starts": set()}
        print("\n== %s %s ==" % (fam, ids))
        for i, tid in enumerate(ids):
            blob = ktgl.unpack_entry(bindata, entries[tid], tid)
            r = fn(blob)
            r.update({"id": tid, "idioma": LANGS[i], "payload_bytes": len(blob)})
            out[fam].append(r)
            agg["tables"] += 1
            agg["records"] += r["count_hdr"]
            agg["slots"] += r["slots"]
            agg["nonempty"] += r["nonempty"]
            agg["bytes_nonempty_no_nul"] += r["bytes_nonempty_no_nul"]
            agg["bytes_nonempty_with_nul"] += r["bytes_nonempty_with_nul"]
            agg["pool_bytes"] += r["pool_bytes"]
            agg["pool_starts"].add(r["pool_start_medido"])
            print("#%d %-5s payload=%d count=%d ver=%d stride=%d pool@%d pool=%d slots=%d nonempty=%d bytes_sin_nul=%d bytes_con_nul=%d okNUL=%s contiguas=%s b=%s" % (
                tid, LANGS[i], len(blob), r["count_hdr"], r["version_hdr"], r["stride_medido"],
                r["pool_start_medido"], r["pool_bytes"], r["slots"], r["nonempty"],
                r["bytes_nonempty_no_nul"], r["bytes_nonempty_with_nul"],
                r.get("ok_before_nul", r.get("gap_6_zeros")), r.get("contiguas", "-"),
                r.get("b_dist", "-")))
            print("    scripts", r["scripts"], "chars", r["chars"], "bad_utf8", r["bad_utf8_slots"])
        agg["pool_starts"] = sorted(agg["pool_starts"])
        out["familias"][fam] = agg
        print("RESUMEN", fam, agg)
    out["elapsed_s"] = round(time.time() - t0, 2)
    with open(os.path.join(OUT, "text2-summary.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("elapsed", out["elapsed_s"])

if __name__ == "__main__":
    main()
