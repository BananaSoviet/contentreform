# -*- coding: utf-8 -*-
"""Cold measurement of the name and description tables of a Pokopia container.

Usage: python probe_names.py <ROMFS> <out.json>

Read-only. Prints only counts, offsets, lengths and digests: no string from the
game is stored or printed. Works from the container alone (no kit import).
"""
import hashlib
import json
import os
import struct
import sys
import zlib
from collections import Counter

BLOCK_ALIGN = 128
LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
SIMPLIFIED = set("们这门时里发东车马鸟龙点纸墙树红绿蓝说进来关个为对开气样")
TRADITIONAL = set("們這門時裡發東車馬鳥龍點紙牆樹紅綠藍說進來關個為對開氣樣")
DIACRITICS = {"de": "ßäöü", "es": "ñ¿¡", "fr": "çœèê", "it": "òìùà"}
FUNC = {
    "en": ("the", "and", "of", "with", "a"),
    "de": ("der", "die", "das", "und", "mit"),
    "fr": ("le", "la", "les", "et", "avec"),
    "es": ("el", "la", "los", "y", "con"),
    "it": ("il", "la", "di", "per", "delle"),
}


def align(n, a):
    return (n + a - 1) // a * a


class Container:
    def __init__(self, romfs):
        self.idx = open(os.path.join(romfs, "LI_C0_R.IDX"), "rb").read()
        self.bin = open(os.path.join(romfs, "LD_C0_R.BIN"), "rb").read()
        n = len(self.idx) // 32
        self.n = n
        self.recs = [struct.unpack_from("<qqqq", self.idx, i * 32) for i in range(n)]

    def payload(self, i):
        off, raw, pack, flag = self.recs[i]
        if pack == 0:
            return b""
        if flag == 0:
            return self.bin[off:off + raw]
        bs, nb, hraw = struct.unpack_from("<III", self.bin, off)
        table = struct.unpack_from("<%dI" % nb, self.bin, off + 12)
        pos = align(12 + nb * 4, BLOCK_ALIGN)
        out = []
        for b in range(nb):
            slot = table[b]
            want = min(bs, raw - b * bs)
            chunk = self.bin[off + pos:off + pos + slot]
            if len(chunk) > 4 and chunk[4] == 0x78:
                dec = zlib.decompressobj()
                try:
                    data = dec.decompress(chunk[4:]) + dec.flush()
                except zlib.error:
                    data = None
                if data is not None and dec.eof and len(data) == want:
                    out.append(data)
                    pos = align(pos + slot, BLOCK_ALIGN)
                    continue
            out.append(chunk)
            pos = align(pos + slot, BLOCK_ALIGN)
        return b"".join(out)


def split_pool(blob, pool_start):
    pool = blob[pool_start:]
    slots = []
    p = 0
    while True:
        q = pool.find(b"\x00", p)
        if q < 0:
            slots.append(pool[p:])
            return slots, False
        slots.append(pool[p:q])
        p = q + 1
        if p >= len(pool):
            return slots, True


def text_records_report(blob, count, stride, header=64):
    """Report on the 6 int32 per record relative to their own field."""
    pool_start = header + stride * count + 6
    slots, _ = split_pool(blob, pool_start)
    starts = set()
    pos = pool_start
    for s in slots:
        starts.add(pos)
        pos += len(s) + 1
    land = 0
    total = 0
    values = []
    for r in range(count):
        rec = header + stride * r
        ints = struct.unpack_from("<6i", blob, rec)
        for j, v in enumerate(ints):
            total += 1
            if rec + 4 * j + v in starts:
                land += 1
        values.append(ints)
    return {"fields": total, "land_on_slot_start": land, "values": values}


def lang_profile(slots):
    kana = hangul = simp = trad = 0
    diac = {k: 0 for k in DIACRITICS}
    func = {k: 0 for k in FUNC}
    for s in slots:
        if not s:
            continue
        try:
            t = s.decode("utf-8")
        except UnicodeDecodeError:
            t = s.decode("utf-8", "replace")
        if any("\u3040" <= c <= "\u30ff" for c in t):
            kana += 1
        if any("\uac00" <= c <= "\ud7a3" for c in t):
            hangul += 1
        if any(c in SIMPLIFIED for c in t):
            simp += 1
        if any(c in TRADITIONAL for c in t):
            trad += 1
        for k, chars in DIACRITICS.items():
            if any(c in chars for c in t):
                diac[k] += 1
        low = " " + t.lower() + " "
        for k, words in FUNC.items():
            for w in words:
                if " %s " % w in low:
                    func[k] += 1
                    break
    return {"kana_slots": kana, "hangul_slots": hangul,
            "simplified_slots": simp, "traditional_slots": trad,
            "diacritic_slots": diac, "function_word_slots": func}


