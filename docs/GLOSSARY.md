# Glossary of parameters

Every term and every field this kit accepts or produces, in one place. Use it as the reference
when reading a `mod.toml`, a CLI transcript or a specification. The full manifest contract is
[MOD-FORMAT.md](MOD-FORMAT.md); this page is the field-by-field summary.

**Conventions**

* Offsets are **bytes**, decimal unless prefixed `0x`. Offsets inside a table row are written
  `+34`; offsets inside the container file are written as plain numbers.
* Little endian throughout. `u16` / `u32` / `i64` … follow `struct` notation (`<H`, `<I`, `<q`).
* A **row** is addressed by its index inside a table; a **table** is addressed by its index in
  the container index (`#983`). Indices are not stable across game versions; the md5 of the
  container is what pins a version.

---

## 0 · Confidence words

The repository uses two vocabularies that mean the same thing at different depths. This is the
single most useful thing to read before trusting a figure.

| Word | Used in | Means | What falsifies it |
|---|---|---|---|
| `measured` | save regions, specs | Produced by walking the real data of the named build, over the whole set, and reproducible with a command in this repository. | One record that violates it. |
| `verified` | tables registry, `mod.toml` | Measured **and** cross-checked with a second source (a screen reading, a second reader, a spec section). | A second source that disagrees. |
| `inference` / `inferred` | tables registry, save regions | The **geometry** is measured (sizes, counts, stride fit) but the **meaning** of the field is not demonstrated. Real data, unknown semantics. | An experiment that shows the assumed meaning is wrong. |
| `guess` | `mod.toml` only | The mod author believes this offset is the field named in `why`, with no evidence. Allowed, always warned about. | Anything. |

A `guess` is a warning, never an error: the format's job is to make the guess **declared**, not
to forbid it.

---

## 1 · Container

The kit reads two bases. `pkp info` detects the base from the container's size and entry count and
confirms it with the md5 of both files:

| Base | Entries | `LI_C0_R.IDX` | `LD_C0_R.BIN` |
|---|---:|---|---|
| `2.0.1a` (compatibility) | 12,298 | 393,536 B · `7e056a097f28a62f002ad961a611edf8` | 247,317,504 B · `358a672d506ce2b0399149ede64a6760` |
| `3.0.0` (main) | 12,897 | 412,704 B · `4b20a3165d10e7eb672d527754a5e328` | 281,570,304 B · `13b92e73cb22de116762d9a838a7e4a3` |

Measured container figures per base (`pkp info`):

| Figure | `2.0.1a` | `3.0.0` |
|---|---:|---:|
| Entries `flag = 0` (raw) | 4,169 | 4,430 |
| Entries `flag = 1` (block-compressed) | 8,129 | 8,467 |
| Entries with `packedSize = 0` (empty) | 2,505 | 2,389 |
| Payload decompressed (`rawSize` sum) | 548,327,864 B | 602,619,398 B |
| Payload packed (`packedSize` sum) | 246,615,606 B | 280,756,204 B |
| Compressed blocks / raw blocks | 8,834 / 19 | 9,351 / 20 |
| `blockSize` 0x10000 / 0x20000 / 0x80000 | 7,624 / 5 / 57 | 7,988 / 7 / 72 |

| Term | Meaning |
|---|---|
| **Container** | The pair `LD_C0_R.BIN` + `LI_C0_R.IDX`, treated as one data set. |
| **Entry** | One logical payload, addressed by its ordinal position in the index, `0 … N-1` in file order. |
| **Record** | The 32-byte index record describing one entry. Exactly as many records as entries. |
| **Payload** | The decompressed bytes of an entry — what a consumer reads. |
| **Slot** | A contiguous byte range in the BIN. An entry occupies one slot. |
| **Block** | One unit of a *compressed* entry: at most `blockSize` payload bytes, stored in its own slot inside the entry. |
| **Raw** | (a) An entry with `flag = 0`, stored verbatim. (b) A block stored verbatim inside an otherwise compressed entry. |
| **Padding** | Zero bytes with no payload meaning, inserted to satisfy an alignment rule. |
| **Empty entry** | `packedSize = 0`. Distinct from entries with `rawSize = 0` and a header in the BIN. |

