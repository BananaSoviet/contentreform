# Name and description table specification: entries `#4905`–`#4922` (3.0.0), `#4636`–`#4653` (2.0.1a)

Pokémon Pokopia — the eighteen text tables that hold item names and item descriptions.

Revision 2. Normative for the **3.0.0** build (main); every figure was re-measured on it.
The **2.0.1a** build (compatibility) is measured alongside and shown in a second column wherever
a figure differs. The method is in §15. Numbers from any other build are unverified.

---

## 1. Scope and version

| | Main base | Compatibility base |
|---|---|---|
| Game version | **3.0.0** | **2.0.1a** |
| Name tables (9) | **`#4914`–`#4922`** | **`#4645`–`#4653`** |
| Description tables (9) | **`#4905`–`#4913`** | **`#4636`–`#4644`** |
| Rows per table | **4,000** | **3,001** |
| Text ids with a name (in each of the 9 name tables) | **2,515** | **2,269** |
| Description rows with text (in each of the 9 description tables) | **1,746** | **1,639** |
| Item table that feeds them | `#1097` (6,000 rows of 56 B) | `#983` (4,600 rows of 68 B) |
| Header version field | 2 in every one of the 18 tables | same |

**In scope:** the layout of the 18 tables, how a text id selects a block of six slots, which slot
is the name, how an item row reaches that id, how a description row is selected, the text pool,
markup that appears inside the text, the invariants a reader can check, test vectors, and how
the mapping was proved against a real save.

**Out of scope:** what the items are or do, how the game renders the text (fonts, layout,
inline commands), entry semantics outside the 18 tables plus the item table's `nameIndex` field,
save structure beyond the inventory record read in §9.1, and **the text itself**: this document
contains no string of the game. Every vector is a length, an offset and a `sha256`.

**Confidence words:** `measured` (walked over all rows/slots of the named build, reproducible as
in §15), `verified` (holds for every case examined), `inference`, `guess` — the vocabulary of
[GLOSSARY.md](GLOSSARY.md) §0.

---

## 2. Glossary

| Term | Meaning |
|---|---|
| **Name table** | One of the nine 32-byte-record tables (§4). One per language. |
| **Description table** | One of the nine 8-byte-record text-pool tables (§10). One per language. |
| **Text id** (`t`) | The identifier used by the kit for a name: `4 … count+3` (`4 … 4,003` in 3.0.0). A *text id*, not a row: see §6.3. |
| **Block** | The six slots of one text id: ordinals `6·(t−4) … 6·(t−4)+5` of the pool (§5). |
| **Slot** | One NUL-terminated string of the pool. Empty slots are a single `NUL` and have length 0. |
| **Ordinal** | Position of a slot in the pool, counted from the pool start: `6·(t−4)+j`. |
| **Pool** | The byte range of the payload that holds the strings; the records do not hold text. |
| **Record row** (`r`) | One 32-byte record of a name table; `r = 0 … count−1`. Row `r` carries the six pointers of text id `t = r+3` (§4). |
| **`nameIndex`** | `u16` at offset 34 of an item row. `0` = no name; `m ≥ 1` → text id `t = m+3`. |
| **Singular / plural** | Slot `+0` / slot `+2` of a block (§6.1, §7). |
| **Mask** | The set of non-empty slots of a block: `0x01` (jp), `0x3F` (de), `0x2D` (the other seven). |
| **Marker** | A placeholder used in this document instead of a string: `<singular>`, `<plural>`, `<text>`. |

---

## 3. Table inventory

The order of the nine entries is the order of the languages, and it is the same in both families:
`jp, en, fr, it, de, es, zh-TW, kr, zh-CN` (ascending index in both builds).

### 3.1 Name tables (3.0.0)

| Lang | Index | Payload B | Pool B | Pool slots (chunks) | Non-empty slots | Distinct strings | Length range | Masks `{empty: named}` |
|---|---:|---:|---:|---:|---:|---:|---|---|
| jp | 4914 | 219,848 | 91,778 | 23,994 | 2,515 | 2,351 | 6–114 | `{0: 1484, 1: 2515}` |
| en | 4915 | 354,104 | 226,034 | 24,000 | 10,060 | 5,916 | 3–71 | `{0: 1485, 45: 2515}` |
| fr | 4916 | 358,336 | 230,266 | 23,999 | 10,060 | 5,473 | 2–46 | `{0: 1485, 45: 2515}` |
| it | 4917 | 359,920 | 231,850 | 23,995 | 10,060 | 5,284 | 2–48 | `{0: 1485, 45: 2515}` |
| de | 4918 | 456,136 | 328,066 | 23,999 | 15,090 | 5,300 | 3–58 | `{0: 1485, 63: 2515}` |
| es | 4919 | 356,232 | 228,162 | 23,995 | 10,060 | 5,912 | 3–44 | `{0: 1485, 45: 2515}` |
| zh-TW | 4920 | 308,160 | 180,090 | 24,001 | 10,060 | 2,351 | 3–39 | `{0: 1485, 45: 2515}` |
| kr | 4921 | 339,296 | 211,226 | 23,998 | 10,060 | 2,351 | 2–40 | `{0: 1485, 45: 2515}` |
| zh-CN | 4922 | 306,584 | 178,514 | 23,998 | 10,060 | 2,352 | 3–39 | `{0: 1485, 45: 2515}` |

Two reading aids for the table: *pool B* is the payload size minus the pool start (§4); *pool
slots* is the number of NUL-terminated chunks found from the pool start to the end, which is
24,000 = 4,000 × 6 except where the last id's block is missing from the pool (§5). *Masks* is
the histogram of the slot-occupancy mask over the 4,000 ids. Every table has 0 invalid UTF-8
strings and 0 non-zero bytes after the last NUL *(measured)*.

In 2.0.1a the same nine tables are `#4645`–`#4653`, count 3,001, pool at 96,102, 2,269 named ids:
payloads 174,680 / 296,600 / 299,680 / 301,944 / 389,288 / 298,584 / 254,384 / 282,344 / 252,800 B;
pools 78,578 / 200,498 / 203,578 / 205,842 / 293,186 / 202,482 / 158,282 / 186,242 / 156,698 B;
non-empty slots 9,076 in the seven `0x2D` languages, 13,614 in `de` and 2,269 in `jp`; masks
`{0: 732, 45: 2269}` (`jp`: `1`, `de`: `63` with `{0: 731, 63: 2269}`) *(measured)*.

### 3.2 Description tables (3.0.0)

