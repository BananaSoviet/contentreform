# Container specification: `LD_C0_R.BIN` / `LI_C0_R.IDX`

Pokémon Pokopia — the data container of the two supported romfs builds.

Revision 2. Normative for the **3.0.0** build (main); every figure was re-measured on it. The
**2.0.1a** build (compatibility) is measured alongside and shown in a second column wherever a
figure differs. The method is in §13. Numbers from any other build are unverified.

---

## 1. Scope and version

| | Main base | Compatibility base |
|---|---|---|
| Game version | **3.0.0** | **2.0.1a** |
| Data set | romfs of the version 3.0.0 NUP dump | romfs of update build 655360 |
| Files covered | `LD_C0_R.BIN` (payloads), `LI_C0_R.IDX` (index) | same |
| `LI_C0_R.IDX` size | **412,704** B | **393,536** B |
| `LI_C0_R.IDX` md5 | `4b20a3165d10e7eb672d527754a5e328` | `7e056a097f28a62f002ad961a611edf8` |
| `LD_C0_R.BIN` size | **281,570,304** B | **247,317,504** B |
| `LD_C0_R.BIN` md5 | `13b92e73cb22de116762d9a838a7e4a3` | `358a672d506ce2b0399149ede64a6760` |
| Entries | **12,897** | **12,298** |
| Total payload, decompressed | **602,619,398** B | **548,327,864** B |
| Byte order | little endian throughout | same |

**In scope:** the byte-level layout of both files, the index record format, the two entry
encodings, the block framing, the alignment and padding rules, the compressor behaviour needed to
reproduce the build's bytes exactly, and test vectors for both bases.

**Out of scope:** what any entry *means* (the container is a flat table; it assigns no names,
types or schema to its entries), the game code that consumes it, save files, asset or texture
formats, any other build, and any statement about how to run the game. A reader implemented from
this document can extract and re-insert payloads; it cannot interpret them.

**Confidence words:** a claim marked *(measured)* was produced by a walk over **all** records of
the named build, reproducible with the commands of §13. The vocabulary is the one in
[GLOSSARY.md](GLOSSARY.md) §0: `measured`, `verified`, `inference`, `guess`.

---

## 2. Glossary

| Term | Meaning |
|---|---|
| **Container** | The pair (`LI_C0_R.IDX`, `LD_C0_R.BIN`) treated as one data set. |
| **Entry** | One logical payload, addressed by its ordinal position in the index. Entries are numbered `0 … N-1` in file order. |
| **Record** | The 32-byte index record that describes one entry. There are exactly as many records as entries. |
| **Payload** | The decompressed bytes of an entry — what a consumer of the container reads. |
| **Slot** | One contiguous byte range inside `LD_C0_R.BIN`. An entry occupies *one* slot; the blocks of a compressed entry occupy further slots *inside* that entry slot. |
| **Block** | One unit of a compressed entry: at most `blockSize` payload bytes, stored in its own slot. |
| **Raw** | (a) An entry with `flag = 0`, stored verbatim. (b) A *block* stored verbatim inside an otherwise compressed entry. Both are "raw"; the context says which. |
| **Slot size** | For an entry, `packedSize` (bytes the entry occupies in the BIN). For a block, `slotSize[b]` (bytes that block occupies). |
| **Padding** | Zero bytes with no payload meaning, inserted to satisfy an alignment rule. Two kinds: between entry slots (256-byte alignment) and between block slots (128-byte alignment). |
| **`blockSize`** | The maximum payload bytes per block of one compressed entry. Per entry, not global. |

---

## 3. Container layout

| File | Size 3.0.0 | Size 2.0.1a | Role |
|---|---:|---:|---|
| `LI_C0_R.IDX` | 412,704 B | 393,536 B | Flat array of 32-byte records, nothing else |
| `LD_C0_R.BIN` | 281,570,304 B | 247,317,504 B | Concatenation of the entry slots, in index order |

**The index has no header.** Record 0 starts at byte 0 of the file; its first field is
`offset = 0`, which is also the first byte of the BIN *(measured in both bases)*. There is no
magic number, no version field, no entry count and no checksum in either file. The entry count is
implicit:

```
N = size(LI_C0_R.IDX) / 32          # exact division required
```

`412,704 / 32 = 12,897` and `393,536 / 32 = 12,298`, both with no remainder *(measured)*.

**Relationship between the files.** The index holds only offsets and sizes; every payload byte
lives in the BIN. Consequences, all measured:

| Property | 3.0.0 | 2.0.1a |
|---|---:|---:|
| Record offsets strictly ascending | No — non-decreasing; 0 records go backwards | same (0 backwards) |
| Distinct offsets | 10,509 of 12,897 (118 offsets shared by more than one record) | 9,794 of 12,298 (116 shared) |
| All offsets multiples of 256 | 12,897 / 12,897 | 12,298 / 12,298 |
| First slot starts at BIN byte | 0 | 0 |
| Last slot ends at BIN size | Yes: last `offset + packedSize` = file size | Yes |
| Sum of all `packedSize` | 280,756,204 B | 246,615,606 B |
| Sum of all inter-slot padding | 814,100 B (= BIN size − sum `packedSize`) | 701,898 B |
| Records with `packedSize = 0` | 2,389 | 2,505 |

**Can the index be used alone?** For locating: yes. For reading: no — it contains no payload
bytes whatsoever.