def classify(prof):
    if prof["kana_slots"] > 100:
        return "jp"
    if prof["hangul_slots"] > 100:
        return "kr"
    if prof["simplified_slots"] > 100:
        return "zh-CN"
    if prof["traditional_slots"] > 100:
        return "zh-TW"
    d = prof["diacritic_slots"]
    best = max(d, key=lambda k: d[k])
    if d[best] > 50:
        return best
    f = prof["function_word_slots"]
    return max(f, key=lambda k: f[k])


def names_report(c, ids, count, stride):
    out = {"tables": []}
    for i, lang_expected in zip(ids, LANGS):
        off, raw, pack, flag = c.recs[i]
        blob = c.payload(i)
        count_h, version_h = struct.unpack_from("<II", blob, 0)
        reserved_zero = not any(blob[8:64])
        pool_start = 64 + stride * count_h
        sep = blob[pool_start:pool_start + 6]
        # names: the pool starts 6 zero bytes after the record area
        pool_start = 64 + stride * count_h + 6
        slots_all, terminated = split_pool(blob, pool_start)
        nonempty = [s for s in slots_all if s]
        bad_utf8 = 0
        for s in nonempty:
            try:
                s.decode("utf-8")
            except UnicodeDecodeError:
                bad_utf8 += 1
        prof = lang_profile(slots_all)
        named_ids = []
        masks = Counter()
        empty_block_ids = []
        beyond_pool = 0
        for r in range(4, count_h + 4):
            k = 6 * (r - 4)
            if k >= len(slots_all):
                beyond_pool += 1
                continue
            blk = slots_all[k:k + 6]
            m = 0
            for j, s in enumerate(blk):
                if s:
                    m |= 1 << j
            masks[m] += 1
            if m:
                named_ids.append(r)
            else:
                empty_block_ids.append(r)
        out["tables"].append({
            "index": i, "lang_expected": lang_expected,
            "payload_size": len(blob), "container_payload_size": raw,
            "index_packed": pack, "index_flag": flag,
            "payload_sha256": hashlib.sha256(blob).hexdigest(),
            "count": count_h, "version": version_h,
            "reserved_56_zero": reserved_zero,
            "separator_6": sep.hex(),
            "pool_start": pool_start, "pool_bytes": len(blob) - pool_start,
            "slots": len(slots_all), "slots_terminated": terminated,
            "nonempty": len(nonempty),
            "bad_utf8": bad_utf8,
            "distinct_strings": len(set(nonempty)),
            "len_min": min(len(s) for s in nonempty),
            "len_max": max(len(s) for s in nonempty),
            "trailing_zeros": len(blob) - (pool_start + sum(len(s) + 1 for s in slots_all)),
            "masks": dict(masks),
            "ids_beyond_pool": beyond_pool,
            "named_ids": len(named_ids),
            "first_named": named_ids[0] if named_ids else None,
            "last_named": named_ids[-1] if named_ids else None,
            "first_unnamed": empty_block_ids[0] if empty_block_ids else None,
            "profile": prof, "classifier": classify(prof),
            "slots_needed_for_all_ids": 6 * (count_h - 4 + 1),
        })
    return out


def desc_report(c, ids, count, stride):
    out = {"tables": []}
    for i, lang_expected in zip(ids, LANGS):
        off, raw, pack, flag = c.recs[i]
        blob = c.payload(i)
        count_h, version_h = struct.unpack_from("<II", blob, 0)
        reserved_zero = not any(blob[8:64])
        pool_start = 64 + stride * count_h
        pool = blob[pool_start:]
        bad_utf8 = 0
        nonempty = 0
        brs = 0
        strings = []
        b_vals = Counter()
        contiguous = True
        pos = 0
        for row in range(count_h):
            a, b = struct.unpack_from("<II", blob, 64 + 8 * row)
            b_vals[b] += 1
            ini_expected = a - 8 * (count_h - row)
            if ini_expected != pos:
                contiguous = False
            fin = pool.find(b"\x00", pos)
            s = pool[pos:fin] if fin >= 0 else pool[pos:]
            if s:
                nonempty += 1
                strings.append(s)
                brs += s.count(b"<br>")
                try:
                    s.decode("utf-8")
                except UnicodeDecodeError:
                    bad_utf8 += 1
            pos = fin + 1 if fin >= 0 else len(pool)
        out["tables"].append({
            "index": i, "lang_expected": lang_expected,
            "payload_size": len(blob), "container_payload_size": raw,
            "index_packed": pack, "index_flag": flag,
            "payload_sha256": hashlib.sha256(blob).hexdigest(),
            "count": count_h, "version": version_h, "stride": stride,
            "reserved_56_zero": reserved_zero,
            "pool_start": pool_start, "pool_bytes": len(pool),
            "slots": count_h, "contiguous": contiguous,
            "nonempty": nonempty, "bad_utf8": bad_utf8,
            "distinct_strings": len(set(strings)),
            "len_min": min(len(s) for s in strings), "len_max": max(len(s) for s in strings),
            "br_markup": brs,
            "trailing_after_last_nul": len(pool) - pos,
            "tail_nonzero": any(pool[pos:]) if not pool[pos:] == b"" else False,
            "b_hist": dict(b_vals),
            "profile": lang_profile(strings),
        })
    return out