### 1.1 Index record — 32 bytes

| Field | Offset | Type | Meaning |
|---|---|---|---|
| `offset` | `+0` | `i64` LE | File offset of the entry's slot in the BIN. A multiple of 256. |
| `rawSize` | `+8` | `i64` LE | Payload length after decompression. |
| `packedSize` | `+16` | `i64` LE | Bytes the entry occupies in the BIN, **excluding** the padding that follows it. |
| `flag` | `+24` | `i64` LE | `0` raw, `1` block-compressed. |

`N = size(IDX) / 32`, exact division required. There is no header, no magic, no count and no
checksum in either file.

### 1.2 Constraints a valid pair satisfies

Every one of these holds in both supported bases (`pkp info` reports `problemas: 0`):

* `offset` non-decreasing, each a multiple of 256, first one `0`;
* last `offset + packedSize` = BIN size;
* `flag = 0` ⇒ `rawSize == packedSize`;
* for `flag = 1`: `header.rawSize == record.rawSize` and `nBlocks == ceil(rawSize / blockSize)`;
* block walk ends exactly at `packedSize` (see 1.3);
* all inter-slot and inter-block padding is zero.

### 1.3 Compressed entry (`flag = 1`)

```
+0    u32 blockSize      maximum payload bytes per block, for THIS entry
+4    u32 nBlocks        must equal ceil(rawSize / blockSize)
+8    u32 rawSize        must equal the record's rawSize
+12   u32 slotSize[nBlocks]
      zero padding to align128(12 + 4*nBlocks)
      block 0 … block n-1, each followed by zero padding to the next 128-byte boundary
```

`align128(x) = (x + 127) & ~127`. `blockSize` cannot be derived from `rawSize`: it is build
metadata, and a writer preserves it per entry. The three values observed in the supported bases
are `0x10000`, `0x20000` and `0x80000` (counts in the table above).

### 1.4 Slot contents

| Slot kind | Contents | Size relation |
|---|---|---|
| Compressed block | `[u32 len][zlib stream]`, `len` = length of the stream | `slotSize == len + 4` |
| Raw block | the payload bytes verbatim, **no prefix** | `slotSize == want` |

`want = min(blockSize, rawSize - b*blockSize)`. Decoding rule: treat the slot as compressed if
`u32(chunk, 0) == slotSize - 4` **and** it inflates to exactly `want` **and** the stream ends;
otherwise treat it as raw if `slotSize == want`; otherwise the container is malformed.

---

## 2 · Table geometry

The kit knows the geometry of the tables it has measured. That knowledge is **data**, in
`pokopia/tables/registry.py`; no table's *content* is in this repository. Geometry is per base:

| Role | `2.0.1a` | `3.0.0` |
|---|---|---|
| Item / object table (`records`) | `#983`: 64 + 4,600 × 68 B, inference; named fields include `nameIndex` u16 at `+34` | `#1097`: 64 + 6,000 × 56 B, inference; 21 declared fields, `nameIndex` u16 at `+34` |
| Description tables (`textpool`) | `#4636`–`#4644`: 64 + 3,001 × 8 B, pool at 24,072, verified | `#4905`–`#4913`: 64 + 4,000 × 8 B, pool at 32,064, verified |
| Name tables (`text`) | `#4645`–`#4653`: 64 + 3,001 × 32 B, pool at 96,102, verified | `#4914`–`#4922`: 64 + 4,000 × 32 B, pool at 128,070, verified |
| Placed pieces (`records`) | `#40`: 64 + 4,096 × 80 B, inference | `#44`: 64 + 4,096 × 84 B, inference |
| Variations (`records`) | `#41`: 64 + 4,096 × 16 B, inference | `#45`: 64 + 4,096 × 16 B, inference |
| Dimensions (`records`) | `#42`: 64 + 256 × 4 B, inference | `#46`: 64 + 256 × 4 B, inference |
| Models / aspect (`records`) | `#44`: 64 + 4,096 × 100 B, inference | `#48`: 64 + 4,096 × 100 B, inference |