| Derivable from `LI_C0_R.IDX` alone | Not derivable |
|---|---|
| Number of entries | Any payload byte |
| File size of the BIN (last record's `offset`) | Which entries share a payload |
| Byte range of every entry | Whether the BIN on disk is the one this index describes (no checksum) |
| Payload size of every entry (`rawSize`) | Anything about entry semantics |

Because there is no checksum in either file, a mismatched pair is only detectable indirectly:
every alignment, `nBlocks` and block-walk constraint in this document must hold, and the last
slot must end exactly at end-of-file. All of those hold for both pairs *(measured: 0 violations,
`pkp info` reports `problemas: 0`)*.

**Layout of `LD_C0_R.BIN`, in order:**

```
offset 0 ─────────────────────────────────────────────────────────────
  entry 0 slot   [offset=0, length=packedSize]
  zero padding   (0 … 255 B, to the next 256-byte boundary)
  entry 1 slot
  zero padding
  …
  entry N-1 slot → ends exactly at end of file
```

---

## 4. Index record (32 bytes)

```
 0                   8                  16                  24            32
 +-------------------+------------------+-------------------+-------------+
 | offset  : int64   | rawSize : int64  | packedSize : int64| flag : int64|
 +-------------------+------------------+-------------------+-------------+
```

| Field | Offset in record | Type | Semantics | Range in 3.0.0 | Range in 2.0.1a |
|---|---|---|---|---|---|
| `offset` | `0x00` | int64 LE | File offset of the entry's slot in `LD_C0_R.BIN`. Always a multiple of 256. | 0 … 281,570,304 | 0 … 247,317,504 |
| `rawSize` | `0x08` | int64 LE | Payload length after decompression. For `flag = 1` it repeats the third `u32` of the entry header. | 0 … 48,768,688 | 0 … 48,768,688 |
| `packedSize` | `0x10` | int64 LE | Bytes the entry occupies in the BIN, from `offset`, **excluding** the padding that follows the slot. | 0 … 16,965,248 | 0 … 16,965,248 |
| `flag` | `0x18` | int64 LE | Storage encoding: `0` raw, `1` block-compressed. No other value occurs. | 0 or 1 | 0 or 1 |

All four fields are non-negative in both builds, so the signed/unsigned distinction is not
observable; treat them as unsigned 64-bit and reject values above `2^63-1` if you need
portability of your error handling.

`flag` semantics:

| `flag` | Encoding | Count 3.0.0 | Count 2.0.1a | `rawSize` vs `packedSize` |
|---|---|---:|---:|---|
| `0` | Raw: the slot *is* the payload (§5) | 4,430 | 4,169 | `rawSize == packedSize` in every entry |
| `1` | Block-framed, possibly compressed (§6) | 8,467 | 8,129 | No fixed relation; see below |
| other | Undefined | 0 | 0 | A reader must reject the container |

Among the `flag = 1` entries that carry a slot (3.0.0: 8,067; 2.0.1a: 7,686):

| `packedSize` vs `rawSize` | 3.0.0 | 2.0.1a |
|---|---:|---:|
| `packedSize > rawSize` | 1,625 | 1,682 |
| `packedSize < rawSize` | 6,420 | 5,990 |
| `packedSize == rawSize` | 22 | 14 |

**What `packedSize` guarantees** *(measured for all records of both bases)*:

1. The entry's bytes are exactly `BIN[offset : offset + packedSize)`; nothing outside that
   range belongs to the entry.
2. For `flag = 0`, `packedSize == rawSize`.
3. For `flag = 1`, `packedSize` equals the position reached by walking the entry's blocks and
   rounding each step up to 128 bytes (§6). It therefore *includes* the 12-byte header, the
   block table, the zero padding after the table, and the zero padding after every block.
4. Entries do not overlap: `offset[i] + packedSize[i] <= offset[i+1]` for every `i` (0
   violations). The gap `offset[i+1] − (offset[i] + packedSize[i])` is **either 0 or 4–255
   bytes**: 3.0.0 has 7,845 gaps of 0 and 5,051 gaps of 4–255 bytes (86 distinct sizes, total
   814,100 B); 2.0.1a has 7,793 and 4,504 (87 distinct sizes, total 701,898 B) out of 12,297
   gaps *(measured; do not assert a minimum gap of 4, it rejects 7,845 valid slots)*.

**What `packedSize` does not guarantee:**

1. `packedSize != offset[i+1] - offset[i]` — false in 5,051 of 12,897 records of 3.0.0 (4,504 of
   12,298 in 2.0.1a), because of the 256-byte slot alignment (§8c).
2. It says nothing about compression: `flag = 1` does not imply the slot is smaller than the
   payload (1,625 counter-examples in 3.0.0).
3. It does not make `offset` unique: 2,388 of the 2,389 `packedSize = 0` records of 3.0.0 share
   their offset with the next record; the remaining one is the last record of the table, which
   points at end-of-file (§9).
4. It carries no checksum, length of the compressed stream, or block count; all of that is
   inside the slot.

---

## 5. Entry, raw form (`flag = 0`)

```
offset ────────────────────────────────────────────
        payload bytes (rawSize bytes, verbatim)
```

| Property | 3.0.0 | 2.0.1a |
|---|---:|---:|
| Header | None — the first payload byte is at `offset` | same |
| `packedSize` vs `rawSize` | Equal, 4,430 / 4,430 | Equal, 4,169 / 4,169 |
| Padding *inside* the slot | None | None |
| Entries with a payload | 2,441 (the other 1,989 are zero-length, §9) | 2,107 (other 2,062) |
| Smallest / largest payload | 4 B / 15,134,496 B (record 12,892) | 4 B / 14,931,584 B (record 12,294) |
| Total raw payload | 167,391,724 B | 136,286,774 B |
| Index range of raw entries | 7,493 … 12,892 | 7,101 … 12,294 |

Padding exists only *between* slots: the next slot starts at `align256(offset + packedSize)`
and the gap is zero-filled (§8c). An entry whose payload is already 256-aligned has no gap after
it — that happens in 7,845 records of 3.0.0; the last records of the table are some of them
(they are empty and sit at EOF, §9).

A reader must not "repair" a raw entry: if `rawSize != packedSize` with `flag = 0`, the
container is malformed.

---

## 6. Entry, compressed form (`flag = 1`)

### 6.1 Layout

```
offset + 0     ┌──────────────────────────────────────────┐
               │ u32 blockSize                            │  header
               │ u32 nBlocks                              │  12 bytes
               │ u32 rawSize                              │
offset + 12    ├──────────────────────────────────────────┤
               │ u32 slotSize[0]                          │  block table
               │ u32 slotSize[1]                          │  nBlocks × 4 bytes
               │ …                                        │
               │ u32 slotSize[nBlocks-1]                  │
               ├──────────────────────────────────────────┤
               │ zero padding to the 128-byte boundary    │
offset + p0    ├──────────────────────────────────────────┤  p0 = align128(12 + 4·nBlocks)
               │ block 0   (slotSize[0] bytes)            │
               ├──────────────────────────────────────────┤
               │ zero padding to the 128-byte boundary    │
offset + p1    ├──────────────────────────────────────────┤  p1 = align128(p0 + slotSize[0])
               │ block 1   (slotSize[1] bytes)            │
               │ …                                        │
offset + packedSize ─ last block + its padding ──────────┘
```

### 6.2 Header fields

| Field | Offset in entry | Type | Semantics |
|---|---|---|---|
| `blockSize` | `+0` | u32 LE | Maximum payload bytes per block, for **this** entry. Not a global constant. |
| `nBlocks` | `+4` | u32 LE | Number of blocks; must equal `ceil(rawSize / blockSize)`. |
| `rawSize` | `+8` | u32 LE | Payload length; must equal the record's `rawSize`. |

Measured constraints, over all compressed entries with a slot (3.0.0: 8,067; 2.0.1a: 7,686) —
the one `nBlocks = 0` entry is the header-only empty entry of §9:

| Constraint | 3.0.0 | 2.0.1a |
|---|---:|---:|
| `header.rawSize == record.rawSize` | 8,067 / 8,067 | 7,686 / 7,686 |
| `nBlocks == ceil(rawSize / blockSize)` | 8,067 / 8,067 | 7,686 / 7,686 |
| Block walk ends exactly at `packedSize` | 8,067 / 8,067 | 7,686 / 7,686 |
| `nBlocks = 0` | 1 (record 12,188) | 1 (record 11,596) |
| `nBlocks = 1` | 7,627 | 7,304 |
| `nBlocks > 1` | 439 | 381 |
| `packedSize = 0` (no slot, §9) | 400 | 443 |

### 6.3 Block table and walk

```
table[b]  = u32 at  offset + 12 + 4*b          for b in 0 … nBlocks-1
pos       = align128(12 + 4*nBlocks)           # offset of block 0 relative to the entry
pos[b+1]  = align128(pos[b] + table[b])
            and the walk must end with  pos[nBlocks] == packedSize
```

`align128(x) = (x + 127) & ~127`.

The 128 constant is measured, not assumed: walking all compressed entries of 3.0.0 with a block
alignment of 32, 64, 128, 256, 512 or 1,024 leaves exactly one value that makes every walk land
on `packedSize` — 128 (0 mismatches); every other value mismatches in 8,067 of 8,067 entries
*(measured; 2.0.1a: same result over its 7,686 entries)*.

The zero padding after the table (between `12 + 4·nBlocks` and `pos[0]`) and after every block
is zero in every entry; no non-zero byte was found in any inter-block or post-table gap
*(measured: 0 entries in both bases)*.

### 6.4 `blockSize` values in 3.0.0

| `blockSize` | Entries | Blocks | Smallest payload | Largest payload |
|---|---:|---:|---|---|
| `0x10000` (65,536) | 7,988 | 8,680 | 0 B (record 12,188) | 4,315,804 B (record 6,297) |
| `0x20000` (131,072) | 7 | 35 | 16,100 B (record 6,294) | 1,869,324 B (record 6,207) |
| `0x80000` (524,288) | 72 | 656 | 568 B (records 6,218, 6,219, 6,226–6,231) | 48,768,688 B (record 6,182) |

The `0x20000` entries are records 6,207, 6,209, 6,291, 6,292, 6,294, 6,295 and 7,490; their
`nBlocks` are 15, 9, 6, 2, 1, 1 and 1 respectively *(measured)*.

In 2.0.1a the same three values occur: `0x10000` in 7,624 entries (8,189 blocks, payloads 0 …
3,330,848 B), `0x20000` in 5 (33 blocks, 69,760 … 1,863,044 B) and `0x80000` in 57 (631 blocks,
568 … 48,768,688 B) *(measured)*.

`blockSize` cannot be derived from `rawSize`: a 568-byte payload can carry `0x80000` (record
6,218 stores one 53-byte slot) and a 4.3 MB payload can carry `0x10000` (record 6,297). It is
build metadata; a writer must preserve it per entry (§8a).

`blockSize` may exceed `rawSize`; then `nBlocks = 1` and the single block holds the whole
payload.

---

## 7. Slot contents, and how a reader tells the two kinds apart

### 7.1 Contents

| Slot kind | Contents | Size relation |
|---|---|---|
| Compressed block | `[u32 len][zlib stream]` — `len` is the length of the zlib stream that follows | `slotSize == len + 4` |
| Raw block | The block's payload bytes, verbatim, **no length prefix** | `slotSize == length of the block` |

The block's expected payload length is `min(blockSize, rawSize - b*blockSize)`; call it `want`.

Measured over all blocks of all compressed entries (3.0.0: 9,371; 2.0.1a: 8,853):

| | 3.0.0 | 2.0.1a |
|---|---:|---:|
| Blocks total | 9,371 | 8,853 |
| Blocks matching the compressed form (`slotSize == len+4`, stream inflates to exactly `want` and reaches end-of-stream) | 9,351 | 8,834 |
| Blocks matching the raw form (`slotSize == want`) | 20 | 19 |
| Blocks matching **both** forms | **0** | **0** |
| Blocks matching **neither** | **0** | **0** |
| Compressed slots whose `slotSize` also equals `want` (a potential raw-reading) | **0** | **0** |
| Raw slots that begin with a valid-looking length prefix | **0** | **0** |
| Raw slots with `0x78` at byte 4 (a plausible zlib start) | **0** | **0** |

The 20 raw blocks of 3.0.0 are all short tails where compression does not pay: 16 slots of 18 B,
2 of 16 B, 1 of 14 B and 1 of 22 B. Eighteen of them are the only block of their entry (for
example record 10,614, payload 18 B, `slotSize = 18`); one is the last block of a two-block entry
(record 10,812, block 1, `slotSize = 14`) and one is the last block of a three-block entry
(record 11,642, block 2, `slotSize = 22`). In 2.0.1a there are 19 raw blocks: 16 of 18 B, 2 of
16 B and 1 of 14 B (record 10,220, block 1 of 2).

### 7.2 Deterministic rule

For each block, in this order:

```
want  = min(blockSize, rawSize - b*blockSize)
chunk = BIN[offset + pos : offset + pos + slotSize]

if slotSize >= 4 and u32(chunk, 0) == slotSize - 4
   and inflate(chunk[4:]) succeeds, consumes the whole stream (end of stream reached)
   and yields exactly `want` bytes:
        block = inflate(chunk[4:])            # compressed
elif slotSize == want:
        block = chunk                         # raw
else:
        malformed container
```

Three properties make the rule unambiguous rather than merely heuristic:

1. **The length must agree with the slot size.** `len` is redundant with `slotSize` for a
   compressed block, which is exactly what makes the test decisive: no raw block in either build
   satisfies `slotSize == len+4`.
2. **The decompressed size must be exactly `want` and the stream must end.** A coincidental
   4-byte prefix that happens to inflate is rejected unless it produces the right length.
3. **Order does not matter.** No block satisfies both branches (0 / 9,371 and 0 / 8,853), so
   trying the raw form first gives the same result.

Applying the rule to all records yields 9,371 decoded blocks and 12,897 payloads in 3.0.0
(8,853 blocks and 12,298 payloads in 2.0.1a), with no undecidable block and no other error
*(measured)*.

### 7.3 Compressed stream framing

Every compressed block in both builds is a **zlib** stream (RFC 1950) whose two-byte header is
`78 da` in 9,351 / 9,351 blocks of 3.0.0 and 8,834 / 8,834 of 2.0.1a: CMF `0x78` = deflate,
32 KB window; FLG `0xda` = FLEVEL 3 (maximum level). The FCHECK value was verified in every
stream (0 bad). A strict reader that checks the zlib header and the deflate data independently
of `slotSize` accepts all of them *(measured)*.

---

## 8. The four traps

Each of these breaks a reader that has the "obvious" model of the format.

### (a) `blockSize` is per entry, not a constant

Measured (3.0.0): `0x10000` in 7,988 entries, `0x20000` in 7, and **`0x80000` in 72**. The 79
entries that are not `0x10000` carry 691 blocks; assuming `0x10000` for them implies 4,952
blocks instead (7.2×).

| Example (3.0.0) | `rawSize` | `blockSize` | `nBlocks` |
|---|---|---|---|
| Record 6,218 | 568 | `0x80000` | 1 |
| Record 6,294 | 16,100 | `0x20000` | 1 |
| Record 6,297 | 4,315,804 | `0x10000` | 66 |
| Record 6,182 | 48,768,688 | `0x80000` | 94 |

**If ignored:** a reader that hard-codes `0x10000` and always assumes `slotSize == len + 4`
fails on **99 records** of 3.0.0 with **187 failed checks**: 79 records whose `blockSize` is not
`0x10000`, 44 records whose `nBlocks` disagrees with the hard-coded `blockSize` (44 + 20 = 64
records fail the unconditional `[u32 len][zlib]` decode: the 44, which decode to a length other
than the assumed one, and the 20 of trap (b), which have no length prefix). The *first* failure is
record **6,179** (`rawSize` 34,480,304, `blockSize` `0x80000`, 66 blocks), where the naive block
count would be 527. Everything before record 6,179 decodes, which is what makes the bug easy to
miss. In 2.0.1a the same probe gives 81 records and 163 failed checks (62 + 41 + 60), first
failure at record 5,879 *(measured)*.

### (b) `slotSize` is not `len + 4`

Measured: 20 of the 9,371 blocks of 3.0.0 have no length prefix at all — the slot *is* the block.

| Example (3.0.0) | Block | `slotSize` | Payload bytes |
|---|---|---:|---:|
| Record 10,614 | 0 | 18 | 18 |
| Record 11,356 | 0 | 16 | 16 |
| Record 10,812 | 1 | 14 | 14 |
| Record 11,642 | 2 | 22 | 22 |

**If ignored:** a reader that reads `[u32 len][zlib]` unconditionally throws a zlib error on
these 20 blocks (`incomplete or truncated stream` is the usual symptom, because it starts
inflating one byte too late) or, worse, invents a block length and walks off the entry; the walk
then fails to land on `packedSize`. Nineteen of the 20 are the whole payload of entries of 16–18
bytes, so the failure is confined to tiny blocks — exactly the kind of defect that survives
casual testing and corrupts a container silently.

### (c) Entry slots are aligned to 256, and the padding is zero

Measured: every `offset` is a multiple of **256**. The rule is
`offset[i+1] = align256(offset[i] + packedSize[i])`. Alignment trials over all records:

| Alignment tried | 3.0.0 records violating the rule | 2.0.1a records violating the rule |
|---|---:|---:|
| 64 | 4,909 | 4,382 |
| 128 | 4,729 | 3,812 |
| **256** | **0** | **0** |
| 512 | 6,280 | 7,196 |
| 1,024 | 9,237 | 9,704 |

Consequence: in **5,051** records of 3.0.0 `packedSize != offset[i+1] - offset[i]`; the other
7,845 already end on a 256-byte boundary and have a gap of exactly 0. The non-zero gaps run from
**4 to 255 bytes** (86 distinct sizes), total 814,100 B, and every one of them is zero-filled
(0 non-zero gaps). In 2.0.1a: 4,504 non-zero gaps (87 sizes), total 701,898 B, 7,793 zeros.

| Example (3.0.0) | `offset` | `packedSize` | Next `offset` | Gap |
|---|---:|---:|---:|---:|
| Record 12,892 | 266,394,368 | 15,134,496 | 281,529,088 | 224 |
| Record 44 | 55,552 | 38,528 | 94,208 | 128 |
| Record 46 | 106,496 | 512 | 107,008 | 0 |

**If ignored:** a reader that computes entry length as `nextOffset - offset` gets 5,051 entries
wrong — it hands the trailing zeros to the block walk (which then fails to end on `packedSize`)
or to the payload. A writer that aligns to 128 produces a container that a correct reader rejects
at the first 128-but-not-256 offset.

### (d) There are three empty-entry encodings

Measured (3.0.0): 1,989 + 400 + 1 entries have `rawSize = 0`, in three different shapes (§9).
The third — one record, #12,188 — is a complete 128-byte header with `nBlocks = 0` and no
blocks. In 2.0.1a the counts are 2,062 + 443 + 1 and the header-only record is #11,596.

**If ignored:** a reader that decides "empty" by `packedSize == 0` alone mishandles record
12,188: it sees `flag = 1`, `packedSize = 128` and tries to decode a block table that does not
exist (`nBlocks = 0` means the table is empty and the walk ends after the header padding, which
is exactly the 128 bytes). A writer that emits zero bytes for it produces a container that is
valid by every other rule but not byte-identical to the build.

---

## 9. Empty entries

`rawSize = 0` occurs in 2,390 records of 3.0.0 (2,506 in 2.0.1a), in three encodings:

| # | Form | 3.0.0 count | 2.0.1a count | `flag` | `packedSize` | Bytes in the BIN |
|---|---|---:|---:|---|---|---|
| 1 | No slot at all | 1,989 | 2,062 | 0 | 0 | none |
| 2 | No slot at all | 400 | 443 | 1 | 0 | none |
| 3 | Header with `nBlocks = 0` | 1 (record 12,188) | 1 (record 11,596) | 1 | 128 | 12-byte header + 116 zero bytes |

Details, all measured on 3.0.0:

- **Forms 1 and 2 occupy zero bytes.** `offset` equals the *next* record's `offset` in 1,988 of
  the 1,989 form-1 cases and 400 of 400 form-2 cases. The single exception is the last record of
  the table (index **12,896**): it is form 1 and its `offset` is **281,570,304** = end of
  `LD_C0_R.BIN`, so it has no next record to compare with — a zero-length terminator at EOF.
  Record 12,895 immediately before it is form 1 at the same offset 281,570,304; the last record
  that carries bytes (12,894, 12,592 B) ends at 281,570,096 and is followed by 208 bytes of
  alignment padding up to EOF. Nothing in the BIN belongs to forms 1 and 2, and the two forms are
  distinguishable only by `flag`, which carries no payload meaning here.
- **Form 3** (record 12,188, `offset` 116,359,936): header `blockSize = 0x10000`, `nBlocks = 0`,
  `rawSize = 0`; the remaining 116 bytes of the 128-byte slot are zero. The entry's `sha256`
  (the full 128-byte slot) is
  `cb1b09a2f5bf589949341a07542d08c82160e0c07314df2165ac9060fb651fb2`. The entry's walk is empty and
  ends at 128 = `packedSize`.
- 118 offsets in the file are shared by more than one record; the largest group is 523 records.
- Examples in 2.0.1a: form 3 is record 11,596 at `offset` 111,944,192 with the same 128 bytes;
  the last record carrying bytes is 12,295 (12,552 B), followed by 248 bytes of padding.

**Unambiguous detection**, in this order:

```
if rawSize == 0:
    payload = empty                                 # all three forms, no special case
elif packedSize == 0:
    malformed container                             # rawSize > 0 without stored bytes
```

The `packedSize == 0` case must never be turned into "read `rawSize` bytes at `offset`": for
the 2,389 zero-length records that region belongs to the following entry and reading it would
silently duplicate another payload. Distinguishing form 3 from forms 1–2 is only needed by a
*writer* that wants byte identity; a reader can ignore it.

---

## 10. Compressor dependency (normative note)

Every compressed block in both builds is a zlib stream with the header `78 da` (§7.3).

The stream is produced by **stock zlib at level 9**. Reproducing the build's bytes requires the
same implementation, not merely the same parameters. Recompressing every compressed block of
3.0.0 with stock zlib 1.3.2 at level 9 and comparing with the stored slot:

| Compressor | Blocks reproduced byte for byte | Blocks | Raw blocks kept | Entries checked |
|---|---:|---:|---:|---:|
| stock zlib 1.3.2, level 9, default window/strategy/memLevel | **9,371 / 9,371** | 9,371 | 20 | 8,067 |
| zlib-ng 1.3.1, level 9, default window/strategy/memLevel | 5,189 / 9,371 | 9,371 | 20 | 8,067 |

Consequences, measured on the whole container with `pkp repack <out> --recompress`:

| Compressor used to re-pack 3.0.0 | `LD_C0_R.BIN` | `LI_C0_R.IDX` | Wall time |
|---|---|---|---|
| stock zlib 1.3.2, level 9 | **identical**: md5 `13b92e73…`, 281,570,304 B | **identical**: md5 `4b20a316…`, 412,704 B | 48 s |
| zlib-ng 1.3.1, level 9 | 281,381,120 B (−189,184), md5 `3080e0f7…`, **4,182 entries differ** | 412,704 B, md5 `c367a57a…`, 12,851 records changed | 16 s |

With zlib-ng, 4,182 of the 8,067 compressed entries with a slot come out with a different
stored slot; the other 3,885 come out identical by chance, and the 4,430 raw entries, the 2,389
zero-length ones and the header-only entry are copied verbatim. 12,842 offsets move because an
earlier slot changed size, and 244 records change `rawSize`/`packedSize` (same payloads, other
compressed lengths). The same probe on 2.0.1a gives 4,055 differing entries and a BIN 190,464 B
smaller (247,127,040 B) with the same 8,243 entries identical.

The interpreter used matters: the project's pinned interpreter (3.11) ships stock zlib 1.3.2 and
reproduces the build through its own `zlib` module, while the system Python 3.14 of the reference
machine ships zlib-ng 1.3.1 and produces the differing container above. The kit's `--backend
stock` requires a stock zlib; `--backend auto` prefers one when it finds it.

**Normative statements:**

1. To reproduce a build byte for byte, compress with stock zlib (the reference implementation;
   measured here with 1.3.2) at level 9, default window, strategy and memLevel.
2. zlib-ng and other zlib-compatible implementations produce **valid** containers — every
   reader following §6–§7 accepts them — but **not identical** ones. Validity and identity are
   different claims; test them separately.
3. The stream header cannot tell you which implementation produced it: zlib-ng level 9 also
   emits `78da`. Only a byte comparison against the stored stream can.
4. Nothing in the container records the compressor, its version or its level.
5. The `--backend auto` of the kit prefers a stock zlib when one is present and falls back to
   the interpreter's; `--backend stock` refuses to fall back.

---

## 11. Test vectors

Six records of **3.0.0** covering every shape that exists in the build: a large raw entry, a
single-block compressed entry, a multi-block entry, the header-only empty entry, an entry with
`blockSize = 0x80000`, and an entry whose last block is stored raw.

| # | `index` | `offset` | `rawSize` | `packedSize` | `flag` | `blockSize` | `nBlocks` | `slotSize[]` | `sha256(payload)` | `sha256(stored slot)` |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 12,892 | 266,394,368 | 15,134,496 | 15,134,496 | 0 | — | — | — | `5125b74934879fe6de37ce073f544baa2786578ff0a445dec02e9c04a1c11e2e` | same as payload |
| B | 46 | 106,496 | 1,088 | 512 | 1 | `0x10000` | 1 | `[382]` | `34cd1b1f89a199e0c7b9d07f1e148e58edec2105692bfb671240de3ae19fcea4` | `1f3c59a0e9d0458fbd2744507cbffd9a0a419c3be57c7e1c32c290984b5801c7` |
| C | 44 | 55,552 | 344,128 | 38,528 | 1 | `0x10000` | 6 | `[10610, 5507, 6414, 7042, 5320, 3065]` | `3eeab08531338cccf88c3dccce751537d7b2ef1a2df364676674dea15914136d` | `49a7a119997ea1463bca82f598eae3cd1df73af5621711bff64ce150bdc5cb8c` |
| D | 12,188 | 116,359,936 | 0 | 128 | 1 | `0x10000` | 0 | `[]` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (empty) | `cb1b09a2f5bf589949341a07542d08c82160e0c07314df2165ac9060fb651fb2` |
| E | 6,218 | 99,906,560 | 568 | 256 | 1 | `0x80000` | 1 | `[53]` | `0fbf20d96641280ac7a6ba3061e46f67bd6a69c94333c2cabe95aaf179889fe6` | `4a2331a6b3329fbb5b41e745d9b823ef57af11a32e6fbf4464674f05a1c96068` |
| F | 10,812 | 113,360,896 | 65,550 | 11,264 | 1 | `0x10000` | 2 | `[10907, 14]` | `f8aaf7af8665112a39058b8e8991bac8f35d4534a39a39ba2a220791ca229e8b` | `eb54ccdac0f35ef1fb4d78a2798f681274bc7e84808ea5e448e7f9d8284b1718` |

Block-level detail for the compressed vectors (3.0.0):

| # | First block at (entry-relative) | Blocks | Comments |
|---|---|---|---|
| B | 128 | 1 compressed | `slotSize = 382` = 4 + 378, payload 1,088 B |
| C | 128 | 6 compressed | slots 10,610 / 5,507 / 6,414 / 7,042 / 5,320 / 3,065; walk ends at 38,528 |
| D | 128 | none | `nBlocks = 0`; walk ends at 128 = `packedSize` |
| E | 128 | 1 compressed | 53-byte slot for 568 payload bytes; `blockSize` (524,288) is 923× the payload |
| F | 128 | compressed + **raw** | block 0 `slotSize` 10,907 (compressed), block 1 `slotSize` 14 = payload 14 B, no prefix |

The same six shapes in **2.0.1a**, for a reader that wants to be checked against both bases:

| # | `index` | `offset` | `rawSize` | `packedSize` | `flag` | `blockSize` | `nBlocks` | `slotSize[]` | `sha256(payload)` | `sha256(stored slot)` |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 12,294 | 232,372,992 | 14,931,584 | 14,931,584 | 0 | — | — | — | `9ef5565a45d35d406590ebe1364348d829dd906c7a324515bdb8ae884bedfeb3` | same as payload |
| B | 42 | 86,784 | 1,088 | 512 | 1 | `0x10000` | 1 | `[364]` | `f45654d2c4b2063a62b52d3aeb1fc4cbe297a7103a9761a99d23d4abe9b09525` | `a0782f58a6da532af073173b278cfd4e63fb6962f03e453250bfa24c970c715e` |
| C | 40 | 44,032 | 327,744 | 31,360 | 1 | `0x10000` | 6 | `[8366, 4156, 4944, 8186, 5135, 30]` | `84d16993a3d6bd8506971aee5e069188f5acefa75619f655e8f02c2c3f60370d` | `378a1cab5e7216b5f7dc3376ef1f830bf0ba3b762416a0bb3899580810ba0953` |
| D | 11,596 | 111,944,192 | 0 | 128 | 1 | `0x10000` | 0 | `[]` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (empty) | `cb1b09a2f5bf589949341a07542d08c82160e0c07314df2165ac9060fb651fb2` |
| E | 5,918 | 98,521,088 | 568 | 256 | 1 | `0x80000` | 1 | `[53]` | `0fbf20d96641280ac7a6ba3061e46f67bd6a69c94333c2cabe95aaf179889fe6` | `4a2331a6b3329fbb5b41e745d9b823ef57af11a32e6fbf4464674f05a1c96068` |
| F | 10,220 | 109,422,848 | 65,550 | 11,264 | 1 | `0x10000` | 2 | `[10907, 14]` | `f8aaf7af8665112a39058b8e8991bac8f35d4534a39a39ba2a220791ca229e8b` | `eb54ccdac0f35ef1fb4d78a2798f681274bc7e84808ea5e448e7f9d8284b1718` |

How to use them: a reader is correct on these vectors if (1) it reads the records from the
index, (2) it produces payloads with the `sha256(payload)` values above, and (3) it reports the
`blockSize` / `nBlocks` / `slotSize` values above. `sha256(stored slot)` covers the raw bytes of
`BIN[offset : offset + packedSize)` and lets you check the block parsing independently of the
payload hashing.

Two whole-container digests, for a reader that wants one number over everything. Both cover the
payloads of the **compressed entries that carry a slot** — 8,067 in 3.0.0, 7,686 in 2.0.1a — in
index order. The sha256 of their concatenation (no separators) is
`efd15ec97e5382002812dc7f2302f6cd3f738b15c8de208fbadc8a8d835f5cd5` for 3.0.0 and
`b15bc0b234e8aaad04489fc41972db1350d849c881056a35002c708f4f2c9682` for 2.0.1a. A second digest
over the same payloads, built by hashing one text line per entry of the form
`<index>:<length>:<sha256 of payload>\n`, is
`91fcfe1ef39e6155879faac1ad93fe76109974763da4aa277a9a0ced76a5092a` (3.0.0) and
`f0eca7d159bed46f93b89772b5ace55d940843ce0173e6432ebd34c18ec420ea` (2.0.1a). The two digests
cover different bytes; do not compare one with the other *(both measured)*.

---

## 12. Known limits and open questions

| # | Open question | What we know | Impact |
|---|---|---|---|
| 1 | What rule the build uses to choose `blockSize` per entry | Three values occur in both bases; it does not follow from `rawSize` (568 B with `0x80000`, 4.3 MB with `0x10000`). Preserve it per entry, never predict it. | A writer that guesses will not reproduce the build. |
| 2 | Exact tie-break of the build's raw-slot rule | The rule "store the block raw when `len(comp) + 4 >= len(block)`" reproduces all 20 raw blocks of 3.0.0. No compressed block in either build has `slotSize` equal to its payload length *(0 of 9,351 and 0 of 8,834)*, so an exact tie never occurs and its tie-break is unmeasured. | Writers may differ from the build on an exact tie; readers are unaffected (§7). |
| 3 | Whether the 256-byte slot alignment is a requirement of the game or an artefact of the build | All offsets are 256-aligned and all padding is zero in both bases. We have not tested a container with different alignment inside the game. | Use 256. |
| 4 | Whether `packedSize` may include trailing padding in another build | In both bases it never does: the 814,100 (3.0.0) / 701,898 (2.0.1a) padding bytes all lie outside `packedSize`. | A reader that trusts the measured rule is correct here; another build must be re-measured. |
| 5 | What the 400 zero-length `flag = 1` entries of 3.0.0 mean | They occupy zero bytes and point at the next entry's offset; byte-exact repacking reproduces them, but nothing in the file distinguishes them from the 1,989 zero-length `flag = 0` entries except the flag. | Readers: ignore. Writers: preserve the flag to stay identical. |
| 6 | Why one empty entry uses the header form and the others do not | Reproducible from the record alone (`flag = 1` and `packedSize = 128`); the reason is build-internal. | Writers must copy the form, not invent it. |
| 7 | Whether entries above `size/32` records, or a truncated IDX, are tolerated by the game | Untested. The format has no count field, so only the file size delimits the table. | Validate `size % 32 == 0` and the last offset before trusting a pair. |
| 8 | Semantics of the entries | None established. The container is a flat table; this document assigns no meaning to any index. | Out of scope (§1). |
| 9 | Coverage | Two builds, one platform. The base game and later updates were not measured. | Re-measure before applying these constants elsewhere. |

### 12.1 Figures corrected since the 2.0.1a-only edition of this document

The previous edition of this specification covered 2.0.1a alone. Re-measuring both bases changed
the following figures; everywhere else in this document the new measured value is the one used.

| Earlier figure | Was stated for | This edition | Comment |
|---|---|---|---|
| 122 failed checks over 81 records for the naive reader | 2.0.1a | **163** failed checks over 81 records | The third check was counted as "records holding a raw block" (19); here it is "records whose unconditional `[u32 len][zlib]` decode fails" (60 = 41 with a wrong `nBlocks` + those 19). Same 81 records either way. |
| 19 raw blocks | 2.0.1a | 19 (2.0.1a) / **20** (3.0.0) | 3.0.0 adds a 22-byte raw block as block 2 of record 11,642. |
| 2,505 empty entries | 2.0.1a | 2,505 (`packedSize = 0`) / **2,506** (`rawSize = 0`) | 2.0.1a unchanged; 3.0.0 is 2,389 (`packedSize = 0`) and 2,390 (`rawSize = 0`). |
| 7,794 gaps of 0 and 4,504 non-zero | 2.0.1a | 7,793 and 4,504 out of 12,297 | The last record has no successor to compare with; the earlier count compared the two EOF records with themselves. |
| `0x10000` blocks 8,189 for 7,624 entries | 2.0.1a | unchanged for 2.0.1a; 3.0.0 is 8,680 blocks for 7,988 entries | No correction; both bases reported per base. |
| zlib-ng 1.3.1 rebuild: 4,055 entries differ, BIN 247,127,040 B | 2.0.1a | **reproduced** for 2.0.1a; 3.0.0 gives 4,182 entries and 281,381,120 B | Re-measured on both bases with `pkp repack --recompress --backend stdlib` under an interpreter with zlib-ng. |
| All `2.0.1a`-only totals | 2.0.1a | 3.0.0 column added throughout | The 2.0.1a figures that were re-measured here agree with the earlier edition unless listed above. |

---

## 13. How we verified

Four kinds of check were run against the two containers; every number in this document comes
from one of them.

**1. `pkp info`** (structural walk of every record and block; read-only). Verbatim output for
3.0.0, except that the path is replaced by the placeholder `<romfs>`:

```
$ python pkp.py info --container <romfs>
contenedor : <romfs>
base       : 3.0.0
  LD_C0_R.BIN  281570304 B  md5 13b92e73cb22de116762d9a838a7e4a3
  LI_C0_R.IDX  412704 B  md5 4b20a3165d10e7eb672d527754a5e328
entradas   : 12897   flags {'0': 4430, '1': 8467}   vacias 2389
payload    : 602619398 B descomprimidos en 280756204 B empaquetados
bloques    : 9351 comprimidos, 20 crudos
problemas  : 0
```

The command asserts: IDX size is a multiple of 32; every offset is 256-aligned and
non-decreasing; every entry lies inside the BIN; `flag = 0` implies `rawSize == packedSize`;
header `rawSize` and `nBlocks` are coherent; the block walk ends exactly at `packedSize`; every
byte of inter-entry and inter-block padding is zero; the last record's `offset + packedSize`
equals the BIN size. Result: **0 problems** in both bases.

**2. `pkp repack <out> --recompress`** (rebuild the whole container from scratch with stock zlib
level 9 and compare it with the source). Verbatim for 3.0.0:

```
$ python pkp.py repack <out> --container <romfs> --recompress
compresor: stock (zlib 1.3.2) <path to zlib1.dll>
repack: <out>
  LD_C0_R.BIN  origen 13b92e73cb22de116762d9a838a7e4a3  repack 13b92e73cb22de116762d9a838a7e4a3  IDENTICO
  LI_C0_R.IDX  origen 4b20a3165d10e7eb672d527754a5e328  repack 4b20a3165d10e7eb672d527754a5e328  IDENTICO
```

0 bytes differ in 281,570,304 + 412,704 bytes. Exit status 0 only when both lines say `IDENTICO`.
This is what fixes the compressor requirement of §10. Run with an interpreter whose `zlib` is
zlib-ng (3.14 on the reference machine) and `--backend stdlib` — `--backend auto` still prefers a
stock zlib whenever one is on `PATH` (§10) — the same command prints
`compresor: stdlib (zlib 1.3.1.zlib-ng)`, `DISTINTO` for both files and exits non-zero
(BIN 281,381,120 B, md5 `3080e0f7…`; IDX md5 `c367a57a…`).

**3. Recompression of every block** with stock zlib at level 9: 9,371 blocks of 9,371 reproduced
byte for byte, 20 raw blocks kept verbatim, over the 8,067 compressed entries with a slot (3.0.0).
The same check with zlib-ng 1.3.1 reproduces 5,189 of 9,371 blocks, the source of the 4,182
differing entries of §10.

**4. An independent walk** written separately from the kit, reading only the two files and
emitting counts and digests (no shared code with `pokopia.container`): 12,897 entries, 9,371
blocks, 0 problems; entry-level alignment trials §8c, block alignment trials §6.3, the naive
reader counters of §8a–§8b, the empty-entry forms of §9 and the six test vectors of §11 are its
output. It decoded 602,619,398 payload bytes and produced the two whole-container digests of
§11.

**5. Source container untouched.** The two files were only opened for reading; their md5 and
sizes are the ones listed in §1 before and after every run, and every artefact was written
outside the dump tree.

**Timings** (reference hardware, local disk, Python, 3.0.0): `pkp info` 1.6 s; independent
structural walk 2.9 s; recompression of every block 40 s; whole-container repack with comparison
48 s.

**Related:** [GLOSSARY.md](GLOSSARY.md) · [SPEC-NAMES.md](SPEC-NAMES.md) ·
[MOD-FORMAT.md](MOD-FORMAT.md) · [COMMANDS.md](COMMANDS.md) · [ALCANCE-1.0.md](ALCANCE-1.0.md)