| Lang | Index | Payload B | Pool B | Rows with text | Distinct strings | Length range | `<br>` rows | `b` histogram | Trailing zeros after last NUL |
|---|---:|---:|---:|---:|---:|---|---:|---|---:|
| jp | 4905 | 282,728 | 250,664 | 1,746 | 1,412 | 9–217 | 1,696 | `{0:2249, 1:1387, 8:28, 9:13, 10:214, 11:108, 18:1}` | 6 |
| en | 4906 | 184,880 | 152,816 | 1,746 | 1,408 | 3–117 | 1,624 | same | 7 |
| fr | 4907 | 200,392 | 168,328 | 1,746 | 1,415 | 3–122 | 1,730 | same | 6 |
| it | 4908 | 190,920 | 158,856 | 1,746 | 1,415 | 3–117 | 1,692 | same | 6 |
| de | 4909 | 198,128 | 166,064 | 1,746 | 1,407 | 3–118 | 1,722 | same | 2 |
| es | 4910 | 193,248 | 161,184 | 1,746 | 1,430 | 3–125 | 1,714 | same | 5 |
| zh-TW | 4911 | 168,960 | 136,896 | 1,746 | 1,408 | 9–121 | 1,688 | same | 7 |
| kr | 4912 | 189,088 | 157,024 | 1,746 | 1,407 | 3–128 | 1,693 | same | 0 |
| zh-CN | 4913 | 163,536 | 131,472 | 1,746 | 1,412 | 9–106 | 1,689 | same | 6 |

The `b` histogram is identical in all nine tables — the two `u32` of a description row are
analysed in §10. The "<br> rows" column counts rows that contain the literal `<br>`; the markup
inventory is in §10.3. Every table: 0 invalid UTF-8, 0 non-zero bytes after the last NUL.

In 2.0.1a: `#4636`–`#4644`, count 3,001, pool at 24,072, 1,639 rows with text; payloads 258,736 /
166,968 / 181,408 / 172,160 / 179,416 / 174,656 / 152,248 / 170,424 / 146,912 B; pools 234,664 /
142,896 / 157,336 / 148,088 / 155,344 / 150,584 / 128,176 / 146,352 / 122,840 B; `b` histogram
`{0: 1357, 1: 1388, 8: 28, 9: 13, 10: 214, 18: 1}`; trailing zeros 0–7 *(measured)*.

### 3.3 How the language of each table was assigned

No table carries a language tag; the assignment is a fingerprint of the text plus the order.
The fingerprint counts, per table (3.0.0, own computation over the slots, `(measured)`):

| Table | kana slots | hangul slots | simplified chars | traditional chars | de/umlaut | es diacritics | en function words | it function words | → language |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 4914 | **2,514** | 0 | 0 | 14 | 0 | 0 | 0 | 0 | jp |
| 4915 | 0 | 0 | 0 | 0 | 0 | 0 | **1,788** | 0 | en |
| 4916 | 0 | 0 | 0 | 0 | 0 | `fr: 710` | 8 | 304 | fr |
| 4917 | 0 | 0 | 0 | 0 | 0 | `it: 100` | 560 | **4,472** | it |
| 4918 | 0 | 0 | 0 | 0 | **3,662** | 0 | 18 | 0 | de |
| 4919 | 0 | 0 | 0 | 0 | 0 | **454** | 88 | 374 | es |
| 4920 | 0 | 0 | 0 | **2,012** | 0 | 0 | 0 | 0 | zh-TW |
| 4921 | 0 | **10,048** | 0 | 0 | 0 | 0 | 0 | 0 | kr |
| 4922 | 12 | 0 | **2,085** | 3 | 0 | 0 | 0 | 0 | zh-CN |

The row order (jp first, zh-CN last) matches the order used by the item table's language blocks
and by every other nine-language family in the container, so once one table is identified the
rest follow by position. `fr` vs `it` and `es` vs `it` are the only pairs that need the
function-word column; the others are decided by script alone.

---

## 4. Record layout (32 bytes)

Each name table payload starts with a 64-byte header, then `count` records of 32 bytes, then a
6-byte gap, then the pool:

```
 0                  64                  64+32*count    +6
 +------------------+-------------------+--------------+------------------+
 | header (64 B)    | records (32 B ×N) | gap: 6 × 0x00| text pool        |
 +------------------+-------------------+--------------+------------------+
```

| Header | Offset | Type | Value (3.0.0, 2.0.1a) |
|---|---|---|---|
| `count` | `+0` | u32 | 4,000 / 3,001 |
| `version` | `+4` | u32 | 2 / 2 |
| reserved | `+8` … `+63` | 56 B | all zero *(measured in all 18 tables)* |

**Record `r`** (at `64 + 32·r`, `r = 0 … count−1`) — 32 bytes:

```
 +0                    +0x18      +0x1C  +0x20
 +---------------------+----------+------+
 | six int32 LE        | word A   | word B|
 +---------------------+----------+------+
```

| Field | Offset | Type | Meaning |
|---|---|---|---|
| `ptr[j]`, `j = 0…5` | `+4·j` | int32 LE | Signed offset **relative to its own field**: the bytes of slot `j` start at `(64 + 32·r + 4·j) + ptr[j]`. |
| `word A` | `+0x18` | u32 | Not a pointer. Meaning unmeasured (§14). Zero in 1,484 rows. |
| `word B` | `+0x1C` | u32 | Not a pointer. Meaning unmeasured (§14). |

**The record a pointer belongs to is row `r`, and its six slots are the block of text id
`t = r + 3`** — not `t = r`. Row 0 therefore points at the gap, which is why the gap exists:
its six `ptr` values land on the six zero bytes before the pool (values `pool_start − 6 −
(64+4·j)`, which for 3.0.0 are `128000, 127997, 127994, 127991, 127988, 127985` and for 2.0.1a
`96032, 96029, 96026, 96023, 96020, 96017`). Ids 0–3 have no row and are never dereferenced.

Measured over **all** fields:

| Check | 3.0.0 (`es`) | 3.0.0 (`de`) | 2.0.1a (`es`) |
|---|---:|---:|---:|
| Fields checked | 24,000 | 24,000 | 18,000 |
| Fields whose absolute target is the start of a pool chunk | **23,994** (= 6 of row 0 in the gap + 23,988 in the pool) | 24,000 / 24,000 | 18,000 / 18,000 |
| Mismatches | **0** | 0 | 0 |
| Rows whose six slots are all empty | 1,485 | 1,485 | 732 |
| Of those, rows with `word A = word B = 0` | 1,484 (all but row 2,989) | same | 731 (all but one) |