| Parameter | Meaning |
|---|---|
| `index` | The table's entry index in the container (`#1097`, `#4919`). |
| `kind` | `records` (fixed-size rows), `textpool` (description rows: an 8-byte record plus one NUL-terminated string in a contiguous pool) or `text` (rows of six NUL-delimited slots plus a pool). |
| `header` | Bytes before the first row. 64 in every table measured so far. |
| `stride` | Bytes per row. |
| `count` | Number of rows (or text ids). |
| `count_field` | Offset in the header holding `count` (default `+0`). A mismatch with the declared `count` is a hard error, not a warning. |
| `version` / `version_field` | Expected value of the header's `version` field (default `+4`). |
| `pool_start` | For text kinds: byte where the NUL-separated text pool begins. |
| `language` | For text kinds: language tag of that table, in the order `jp, en, fr, it, de, es, zh-TW, kr, zh-CN`. |
| `confidence` | `verified` or `inference`, per group 0. |
| `fields` | Declared fields: `offset`, `type`, `name`, `note`, `confidence`. Undeclared bytes are reported as such. |

Derived values:

```
row_offset(row)  = header + row * stride
records_end      = header + count * stride
```

A table **without** declared geometry can still be edited: `pkp table <n>` dumps it, and
`mod.toml` accepts it, emitting the `mod.unknown_table` warning. Text edits require a declared
text table.

---

## 3 · Text parameters

| Parameter | Meaning |
|---|---|
| `id` | Catalogue id of a name text. Valid range `4 … count+3` (`4 … 3004` in `2.0.1a`, `4 … 4003` in `3.0.0`). For description tables (`textpool`), `id` is the **row** `0 … count-1`, which is the item's `nameIndex`. |
| `slot` | `0`–`5` inside the six-slot block of one name id. `0` = singular, `2` = plural. Description tables have only `slot = 0`. |
| `ordinal` | Absolute position in the pool: `6 * (id - 4) + slot` for name tables. The game addresses by **ordinal**, not by offset. |
| Terminator | `\x00`. Slots are NUL-delimited; the last slot may lack a terminator and that is preserved. |
| `pool prefix` | The record area (`64 + 32*count` bytes for name tables, `64 + 8*count` for descriptions) must stay byte-identical across a text edit. Reported as `prefijo de texto identico`. |
| `expect_sha256` | sha256 over the concatenation of the bytes of the six slots of `id` (in order `+0` → `+5`, no terminator, no separator, no normalisation). Empty block: `e3b0c442…`. The publishable form; `expect` (the clear text) is accepted but never published. |
| `nameIndex` | `u16` at `+34` of an item row. The name text id is `nameIndex + 3`; the description row is `nameIndex` (see [MOD-FORMAT.md](MOD-FORMAT.md) §3). |

Consequence, and the reason `expect` / `expect_sha256` is mandatory for text too: a text edit
changes the payload **size**, so the index is recalculated and later entries change `offset` —
their bytes are copied untouched, but their position in the file moves.

---

## 4 · `mod.toml` — fields

The full contract, the merge table, the `apply` guarantees and the worked examples are in
[MOD-FORMAT.md](MOD-FORMAT.md). This section is the field reference it relies on.

### 4.1 Root keys