def item_report(c, item_id, count, stride, name_count):
    blob = c.payload(item_id)
    count_h, version_h = struct.unpack_from("<II", blob, 0)
    nidx = []
    zero_rows = 0
    for row in range(count_h):
        v = struct.unpack_from("<H", blob, 64 + stride * row + 34)[0]
        nidx.append(v)
        if v == 0:
            zero_rows += 1
    distinct = sorted(set(nidx))
    return {"index": item_id, "payload_size": len(blob), "count": count_h,
            "version": version_h, "stride": stride,
            "reserved_56_zero": not any(blob[8:64]),
            "distinct_nameIndex": len(distinct),
            "max_nameIndex": max(distinct), "zero_rows": zero_rows,
            "rows": count_h, "nameIndex": nidx}


def group_report(names_out, name_ids_by_lang):
    """Slot masks, group A/B and singular/plural relations per language."""
    res = {}
    for t in names_out["tables"]:
        lang = t["lang_expected"]
        res[lang] = t
    return res


def main():
    romfs, out_path = sys.argv[1], sys.argv[2]
    c = Container(romfs)
    base = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
    out = {"romfs": romfs}
    # families: 3.0.0 = desc 4905..4913, names 4914..4922, items 1097; 2.0.1a = 4636..4644 / 4645..4653 / 983
    if c.n == 12897:
        desc_ids = list(range(4905, 4914))
        name_ids = list(range(4914, 4923))
        item_id = 1097
        name_count = 4000
        item_count, item_stride = 6000, 56
        desc_stride = 8
    elif c.n == 12298:
        desc_ids = list(range(4636, 4645))
        name_ids = list(range(4645, 4654))
        item_id = 983
        name_count = 3001
        item_count, item_stride = 4600, 68
        desc_stride = 8
    else:
        raise SystemExit("unknown container (%d entries)" % c.n)
    out["entries"] = c.n
    nm = names_report(c, name_ids, name_count, 32)
    ds = desc_report(c, desc_ids, name_count, desc_stride)
    it = item_report(c, item_id, item_count, item_stride, name_count)

    # per-language block analysis (needs the pools again; cheap enough)
    for t, tid in zip(nm["tables"], name_ids):
        blob = c.payload(tid)
        slots, _ = split_pool(blob, t["pool_start"])
        count_h = t["count"]
        both = a_ne = p_ne = a_longer = a_contains = a_prefix = suffix3 = 0
        plural_eq = prefix5 = 0
        mid_equals_sing = 0
        for r in range(4, count_h + 4):
            k = 6 * (r - 4)
            if k + 6 > len(slots):
                continue
            blk = slots[k:k + 6]
            if not blk[0]:
                continue
            A, P, A2, P2 = blk[0], blk[2], blk[3], blk[5]
            if blk[1] and blk[1] == A:
                mid_equals_sing += 1
            if blk[4] and blk[4] == A:
                pass
            if A == A2 and P == P2:
                both += 1
            else:
                if A != A2:
                    a_ne += 1
                    if len(A2) > len(A):
                        a_longer += 1
                    if A in A2:
                        a_contains += 1
                    if A2.startswith(A):
                        a_prefix += 1
                    m = 0
                    while m < min(len(A), len(A2)) and A[len(A) - 1 - m] == A2[len(A2) - 1 - m]:
                        m += 1
                    if m >= 3:
                        suffix3 += 1
                if P != P2:
                    p_ne += 1
            if P == A:
                plural_eq += 1
            m = 0
            while m < min(len(A), len(P)) and A[m] == P[m]:
                m += 1
            if m >= 5:
                prefix5 += 1
        t["groups"] = {"both_identical": both, "A_ne_A2": a_ne, "P_ne_P2": p_ne,
                       "A2_longer": a_longer, "A_in_A2": a_contains,
                       "A2_startswith_A": a_prefix, "suffix_ge3": suffix3,
                       "plural_eq_singular": plural_eq, "prefix_ge5": prefix5,
                       "slot1_equals_A": mid_equals_sing}

    # description -> item mapping checks
    desc_blob = c.payload(desc_ids[5])  # es
    dcount, dver = struct.unpack_from("<II", desc_blob, 0)
    dstride = 8
    dpool_start = 64 + dstride * dcount
    dstrings = []
    pos = 0
    pool = desc_blob[dpool_start:]
    for row in range(dcount):
        fin = pool.find(b"\x00", pos)
        dstrings.append(pool[pos:fin] if fin >= 0 else pool[pos:])
        pos = fin + 1 if fin >= 0 else len(pool)
    nz_rows = [i for i, v in enumerate(it["nameIndex"]) if v != 0]
    hit = sum(1 for i in nz_rows if it["nameIndex"][i] < dcount and dstrings[it["nameIndex"][i]])
    shifts = {}
    for d in (-3, -2, -1, 1, 2, 3):
        shifts[d] = sum(1 for i in nz_rows
                        if 0 <= it["nameIndex"][i] + d < dcount
                        and dstrings[it["nameIndex"][i] + d])
    out["desc_map"] = {"rows_with_nameIndex_nonzero": len(nz_rows),
                       "hit_at_shift_0": hit, "hit_at_other_shifts": shifts,
                       "desc_rows_with_text": sum(1 for s in dstrings if s),
                       "desc_rows_with_text_used_by_nameIndex":
                           sum(1 for i, s in enumerate(dstrings)
                               if s and i in set(it["nameIndex"]))}
    out["names"] = nm
    out["descs"] = ds
    out["items"] = it

    # name coverage: named ids (es table) vs item rows
    es = nm["tables"][5]
    blob_es = c.payload(name_ids[5])
    slots_es, _ = split_pool(blob_es, es["pool_start"])
    named = set()
    for r in range(4, es["count"] + 4):
        k = 6 * (r - 4)
        if k < len(slots_es) and slots_es[k]:
            named.add(r)
    by_r = Counter(v + 3 for v in it["nameIndex"])
    by_field = Counter(it["nameIndex"])
    out["coverage"] = {
        "named_ids_es": len(named),
        "r_referenced_by_items": len(set(by_r)),
        "r_referencing_named": len(set(by_r) & named),
        "r_referencing_unnamed": len(set(by_r) - named),
        "orphans_named_not_referenced": len(named - set(by_r)),
        "rows_pointing_named": sum(1 for v in it["nameIndex"] if (v + 3) in named),
        "rows_field_alone_pointing_named": sum(1 for v in it["nameIndex"] if v in named),
        "rows_r_out_of_range": sum(1 for v in it["nameIndex"] if not (4 <= v + 3 <= es["count"] + 3)),
    }

    # names identical across languages: ids
    named_by_lang = {}
    for t, tid in zip(nm["tables"], name_ids):
        blob = c.payload(tid)
        slots, _ = split_pool(blob, t["pool_start"])
        named_by_lang[t["lang_expected"]] = set(
            r for r in range(4, t["count"] + 4)
            if 6 * (r - 4) < len(slots) and slots[6 * (r - 4)])
    sets = list(named_by_lang.values())
    out["same_named_set_all_langs"] = all(s == sets[0] for s in sets)

    # record area six-int32 model + word pairs, for es and de
    rec_rep = {}
    for lang, tid in (("es", name_ids[5]), ("de", name_ids[4]), ("jp", name_ids[0])):
        blob = c.payload(tid)
        rep = text_records_report(blob, name_count, 32)
        vals = rep["values"]
        pairs = Counter((v[4], v[5]) for v in vals)
        zero_words = [r for r, v in enumerate(vals) if v[4] == 0 and v[5] == 0]
        prog = [r for r, v in enumerate(vals)
                if all(v[j + 1] - v[j] == -3 for j in range(5))]
        rec_rep[lang] = {
            "fields": rep["fields"], "land_on_slot_start": rep["land_on_slot_start"],
            "zero_word_records": len(zero_words),
            "minus3_progression_records": len(prog),
            "zero_word_equals_progression": set(zero_words) == set(prog),
            "top_pairs": [["0x%08x" % a, "0x%08x" % b, n] for (a, b), n in pairs.most_common(6)],
            "word18_top": [["0x%08x" % a, n] for a, n in Counter(v[4] for v in vals).most_common(4)],
            "first_record_ints": vals[4],
            "id0_ints": vals[0],
        }
    out["records"] = rec_rep

    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True, default=str)
    print("ok", out_path, "entries", c.n, "named_es", out["coverage"]["named_ids_es"],
          "same_set", out["same_named_set_all_langs"])


if __name__ == "__main__":
    main()