All six `ptr` of an empty row point into a run of NUL bytes (for row 0 the gap itself, for the
others a NUL run inside the pool), so every empty slot reads as zero bytes. `ptr[j]` can be
negative (it is a difference) but never small enough to leave the payload: a reader must
validate `64+32·r+4·j+ptr[j]` against `[pool_start, len(payload))`.

**Word pairs.** There are 104 distinct `(word A, word B)` pairs across the 4,000 rows of `es`
(3.0.0). The most frequent are `(0, 0)` × 1,484 (the empty rows), `(0x00800000, 0x00018000)` ×
795, `(0x10900010, 0x00019000)` × 362, `(0x00800000, 0x000A8000)` × 193, `(0x00900010, 0x00018000)`
× 127, `(0x00800000, 0x000B8000)` × 112. Visible structure: bit 23 is set in most non-zero
pairs, and `word B` is always a multiple of 0x8000. We have not found what they encode; they
are **not** offsets (they do not fall in the pool range) and must be preserved byte for byte by
any writer.

---

## 5. Text pool

The pool starts at `pool_start = 64 + 32·count + 6` — after the record area and after a **6-byte
gap** that is zero in all 18 tables *(measured)*. There is no header inside the pool and no
index: the pool is the concatenation of NUL-terminated strings,

```
text = slot_0 NUL slot_1 NUL slot_2 NUL …
```

so the slot boundaries are recovered by walking the `NUL` bytes from `pool_start`:

```
pos = pool_start
ordinal = 0
while pos < len(payload):
    end = find NUL at or after pos        # required: must exist
    slot[ordinal] = payload[pos:end]
    pos = end + 1
    ordinal += 1
```

Measured: every table of both builds is a clean sequence of NUL-terminated chunks with **no
padding at the end** — the payload stops on the `NUL` of its last chunk, so an extra empty chunk
only means the last bytes are a run of `NUL`s — and 0 invalid UTF-8 sequences in any chunk. There is no BOM, no length prefix and
no string table: a chunk is the raw bytes up to its `NUL`.

Consequences a reader can rely on:

1. **Slot length is its byte length**, not a character count. Multi-byte UTF-8 (all of jp, kr,
   zh; accented letters in the others) is stored as plain UTF-8 and the NUL is a byte, not a
   code point.
2. **An empty slot is one byte** (`NUL`) with length 0. There is no other way to encode "no
   text", and no "missing slot": an ordinal either exists in the pool or the pool ends before
   it (§8).
3. The number of chunks is 24,000 = 4,000 × 6 for most tables, but 23,994–24,001 across the
   nine: the block of the last text ids may fall beyond the end of the pool, and a trailing
   empty chunk may appear. A reader must treat "ordinal ≥ chunk count" as an empty slot, not as
   an error.
4. **The record area is not part of the pool** and the pool is not sorted: chunk `k` belongs to
   text id `4 + k//6`, slot `k%6` (§6), and nothing in the pool says so — only the ordinal.

---

## 6. Slot rule

### 6.1 The six slots, per language

The six slots of text id `t` are the pool ordinals `6·(t−4)+j`, `j = 0…5`. The occupancy mask
(bit `j` set when slot `j` is non-empty) is a property of the language, and it is constant for
every named id of that language:

| Language | Mask | Slot `+0` | `+1` | `+2` | `+3` | `+4` | `+5` | Named ids with this mask (3.0.0 / 2.0.1a) |
|---|---|---|---|---|---|---|---|---|
| jp | `0x01` | **name (singular)** | — | — | — | — | — | 2,515 / 2,269 |
| de | `0x3F` | **singular** | singular again | **plural** | singular again | singular again | **plural** | 2,515 / 2,269 |
| en, fr, it, es, zh-TW, kr, zh-CN | `0x2D` | **singular** | — | **plural** | singular again | — | **plural** | 2,515 / 2,269 each |

("`—`" = empty slot, a single `NUL`.) Verified over all 2,515 named ids of 3.0.0 and all 2,269
of 2.0.1a in all nine languages: the mask of a named id is exactly the row of the table above,
and an unnamed id has mask `0x00` *(measured)*.

**Reading rule.** The name of a text id is `slot[6·(t−4)]`, the singular, in every language —
`jp` proves slot 0 is the only choice there, and the other eight agree. The plural is
`slot[6·(t−4)+2]`. Slot `+3` is a second singular and `+5` a second plural; their relation to
`+0`/`+2` is in §7.

**2.0.1a mask quirk.** The `de` table of 2.0.1a has 731 ids with mask `0x00` and 2,269 with
`0x3F`; the other eight tables have 732 with `0x00`. The difference of one is the same id
(`t = 131`, §8) that is empty in the other tables: in `de` it carries an empty block with six
NUL pointers but is counted as named (§8).

### 6.2 Why the naive "two strings per id" mapping is wrong

A reader that assumes one singular and one plural per id — "slot 2k and 2k+1 of the pool" —
gets every id after the first wrong for three independent reasons, each measured:

1. **The block is six slots, not two.** In eight languages four of the six are non-empty
   (`0x2D`), in `de` all six. Taking two slots per id shifts ids 5, 6, … by 4 or 6 slots and
   returns the wrong string from the third id onward.
2. **The slot index is the ordinal, not the offset.** Records *do* carry offsets (§4) and they
   land exactly on chunk starts, but they are relative to their own field and they are one row
   ahead: row `r` points at the block of `t = r+3`. A reader that reads record `r` as row `r`
   (or that reads `ptr` as an absolute offset) desynchronises from the first id: the fraction
   of fields that look like valid absolute pool offsets is small and misleading.
3. **Empty slots are real slots.** In `jp` five of every six slots are empty, and in every
   language the unnamed ids are six empty slots. Skipping empty chunks when counting ordinal
   changes the meaning of every id that follows a hole (1,485 holes in 3.0.0).

The mapping used here was checked end to end: for every named id, the record pointers of row
`t−3` resolve to the six chunk starts of block `t` (23,994/23,994 in 3.0.0 `es`, 24,000/24,000
in `de`, 18,000/18,000 in 2.0.1a `es`), and the text of slot 0 is what an item row's
`nameIndex` resolves to (§6.3, §9).

### 6.3 From an item row to `r`: the field holds `nameIndex = t − 3`

The item table is `#1097` in 3.0.0 — 64-byte header (count 6,000, version 3), 6,000 rows of
56 bytes — and `#983` in 2.0.1a — 64-byte header (count 4,600, version 3), 4,600 rows of
68 bytes. Inside a row, at byte offset **34**, there is a `u16`:

```
item row  i            →  u16 at row_start + 34  =  nameIndex
nameIndex == 0         →  no name
nameIndex == m >= 1    →  text id t = m + 3   →  block at ordinal 6·(t−4) = 6·(m−1)
```

