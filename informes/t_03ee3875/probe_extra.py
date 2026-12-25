# -*- coding: utf-8 -*-
"""Extra cold measurements on the name tables, their records and test vectors.

Usage: python probe_extra.py <ROMFS> <out.json>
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


def align(n, a):
    return (n + a - 1) // a * a


class Container:
    def __init__(self, romfs):
        self.idx = open(os.path.join(romfs, "LI_C0_R.IDX"), "rb").read()
        self.bin = open(os.path.join(romfs, "LD_C0_R.BIN"), "rb").read()
        self.n = len(self.idx) // 32
        self.recs = [struct.unpack_from("<qqqq", self.idx, i * 32) for i in range(self.n)]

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
                data = dec.decompress(chunk[4:]) + dec.flush()
                out.append(data)
            else:
                out.append(chunk)
            pos = align(pos + slot, BLOCK_ALIGN)
        return b"".join(out)


def slots_of(blob, pool_start):
    pool = blob[pool_start:]
    out, p = [], 0
    while True:
        q = pool.find(b"\x00", p)
        if q < 0:
            out.append(pool[p:])
            return out, False
        out.append(pool[p:q])
        p = q + 1
        if p >= len(pool):
            return out, True


def main():
    romfs, outp = sys.argv[1], sys.argv[2]
    c = Container(romfs)
    if c.n == 12897:
        name_ids = list(range(4914, 4923))
        desc_ids = list(range(4905, 4914))
        item_id, count = 1097, 4000
    else:
        name_ids = list(range(4645, 4654))
        desc_ids = list(range(4636, 4645))
        item_id, count = 983, 3001
    out = {"entries": c.n}

    res = {}
    blobs = {}
    slots_by = {}
    for lang, tid in zip(LANGS, name_ids):
        blob = c.payload(tid)
        blobs[lang] = blob
        pool_start = 64 + 32 * count + 6
        slots, term = slots_of(blob, pool_start)
        slots_by[lang] = slots
        starts = {}
        pos = pool_start
        for idx, s in enumerate(slots):
            starts[pos] = idx
            pos += len(s) + 1
        # records: six int32 relative to own field, rows 1..count-1
        land_rows1 = 0
        fields_rows1 = 0
        missing = []
        zero_words = 0
        words = Counter()
        minus3 = []
        emptyblock = []
        for r in range(count):
            rec = 64 + 32 * r
            ints = struct.unpack_from("<6i", blob, rec)
            w0, w1 = struct.unpack_from("<II", blob, rec + 24)
            if w0 == 0 and w1 == 0:
                zero_words += 1
            words[(w0, w1)] += 1
            if all(ints[j + 1] - ints[j] == -3 for j in range(5)):
                minus3.append(r)
            if r >= 1:
                for j in range(6):
                    fields_rows1 += 1
                    if rec + 4 * j + ints[j] in starts:
                        land_rows1 += 1
                    else:
                        missing.append((r, j, rec + 4 * j + ints[j]))
            k = 6 * (r - 4)
            if r >= 4 and k + 6 <= len(slots) and not any(slots[k:k + 6]):
                emptyblock.append(r)
        # masks
        named = []
        for r in range(4, count + 4):
            k = 6 * (r - 4)
            if k + 6 <= len(slots) and slots[k]:
                named.append(r)
        res[lang] = {
            "index": tid,
            "fields_rows1": fields_rows1, "land_rows1": land_rows1,
            "missing_examples": missing[:8],
            "row0_ints": struct.unpack_from("<6i", blob, 64),
            "row4_ints": struct.unpack_from("<6i", blob, 64 + 32 * 4),
            "zero_word_pairs_at_24_28": zero_words,
            "top_word_pairs": [["0x%08x" % a, "0x%08x" % b, n]
                               for (a, b), n in words.most_common(8)],
            "minus3_count": len(minus3),
            "minus3_first_last": (minus3[0], minus3[-1]) if minus3 else None,
            "minus3_set_sorted_head": minus3[:8],
            "emptyblock_count": len(emptyblock),
            "emptyblock_equals_minus3": set(emptyblock) == set(minus3),
            "named_count": len(named),
            "named_min_max": (named[0], named[-1]) if named else None,
            "pool_start": pool_start,
            "pool_len": len(blob) - pool_start,
            "slots": len(slots),
        }
        # de middle slots
        if lang in ("de",):
            s1 = s4 = 0
            len1 = []
            for r in range(4, count + 4):
                k = 6 * (r - 4)
                if k + 6 > len(slots) or not slots[k]:
                    continue
                A = slots[k]
                if slots[k + 1] == A:
                    s1 += 1
                if slots[k + 4] == A:
                    s4 += 1
                len1.append(len(slots[k + 1]))
            res[lang]["slot1_equals_A"] = s1
            res[lang]["slot4_equals_A"] = s4
            res[lang]["slot1_len_min_max"] = (min(len1), max(len1))
    out["tables"] = res

    # disambiguate minus3: ids 0..3 included?
    # (minus3 for es printed below)

    # test vectors from es/en/jp/de and the description table
    es = slots_by["es"]
    vec = {}

    def slot_bytes(lang, k):
        blob = blobs[lang]
        pool_start = 64 + 32 * count + 6
        pos = pool_start
        offsets = []
        for s in slots_by[lang]:
            offsets.append(pos)
            pos += len(s) + 1
        s = slots_by[lang][k]
        return offsets[k], len(s), hashlib.sha256(s).hexdigest()

    named = [r for r in range(4, count + 4)
             if 6 * (r - 4) + 6 <= len(es) and es[6 * (r - 4)]]
    first, last = named[0], named[-1]
    unnamed = [r for r in range(4, count + 4)
               if 6 * (r - 4) + 6 <= len(es) and not es[6 * (r - 4)]]
    vec["first_named"] = first
    vec["last_named"] = last
    vec["first_unnamed"] = unnamed[0]
    rows = []
    for label, r, lang in (("first named", first, "jp"), ("first named", first, "en"),
                           ("first named", first, "es"), ("first named", first, "zh-CN"),
                           ("last named", last, "jp"), ("last named", last, "en"),
                           ("last named", last, "es"), ("last named", last, "zh-CN"),
                           ("empty block", unnamed[0], "es"), ("empty block", unnamed[0], "jp")):
        k = 6 * (r - 4)
        for slot_name, kk in (("singular", k), ("plural", k + 2)):
            off, ln, h = slot_bytes(lang, kk)
            rows.append({"case": label, "r": r, "lang": lang, "slot_name": slot_name,
                         "slot_index": kk, "offset": off, "length": ln, "sha256": h})
    vec["rows"] = rows
    # de six-slot block of id 4
    de_rows = []
    for j in range(6):
        off, ln, h = slot_bytes("de", 6 * (first - 4) + j)
        de_rows.append({"slot": j, "offset": off, "length": ln, "sha256": h})
    vec["de_id_first"] = {"r": first, "slots": de_rows}
    out["vectors"] = vec

    # description table vectors and checks
    dblob = c.payload(desc_ids[5])  # es
    dcount = struct.unpack_from("<I", dblob, 0)[0]
    pool_start = 64 + 8 * dcount
    pool = dblob[pool_start:]
    dstrings = []
    p = 0
    astarts = []
    for row in range(dcount):
        a = struct.unpack_from("<I", dblob, 64 + 8 * row)[0]
        astarts.append(pool_start + a - 8 * (dcount - row))
        fin = pool.find(b"\x00", p)
        dstrings.append(pool[p:fin] if fin >= 0 else pool[p:])
        p = fin + 1 if fin >= 0 else len(pool)
    nonempty_rows = [i for i, s in enumerate(dstrings) if s]
    out["desc_es"] = {
        "count": dcount, "pool_start": pool_start,
        "nonempty_rows": len(nonempty_rows),
        "first_nonempty_row": nonempty_rows[0], "last_nonempty_row": nonempty_rows[-1],
        "row_158": {"len": len(dstrings[158]), "sha256": hashlib.sha256(dstrings[158]).hexdigest()},
        "row_2963": {"len": len(dstrings[2963]) if 2963 < len(dstrings) else None,
                     "sha256": hashlib.sha256(dstrings[2963]).hexdigest() if 2963 < len(dstrings) else None},
        "header_a_first_rows": astarts[:6],
        "last_row_a_plus_len": astarts[-1] + len(dstrings[-1]) + 1,
        "payload_len": len(dblob),
    }
    # item rows: r for a handful of rows
    iblob = c.payload(item_id)
    icount, iver = struct.unpack_from("<II", iblob, 0)
    stride = 56 if c.n == 12897 else 68
    idx = [struct.unpack_from("<H", iblob, 64 + stride * r + 34)[0] for r in range(icount)]
    out["items"] = {"count": icount, "version": iver, "stride": stride,
                    "row63_nameIndex": idx[63], "row64_nameIndex": idx[64],
                    "row4001_nameIndex": idx[4001] if icount > 4001 else None,
                    "row63_r": idx[63] + 3, "row64_r": idx[64] + 3}
    with open(outp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    print("ok", outp)


if __name__ == "__main__":
    main()
