# -*- coding: utf-8 -*-
"""Re-check docs/SPEC-NAMES.md against the dump, row by row.

Usage: python tools/spec/verify_spec_names.py <ROMFS> [DOC] [--save <SAVE-SLOT-DIR>]

Parses the tables of the specification and recomputes every figure they state
(entry inventory, language profiles, record words, slot groups, the +3 link of
§6.3, coverage, save resolution, test vectors).  Prints one summary line and a
FAIL line per drifted figure.

The save-dependent figures of §9 (and two rows of §6.2) are checked when the
save slot is available: `--save DIR`, or the default Eden path if it exists.
Without it they are skipped with a note, never assumed.

§9 pins the save it describes by the md5 of its two page files.  The live save is
written by the game while it runs, so those digests move.  When the save passed does
not carry the pinned digests, the figures are checked against the frozen copy of the
pinned save (`--snapshot DIR`, or `build/save-snapshot`, or
`build/t_e4f8d673/save-snapshot`), and the invariants of §9.1 are checked on the save
passed as well.  If neither is available the mismatch is reported as a failure: a
document that cannot be reproduced is not verified.

A save inventory record is 5 bytes at `0x46ECEA` (save version 0x0200017D, i.e.
2.0.1 — the offset is per version, not universal):

  +0  u32  raw    -> item id = raw & 0x1FFF  (13 bits, 0 = empty slot)
                     bits 13..31 = variant and placement of the object
  +4  u8   count  -> stack size, max 255

The first two bytes read as a plain u16 give four B00 records an id above #983's
count (10,208 / 34,278 / 42,546 / 42,548), which the earlier reader reported as
"no row in #983".  §9.1 and §12.3 pin the masked reading: every id of the save is
13 bits and below `count`, the mask changes nothing where bits 13.. are zero, and
those four records resolve to their own names in `es` and `en`.

Read-only, and prints no game text: only offsets, lengths, counts and digests.
"""
import hashlib
import os
import re
import struct
import sys
import zlib
from collections import Counter

INDEX_ENTRY = 32
BLOCK_ALIGN = 128
DEFAULT_SAVE = os.path.expandvars(
    r"%APPDATA%\eden\nand\user\save\0000000000000000\F10E468CB820AC187BC31F0843C1398B"
    r"\0400A3A01EE4C000")
SAVE_HEADER = 0x130
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Frozen copies of the save page §9 belongs to (save data, so it is not in the repository).
SNAPSHOT_CANDIDATES = (
    os.path.join(REPO_ROOT, "build", "save-snapshot"),
    os.path.join(REPO_ROOT, "build", "t_e4f8d673", "save-snapshot"),
)
INVENTORY_OFFSET = 0x46ECEA          # save version 0x0200017D (2.0.1)
INVENTORY_ITEM_BYTES = 5
INVENTORY_SLOTS = 130
ITEM_ID_MASK = 0x1FFF
LANG2ENTRY = {"jp": 4645, "en": 4646, "fr": 4647, "it": 4648, "de": 4649,
              "es": 4650, "zh-TW": 4651, "kr": 4652, "zh-CN": 4653}
SIMPLIFIED = set("们这门时里发东车马鸟龙点纸墙树红绿蓝说进来关个为对开气样")
TRADITIONAL = set("們這門時裡發東車馬鳥龍點紙牆樹紅綠藍說進來關個為對開氣樣")
DIACRITICS = {"de": "ßäöü", "es": "ñ¿¡", "fr": "çœèê", "it": "òìùà"}