| Key | Type | Required | Semantics | Checked |
|---|---|---|---|---|
| `id` | string | **yes** | Mod identity; Modtopia's rule: 2–64 chars, starts with a lowercase letter, only `a-z`, `0-9`, `_`, `-`. Becomes a folder name and a CLI argument. | error |
| `version` | string | **yes** | `x.y.z` semver. | error if missing; warning if not semver-shaped |
| `name` | string | no | Display name for Modtopia; defaults to `id`. | — |
| `authors` | list of strings | **yes** | May be empty. | error if missing; warning if empty |
| `description` | string | no | Free text. Must not contain game content if the mod is shared. | — |
| `license` | string | no | SPDX expression; generated manifests write `GPL-3.0-or-later`. | — |
| `game` | list of strings | **yes** | Build(s) the mod was written for; the kit validates against the first one. Recompia/Modtopia use `2.0.1` for both the 2.0.1a dump and 3.0.0 — `pkp mod new` writes `game = ["2.0.1"]`. | error |
| `title` | string | no | Internal title id; defaults to `pokopia`. | — |
| `mod_format` | integer | **yes** | Format version; only `1` today. | error if missing/other |
| `container_md5` | inline table | **yes** | md5 of **both** container files. Without it nothing is applied. | error if it differs from the real files |
| `data` | string | no | Folder of the declared files in the package; written by `pack` / `compile` when generating packages. | — |
| `tokens`, `token_context`, `alias_token_names`, `include`, `tokens` | see [MOD-FORMAT.md](MOD-FORMAT.md) §13–§15 | no | Declarative conditions and includes. | shape |
| `priority` | integer (default `0`) | no | Higher wins when two mods (installed in the overlay store, or checked as packages) write the same cell. | ignored if not an int |
| `override` | `true` \| list of mod ids \| mod id | no | Authorises replacing the named mod(s) on a shared cell; `true` covers all. With equal priority, an `override` beats no `override`; two identical claims resolve by id. Without either, the install is blocked (`conflicto`). | shape |

A legacy `mod.json` is still read and maps to the same document: `name` → `id`, `game.version`
→ `game`, `game.container_md5` → `container_md5`, `requires` → `[[dependencies]]`, arrays →
`[[edits]]`, `[[text]]`, `[[romfs]]`, `[[files]]`. Unknown root keys produce a **warning**, not an
error.

### 4.2 `[[edits]]` — byte writes

| Key | Type | Required | Semantics |
|---|---|---|---|
| `table` | integer ≥ 0 | **yes** | Entry index in the container. |
| `row` | integer ≥ 0 | **yes** | Row index inside the table. |
| `offset` | integer ≥ 0 | **yes** | Byte offset relative to the start of the row. |
| `type` | string | **yes** | `u8 i8 u16 i16 u32 i32 u64 i64 f32 f64 bytes`. |
| `expect` | number or string | **yes** | What is there **now**. If it differs, the mod does not apply. |
| `value` | number or string | **yes** | What gets written. Must fit `type`. |
| `why` | string | **yes** | Which field you believe you are touching. Cannot be empty. |
| `confidence` | `verified` \| `inference` \| `guess` | no (`verified`) | `guess` warns on every validation. |
| `note` | string | no | Free comment. |

Numbers are decimal (`2279`) or hex (`"0x8e7"`); negative values allowed in `i*` types; `bytes`
is written in hex (`"0012ab"`, `"00 12 ab"`) with free length. Ranges checked: `offset + size <=
stride`, `row < count`, and the absolute bytes must fit inside the payload. A byte edit **cannot
change the payload size**.

### 4.3 `[[text]]` — text writes

| Key | Type | Required | Semantics |
|---|---|---|---|
| `table` | integer | **yes** | Must be a text table (`#4636`–`#4653` in `2.0.1a`, `#4905`–`#4922` in `3.0.0`). |
| `id` | integer | **yes** | Name id `4 … count+3`, or description row `0 … count-1`. |
| `slot` | integer 0–5 | no (`0`) | Position in the six-slot block (`0` only for descriptions). |
| `expect_sha256` | 64 lowercase hex | **one of the two** | Block digest (§3 above, [MOD-FORMAT.md](MOD-FORMAT.md) §3.1). This is the form that travels. |
| `expect` | string | **one of the two** | Current text of that slot in clear (`""` if empty). Accepted; not published. |
| `value` | string | **yes** | New text, UTF-8, no `\x00`. |
| `why` | string | **yes** | As in `[[edits]]`. |
| `confidence` | as `[[edits]]` | no | |