| Measured | 3.0.0 `#1097` | 2.0.1a `#983` |
|---|---:|---:|
| Rows | 6,000 | 4,600 |
| Rows with `nameIndex = 0` | 1,989 | 925 |
| Rows with `nameIndex ≠ 0` | 4,011 | 3,675 |
| Distinct `nameIndex` values (non-zero) | 2,554 | 2,307 |
| Largest `nameIndex` | 3,341 | 2,997 |
| Rows whose text id is a named id | 3,919 | 3,585 |
| Rows whose text id is an unnamed id | 92 | 90 |
| Named text ids never referenced | 20 | 21 |

The field is **not** the text id: it is the text id minus 3, because record row `r` describes
text id `r+3` (§4). Equivalently: item row → `nameIndex = m` → the block whose record row is
`m−1`. Reading `m` directly as the text id names the item three ids early — off by three for
every item, and for the first three named ids (`m = 1, 2, 3`) it lands on ids 1–3 which have no
row.

The offsets above are verified against the dump for both bases: the `u16` at +34 is the only
field of the item row whose value distribution matches the named-id set (2,554 distinct values
in 3.0.0, all ≤ 3,341, and the 4,011 non-zero rows resolve to 2,495 distinct named blocks).

---

## 7. Singular and plural

**Slot `+0` is the singular and slot `+2` is the plural.** Slot 0 is non-empty for every named
id in all nine languages (it is the only non-empty slot in `jp`); slot 2 is non-empty exactly
when the mask is `0x2D` or `0x3F`, i.e. in eight languages and in `de`.

Measured over the 2,515 named ids of 3.0.0, comparing the four non-empty slots of the `0x2D`
languages and the six of `de` (A = slot 0, P = slot 2, A′ = slot 3, P′ = slot 5):

| Language | A ≠ A′ | P ≠ P′ | P = A (plural identical to singular) | `+1`/`+4` = A | A is a prefix of A′ (≥ 5 chars) | A is a suffix of A′ (≥ 3 chars) |
|---|---:|---:|---:|---:|---:|---:|
| jp | — | — | — | — | — | — |
| en | 872 | 872 | 552 | — | 2,492 | 662 |
| fr | 658 | 659 | 402 | — | 2,106 | 656 |
| it | 813 | 814 | 1,064 | — | 2,255 | 807 |
| de | 667 | 675 | 877 | 2,347 / 2,515 | 2,481 | 667 |
| es | 731 | 731 | 386 | — | 2,106 | 546 |
| zh-TW | 1 | 1 | 0 | — | 0 | 0 |
| kr | 0 | 0 | 0 | — | 0 | 0 |
| zh-CN | 2 | 0 | 0 | — | 0 | 0 |

Reading the table: for the two Chinese tables and Korean, A′ = A and P′ = P for essentially all
ids (no inflection), and `P = A` never — the plural slot duplicates the singular text, it is not
a shared string for a null plural. For the five European languages the pattern is "A′ starts
with A and adds a suffix" in 2,106–2,492 ids, `P` repeats `A` in 386–1,064 ids, and `+3`/`+5`
are identical to `+0`/`+2` in 1,643–1,856 ids. `de` is the only language where slots `+1` and
`+4` are used; they equal A in 2,347 of 2,515 ids (§12.2) — **not all**, so a reader must not
assume it.

In 2.0.1a (2,269 named ids) the same measures read: en A≠A′ 805 / P≠P′ 805 / P=A 501 / both
identical 1,464; fr 622 / 623 / 352 / 1,646; it 752 / 753 / 982 / 1,515; de 635 / 642 / 780 /
1,627 with `+1`=A in 2,118; es 676 / 676 / 336 / 1,593; zh-TW 0 / 1 / 2,269 / 2,268; kr 0 / 0 /
2,269 / 2,269; zh-CN 1 / 0 / 2,268 / 2,268 *(measured)*.

---

## 8. Coverage and holes

A **named id** is a text id whose block is not all empty. Measured per table, over the count
of ids (`t = 4 … count+3`):

| | 3.0.0 | 2.0.1a |
|---|---:|---:|
| Text ids in range (`4 … count+3`) | 4,000 | 3,001 |
| Named ids | **2,515** | **2,269** |
| Unnamed ids (empty block) | 1,485 | 732 |
| First named id | 4 | 4 |
| Last named id | **3,344** | **3,000** |
| First unnamed id | 161 | 131 |
| Named set identical in the nine languages | **yes** | yes |
| Ids whose block falls beyond the last pool chunk | 1 (`jp`, `t = 4003`) | 1 (`de`, `t = 3004`) |

Consequences and details:

- **The hole is real and shared.** The set of named ids is the same in all nine languages
  *(measured: set equality, 0 differences)*; whichever id has no name has no name in any
  language. 1,485 of the 4,000 ids of 3.0.0 have an empty block, spread between the named ones
  (`t = 161` is the first) and after the last named one.
- **The block can point outside the pool.** The kit's id range ends at `count+3` (`4,003`), but
  the rows of a 4,000-record table cover ids 3–4,002 (§4). Id `count+3` has no record row and
  usually no chunk either: it is empty. `t = 4,003` in `jp` has no chunk at all; reading it must
  return empty, not raise.
- **Rows and holes.** There are 4,000 record rows; 1,485 of them have their six slots empty
  (the unnamed ids of §4). The 2,515 others are the named ids. The item table leaves 1,989 rows
  without a `nameIndex` (3.0.0) and references 2,495 distinct named ids, leaving 20 named ids
  that no item row points at (orphans) and 92 rows that point at an unnamed id (a `nameIndex`
  whose text block is empty — the name prints as no text, the resolver returns its placeholder
  and does not fail).
- **The second hole is structural.** In 2.0.1a `de`, id 131 has an empty six-NUL block but is
  counted as named by the mask; all other tables call it unnamed. The text is empty either way;
  only the mask differs (§6.1).

---

## 9. Resolution against a real save

A save written by the 2.0.1a build (game version `0x0200017D`) was read with the 2.0.1a tables.
The save is a set of pages; the inventory lives in the page that reports region `inventory`
at `0x46ECEA`, 130 records of 5 bytes each (`pkp save read --all --save <page> --container
<romfs>`).

### 9.1 The inventory record: `u32 & 0x1FFF` and a `u8` count

```
 +0                  +4       +5
 +-------------------+--------+
 | u32 id (13 bits)  | u8 qty |
 +-------------------+--------+
```

