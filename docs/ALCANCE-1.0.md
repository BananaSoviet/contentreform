# ContentReForm 1.0 — scope

This page states what the 1.0 release covers, what it leaves out and why. It is the one-page
reference for anyone deciding whether this toolkit does what they need. Commands and file format
are in [QUICKSTART.md](QUICKSTART.md) and [MOD-FORMAT.md](MOD-FORMAT.md).

## What 1.0 is

ContentReForm turns changes to Pokémon Pokopia's game data into **declarative mods**: you write
what changes (a row, a field, a text, a texture area) in a `mod.toml`, and the kit validates it,
applies it to a copy of your own dump and packages it as a `.pkmod`.

Four verbs, in the order a mod author meets them:

1. **Make** a data mod.
2. **Package** it.
3. **Distribute** it.
4. **Let someone else** do it with the docs.

The capability map is **parity with Content Patcher (Stardew Valley) in 14 rows**. A row counts as
done when a modder uses it and the change is seen in the game (Recompia).

## Supported game data

Base **3.0.0** (main): 12,897 container entries, 10,507 non-empty, 602,619,398 bytes raw.
Base 2.0.1a is recognised as a compatibility base. The md5 pairs of both bases are in the
[README](../README.md#bases-soportadas).

## The 14 capabilities in 1.0

| # | Capability | In 1.0 | What it does | State |
|---|---|---|---|---|
| 1 | `Load` | yes | Replaces a whole container entry with your file | Implemented and exercised by the parity example; not yet seen in game |
| 2 | `EditData` | yes | Edits bytes in a table row and texts in the name and description tables; `add`/`copy` create a new row | Seen in game: item names, descriptions and an appended glyph |
| 3 | `EditImage` | yes, with limits | Replaces areas of textures inside the container files (70 files, 1,245 textures) | Implemented; not yet seen in game. BC6H and textures outside the container are not covered |
| 4 | `EditMap` | partial | Writes properties on four tables, and edits the map grid of a **save copy** | Map areas by tile are not in the container: not covered |
| 5 | `Include` | yes | Splits a mod across JSON files, nested, with inherited conditions | Implemented; not yet seen in game |
| 6 | Tokens and conditions | yes | `when`, tokens, query and seeded random | Implemented; not yet seen in game |
| 7 | Player config | yes | `ConfigSchema` → `config.json` inside the `.pkmod` | Implemented. There is no in-game config menu in this game |
| 8 | Translations | yes | Nine languages for names (six slots per id) and descriptions (one slot per row) | Implemented; not yet seen in game |
| 9 | Text operations | yes | Idempotent `Append`, `Prepend`, `RemoveDelimited`, `ReplaceDelimited` | `Append` seen in game; the other three implemented, not yet seen |
| 10 | `MigrateIds` | partial | Renumbers item ids in the inventory of a **save copy**, run by hand | No trigger engine |
| 11 | Custom locations | **no** | Add-on RomFS (`aoc`) with its own map | Measured on 3.0.0: the game never opens the add-on's RomFS |
| 12 | Troubleshooting | yes | Local `validate`, `doctor`, `merge`; no online validator | Used by every mod that has run in game |
| 13 | Format version | yes | `mod_format`, `game` and `container_md5` are mandatory and checked against your files | Used by every mod that has run in game |
| 14 | `Update` and composition | partial | `merge` composes two mods; `Update` re-applies a patch when the state changes | Composition works. `Update` needs an external runtime and a `[new code]` permission to re-evaluate |

Anything not in the table is not a 1.0 capability.

## Seen working in the game

- Editing a bag item's name and description, adding a line of text to an item, and appending a
  glyph to a name.
- A custom music disc: its own catalogue row, its name and description in nine languages, and a
  real song in two versions playing and looping in the disc player.
- The Pokédex icons of a repainted Gyarados.
- Turning the mod off and everything going back to the original files.

Still in progress: the colour of the repainted Gyarados in the world and on its Pokédex page.

## What 1.0 does not include

- **Map areas by tile** (Content Patcher's `FromArea`/`ToArea`). The container carries no map
  geometry; `edit_map` rejects area patches on load. Only table properties and the save grid are
  editable.
- **Custom locations (`aoc`)**: the add-on is installed and declared, but the game does not open
  it on 3.0.0.
- **The `Update` runtime**, **a trigger engine** for `MigrateIds`, **BC6H textures**, and
  **`edit_image` over textures stored outside the container** (16,332 files) — each has its
  reason in the table above.
- **Game content in the release.** The release carries the toolkit, the documentation and the
  examples. A `.pkmod` that the game loads through the mod launcher carries a copy of the
  container, so it is built locally from your own dump and never redistributed. Every number in a
  mod is an offset, an id or a length.

## How far the data coverage goes

Of the 10,507 non-empty entries (602,619,398 bytes), **98.51 %** of the bytes can be rewritten in
form: 21 readers plus the declared text tables read them and rebuild them byte for byte, without
knowing any field by name. The other 1.49 % is outside form: 2,454 small record tables (1.00 %),
12 entries without a reader (0.35 %) and 9 read-only entries (0.14 %).

Name-level knowledge is smaller and counted by field, not by bytes: **80 fields in 9 tables carry a
name, 44 of them verified** against a written specification, 29 marked as inference and 7 still
without a confirmed meaning.

Both views are true and they answer different questions: the kit can carry almost any byte back
exactly, and it can name only a small part of them. Name-level knowledge is growing table by
table, and it is tracked as an open list, not as a promise.

## Where to go next

- [QUICKSTART.md](QUICKSTART.md) — apply your first mod in a copy of your dump.
- [MOD-FORMAT.md](MOD-FORMAT.md) — the `mod.toml` contract, section by section.
- [README](../README.md) — supported bases and command list.