Exactly one of `expect` / `expect_sha256`. Error messages never print the text: a mismatch is
reported as *expected* versus *found* by **length and truncated `sha256`**. Two edits of the same
`(table, id, slot)` are an error (`mod.text.duplicate`).

`[[text_ops]]` computes a slot value from the text currently in the container instead of writing
it whole: `operation = "Append" | "Prepend" | "RemoveDelimited" | "ReplaceDelimited"`,
`target = "<table>.<id>.<field>"` (`field` = `singular`, `plural` or `0..5`), `value`, optional
`delimiter`, `expect_sha256` and `why` ([MOD-FORMAT.md](MOD-FORMAT.md) §3.2).

### 4.4 `[[romfs]]` — whole-file overlay

| Key | Type | Required | Semantics |
|---|---|---|---|
| `path` | string | **yes** | Path inside the game romfs: relative, `/`-separated, no `..`, no root, no drive letter. |
| `file` | string | **yes** | File inside the mod; same path rule. |
| `why` | string | **yes** | Which romfs file you replace and why. |
| `size` | integer | no | Payload size. Filled by `pack`; when present, `install` checks it. |
| `sha256` | 64 lowercase hex | no | Payload hash. Filled by `pack`; when present, `install` checks it. |
| `original_sha256` | 64 hex \| null | no | sha256 of what `RomFS.img` serves at `path`; `pack --img` fills it, and it is what lets `uninstall` prove the original comes back. `null` = new path. |

`romfs[]` is not composable with `merge`, and a package carrying game files is **local only**
(see [MAKE-A-MOD.md](MAKE-A-MOD.md)).

### 4.5 Merge keys

Composition is per `(table, row, offset)` for bytes and `(table, id, slot)` for text.

| Case | Result |
|---|---|
| Same row, same offset | **conflict**, even if the values are identical |
| Same row, overlapping ranges | **conflict** |
| Same row, disjoint ranges | composed, with a `merge.same_row` warning |
| Different rows or tables | composed silently |
| Same text slot | **conflict** |
| Same block, different slots | composed, with a warning |
| Different `container_md5` | **conflict** |
| Any section `merge` does not compose | `merge.<section>` error, nothing written |

---

## 5 · CLI parameters

Global (accepted before **or** after the subcommand): `--container`, `--json`, `--modificado`,
`--romfs`, `--version` — see [COMMANDS.md](COMMANDS.md).

| Flag | Default | Meaning |
|---|---|---|
| `--dry-run` | on for writes | Nothing is opened for writing: no temporary file, no backup. |
| `--yes` | off | Actually writes. For `mod apply` it **requires** `--container`. |
| `--no-backup` / `--keep-backup` | backup on | `--no-backup` skips the backup — and therefore the undo. |
| `--allow-live-save` | off | Permits `save write` into a save the game may be using (`save migrate-ids` and `save edit-map` refuse it). |
| `--recompress` | off | Recompresses every entry instead of copying unchanged slots (slow). |
| `--backend auto\|stdlib\|stock` | `auto` | Compressor used by `repack`: `auto` prefers a stock zlib, `stdlib` forces the interpreter's, `stock` requires a stock DLL. |
| `--no-expect` | off | `mod validate`: schema only, without comparing `expect` to the container. |
| `--no-container` | off | `mod validate`: skips opening the container at all. |
| `--seco` | off | `mod try`: print the plan without writing. |
| `--primero` | off | `mod install`: gives the mod priority in `DM_ROMFS_OVERLAY`. |
| `--crear` | off | `mod install`: creates the overlay store if it does not exist. |
| `--sin-verificar` | off | `mod uninstall`: accepts not being able to prove the original returns. It is not a success claim. |
| `--forzar` | off | Skips a guard (missing/changed files, the running-runtime check). For tests and recovery; not for the store the game uses. |