# --------------------------------------------------------------------- container
def read_index(path):
    raw = open(path, "rb").read()
    if len(raw) % INDEX_ENTRY:
        raise SystemExit("IDX size %d is not a multiple of %d" % (len(raw), INDEX_ENTRY))
    return [struct.unpack_from("<qqqq", raw, i * INDEX_ENTRY)
            for i in range(len(raw) // INDEX_ENTRY)]


def unpack(data, rec, eid=-1):
    off, raw_size, packed_size, flag = rec
    if packed_size == 0:
        return b""
    slot = data[off:off + packed_size]
    if flag == 0:
        if raw_size != packed_size:
            raise SystemExit("#%d: flag=0 with rawSize != packedSize" % eid)
        return slot
    block_size, n_blocks, hdr_raw = struct.unpack_from("<III", slot, 0)
    if hdr_raw != raw_size or n_blocks != -(-raw_size // block_size):
        raise SystemExit("#%d: header disagrees with the index" % eid)
    pos = (12 + 4 * n_blocks + BLOCK_ALIGN - 1) & ~(BLOCK_ALIGN - 1)
    out = []
    for b in range(n_blocks):
        size = struct.unpack_from("<I", slot, 12 + 4 * b)[0]
        want = min(block_size, raw_size - b * block_size)
        chunk = slot[pos:pos + size]
        payload = None
        if len(chunk) >= 4 and struct.unpack_from("<I", chunk, 0)[0] == len(chunk) - 4:
            obj = zlib.decompressobj()
            try:
                payload = obj.decompress(chunk[4:]) + obj.flush()
            except zlib.error:
                payload = None
        if payload is None and len(chunk) == want:
            payload = chunk
        if payload is None or len(payload) != want:
            raise SystemExit("#%d block %d: undecodable (%d B, want %d)"
                             % (eid, b, size, want))
        out.append(payload)
        pos = (pos + size + BLOCK_ALIGN - 1) & ~(BLOCK_ALIGN - 1)
    return b"".join(out)


def slots_of(blob):
    """Pool start (first non-zero byte after the record area) and (offset, bytes) slots."""
    pool = 64 + 32 * struct.unpack_from("<I", blob, 0)[0]
    while pool < len(blob) and blob[pool] == 0:
        pool += 1
    out, p = [], pool
    while p < len(blob):
        q = blob.index(0, p)
        out.append((p, blob[p:q]))
        p = q + 1
    return pool, out


def num(s):
    return int(s.replace(",", "").replace("**", "").strip())


# T10 ronda 2: the spec quotes ids, not game strings. When a table cell holds the
# placeholder, verify the id link instead of comparing text from the dump.
PLACEHOLDER = re.compile(r"^id ([\d,]+) \(nombre del juego no reproducido\)$")


def slot_text_ok(quoted, raw, r):
    m = PLACEHOLDER.match(quoted.strip())
    if m:
        return num(m.group(1)) == r
    return raw.decode("utf-8", "replace") == quoted


def section(text, start, end):
    """The slice of `text` between two markers (empty if either is missing)."""
    if start not in text:
        return ""
    rest = text.split(start, 1)[1]
    return rest.split(end, 1)[0] if end in rest else rest


def save_page(slot_dir, sub):
    """md5 of the page file and the 130 inventory records of 5 bytes.

    An id is `u32 & 0x1FFF` (13 bits; 0 = empty slot, bits 13..31 = variant and
    placement) and `count` is the byte at +4.  The unmasked u16 and the full u32
    are kept only so the report can show where the mask changes the reading.
    """
    raw = open(os.path.join(slot_dir, sub, "CMNDAT.BIN"), "rb").read()
    length = struct.unpack_from("<i", raw, 0x10)[0]
    data = zlib.decompress(raw[SAVE_HEADER:length])
    words, u16, ids, counts = [], [], [], []
    for k in range(INVENTORY_SLOTS):
        off = INVENTORY_OFFSET + k * INVENTORY_ITEM_BYTES
        rec = data[off:off + INVENTORY_ITEM_BYTES]
        word = struct.unpack_from("<I", rec, 0)[0]
        words.append(word)
        u16.append(word & 0xFFFF)
        ids.append(word & ITEM_ID_MASK)
        counts.append(rec[4])
    return {
        "md5": hashlib.md5(raw).hexdigest(),
        "raw": words,
        "u16": u16,
        "count": counts,
        "ids": ids,
        "occupied": [i for i in ids if i],
        "distinct": sorted({i for i in ids if i}),
    }


def pinned_copy(doc_md5, override=None):
    """The frozen copy of the save §9 describes, as (dir, pages), or (None, None).

    A copy only counts when both page files carry the digests the document pins: a
    snapshot of some other save would verify the document against itself.
    """
    candidates = ((override,) if override else ()) + SNAPSHOT_CANDIDATES
    for cand in candidates:
        if not os.path.isfile(os.path.join(cand, "G00", "CMNDAT.BIN")):
            continue
        pages = {sub: save_page(cand, sub) for sub in ("G00", "B00")}
        if all(pages[sub]["md5"] == doc_md5[sub] for sub in ("G00", "B00")):
            return cand, pages
    return None, None


def common_prefix(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def main():
    argv = sys.argv[1:]
    save_dir = None
    if "--save" in argv:
        i = argv.index("--save")
        save_dir = argv[i + 1]
        del argv[i:i + 2]
    snapshot_dir = None
    if "--snapshot" in argv:
        i = argv.index("--snapshot")
        snapshot_dir = argv[i + 1]
        del argv[i:i + 2]
    if not argv:
        raise SystemExit("usage: verify_spec_names.py <ROMFS> [DOC] [--save DIR] [--snapshot DIR]")
    romfs = argv[0]
    doc = argv[1] if len(argv) > 1 else os.path.join("docs", "SPEC-NAMES.md")
    if save_dir is None and os.path.isdir(DEFAULT_SAVE):
        save_dir = DEFAULT_SAVE
    text = open(doc, encoding="utf-8").read()
    print("save: %s" % (save_dir or "none (save-dependent checks skipped)"))
    idx = read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    data = open(os.path.join(romfs, "LD_C0_R.BIN"), "rb").read()
    cache, fails, checks = {}, [], 0

    def blob_of(eid):
        if eid not in cache:
            cache[eid] = unpack(data, idx[eid], eid)
        return cache[eid]

    def check(ok, label):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append(label)

    # ---------------------------------------------------------- 3.1 / 3.2 inventory
    for line in text.splitlines():
        m = re.match(r"^\| `#(\d+)` \| (\S+) \| ([\d,]+) \| 3,001 \| 2 \| \*?\*?([\d,]+)"
                     r"\*?\*? \| ([\d,]+) \| ([\d,]+) \|(.*)$", line.strip())
        if not m:
            continue
        eid, _lang, size, pool_doc, nslots, nnon, rest = m.groups()
        eid = int(eid)
        blob = blob_of(eid)
        pool, sl = slots_of(blob)
        non = sum(1 for _, t in sl if t)
        check(len(blob) == num(size), "3.x #%d decoded size %d, doc %s" % (eid, len(blob), size))
        check(pool == num(pool_doc), "3.x #%d pool start %d, doc %s" % (eid, pool, pool_doc))
        check(len(sl) == num(nslots), "3.x #%d slots %d, doc %s" % (eid, len(sl), nslots))
        check(non == num(nnon), "3.x #%d non-empty %d, doc %s" % (eid, non, nnon))
        if "<br>" in rest:
            br = sum(1 for _, t in sl if b"<br>" in t)
            extra = re.findall(r"\|\s*([\d,]+)\s*\|", rest)
            if extra:
                check(br == num(extra[0]), "3.2 #%d <br> %d, doc %s" % (eid, br, extra[0]))

    # ------------------------------------------------------------ 6.1 slot masks
    for eid in range(4645, 4654):
        _, sl = slots_of(blob_of(eid))
        masks = set()
        for r in range(4, 3001):
            k = 6 * (r - 4)
            if k + 5 >= len(sl) or not sl[k][1]:
                continue
            mask = 0
            for j in range(6):
                if sl[k + j][1]:
                    mask |= 1 << j
            masks.add(mask)
        want = {4645: 0x01, 4649: 0x3F}.get(eid, 0x2D)
        check(masks == {want}, "6.1 #%d mask %s, expected %#x"
              % (eid, sorted(hex(x) for x in masks), want))

    # ------------------------------------------------------- 7 group A vs group B
    for line in text.splitlines():
        m = re.match(r"^\| (jp|en|fr|it|de|es|zh-TW|kr|zh-CN) \| ([\d,]+) \| ([\d,]+) \|"
                     r" ([\d,]+) \| ([^|]+)\|$", line.strip())
        if not m:
            continue
        lg, same_d, adiff_d, pdiff_d, longer_d = m.groups()
        _, sl = slots_of(blob_of(LANG2ENTRY[lg]))
        rows = [[sl[6 * (r - 4) + j][1] for j in range(6)]
                for r in range(4, 3001) if sl[6 * (r - 4)][1]]
        same = sum(1 for x in rows if x[0] == x[3] and x[2] == x[5])
        adiff = [x for x in rows if x[0] != x[3]]
        pdiff = sum(1 for x in rows if x[2] != x[5])
        check(same == num(same_d), "7 %s groups identical %d, doc %s" % (lg, same, same_d))
        check(len(adiff) == num(adiff_d), "7 %s A!=A' %d, doc %s" % (lg, len(adiff), adiff_d))
        check(pdiff == num(pdiff_d), "7 %s P!=P' %d, doc %s" % (lg, pdiff, pdiff_d))
        if longer_d.strip().isdigit():
            longer = sum(1 for x in adiff if len(x[3]) > len(x[0]))
            check(longer == num(longer_d), "7 %s A'>A %d, doc %s" % (lg, longer, longer_d))

    # ---------------------------------------------- 7 plural == singular, prefix
    for line in text.splitlines():
        m = re.match(r"^\| (en|fr|it|de|es|zh-TW|kr|zh-CN) \| (\d[\d,]*) \([\d.]+ %\)"
                     r" \| ([\d,]+) \|$", line.strip())
        if not m:
            continue
        lg, eq_d, pref_d = m.groups()
        _, sl = slots_of(blob_of(LANG2ENTRY[lg]))
        rows = [[sl[6 * (r - 4) + j][1] for j in range(6)]
                for r in range(4, 3001) if sl[6 * (r - 4)][1]]
        eq = sum(1 for x in rows if x[0] == x[2])
        pref = sum(1 for x in rows if common_prefix(x[0], x[2]) >= 5)
        check(eq == num(eq_d), "7 %s plural==singular %d, doc %s" % (lg, eq, eq_d))
        check(pref == num(pref_d), "7 %s prefix>=5 %d, doc %s" % (lg, pref, pref_d))

    # ------------------------------------------------------------ 3.3 language
    for line in text.splitlines():
        m = re.match(r"^\| `#(\d+)` \| ([\d,]+) \| ([\d,]+) \| ([\d,]+) \| ([\d,]+) \|"
                     r" ([\d,]+) \| ([\d,]+) \| ([\d,]+) \| ([\d,]+) \|", line.strip())
        if not m:
            continue
        eid = int(m.group(1))
        if eid < 4645:
            continue
        _, sl = slots_of(blob_of(eid))
        tx = [t.decode("utf-8", "replace") for _, t in sl if t]
        got = {
            "kana": sum(1 for t in tx if any(0x3040 <= ord(c) <= 0x30FF for c in t)),
            "hangul": sum(1 for t in tx if any(0xAC00 <= ord(c) <= 0xD7A3 for c in t)),
            "simplified": sum(1 for t in tx for c in t if c in SIMPLIFIED),
            "traditional": sum(1 for t in tx for c in t if c in TRADITIONAL),
        }
        for j, key in enumerate(("kana", "hangul", "simplified", "traditional"), start=2):
            check(got[key] == num(m.group(j)),
                  "3.3 #%d %s %d, doc %s" % (eid, key, got[key], m.group(j)))
        for j, key in enumerate(("de", "es", "fr", "it"), start=6):
            hits = sum(1 for t in tx if set(t) & set(DIACRITICS[key]))
            check(hits == num(m.group(j)),
                  "3.3 #%d diacritics %s %d, doc %s" % (eid, key, hits, m.group(j)))

    # ------------------------------------------------------- 4 record word pairs
    recs = blob_of(4650)[64:64 + 32 * 3001]
    pairs = Counter(struct.unpack_from("<8I", recs, 32 * r)[6:] for r in range(3001))
    for line in text.splitlines():
        m = re.match(r"^\| `0x([0-9A-F]{8})` \| `0x([0-9A-F]{8})` \| ([\d,]+) \|$", line.strip())
        if not m:
            continue
        key = (int(m.group(1), 16), int(m.group(2), 16))
        check(pairs.get(key, 0) == num(m.group(3)),
              "4 #4650 pair %#x/%#x is %d, doc %s"
              % (key[0], key[1], pairs.get(key, 0), m.group(3)))

    # ---------------------- 4 value counters vs pair counters, #4649 (de) on flat text
    flat = " ".join(text.split())
    words_de = [struct.unpack_from("<II", blob_of(4649), 64 + 32 * r + 0x18)
                for r in range(3001)]
    val_top = Counter(a for a, _ in words_de if a).most_common(1)[0][0]
    val_n = sum(1 for a, _ in words_de if a == val_top)
    pair_top, pair_n = Counter(p for p in words_de if p != (0, 0)).most_common(1)[0]
    m = re.search(r"most frequent non-zero value of `\+0x18` is `0x([0-9A-F]{8})`.*?"
                  r"in \*\*([\d,]+)\*\* of the 3,001 records", flat)
    if m is None:
        check(False, "4.de value sentence not found")
    else:
        check(int(m.group(1), 16) == val_top,
              "4.de top value %#x, doc %s" % (val_top, m.group(1)))
        check(num(m.group(2)) == val_n,
              "4.de records with that value %d, doc %s" % (val_n, m.group(2)))
    m = re.search(r"combined pair of the whole table is `\((0x[0-9A-F]{8}), (0x[0-9A-F]{8})\)`, "
                  r"in \*\*([\d,]+)\*\* of them", flat)
    if m is None:
        check(False, "4.de pair sentence not found")
    else:
        doc_pair = (int(m.group(1), 16), int(m.group(2), 16))
        check(doc_pair == pair_top, "4.de top pair %r, doc %r" % (pair_top, doc_pair))
        check(num(m.group(3)) == pair_n,
              "4.de records with that pair %d, doc %s" % (pair_n, m.group(3)))
    rest = Counter(b for a, b in words_de if a == val_top and b != pair_top[1])
    m = re.search(r"the other ([\d,]+) carry the same `\+0x18` with `\+0x1C` = "
                  r"`0x([0-9A-F]{8})` \(([\d,]+) records\), `0x([0-9A-F]{8})` \(([\d,]+)\) "
                  r"or `0x([0-9A-F]{8})` \(([\d,]+)\)", flat)
    if m is None:
        check(False, "4.de remainder sentence not found")
    else:
        check(num(m.group(1)) == sum(rest.values()),
              "4.de remaining records %d, doc %s" % (sum(rest.values()), m.group(1)))
        for g in range(2, 8, 2):
            v, n = int(m.group(g), 16), num(m.group(g + 1))
            check(rest.get(v, 0) == n, "4.de +0x1C %#x in %d, doc %d"
                  % (v, rest.get(v, 0), n))
            rest.pop(v, None)
        check(not rest, "4.de unaccounted +0x1C values: %r" % dict(rest))

    # ------------------------ 4 growth of the first int32: endpoint slope and OLS slope
    def signed(s):
        return round(float(s.replace("\u2212", "-")), 2)

    slope = {}
    for lg, eid in (("es", 4650), ("de", 4649), ("jp", 4645)):
        v = [struct.unpack_from("<i", blob_of(eid), 64 + 32 * r)[0] for r in range(3001)]
        named_rows = [(r, x) for r, x in enumerate(v) if r >= 4 and x]
        (r0, x0), (r1, x1) = named_rows[0], named_rows[-1]
        n = len(v)
        mx, my = (n - 1) / 2, sum(v) / n
        ols = (sum((r - mx) * (x - my) for r, x in enumerate(v))
               / sum((r - mx) ** 2 for r in range(n)))
        slope[lg] = ((x1 - x0) / (r1 - r0), ols)
    m = re.search(r"the first one rises \*\*([+\u2212-][\d.]+) B per id\*\* in `es`, "
                  r"\*\*([+\u2212-][\d.]+)\*\* in `de` and \*\*([+\u2212-][\d.]+)\*\* in `jp`", flat)
    if m is None:
        check(False, "4 growth sentence not found")
    else:
        for g, lg in enumerate(("es", "de", "jp"), start=1):
            check(signed(m.group(g)) == round(slope[lg][0], 2),
                  "4 growth %s endpoint %+.2f, doc %s" % (lg, slope[lg][0], m.group(g)))
    m = re.search(r"least-squares fit over all 3,001 records gives ([+\u2212-][\d.]+) / "
                  r"([+\u2212-][\d.]+) / ([+\u2212-][\d.]+)", flat)
    if m is None:
        check(False, "4 OLS sentence not found")
    else:
        for g, lg in enumerate(("es", "de", "jp"), start=1):
            check(signed(m.group(g)) == round(slope[lg][1], 2),
                  "4 growth %s OLS %+.2f, doc %s" % (lg, slope[lg][1], m.group(g)))

    # --------------------------------------------- 5 / 10 UTF-8 validity of the slots
    def invalid_slots(eid):
        _, sl = slots_of(blob_of(eid))
        bad = []
        for k, (off, t) in enumerate(sl):
            try:
                t.decode("utf-8")
            except UnicodeDecodeError:
                bad.append((k, off, len(t)))
        return bad

    for eid in range(4645, 4654):
        bad = invalid_slots(eid)
        check(not bad, "5 #%d: %d invalid UTF-8 slots, doc says 0" % (eid, len(bad)))
    want = {}
    for eid in range(4636, 4645):
        bad = invalid_slots(eid)
        if bad:
            check(len(bad) == 1 and bad[0][0] == 0 and bad[0][1] == 96_096,
                  "10 #%d: unexpected invalid slot %r" % (eid, bad[0]))
            want[eid] = bad[0][2]
    m = re.search(r"exactly \*\*three\*\* slots fail UTF-8 decoding — slot 0 of `#(\d+)` "
                  r"\((\d+) B\), `#(\d+)` \((\d+) B\) and `#(\d+)` \((\d+) B\)", flat)
    if m is None:
        check(False, "10 invalid UTF-8 bullet not found")
    else:
        got = {int(m.group(i)): int(m.group(i + 1)) for i in (1, 3, 5)}
        check(got == want, "10 invalid UTF-8 tables/sizes %r, doc %r" % (want, got))
    m = re.search(r"\*\*3\*\* — all of them slot 0 \(offset 96,096\) of `#(\d+)`, `#(\d+)` "
                  r"and `#(\d+)`", flat)
    if m is None:
        check(False, "5 invalid UTF-8 row not found")
    else:
        check(sorted(int(m.group(i)) for i in (1, 2, 3)) == sorted(want),
              "5 invalid UTF-8 tables %r, measured %r"
              % ([m.group(i) for i in (1, 2, 3)], sorted(want)))

    # ------------------------------------------------------------------ 8 coverage
    items = blob_of(983)
    count_983 = struct.unpack_from("<I", items, 0)[0]
    ni = [struct.unpack_from("<H", items, 64 + 68 * r + 34)[0] for r in range(count_983)]
    _, sl_es = slots_of(blob_of(4650))
    named = {r for r in range(4, 3001) if sl_es[6 * (r - 4)][1]}
    ref_field = {v for v in ni if v}            # revision 1: the +34 field read as r
    ref_r = {v + 3 for v in ref_field}          # revision 2: r = nameIndex + 3
    orphans = sorted(named - ref_r)
    b41 = blob_of(41)
    rows41 = (len(b41) - 64) // 16
    b1172 = blob_of(1172)
    zero1172 = sum(1 for r in orphans if not any(b1172[64 + 20 * r:64 + 20 * r + 20]))
    actual = {
        "named": len(named),
        "unnamed": 2997 - len(named),
        "orphans": len(orphans),
        "distinct nameIndex": len(ref_field),
        "distinct r": len(ref_r),
        "to named": len(ref_r & named),
        "to unnamed": len({v for v in ref_r if 4 <= v <= 3000} - named),
        "nameIndex 0": ni.count(0),
        "rows to named": sum(1 for v in ni if v + 3 in named),
        "rows field as r": sum(1 for v in ni if v in named),
        "empty #41": sum(1 for r in range(rows41)
                        if not any(b41[64 + 16 * r:64 + 16 * r + 16])),
        "partIds": len({struct.unpack_from("<H", b41, 64 + 16 * r + 4)[0]
                        for r in range(rows41)} - {0}),
        "orphans zero 1172": zero1172,
    }
    patterns = {
        "named": r"\*\*Ids with a name\*\* \| \*\*([\d,]+)\*\*",
        "unnamed": r"\*\*Ids without a name\*\* \| \*\*([\d,]+)\*\*",
        "orphans": r'\("orphans"\)\*\* \| \*\*([\d,]+)\*\*',
        "distinct nameIndex": r"Distinct non-zero `nameIndex` values in `#983` \| ([\d,]+)",
        "distinct r": r"… distinct `r = nameIndex \+ 3` \| ([\d,]+)",
        "to named": r"… of which point to a named id \| ([\d,]+)",
        "to unnamed": r"… of which point to an unnamed id \| ([\d,]+)",
        "nameIndex 0": r"Item rows with `nameIndex = 0` \| ([\d,]+)",
        "rows to named": r"Item rows whose `r` has a name \| ([\d,]+)",
        "rows field as r": r"wrong by three \| ([\d,]+)",
        "empty #41": r"All-zero rows of the variation table `#41` \| \*\*([\d,]+)\*\*",
        "partIds": r"Distinct partId values in `#41` \| ([\d,]+)",
    }
    for key, rx in patterns.items():
        m = re.search(rx, text)
        if m is None:
            check(False, "8 row not found in the document: %s" % key)
        else:
            check(actual[key] == num(m.group(1)),
                  "8 %s is %d, doc %s" % (key, actual[key], m.group(1)))

    m = re.search(r"table has its text\. The \*\*([\d,]+)\*\* are, in id order `([\d,\s]+)`", flat)
    if m is None:
        check(False, "8 orphan id list not found in the document")
    else:
        doc_orphans = [num(x) for x in m.group(2).replace(" ", "").split(",") if x]
        check(num(m.group(1)) == len(orphans) and doc_orphans == orphans,
              "8 orphan id list %r, measured %r" % (doc_orphans, orphans))
    m = re.search(r"only \*\*(\d+)\*\* has an all-zero row in `#1172`", flat)
    if m is None:
        check(False, "8 #1172 sentence not found in the document")
    else:
        check(int(m.group(1)) == zero1172,
              "8 orphans with a zero #1172 row is %d, doc %s" % (zero1172, m.group(1)))

    # ------------------------ 4 / 8 / 11.7 / 14 the −3 set vs. the empty-block set
    def six_of(b, r):
        return struct.unpack_from("<6i", b, 64 + 32 * r)

    minus3, zeroword, blocks = {}, {}, {}
    for eid in range(4645, 4654):
        b = blob_of(eid)
        minus3[eid] = {r for r in range(3001)
                       if all(six_of(b, r)[i + 1] - six_of(b, r)[i] == -3 for i in range(5))}
        zeroword[eid] = {r for r in range(3001)
                         if struct.unpack_from("<II", b, 64 + 32 * r + 0x18) == (0, 0)}
        _, sl = slots_of(b)
        blocks[eid] = {r for r in range(4, 3001)
                       if all(not sl[6 * (r - 4) + k][1] for k in range(6))}
    m3, zw, emp = minus3[4650], zeroword[4650], blocks[4650]
    empty_all = emp | {0, 1, 2, 3}
    inter = empty_all & m3
    step_patterns = Counter(tuple(six_of(blob_of(4650), r)[i + 1] - six_of(blob_of(4650), r)[i]
                                 for i in range(5))
                            for r in empty_all - m3)
    patterns_728 = Counter(tuple(six_of(blob_of(4650), r)[i + 1] - six_of(blob_of(4650), r)[i]
                                for i in range(5))
                           for r in emp)
    top_pattern, top_n = step_patterns.most_common(1)[0]
    r2989 = 2989
    check(all(minus3[e] == m3 for e in minus3),
          "4 the −3 set is not the same 732 ids in all nine tables")
    check(all(zeroword[e] == zw for e in zeroword),
          "4 the zero-word set is not the same ids in all nine tables")
    checks_spec = [
        (r"same ([\d,]+) ids, ([\d,]+) records form an arithmetic sequence",
         [len(m3), len(m3)]),
        (r"it is the \*\*([\d,]+)\*\* records whose `\+0x18`/`\+0x1C` words are both zero",
         [len(zw)]),
        (r"plus \*\*id ([\d,]+)\*\*, whose `\+0x1C` is `(0x[0-9A-F]{8})`",
         [r2989, struct.unpack_from("<II", blob_of(4650), 64 + 32 * r2989 + 0x18)[1]]),
        (r"only \*\*([\d,]+)\*\* follow the progression — id 0 and \*\*([\d,]+)\*\* of the 728",
         [len(inter), len(inter - {0})]),
        (r"the other \*\*([\d,]+)\*\* show one of \*\*([\d,]+)\*\* other step patterns",
         [len(empty_all - m3), len(step_patterns)]),
        (r"most frequent being `(\(\d[^)]*\))` in (\d+) of them", [top_pattern, top_n]),
        (r"Conversely \*\*([\d,]+)\*\* of the −3 records are \*named\* ids",
         [len(m3 - empty_all)]),
        (r"the two sets share only \*\*([\d,]+)\*\* ids", [len(inter)]),
        (r"of the 732 empty blocks only \*\*([\d,]+)\*\* follow the −3 progression", [len(inter)]),
        (r"\(\*\*([\d,]+)\*\* do not\)", [len(empty_all - m3)]),
        (r"the 731 zero-word records step −3 throughout, ([\d,]+) of the 728 unnamed ids do too",
         [len(emp & m3)]),
        (r"the 728 empty blocks alone show (\d+) distinct patterns", [len(patterns_728)]),
        (r"The named ids whose steps are all −3 are\s*exactly the \*\*([\d,]+)\*\* named zero-word "
         r"records plus \*\*id ([\d,]+)\*\*",
         [len(named & zw), r2989]),
    ]
    check((named & m3) == ((named & zw) | {r2989}),
          "4 the named −3 records are not the named zero-word records plus id 2,989")
    for rx, want in checks_spec:
        found = re.findall(rx, flat)
        label = "4/8/11.7/14 −3: /%s/" % rx[:44]
        if not found:
            check(False, label + " not found in the document")
            continue
        groups = found[0] if isinstance(found[0], tuple) else (found[0],)
        check(len(groups) == len(want), label + " groups, %d documented values" % len(groups))
        for g, expected in zip(groups, want):
            g = g.strip()
            if g.startswith("("):
                got = tuple(int(x.strip().replace("\u2212", "-"))
                            for x in g.strip("()").split(","))
            elif g.lower().startswith("0x"):
                got = int(g, 16)
            else:
                got = num(g)
            check(got == expected, label + " doc %r, measured %r" % (got, expected))

    # ------------------------------------------------------- 6.2 the dense rule
    dense = [t for _, t in sl_es if t]

    def dense_at(r):
        k = 2 * (r - 4)
        return dense[k] if 0 <= k < len(dense) else b""

    def sing(r):
        k = 6 * (r - 4)
        return sl_es[k][1] if 0 <= k < len(sl_es) else b""

    def field_of(iid):
        return struct.unpack_from("<H", items, 64 + 68 * iid + 34)[0]

    sec62 = section(text, "### 6.2", "### 6.3")
    sec9 = section(text, "## 9. Resolution against a real save", "## 10.")
    m = re.search(r'Ids it "resolves" in `#4650` \| \*\*([\d,]+) of ([\d,]+)\*\*', sec62)
    if m is None:
        check(False, "6.2 dense coverage row not found")
    else:
        check([num(m.group(1)), num(m.group(2))]
              == [sum(1 for r in range(4, 3001) if dense_at(r)), 2997],
              "6.2 dense resolves %d of %d, doc %s of %s"
              % (sum(1 for r in range(4, 3001) if dense_at(r)), 2997, m.group(1), m.group(2)))
    m = re.search(r"gives a non-empty string to \*\*([\d,]+) of ([\d,]+)\*\*", sec62)
    if m is None:
        check(False, "6.2 empty-block row not found")
    else:
        un = [r for r in range(4, 3001) if r not in named]
        check([num(m.group(1)), num(m.group(2))]
              == [sum(1 for r in un if dense_at(r)), len(un)],
              "6.2 dense on the unnamed ids %d of %d, doc %s of %s"
              % (sum(1 for r in un if dense_at(r)), len(un), m.group(1), m.group(2)))
    m = re.search(r"Agreement with the slot rule over the 2,269 named ids \| \*\*([\d,]+)\*\*",
                  sec62)
    if m is None:
        check(False, "6.2 agreement row not found")
    else:
        agree = sum(1 for r in named if dense_at(r) == sl_es[6 * (r - 4)][1])
        check(num(m.group(1)) == agree, "6.2 dense agreement %d, doc %s"
              % (agree, m.group(1)))

    # ------------------------------------------------ 6.3 / 7 the on-screen anchors
    rows63 = 0
    for line in section(text, "### 6.3", "\n---").splitlines():
        m = re.match(r"^\| ([\d,]+) \| ([\d,]+) \| \*\*([\d,]+)\*\* \| ([\d,]+) \| ([\d,]+) \|"
                     r" `([^`]+)`", line.strip())
        if not m:
            continue
        rows63 += 1
        iid, f_doc, r_doc = num(m.group(1)), num(m.group(2)), num(m.group(3))
        k_doc, k2_doc, txt = num(m.group(4)), num(m.group(5)), m.group(6)
        check(field_of(iid) == f_doc,
              "6.3 item %d: +34 field %d, doc %d" % (iid, field_of(iid), f_doc))
        check(field_of(iid) + 3 == r_doc,
              "6.3 item %d: r %d, doc %d" % (iid, field_of(iid) + 3, r_doc))
        check(k_doc == 6 * (r_doc - 4) and k2_doc == k_doc + 2,
              "6.3 item %d: slots %d/%d do not follow 6*(r-4)" % (iid, k_doc, k2_doc))
        check(k_doc < len(sl_es) and slot_text_ok(txt, sl_es[k_doc][1], r_doc),
              "6.3 item %d: the slot text differs from the one quoted" % iid)
        check(k_doc < len(sl_es) and sl_es[k_doc][1] != b"",
              "6.3 item %d: slot %d is empty" % (iid, k_doc))
    check(rows63 == 7, "6.3 anchors parsed: %d rows, expected 7" % rows63)

    rows7 = 0
    for line in section(text, "**Where `r` comes from", "**What is in the slot between them")\
            .splitlines():
        m = re.match(r"^\| ([\d,]+) \| ([\d,]+) \| ([\d,]+) \| ([\d,]+) \| `([^`]+)` \|$",
                     line.strip())
        if not m:
            continue
        rows7 += 1
        iid, r_doc, k_doc, k2_doc = num(m.group(1)), num(m.group(2)), num(m.group(3)), \
            num(m.group(4))
        check(field_of(iid) + 3 == r_doc,
              "7 item %d: r %d, doc %d" % (iid, field_of(iid) + 3, r_doc))
        check(k_doc == 6 * (r_doc - 4) and k2_doc == k_doc + 2,
              "7 item %d: slots %d/%d do not follow 6*(r-4)" % (iid, k_doc, k2_doc))
        check(slot_text_ok(m.group(5), sl_es[k_doc][1], r_doc),
              "7 item %d: the slot text differs from the one quoted" % iid)
    check(rows7 == 3, "7 anchors parsed: %d rows, expected 3" % rows7)
    m = re.search(r"moves all three three ids back — to slots ([\d,]+), ([\d,]+) and ([\d,]+)",
                  flat)
    if m is None:
        check(False, "7 field-as-r sentence not found")
    else:
        got = [num(m.group(i)) for i in (1, 2, 3)]
        want = [6 * (field_of(i) - 4) for i in (63, 3926, 3927)]
        check(got == want, "7 field-as-r slots %r, measured %r" % (got, want))
    m = re.search(r"item 14 reads slot ([\d,]+) \(empty\)", flat)
    if m is None:
        check(False, "6.3 item-14 empty-slot sentence not found")
    else:
        check(sing(field_of(14)) == b"",
              "6.3 the field-as-r slot of item 14 is not empty")
        check(num(m.group(1)) == 6 * (field_of(14) - 4),
              "6.3 item 14 field-as-r slot %d, doc %s" % (6 * (field_of(14) - 4), m.group(1)))

    # ------------------------------------------------ 9 what is verifiable without a save
    m = re.search(r"The four ids an earlier revision listed as out of range: `([\d,\s]+)`",
                  sec9)
    doc_old_norow = None
    if m is None:
        check(False, "9 the historical no-row id list is not in the document")
    else:
        doc_old_norow = sorted(num(x) for x in m.group(1).replace(" ", "").split(",") if x)
        check(len(doc_old_norow) == 4,
              "9 the historical list has %d entries, expected 4" % len(doc_old_norow))
        check(all(i >= count_983 for i in doc_old_norow),
              "9 a historically out-of-range id has a row in #983: %r"
              % [i for i in doc_old_norow if i < count_983])
    m = re.search(r"`nameIndex` max is ([\d,]+)", sec9)
    if m is not None:
        check(num(m.group(1)) == max(ni),
              "9 nameIndex max %d, doc %s" % (max(ni), m.group(1)))

    if save_dir is None:
        print("  (save-dependent checks of §9 and §6.2 skipped: no save slot)")
    else:
        live = {sub: save_page(save_dir, sub) for sub in ("G00", "B00")}
        doc_md5 = {}
        for sub in ("G00", "B00"):
            m = re.search(r"`%s/CMNDAT\.BIN` md5 `([0-9a-f]{32})`" % sub, sec9)
            doc_md5[sub] = m.group(1) if m else None
        pages, other = live, None
        if not all(doc_md5[sub] == live[sub]["md5"] for sub in ("G00", "B00")):
            snap, snap_pages = pinned_copy(doc_md5, snapshot_dir)
            if snap_pages is None:
                print("  note: the save passed is not the one §9 describes (G00 %s, B00 %s) "
                      "and no frozen copy of the pinned digests was found"
                      % (live["G00"]["md5"], live["B00"]["md5"]))
                print("  note: the figure checks of §9/§6.2/§12.3 will fail by design: "
                      "the document cannot be reproduced from this save")
            else:
                pages, other = snap_pages, live
                print("  note: the save passed is not the one §9 describes (G00 %s, B00 %s)"
                      % (live["G00"]["md5"], live["B00"]["md5"]))
                print("  note: §9/§6.2/§12.3 figures checked against the pinned copy at %s"
                      % snap)
                print("  note: §9.1 invariants checked on both the pinned copy and the save "
                      "passed")
        saves = {sub: set(p["distinct"]) for sub, p in pages.items()}
        union = sorted(saves["G00"] | saves["B00"])
        res, empty_ids, norow = [], [], []
        for iid in union:
            if iid >= count_983:
                norow.append(iid)
                continue
            (res if field_of(iid) + 3 in named else empty_ids).append(iid)
        got9 = dict(g00=len(saves["G00"]), b00=len(saves["B00"]),
                    shared=len(saves["G00"] & saves["B00"]), union=len(union),
                    resolved=len(res), empty=len(empty_ids), norow=len(norow))
        pat9 = {
            "g00": r"Distinct item ids in `G00` \| (\d+)",
            "b00": r"Distinct item ids in `B00` \| (\d+)",
            "shared": r"Shared between the two pages \| (\d+)",
            "union": r"\*\*Distinct item ids in the save\*\* \| \*\*(\d+)\*\*",
            "empty": r"the block is empty in all nine languages \| \*\*(\d+)\*\*",
            "norow": r"no row in `#983` at all \| \*\*(\d+)\*\*",
        }
        for key, rx in pat9.items():
            m = re.search(rx, sec9)
            if m is None:
                check(False, "9 row not found: %s" % key)
            else:
                check(num(m.group(1)) == got9[key],
                      "9 %s is %d, doc %s" % (key, got9[key], m.group(1)))

        # occupied slots vs. distinct ids — the distinction the doc now spells out
        for sub in ("G00", "B00"):
            m = re.search(r"Slots occupied in `%s` \| (\d+)" % sub, sec9)
            if m is None:
                check(False, "9 occupied-slot row not found: %s" % sub)
            else:
                check(num(m.group(1)) == len(pages[sub]["occupied"]),
                      "9 %s occupied slots %d, doc %s"
                      % (sub, len(pages[sub]["occupied"]), m.group(1)))
        # the page digests pin which save the section describes
        for sub in ("G00", "B00"):
            m = re.search(r"`%s/CMNDAT\.BIN` md5 `([0-9a-f]{32})`" % sub, sec9)
            if m is None:
                check(False, "9 %s digest not found in the document" % sub)
            else:
                check(m.group(1) == pages[sub]["md5"],
                      "9 %s md5 %s, doc %s" % (sub, pages[sub]["md5"], m.group(1)))
        m = re.search(r"item (\d+) sits in two slots", sec9)
        if m is None:
            check(False, "9 stacked-id sentence not found")
        else:
            iid = num(m.group(1))
            check(pages["G00"]["occupied"].count(iid) == 2,
                  "9 item %d occupies %d slots in G00, doc says two"
                  % (iid, pages["G00"]["occupied"].count(iid)))
            check(pages["B00"]["occupied"].count(iid) == 1,
                  "9 item %d occupies %d slots in B00, expected one"
                  % (iid, pages["B00"]["occupied"].count(iid)))
        check(len(pages["B00"]["occupied"]) == len(pages["B00"]["distinct"]),
              "9 B00 has a stacked id, so its slots and its distinct ids differ")
        m = re.search(r"slot (\d+) is empty", sec9)
        if m is None:
            check(False, "9 empty-slot sentence not found")
        else:
            k = num(m.group(1))
            check(0 <= k < INVENTORY_SLOTS and pages["G00"]["ids"][k] == 0,
                  "9 G00 slot %d holds item %d, doc says empty"
                  % (k, pages["G00"]["ids"][k] if 0 <= k < INVENTORY_SLOTS else -1))
        m = re.search(r"Resolved by the slot rule \(`r = nameIndex \+ 3`\) \| "
                      r"\*\*(\d+)\*\* of (\d+) \(([\d.]+) %\)", sec9)
        if m is None:
            check(False, "9 resolved row not found")
        else:
            check([num(m.group(1)), num(m.group(2))] == [got9["resolved"], got9["union"]],
                  "9 resolved %d/%d, doc %s/%s"
                  % (got9["resolved"], got9["union"], m.group(1), m.group(2)))
            check(abs(float(m.group(3))
                      - round(100.0 * got9["resolved"] / max(got9["union"], 1), 1)) < 1e-9,
                  "9 resolved percentage %s, measured %.1f"
                  % (m.group(3), 100.0 * got9["resolved"] / max(got9["union"], 1)))
        check(norow == [], "9 the save has ids without a row in #983: %r" % norow)
        bite = sorted(pages["B00"]["u16"][k] for k in range(INVENTORY_SLOTS)
                      if pages["B00"]["raw"][k] & ~ITEM_ID_MASK)
        check(bite == [10208, 34278, 42546, 42548],
              "9 the unmasked u16 of the variant-bearing records is %r" % bite)
        check(doc_old_norow == bite,
              "9 the historical no-row ids %r, measured %r" % (doc_old_norow, bite))

        field_res = [i for i in union if i < count_983 and field_of(i) in named]
        same_old = sum(1 for i in field_res if sing(field_of(i)) == sing(field_of(i) + 3))
        m = re.search(r"field-only rule returns a string for \*\*([\d,]+)\*\*, and "
                      r"\*\*([\d,]+) of those (\d+)", flat)
        if m is None:
            check(False, "6.3 field-only sentence not found")
        else:
            check(num(m.group(1)) == len(field_res),
                  "6.3 field-only resolves %d, doc %s" % (len(field_res), m.group(1)))
            check(num(m.group(2)) == len(field_res) - same_old,
                  "6.3 field-only wrong names %d, doc %s"
                  % (len(field_res) - same_old, m.group(2)))
            check(num(m.group(3)) == len(field_res),
                  "6.3 field-only total %d, doc %s" % (len(field_res), m.group(3)))
        m = re.search(r"([\d,]+) of the (\d+) items the correct rule resolves come out empty",
                      flat)
        if m is None:
            check(False, "6.3 empty-under-old-link sentence not found")
        else:
            empty_old = sum(1 for i in res if field_of(i) not in named)
            check([num(m.group(1)), num(m.group(2))] == [empty_old, len(res)],
                  "6.3 empty under the old link %d of %d, doc %s of %s"
                  % (empty_old, len(res), m.group(1), m.group(2)))
        m = re.search(r"only\s+\*\*(\d+)\*\* of the (\d+) resolve, and \*\*(\d+) of those (\d+)",
                      flat)
        if m is None:
            check(False, "9 field-as-r sentence not found")
        else:
            check([num(m.group(1)), num(m.group(2)), num(m.group(3)), num(m.group(4))]
                  == [len(field_res), len(union), len(field_res) - same_old, len(field_res)],
                  "9 field-as-r coverage %d/%d (%d wrong of %d), doc %s/%s (%s of %s)"
                  % (len(field_res), len(union), len(field_res) - same_old, len(field_res),
                     m.group(1), m.group(2), m.group(3), m.group(4)))

        m = re.search(r"Save items resolved \(§9\) \| (\d+) / (\d+) \| (\d+) / (\d+)", sec62)
        dense_res = [i for i in union if i < count_983 and dense_at(field_of(i) + 3)]
        if m is None:
            check(False, "6.2 save row not found")
        else:
            check([num(m.group(1)), num(m.group(2)), num(m.group(3)), num(m.group(4))]
                  == [len(res), len(union), len(dense_res), len(union)],
                  "6.2 save coverage %d/%d (dense %d/%d), doc %s/%s (%s/%s)"
                  % (len(res), len(union), len(dense_res), len(union),
                     m.group(1), m.group(2), m.group(3), m.group(4)))
        m = re.search(r"Of those, text identical \| \*\*(\d+)\*\* of (\d+)", sec62)
        same_dense = sum(1 for i in res if dense_at(field_of(i) + 3) == sing(field_of(i) + 3))
        if m is None:
            check(False, "6.2 identical row not found")
        else:
            check([num(m.group(1)), num(m.group(2))] == [same_dense, len(res)],
                  "6.2 dense identical %d of %d, doc %s of %s"
                  % (same_dense, len(res), m.group(1), m.group(2)))
        m = re.search(r"returns a string for \*\*(\d+)\*\* of the (\d+)\s*as well", flat)
        if m is not None:
            check([num(m.group(1)), num(m.group(2))] == [len(dense_res), len(union)],
                  "9 dense coverage %d/%d, doc %s/%s"
                  % (len(dense_res), len(union), m.group(1), m.group(2)))

        # ------------------- 9.1 / 12.3 the item id is 13 bits: u32 & 0x1FFF
        # Added 2026-11-03, after the defect: the reader took the first two bytes as
        # a u16, so four B00 records came out above #983's count and were reported
        # as "no row in #983".  Every family below fails on that reader.
        every_id = [i for sub in ("G00", "B00") for i in pages[sub]["ids"]]
        every_u16 = [u for sub in ("G00", "B00") for u in pages[sub]["u16"]]
        every_raw = [w for sub in ("G00", "B00") for w in pages[sub]["raw"]]

        # (a) the id never leaves 13 bits, so it always has a row in #983
        check(all(i <= ITEM_ID_MASK for i in every_id),
              "9.1 an item id exceeds 0x1FFF: %r"
              % [i for i in every_id if i > ITEM_ID_MASK][:8])
        check(all(i < count_983 for i in every_id),
              "9.1 an item id is at or above #983 count %d: %r"
              % (count_983, [i for i in every_id if i >= count_983][:8]))

        # (b) where bits 13.. are zero the mask cannot change anything
        high_zero = [k for k in range(len(every_raw)) if not (every_raw[k] >> 13)]
        check(len(high_zero) == len(every_raw) - 4,
              "9.1 %d of %d records have bits 13.. zero, expected %d"
              % (len(high_zero), len(every_raw), len(every_raw) - 4))
        check(all(every_id[k] == every_u16[k] for k in high_zero),
              "9.1 the mask changed an id whose bits 13.. are zero: %r"
              % [(k, every_u16[k], every_id[k]) for k in high_zero
                 if every_id[k] != every_u16[k]][:8])
        # the mask must bite somewhere, or the two checks above prove nothing
        cutter = [k for k in range(len(every_raw)) if every_raw[k] & ~ITEM_ID_MASK]
        check(len(cutter) == 4,
              "9.1 %d records carry variant bits, expected 4" % len(cutter))
        check(all(ITEM_ID_MASK < every_u16[k] <= 0xFFFF for k in cutter),
              "9.1 a variant-bearing record still reads inside 13 bits: %r"
              % [(k, every_u16[k]) for k in cutter if every_u16[k] <= ITEM_ID_MASK])

        # the same invariants on the save passed, when it is not the pinned one: another
        # save must still read inside 13 bits and resolve completely, or the mask is wrong
        if other is not None:
            for sub in ("G00", "B00"):
                p = other[sub]
                hz = [k for k in range(INVENTORY_SLOTS) if not (p["raw"][k] >> 13)]
                check(all(i <= ITEM_ID_MASK for i in p["ids"]),
                      "9.1 (save passed) %s: an item id exceeds 0x1FFF: %r"
                      % (sub, [i for i in p["ids"] if i > ITEM_ID_MASK][:8]))
                check(all(p["ids"][k] == p["u16"][k] for k in hz),
                      "9.1 (save passed) %s: the mask changed an id whose bits 13.. are zero: %r"
                      % (sub, [(k, p["u16"][k], p["ids"][k]) for k in hz
                               if p["ids"][k] != p["u16"][k]][:8]))
                dist = sorted({i for i in p["ids"] if i})
                unres = [i for i in dist if i >= count_983 or field_of(i) + 3 not in named]
                check(unres == [],
                      "9.1 (save passed) %s: %d of %d ids do not resolve: %r"
                      % (sub, len(unres), len(dist), unres[:8]))

        # the document's own §9.1 rows
        sec91 = section(sec9, "### 9.1", "## 10.")
        rows91 = (
            ("records whose id changes under the mask",
             r"Records whose id changes when the mask is applied[^|]*\| \*\*(\d+)\*\*",
             len(cutter)),
            ("largest masked id",
             r"Largest `u32 & 0x1FFF` of the save \| \*\*([\d,]+)\*\*", max(every_id)),
            ("largest unmasked u16",
             r"Largest unmasked `u16` of the save \| \*\*([\d,]+)\*\*", max(every_u16)),
            ("ids with no row in #983",
             r"Ids of the save with no row in `#983` \| \*\*(\d+)\*\*", len(norow)),
        )
        for label, rx, got in rows91:
            m = re.search(rx, sec91)
            if m is None:
                check(False, "9.1 row not found: %s" % label)
            else:
                check(num(m.group(1)) == got,
                      "9.1 %s is %d, doc %s" % (label, got, m.group(1)))

        # (c) the four records the unmasked read put out of range, ES and EN
        _, sl_en = slots_of(blob_of(4646))
        rows123 = 0
        for line in text.splitlines():
            m = re.match(r"^\| `(G00|B00)` \| ([\d,]+) \| ([\d,]+) \| \*\*([\d,]+)\*\* \| "
                         r"([\d,]+) \| ([\d,]+) \| `([^`]+)` \| `([^`]+)` \|$", line.strip())
            if not m:
                continue
            rows123 += 1
            sub, slot_doc = m.group(1), num(m.group(2))
            u16_doc, id_doc = num(m.group(3)), num(m.group(4))
            r_doc, k_doc = num(m.group(5)), num(m.group(6))
            es_doc, en_doc = m.group(7), m.group(8)
            check(pages[sub]["u16"][slot_doc] == u16_doc,
                  "12.3 %s slot %d: unmasked u16 %d, doc %d"
                  % (sub, slot_doc, pages[sub]["u16"][slot_doc], u16_doc))
            check(pages[sub]["ids"][slot_doc] == id_doc,
                  "12.3 %s slot %d: masked id %d, doc %d"
                  % (sub, slot_doc, pages[sub]["ids"][slot_doc], id_doc))
            check(field_of(id_doc) + 3 == r_doc,
                  "12.3 id %d: r %d, doc %d" % (id_doc, field_of(id_doc) + 3, r_doc))
            check(k_doc == 6 * (r_doc - 4),
                  "12.3 id %d: slot %s does not follow 6*(r-4)" % (id_doc, m.group(6)))
            check(k_doc < len(sl_es) and slot_text_ok(es_doc, sl_es[k_doc][1], r_doc),
                  "12.3 id %d: the es slot text differs from %r" % (id_doc, es_doc))
            check(k_doc < len(sl_en) and slot_text_ok(en_doc, sl_en[k_doc][1], r_doc),
                  "12.3 id %d: the en slot text differs from %r" % (id_doc, en_doc))
        check(rows123 == 4, "12.3 anchors parsed: %d rows, expected 4" % rows123)

    # --------------------------------------------------------------- 12.1 vectors
    block = text.split("### 12.1")[1].split("### 12.2")[0]
    for line in block.splitlines():
        m = re.match(r"^\| (first named|last named|empty block) \| ([\d,]+) \| `#(\d+)` \|"
                     r" (\S+) \| (\d+)(?: \(\w+\))? \| ([\d,]+) \| (\d+) \| `([0-9a-f]{64})` \|$",
                     line.strip())
        if not m:
            continue
        case, id_doc, eid, lg, slot, off_doc, len_doc, hash_doc = m.groups()
        eid = int(eid)
        check(LANG2ENTRY[lg] == eid, "12.1 %s: %s is not #%d" % (case, lg, eid))
        r = num(id_doc)
        k = int(slot)                      # absolute slot index in the pool
        check(k in (6 * (r - 4), 6 * (r - 4) + 2),
              "12.1 %s id %d: slot %d is neither +0 nor +2" % (case, r, k))
        _, sl = slots_of(blob_of(eid))
        off, raw = sl[k]
        check(off == num(off_doc), "12.1 %s id %d slot %s: offset %d, doc %s"
              % (case, r, slot, off, off_doc))
        check(len(raw) == num(len_doc), "12.1 %s id %d slot %s: length %d, doc %s"
              % (case, r, slot, len(raw), len_doc))
        check(hashlib.sha256(raw).hexdigest() == hash_doc,
              "12.1 %s id %d slot %s: sha256" % (case, r, slot))

    # --------------------------------------------------------------- 12.2 vectors
    block = text.split("### 12.2")[1].split("### 12.3")[0]
    _, sl_de = slots_of(blob_of(4649))
    for line in block.splitlines():
        m = re.match(r"^\| ([0-5]) \| ([\d,]+) \| (\d+) \| `([0-9a-f]{64})` \|$", line.strip())
        if not m:
            continue
        j, off_doc, len_doc, hash_doc = m.groups()
        off, raw = sl_de[int(j)]
        check(off == num(off_doc), "12.2 slot %s: offset %d, doc %s" % (j, off, off_doc))
        check(len(raw) == num(len_doc), "12.2 slot %s: length %d, doc %s"
              % (j, len(raw), len_doc))
        check(hashlib.sha256(raw).hexdigest() == hash_doc, "12.2 slot %s: sha256" % j)

    print("checks: %d ; failures: %d" % (checks, len(fails)))
    for f in fails:
        print("  FAIL", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