- `id = u32 & 0x1FFF` (0 … 8,191). The upper 19 bits of the `u32` are not part of the id.
- `qty` is the stack count; a record with `qty = 0` is an empty inventory slot.
- The record is 5 bytes; 130 records = 650 bytes. The record is not padded.

Measured on the save (2.0.1a tables):

| Page | Records | `qty > 0` | Distinct ids | Resolve to an item row | Resolve to a named text id | Failures |
|---|---:|---:|---:|---:|---:|---:|
| G00 | 130 | 80 | 77 | 77 / 77 | **77 / 77** | 0 |
| B00 | 130 | 37 | 37 | 37 / 37 | 37 / 37 | 0 |

Details: every one of the 77 distinct ids of G00 has a row in `#983` with `nameIndex ≠ 0`, and
every `nameIndex` maps to a block whose slot 0 is non-empty: 77 distinct `nameIndex` values,
77 distinct text ids, from `t = 158` to `t = 2,910`, no two ids sharing a block. The largest
masked id seen in G00 is 3,994 (< 4,600 rows of `#983`).

**The mask is load-bearing.** Without the `0x1FFF` mask the raw `u16` at offset 0 of the record
is out of range for the table (or resolves to a wrong row) in **4 of the 130 records of B00**
(slots 6, 24, 122 and 123): raw values 42,546 / 10,208 / 42,548 / 34,278 against masked ids
1,586 / 2,016 / 1,588 / 1,510. In G00 no record has high bits set. A reader that uses the raw
`u16` without masking drops those four records (or crashes) and cannot be caught by testing on
G00 alone.

---

## 10. Description tables (`#4905`–`#4913`, `#4636`–`#4644`)

### 10.1 Geometry

Each description payload is a 64-byte header, `count` rows of **8 bytes**, and the pool directly
after the rows — **no 6-byte gap** here:

```
 0             64                 64+8*count
 +-------------+------------------+------------------+
 | header (64) | rows (8 B × N)   | text pool        |
 +-------------+------------------+------------------+
```

| Header | Offset | Type | Value |
|---|---|---|---|
| `count` | `+0` | u32 | 4,000 (3.0.0) / 3,001 (2.0.1a) |
| `version` | `+4` | u32 | 2 |
| reserved | `+8` … `+63` | 56 B | all zero *(measured)* |

Pool start: `64 + 8·count` = **32,064** (3.0.0) / **24,072** (2.0.1a) — measured by finding where
the first row's pointer lands, and confirmed for all rows (§10.2).

**Row `r`** (at `64 + 8·r`, `r = 0 … count−1`):

```
 +0             +4
 +--------------+--------------+
 | u32 a        | u32 b        |
 +--------------+--------------+
```

- `a` is relative to the **start of the row**: the text of row `r` starts at
  `(64 + 8·r) + a`. Row 0 has `a = 32,000` (`= 32,064 − 64`), so the first text starts exactly
  at the pool start, with a `NUL` behind it (the empty text of row 0).
- The pool is **contiguous and in row order**: the strings are the `count` NUL-terminated
  chunks from the pool start, one per row, so `a` of row `r+1` equals `a` of row `r` plus
  `1 + len(text_r)`. Measured: 4,000 / 4,000 rows contiguous in `es` 3.0.0 (3,001 / 3,001 in
  `es` 2.0.1a), 0 gaps.
- `b` is not an offset and not a length. Its histogram is identical in the nine tables of a
  build (§3.2) and in 3.0.0 takes values `{0, 1, 8, 9, 10, 11, 18}`; see
  [MOD-FORMAT.md](MOD-FORMAT.md) §3: the kit writes `b = 1` on a row it writes that ends
  non-empty and `0` when it ends empty, and preserves `b` for untouched rows. Its meaning in the build is unmeasured (§14).

Content measured, `es` table:

| | 3.0.0 (`#4910`) | 2.0.1a (`#4641`) |
|---|---:|---:|
| Rows | 4,000 | 3,001 |
| Rows with text | 1,746 | 1,639 |
| First / last row with text | 82 / 3,339 | 82 / 2,997 |
| Distinct strings | 1,430 | 1,323 |
| Length range (bytes) | 3–125 | 3–125 |
| Trailing zero bytes after last NUL | 5 | 3 |
| Non-zero bytes after last NUL | 0 | 0 |
| Invalid UTF-8 rows | 0 | 0 |

### 10.2 Which row belongs to which item

A description is **not** indexed like a name. The row is the item's `nameIndex` directly —
no `+3`, no six-slot block:

```
item row  i  →  nameIndex = u16 at +34  →  description row = nameIndex  →  chunk nameIndex
```

Measured in 3.0.0: of the 4,011 item rows with `nameIndex ≠ 0`, **3,079** find a non-empty
description at `row = nameIndex`; the same count at neighbouring offsets is 2,816 (−1), 2,741
(+1), 2,700 (−2), 2,662 (+2), 2,659 (−3), 2,602 (+3) — the peak is at 0, but the signal is
weak because 1,746 description rows have text and only 1,733 of them are hit by some
`nameIndex`; in 2.0.1a the same figures are 2,913 hit at 0 against 2,440–2,648 at the other
shifts, out of 3,675 rows with `nameIndex ≠ 0`, and 1,630 of the 1,639 rows with text are hit.
Treat the mapping as the working rule it is: consistent with the naming chain, not proved for
every single item.

### 10.3 Markup inside the text

The description strings are not plain prose. Counted over the 1,746 non-empty rows of 3.0.0:

| Sequence | Rows (es) | Rows (fr) | Rows (jp) | Meaning |
|---|---:|---:|---:|---|
| `<br>` | 1,714 | 1,730 | 1,696 | line break (all three languages) |
| `<$cdef(27)>` | 2 | — | — | inline command; two rows |
| `</color>` | 2 | — | — | closing tag of a colour span |
| `<gen;-2(o,a)>` and `<gen;-2(e,a)>` | 1 each | — | — | grammatical gender forms |
| `<kanji:kana>` pairs | — | — | ~60 distinct kanji | reading (furigana) after a kanji |