Exit codes: `0` ok (including warnings and a successful dry run), `1` invalid mod / `expect`
mismatch / merge conflict / failed verification / missing mod folder or manifest, `2` usage error,
missing container pair or protected destination.

---

## 6 · Save parameters

Two save versions are recognised, chosen by the version word in the file header (magic
`0x31227687`, header `0x130` bytes):

| Version | Game | Payload after decompression | Inventory region (measured) |
|---|---|---|---|
| `0x0200017D` | 2.0.1 | 4,656,365 B | `0x46ECEA`, 130 records of 5 B |
| `0x02000258` | 3.0.0 | 4,700,837 B | `0x479AA2`, 130 records of 5 B (`= 0x46ECEA + 44,472`) |

Pages: `G00` (main, default) and `B00` (second). The inventory record is the same in both pages
and both versions:

| Field | Meaning | Confidence |
|---|---|---|
| `itemId` | `u32 & 0x1FFF` (13 bits); `0` = empty slot | measured |
| Variant bits | bits 13–31 of that `u32` (variant / placement) | measured as a group |
| `count` | `u8` at `+4` of the record, 0–255 | measured |

Reading an `itemId` without the 13-bit mask is the classic mistake: the upper bits carry variant
and placement. The kit applies the mask everywhere.

Other regions mapped on 2.0.1 only (all of them `measured` geometry, `inferred` semantics unless
noted):

| Region | Offset | Shape |
|---|---|---|
| `villagers` | `0x0` | 1,050 records × 374 B; identifier at `+1..+16` |
| `homes` | `0x079824` | 1,050 records × 21 B |
| `catalogue` | `0x402ED9` | 4,600 B, one byte per item row |
| `player_names` | `0x46E0E5` | 9 records × 25 B — inferred, and deliberately never read (it is content) |

On 3.0.0 only the inventory is mapped; `villagers`, `homes` and `catalogue` are declared as
unmapped rather than copied from 2.0.1.

Compression of the save body (only relevant when a writer recompresses):

| Flag | Default | Meaning |
|---|---|---|
| `--level` | `1` | zlib level 0–9. The game uses 1. |
| `--strategy` | `default` | `default`, `fixed`, `filtered`. The game uses the default. |
| `--memlevel` | `8` | zlib `memLevel` 1–9. The game uses 8. |

Every real write produces a backup folder and a manifest (file, md5 before/after, payload diff);
`pkp save undo` refuses to restore over a file that changed after the backup was taken.

---

## 7 · Progress parameters

`pkp progress` counts magnitudes, never reads content. A `ProgressSpec` is `key`, `region`,
`kind`, `arg`, `arg2`, `total`, `confidence`.

| `kind` | Counts |
|---|---|
| `occupied` | Records with any non-zero byte in `[arg, arg2]` (`0,0` = the whole record). |
| `distinct_ids` | Distinct values of `u32 & arg` at offset `arg2` of the record. |
| `bit_set` | Records whose byte at `arg2` has bit `arg` set. |

`--union` adds the distinct ids of the other page; `--confidence` prints the evidence and the
confidence of each figure.

---

## 8 · Where each number comes from

| Figure | Reproduce with |
|---|---|
| Entries, flags, sizes, md5, base detected | `python pkp.py info` |
| Structure of all records and blocks | `python pkp.py repack <out> --recompress` (must print `IDENTICO`) |
| Table geometry | `python pkp.py table <n>` · `python pkp.py row <n> <r>` |
| Text block digest | `python pkp.py row <text table> <id>` |
| Mod contract | `python pkp.py mod validate <dir>` |
| Save regions | `python pkp.py save read --all` · `python pkp.py progress --confidence` |
| Test suite | `python run-tests.py` |

If a figure in this file disagrees with a command's output, the command wins and this file gets
fixed.

**Related:** [COMMANDS.md](COMMANDS.md) · [MOD-FORMAT.md](MOD-FORMAT.md) ·
[QUICKSTART.md](QUICKSTART.md) · [ALCANCE-1.0.md](ALCANCE-1.0.md)
