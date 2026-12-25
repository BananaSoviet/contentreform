# Changelog

Notable changes to ContentReForm. A release is immutable: a correction supersedes
the release it fixes instead of editing it. The version comes from
`pokopia.__version__`, the single source of truth for `pkp --version`.

## 1.0.0

First release with the 1.0 scope written down: the capability map is parity with
Content Patcher (Stardew Valley) in 14 rows, and
[docs/ALCANCE-1.0.md](docs/ALCANCE-1.0.md) states what each row covers, what has
been seen in the game and what stays out.

- **The `pkp` kit.** One command for the container and for declarative mods:
  `info`, `table`, `row`, `dump`, `repack`; `mod new`, `example`, `validate`,
  `merge`, `apply`, `pack`, `compile`, `unpack`, `install`, `uninstall`, `status`,
  `doctor`; and the readers the mods lean on (`save`, `fdata`, `tex`, `anim`,
  `catalog`, `objdb`, `snd`, `srst`). The interface that matters is the exit code
  (`0` ok, `1` invalid, `2` usage error).
- **`.pkmod` + `mod.toml`.** A mod is a folder with a `mod.toml` manifest and,
  optionally, data files; `pkp mod apply` writes the declared changes into a copy
  of your own container (dry run by default), `pkp mod pack` and `pkp mod compile`
  build the installable `.pkmod`, and `pkp mod unpack --diff` lists the cells a
  package changes. `mod.json` from earlier versions still loads. The contract is
  [docs/MOD-FORMAT.md](docs/MOD-FORMAT.md).
- **Two game bases.** Base **3.0.0** is the main base (12,897 container entries,
  10,507 non-empty, 602,619,398 bytes raw); base **2.0.1a** is recognised as a
  compatibility base. The md5 pair of both is in the README.
- **Data coverage of base 3.0.0.** **98.51 %** of the non-empty bytes can be
  rewritten in form: 21 readers plus the declared text tables read them and
  rebuild them byte for byte. Name-level knowledge is counted by field, not by
  bytes: **80 fields in 9 tables carry a name, 44 of them verified** against a
  written specification.
- **The 14 capabilities.** `Load`; `EditData`; `EditImage` (with limits);
  `EditMap` (partial); `Include`; tokens and conditions; player config;
  translations (nine languages); text operations; `MigrateIds` (partial, run by
  hand on a save copy); troubleshooting (`validate`, `doctor`, `merge`); format
  version checks (`mod_format`, `game`, `container_md5`); and `Update` with
  composition (partial). Custom locations are **not** in 1.0.
- **Seen working in the game.** Editing a bag item's name and description, adding
  a line of text and appending a glyph to a name; a custom music disc with its own
  catalogue row, its name and description in nine languages and a real song
  playing and looping in two versions; the Pokédex icons of a repainted Gyarados;
  and turning the mod off and getting the original files back.
- **Out of 1.0.** Map areas by tile (the container carries no map geometry);
  custom locations (`aoc`: the game does not open the add-on on 3.0.0); the
  `Update` runtime and a trigger engine for `MigrateIds`; BC6H textures; and
  `edit_image` over textures stored outside the container. No game content travels
  in this release: every value in a mod is an offset, an id or a length, and the
  container a `.pkmod` carries is built locally from your own dump.

## 0.8.0

Never tagged; kept as the record of the working versions before 1.0.

- **Reproducible `pack`.** Two runs of `pkp mod pack` over the same source produce
  the same sha256 (byte-for-byte identical package).
- **`doctor` with names.** `pkp mod doctor <package|dir> --dump <path>` names the
  mod and the table/cell it touches (for example `#983 row 63 +67`); a clean
  package reports no fatal findings.
- **`unpack --diff`.** `pkp mod unpack --diff` extracts a package and lists the
  cells it changes against the player's dump, with before/after values.

Loading a `.pkmod` in Recompia v0.14.1 was not part of this version, which made no
claim that a package loads in Recompia.

## 0.7.0

Never tagged.

- **Native `mod.toml` manifest.** `mod.toml` is the native manifest and `mod.json`
  still loads as legacy: one package, two readers. The format is documented in
  [docs/MOD-FORMAT.md](docs/MOD-FORMAT.md).
- **`validate` reports real errors.** A cell that crosses the end of a row exits
  with a non-zero code and prints `file:line`; `--json` returns the structured
  result. The corrected package exits 0.
- Note: 0.6.1 corrected a content leak — the game strings found in the shipped
  documentation and tests were removed and a versioned content gate was added.
  That correction stands; 0.6.1 stays immutable.

## 0.6.1

- Corrected a content leak: no game strings in the shipped artifact, plus a
  versioned build gate that fails if they reappear. No new capability.

## 0.6.0

- First release of the kit itself: version, public documentation and the suite
  green in a clean build. No new capability.