No row contains `\r` or `\n`, and no row contains a control byte below 0x20. String length
limits in §3.2 include the markup. A reader must not strip or interpret these sequences when
returning the text; a writer that rewrites a whole description must keep them (they are part of
the string, and the game's own renderer expects them).

---

## 11. Invariants

A reader may reject a table, or a container, when any of these fails. All were checked over
every row of both builds.

**11.1 Header.** `payload[0:4]` = count, `payload[4:8]` = 2, `payload[8:64]` all zero. The record
area ends at `64 + 32·count`.

**11.2 Geometry in terms of the count** (not hard-coded numbers). Name tables:
`records_end = 64 + 32·count`; `pool_start = records_end + 6`; the six bytes between them are
zero. Description tables: `pool_start = 64 + 8·count`, no gap, same formula with 8 replacing 32
and without the `+6`. In both: the payload ends inside or exactly on the last string's `NUL`,
with at most 7 zero bytes after it and no non-zero byte.

**11.3 Pointers.** For every row `r ≥ 1` and every slot `j`:
`p = (64 + 32·r + 4·j) + ptr[j]` satisfies `pool_start ≤ p < len(payload)` and `p` is the start
of a pool chunk. For row 0, `p` lies in the 6-byte gap (`pool_start − 6 ≤ p < pool_start`).
An empty slot's `p` is a `NUL` byte.

**11.4 Slots.** `slot_of(t, j) = chunk[6·(t−4) + j]`; a chunk index beyond the chunk count is the
empty string. For every named id `t`: `slot(t, 0)` is non-empty in all nine languages, and the
mask of the block is `0x01` (jp), `0x3F` (de) or `0x2D` (the other seven).

**11.5 Item chain.** `nameIndex = u16` at `+34` of an item row; `nameIndex = 0` means no name;
`nameIndex = m ≥ 1` means text id `t = m+3`, block ordinal `6·(m−1)`, and description row `m`.

**11.6 Content hygiene.** Every chunk decodes as UTF-8 with no replacement; no chunk contains a
control byte below 0x20; no chunk contains the byte `0x00` (by construction: it ends it).

---

## 12. Test vectors

All vectors are lengths, offsets and `sha256`. The `sha256` of a block is the hash of its six
slots concatenated in slot order, with empty slots contributing zero bytes — the same value
`pkp row <table> <id>` prints as `bloque` and the mod format calls `expect_sha256`
([MOD-FORMAT.md](MOD-FORMAT.md) §3.1). The empty block hashes to
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

### 12.1 First and last named id, and an id with an empty block

Slot `+0` (the singular) and slot `+2` (the plural) of the first named id (`t = 4`), the last
named id (`t = 3,344` in 3.0.0, `t = 3,000` in 2.0.1a) and the first unnamed id (`t = 161` in
3.0.0, `t = 131` in 2.0.1a), with the offset of the string inside its table payload:

**3.0.0** — tables `#4914` (jp), `#4915` (en), `#4918` (de), `#4919` (es), `#4922` (zh-CN):

| Lang | Text id | Slot 0 offset | Len | `sha256(slot 0)` | Slot 2 offset | Len | `sha256(slot 2)` |
|---|---:|---:|---:|---|---:|---:|---|
| es | 4 | 128,070 | 19 | `9ca4c5493c7f23cea6663ddeb154f27ae2388d04596d556a6d917780cf543765` | 128,091 | 20 | `8347a1aaaebc312569c0d32ca5b5a02adb2b31326b3cd0db0060c3aab0091886` |
| en | 4 | 128,070 | 18 | `132d0ebd4c51640ef3ad2a84b384e7af90125bf7d834c53b4d31a89a1dfa5570` | 128,090 | 19 | `e00e34cd63f3e0795f931a0ad0ee0ae31aef63c200b35194cdc65e6562a95d06` |
| de | 4 | 128,070 | 20 | `294458c64bda2bd08105338b7bce14d1db6d86d16f998c2d5dc61930350e7125` | 128,112 | 21 | `eb501ad2b8d0e55762feceb7c2f6a67073a2c9275593284be3bae213be3c6e73` |
| jp | 4 | 128,070 | 30 | `652281bc8c1c21700ee0815e96219034d870e5f73cd9b85228118ecbb27281ed` | 128,102 | 0 | `e3b0c442…` (empty) |
| zh-CN | 4 | 128,070 | 21 | `18ac6f6b23ef0d8b6ed7fb0e6904343f1f6ce908dce463d956ada5fc0b26e991` | 128,093 | 21 | same as slot 0 |
| es | 3,344 | 352,225 | 12 | `945998f8a68b12517bb9cf76f162bddb2e7a18ec0d7aff6abd23c83a9d548977` | 352,239 | 14 | `ce7228b34438058405ea1797d28c2d7b2e7e5583c19466e0e84ac4dba960c85c` |
| en | 3,344 | 350,094 | 12 | `fd6f6e66e9cf9a693013fb53c505213aeebc1c2b3e815d376c1f3a4f8e8d9cbe` | 350,108 | 13 | `96f4bb525cbdbf3f9e30dcc638db90fd2843bebd9973424e9a19c5d54647586b` |
| jp | 3,344 | 215,867 | 27 | `8818310ac7f7adfc871db591b1ac4ba3d4cab16cf395a860fbd0015d8c2a1576` | 215,896 | 0 | `e3b0c442…` (empty) |
| zh-CN | 3,344 | 302,578 | 12 | `d9140607e504ee1d2c5826052168685ac6c66aec974c438a16949be3772c8764` | 302,592 | 12 | same as slot 0 |
| es | 161 | 140,094 | 0 | `e3b0c442…` (empty) | 140,096 | 0 | empty |

**2.0.1a** — tables `#4645` (jp), `#4646` (en), `#4649` (de), `#4650` (es), `#4653` (zh-CN):

| Lang | Text id | Slot 0 offset | Len | `sha256(slot 0)` | Slot 2 offset | Len | `sha256(slot 2)` |
|---|---:|---:|---:|---|---:|---:|---|
| es | 4 | 96,102 | 19 | `9ca4c5493c7f23cea6663ddeb154f27ae2388d04596d556a6d917780cf543765` | 96,123 | 20 | `8347a1aaaebc312569c0d32ca5b5a02adb2b31326b3cd0db0060c3aab0091886` |
| en | 4 | 96,102 | 18 | `132d0ebd4c51640ef3ad2a84b384e7af90125bf7d834c53b4d31a89a1dfa5570` | 96,122 | 19 | `e00e34cd63f3e0795f931a0ad0ee0ae31aef63c200b35194cdc65e6562a95d06` |
| jp | 4 | 96,102 | 30 | `652281bc8c1c21700ee0815e96219034d870e5f73cd9b85228118ecbb27281ed` | 96,134 | 0 | `e3b0c442…` |
| es | 3,000 | 298,447 | 27 | `cfbd5b41541564558c5986a82dcbcaa6dd7ced9bed72c08bb1e1c234777be532` | 298,476 | 28 | `0b76906944ba9691df60297bef20d3b3bdc75435f909c7d72d545a9269a40047` |
| en | 3,000 | 296,476 | 24 | `e4ad1b3bc83e979a9bd20606d33700f492229e5fe6d885f59406f8fa7f94f452` | 296,502 | 25 | `848e0d272e5401f968a9bd6abd0dd281789427dddc7cf7b9ef221890e0d9503c` |
| jp | 3,000 | 174,610 | 39 | `7316ddc73f39e959635c748ea8410a56e30cb3da0682e0e1263ed52fb61e5eac` | 174,651 | 0 | `e3b0c442…` |
| es | 131 | 105,916 | 0 | `e3b0c442…` (empty) | 105,918 | 0 | empty |

Block digests of `t = 4` (all six slots; empty block for `t = 161` / `131`):

| Lang | 3.0.0 block `sha256` | 2.0.1a block `sha256` |
|---|---|---|
| es | `1c9a9d1a57d49d62dd630cd05acaad669b721547f60ef9010fe5358a46621f06` | same |
| en | `7af401a749e90a40aa198edf0fae1a41b6f987d350b639433f685600716a104e` | same |
| de | `8237edefac8ab0019d401c8893990a9b6b4b28d7cccec01b702b613f0df284ec` | same |
| jp | `652281bc8c1c21700ee0815e96219034d870e5f73cd9b85228118ecbb27281ed` | same |
| zh-CN | `eb4d1beb3018479f24c7045e26d23bd495aef361c0d5a9d06071f93696670115` | same |

The five blocks of `t = 4` are byte-identical between the two builds; only their offset in the
pool changes. Block digests of the last named id:

| Lang | 3.0.0 | 2.0.1a |
|---|---|---|
| es | `d5414c1d268d0d99573d58cd24b9654772581dbb605614a60fd639f97f079a33` | `7c0038c7714726a5a8ada68cf656bb96336d7d912c3eeba339b63761ffb4a4e2` |
| en | `e27acd1927c503ec5f88dc8f2f10f87b12d2ded7b6b27a3458d2d320ac145326` | `69c4c32a6fc086bb0dccf4364d9189a9fa1adff1b642f2c886662b1e593b80ea` |
| de | `850b13d87ac12f81657350eb7878336bf0763d9ad8260bc65eacbe6d75a8cc81` | `c4c57bb1a98810bbe45e853533203f195f6b662aaa6a672cf23327dc7bedea60` |
| jp | `8818310ac7f7adfc871db591b1ac4ba3d4cab16cf395a860fbd0015d8c2a1576` | `7316ddc73f39e959635c748ea8410a56e30cb3da0682e0e1263ed52fb61e5eac` |
| zh-CN | `3c286509e76f6a5efb39ff37ddcdddb7b7d4fe0bb4790bcec2589137f6c6b512` | `0f908a5d9bdb3029d3e72f3b61a24548436c5587e6813b0f5b869ffd53b9ac6e` |

### 12.2 The German six-slot block (all six slots non-empty)

`de` table `#4918` (3.0.0), text id `t = 4`, the only language where slots `+1` and `+4` carry
bytes. Six slots, six offsets, three distinct hashes:

| Slot | 3.0.0 offset | Len | `sha256` | 2.0.1a offset (`#4649`) |
|---:|---:|---:|---|---:|
| +0 | 128,070 | 20 | `294458c64bda2bd08105338b7bce14d1db6d86d16f998c2d5dc61930350e7125` | 96,102 |
| +1 | 128,091 | 20 | `294458c64bda2bd08105338b7bce14d1db6d86d16f998c2d5dc61930350e7125` (= +0) | 96,123 |
| +2 | 128,112 | 21 | `eb501ad2b8d0e55762feceb7c2f6a67073a2c9275593284be3bae213be3c6e73` | 96,144 |
| +3 | 128,134 | 20 | `294458c64bda2bd08105338b7bce14d1db6d86d16f998c2d5dc61930350e7125` (= +0) | 96,166 |
| +4 | 128,155 | 20 | `294458c64bda2bd08105338b7bce14d1db6d86d16f998c2d5dc61930350e7125` (= +0) | 96,187 |
| +5 | 128,176 | 21 | `eb501ad2b8d0e55762feceb7c2f6a67073a2c9275593284be3bae213be3c6e73` (= +2) | 96,208 |
| block | — | 140 | `8237edefac8ab0019d401c8893990a9b6b4b28d7cccec01b702b613f0df284ec` | — |

The two 20-byte slots are identical strings and the two 21-byte slots likewise: `de` stores the
singular three times and the plural twice. That pattern holds in 2,347 of 2,515 ids, not in all
of them (§7).

### 12.3 The four records the unmasked `u16` put out of range

A 2.0.1a save, page B00 (130 inventory records, 5 bytes each at the region `inventory`):
the four slots where the raw `u16` at `+0` differs from the masked id (`& 0x1FFF`):

| Slot | Raw `u16` | Masked id | Outcome without the mask |
|---:|---:|---:|---|
| 6 | 42,546 | 1,586 | no row in `#983` (4,600 rows) — crash or false "no name" |
| 24 | 10,208 | 2,016 | no row |
| 122 | 42,548 | 1,588 | no row |
| 123 | 34,278 | 1,510 | no row |

The four masked ids all exist in `#983` and resolve to a non-empty name block. Without the mask
the value in these four slots is larger than the row count, so the lookup fails; the other 126
records of the page look valid either way, so the bug hides until an inventory reaches these
slots. (No slot of page G00 has high bits set; all 77 distinct ids there are below 3,995.)

### 12.4 How to reproduce any vector

With the container of a build (`<romfs>` is the folder holding `LI_C0_R.IDX` and
`LD_C0_R.BIN`):

```
python pkp.py row <table> <text id>   --container <romfs>    # slots, lengths, block sha256
python pkp.py row <desc table> <row>  --container <romfs>    # the row's string sha256
python pkp.py table <table> --rows 0:2 --container <romfs>   # the raw header and records
python pkp.py info --container <romfs>                       # geometry of all 18 tables
```

`pkp row` prints, for a name table, `id <t> -> slots 0..5` with `+j <len> B sha256 <h>` and the
block digest; for a description table it prints `fila <r> -> texto <r>` with the length and the
single-string digest. Adding `--texto` also shows the strings in clear on your terminal — do not
redirect that output into a file of a repository. The digests above came from an independent
probe that only reads the two container files (§15).

---

## 13. Discrepancies with our earlier notes

The first edition of this specification covered 2.0.1a alone and some of its statements were
wrong or have changed. Corrected here:

| Earlier statement | Status | Measured now |
|---|---|---|
| Description tables are 32-byte records with six `int32` | **wrong** | They are **8-byte** rows (`u32 a`, `u32 b`) plus one contiguous NUL-terminated string per row; pool at `64+8·count`, no gap. Holds in both builds. |
| The six `int32` of a name record do not point at slot starts (only ~5.95 % fell on a slot start) | **wrong** | They are offsets **relative to their own field**; 23,994 / 23,994 land on chunk starts (3.0.0 `es`), 24,000 / 24,000 (`de`), 18,000 / 18,000 (2.0.1a `es`). The 5.95 % came from reading them as absolute offsets. "Do not point at slot starts" is also repeated in the mod-format note and is not correct as written. |
| In `de`, slots `+1` and `+4` are byte-identical to the singular for **all** ids | **corrected** | 2,347 of 2,515 in 3.0.0, 2,118 of 2,269 in 2.0.1a: a majority pattern, not a rule. |
| `74 of 74` inventory ids resolved on the save | **older save state** | Same method, current save: 80 occupied records, 77 distinct ids, **77 of 77** resolved (page G00); page B00 37 of 37. |
| 21 named ids never referenced by an item row | 2.0.1a only | 20 in 3.0.0, 21 in 2.0.1a. |
| Last named id is 3,000 | 2.0.1a only | 3,344 in 3.0.0. |
| Name tables `#4645`–`#4653`, 3,001 rows, pool 96,102 | 2.0.1a only | 3.0.0 is `#4914`–`#4922`, 4,000 rows, pool 128,070, 2,515 named ids. |
| 2,269 named / 732 empty (2.0.1a) | unchanged | Re-measured: 2,269 / 732. |

---

## 14. Open questions

1. **Words `+0x18` and `+0x1C`** of a name record: 104 distinct pairs in `es` 3.0.0, zero in the
   empty rows except row 2,989. Not offsets, not lengths. Meaning unmeasured; copy them.
2. **Does the game read the pointers or the ordinal?** Both hold in the build: the six pointers
   land exactly on the block's chunk starts, and the ordinal rule reproduces the same block. We
   have not observed the engine reading either (§15). The kit writes text by rewriting the pool
   and re-pointing the records (§4 allows it), so a pointer reader stays consistent.
3. **The `b` field** of a description row: same histogram in nine tables and two builds
   (`{0,1,8,9,10,11,18}`), so it is a structural value; what it encodes is not established.
4. **Markup semantics:** `<br>`, `<kanji:kana>` furigana, `<$cdef(27)>`, `</color>` and the
   `<gen;…>` forms are observed and counted (§10.3); what the renderer does with each is not.
5. **Orphans:** 20 (3.0.1a: 21) named ids that no item row points at. Presumably items cut
   from the table; unverified.
6. **Why the first named id is 4** and ids 0–3 have no row; and what decides the 1,485 unnamed
   ids. Unmeasured.
7. **The `de` empty-but-counted id** (2.0.1a `t = 131` with mask `0x3F`, §6.1): cosmetic, text
   is empty either way; cause unknown.
8. **The high bits of the inventory `u32`**: 19 bits outside the id, set in 4 records of B00
   (§9.1). We only mask; we do not know what they are.
9. **Beyond the two builds:** the base game and any other version are unmeasured. The mapping
   chain and the constants must be re-measured before being applied elsewhere.

---

## 15. How this was measured

Everything in this document comes from reading the two container files of each build (read-only;
no game text was copied into the document, into a test or into any file — only lengths, offsets,
counts and `sha256` digests).

**1. Cold probes, independent of the kit.** Two probe scripts read only `LI_C0_R.IDX` and
`LD_C0_R.BIN` (no import of `pokopia`), decoded the 18 tables for both builds and wrote a JSON
of counts, offsets, length ranges, masks, group statistics and digests:

- a records probe: for every one of the 24,000 (3.0.0) / 18,000 (2.0.1a) fields, computed the
  absolute target and checked it against the set of chunk starts; counted rows, masks and word
  pairs;
- a coverage probe: walked the item table (`#1097` / `#983`), read the `u16` at +34 of each row,
  and counted rows per named/unnamed id, distinct `nameIndex` values, orphans and the shift
  test for descriptions (§10.2);
- a save probe: read the inventory page and applied the resolution chain (§9.1).

**2. Cross-checks with the kit, which must agree.**

```
$ python pkp.py info --container <romfs>          # geometry of the 18 text tables
  #4910 textos es   verified   3.0.0: 4000 filas de 8 B; pool en 64+4000*8=32.064
  #4919 textos es   verified   3.0.0: 4000 filas; pool en 128.070 (=128.064+6, medido)

$ python pkp.py row 4919 4 --container <romfs>
#4919 textos es: count 4000, pool en 128070, 23995 slots (terminado=True)
id 4 -> slots 0..5 del bloque
  +0  19 B  sha256 9ca4c5493c7f
  +1  0 B  sha256 e3b0c44298fc
  +2  20 B  sha256 8347a1aaaebc
  +3  19 B  sha256 9ca4c5493c7f
  +4  0 B  sha256 e3b0c44298fc
  +5  20 B  sha256 8347a1aaaebc
  bloque  78 B en 6 slots  sha256 1c9a9d1a57d49d62dd630cd05acaad669b721547f60ef9010fe5358a46621f06
```

The `bloque` digest printed by the kit is identical to the vector of §12.1, and the "slots"
count matches §3.1. The kit's `shift_text_records` implements the same relative-pointer model
(cited to PokoHex `GameItemDumper.cs`, GPL-3.0) and was checked against the dump on both bases.

**3. The unit tests pin three of the vectors** of §12.1 (slot `+0` of `es` and `en` at 2.0.1a
`t = 4` and `es` `t = 3,000`) and must keep passing against the 2.0.1a dump; the rest of the
vectors of this document were checked against the cold probe's digests, not only against the
kit.

**4. Totals.** 3.0.0: 9 name tables × (4,000 rows + 23,994–24,001 chunks) and 9 description
tables × 4,000 rows walked; 2.0.1a: 9 × (3,001 rows + ~18,000 chunks) and 9 × 3,001 rows.
Zero mismatches in the pointer landing, zero invalid UTF-8, zero non-zero padding in any table
of either build.

**Related:** [SPEC-CONTAINER.md](SPEC-CONTAINER.md) · [GLOSSARY.md](GLOSSARY.md) ·
[SPEC-ITEM-ROW.md](SPEC-ITEM-ROW.md) · [MOD-FORMAT.md](MOD-FORMAT.md) ·
[CENSO-3.0.0.md](CENSO-3.0.0.md) · [COMMANDS.md](COMMANDS.md)
