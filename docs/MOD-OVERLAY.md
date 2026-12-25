# Installing and removing a mod: the overlay flow

**What this is:** `pkp mod pack` / `install` / `uninstall` / `status` / `doctor` on top of a
runtime **overlay**. A mod is a **folder**; installing it means putting it where the game looks
first, and removing it means taking it away. The `RomFS.img` is never touched.

**Tutorials:** [MAKE-A-MOD.md](MAKE-A-MOD.md) takes you from your own file to a package;
[INSTALL-AND-DIAGNOSE.md](INSTALL-AND-DIAGNOSE.md) covers install, uninstall and every cause
`doctor` reports; [guide/install-mods.md](guide/install-mods.md) is the two-page version. This
page is the reference behind all of them.

**Why nothing has to be repacked:** the runtime reads `DM_ROMFS_OVERLAY`, a list of folders
separated by `:` that it consults **before** the `RomFS.img` for every `rom:/…` path, falling
back to the `img` when the file is in none of them. The kit never builds that image; it only
places files in the folders the runtime already searches.

---

## 1. The store: one folder per mod

```
<store>/
  installed.json      registry: which mods, in which order, and what each one put there
  mods/<mod>/         the mod's tree, with the romfs paths as they are
  mods/<mod>/<path>   e.g. mods/texture-demo/LD_C0_R.BIN
```

One folder per mod rather than a shared folder, for two reasons:

* removing a mod deletes **its** folder: it cannot take away a file another mod put there;
* two mods overriding the same path are a **visible conflict** (`status` reports it, `doctor`
  counts it). The one earlier in `DM_ROMFS_OVERLAY` wins, which is exactly the runtime's rule.

The list handed to the runtime is the list of mod folders, in install order:

```
DM_ROMFS_OVERLAY=<store>/mods/texture-demo:<store>/mods/audio-demo
```

`mods/<mod>/` may also hold an add-on entry (`<store>/aoc/<aoc_id>/…`) when the mod declares
`[[aoc]]` blocks; that tree is verified by `sha256` as well and is not served through
`DM_ROMFS_OVERLAY`.

---

## 2. Three steps

```bash
# 1 · pack the working folder (optional: install accepts the folder as-is)
python pkp.py mod pack my-mod -o build/pkmod --img <RomFS.img>

# 2 · install into the overlay store (the img is not touched)
python pkp.py mod install build/pkmod/my-mod-0.1.0.pkmod \
    --overlay <store> --crear --img <RomFS.img>

# 3 · launch the game with the variable set (install and status print it)
export DM_ROMFS_OVERLAY=<store>/mods/my-mod     # Windows: set DM_ROMFS_OVERLAY=...
```

List and remove:

```bash
python pkp.py mod status    --overlay <store> --img <RomFS.img>
python pkp.py mod uninstall my-mod --overlay <store> --img <RomFS.img>
python pkp.py mod doctor    --overlay <store> --img <RomFS.img>
```

`uninstall` **never says "I think I removed it"**: for every file it prints what the romfs serves
now and compares the `sha256` against the original recorded at pack time. Without `--img` it
cannot prove it and refuses, unless `--sin-verificar` is given, which records that nothing was
checked. `--primero` on `install` puts the new mod at the front of the overlay order.

---

## 3. The manifest: one more section, `romfs[]`

Same manifest as always ([MOD-FORMAT.md](MOD-FORMAT.md)); an installable mod adds one section:

```toml
id = "my-texture"
version = "0.1.0"
name = "my-texture"
authors = ["me"]
license = "GPL-3.0-or-later"
game = ["2.0.1"]
mod_format = 1
title = "pokopia"
container_md5 = { "LD_C0_R.BIN" = "…", "LI_C0_R.IDX" = "…" }
data = "payload"

[[romfs]]
path = "LD_C0_R.BIN"
file = "payload/LD_C0_R.BIN"
why = "container with texture #5879 replaced"
size = 281570304
sha256 = "…(pack fills this)…"
original_sha256 = "…(pack fills this from the img)…"
```

| Field | Mandatory | What it means |
|---|---|---|
| `path` | yes | Path inside the game romfs, relative and `/`-separated. No root, no `..`, no drive letter. |
| `file` | yes | File inside the mod (same path rule). |
| `why` | yes | Which romfs file you replace and why. |
| `size`, `sha256` | no | Filled by `pack`; when present, `install` checks them before copying. |
| `original_sha256` | no | `sha256` of what the `img` serves today at `path`; `pack --img` fills it and it is what proves the original comes back after uninstall. `null` for a new path. |

`data = "payload"` is the folder the Modtopia/Recompia loader reads files from; the kit writes it
when it generates a package with `romfs[]`. Empty `edits[]`, `text[]` or `files[]` are simply not
written. A legacy `mod.json` with the same content still installs.

A mod **without** `romfs[]` is still valid and is applied with `pkp mod apply` as before.
`romfs[]` is not composable with `merge`: `pkp mod merge` rejects it and says what to do instead
(install both mods and let the order of `DM_ROMFS_OVERLAY` decide).

---

## 4. Where a texture or a sound goes

Textures and audio are not loose files in the romfs: `G1T` textures live inside `LD_C0_R.BIN`
entries or `.fdata` files, and audio inside `ASRS`/`KTSR` banks. Since the overlay replaces
**whole files**, a texture or audio mod replaces the file that contains them:

```
texture:  pkp tex … / [[edit_image]]         -> modified LD_C0_R.BIN or .fdata
audio:    pkp snd replace … / pkp srst add … -> bank or .srst inside the container or .fdata
                 ↓
          [[romfs]] path = "LD_C0_R.BIN", file = "payload/LD_C0_R.BIN", …
```

For a data mod, `[[edit_image]]` writes only the affected texture blocks into a copy of the
container or `.fdata`; see [MOD-FORMAT.md](MOD-FORMAT.md) §20. For Recompia, `pkp mod compile`
wraps the edited container into the `.pkmod` (see [MAKE-A-MOD.md](MAKE-A-MOD.md) §7).

---

## 5. What this flow does not do

* **It does not write to the `RomFS.img`** or the dump: the `img` is opened read-only, and only to
  hash what it serves.
* **It does not launch the game**: `install`/`uninstall` refuse if the runtime (`nxrt`) is running
  or the `img` cannot be opened; installing while the game runs would leave the overlay half-done.
* **It does not validate that the engine loads the asset**: it checks which file is served and
  that the original comes back. Whether the game accepts a given `G1T` is the `G1T`'s business.
* **It does not publish game content**: a `.pkmod` carrying `LD_C0_R.BIN` or a `.fdata` **is**
  game content; it does not go into the repository.

---

## 6. The `:` in the variable on Windows

The runtime splits `DM_ROMFS_OVERLAY` on `:` — on Windows too. An absolute path that starts with a
drive letter is split at the colon into the letter and the rest; the second part resolves against
the current drive, so it **works by accident when everything is on the same drive** and is
silently ignored when the store lives on another drive. `install` and `status` print both the
absolute line and the one relative to the current folder, and warn when the store's drive is not
the current one. In that case there is no relative-to-cwd form at all, so the warning gives **one**
instruction instead: set the value relative to the store root (`mods/<mod>`, no `:` in it) and
start the game from that folder.

If the game does not see the mod, compare those lines and check `overlay.variable`,
`overlay.trampa_dos_puntos` and `overlay.separador` in `doctor` before looking anywhere else.

---

## 7. `doctor`: what is fatal and what is only a warning

`doctor` answers one question: **will the game load, from this store, what the registry says?**
Every line it prints is one check, and each check has a fixed severity.

| Severity | Rule |
|---|---|
| `FALLO` (`fatal: true`) | the game will not load what the store promises, or the store cannot be used at all. |
| `aviso` (`fatal: false`) | something worth fixing that does not, on its own, stop the mod from loading — **or** a check `doctor` cannot make in this run. |

The exit code is `0` when there is no `FALLO`, warnings included, and non-zero otherwise.

| Check | Severity | Why |
|---|---|---|
| `almacen.existe` | `FALLO` | there is no overlay to mount |
| `almacen.protegido` | `FALLO` | a store inside the game's dump would be written on the dump |
| `registro.legible` | `FALLO` | without the registry, `doctor` does not know what should be there |
| `mod.<mod>.carpeta` | `FALLO` | the mod is registered and its folder is gone |
| `mod.<mod>.formato` | `FALLO` | a `mod_format` this kit does not read (`mod_format: 1` only; an entry from an older kit with no recorded format passes with a note) |
| `mod.<mod>.<path>` missing | `FALLO` | the registry says that mod serves that path and it is not there |
| `mod.<mod>.<path>` different hash | `FALLO` | those are not the bytes that were installed |
| `mod.<mod>.<path>.ruta` | `aviso` | the path is either new on purpose or a typo; the game only asks for paths that exist (also fires when the original was not recorded) |
| `img.<path>` | `FALLO` | the `img` no longer serves the original the registry recorded |
| `mod.<mod>.img` | `FALLO` | the image fingerprint (`size` + `index_sha256`) recorded by `install` does not match the `--img` in use: the store belongs to another image |
| `almacen.sin_sobras` | `aviso` | a folder under `mods/` that the registry does not know |
| `mods.sin_conflictos` | `aviso` | two mods replace the same path: the first one in `DM_ROMFS_OVERLAY` wins, which is a choice, not corruption |
| `overlay.variable` | `FALLO` when the variable is set to a list that skips a mod or orders them differently — `aviso` when it is **not set** in this process (`si el juego arranca asi no vera ningun mod`) | the game is started with a list that does not include the store, or in another order |
| `overlay.trampa_dos_puntos` | `aviso` | an absolute Windows path in the variable; it works only while store and game sit on the same drive |
| `overlay.separador` | `aviso` | the store is on another drive: use the form relative to the store root (§6) |
| `img.comprobado` | `aviso` | no `--img`: nothing was compared against the image |
| `mod.<mod>.juego` | `FALLO` / `aviso` | see next section |

### `mod.<mod>.juego`: one finding, two severities

`container_md5` in the manifest is written by the **mod author**: it says which build of the
game the mod was made for. Whether a mismatch is fatal depends on which reference `doctor`
compared it with:

* `--container <folder>`: you are declaring *that* container as the game you are going to run, so
  a mod made for another build is a `FALLO` (non-zero exit);
* `PKP_ROMFS` (the kit's default container, `--container` not passed): the same mismatch is an
  `aviso` (exit 0), because that default may be another dump and the overlay still loads by path;
* neither: the check is not made and is reported as an `aviso` saying so.

`--container` wins over `PKP_ROMFS`. The CLI resolves the container and passes it in; `doctor`
itself reads no container variable. It does read `DM_ROMFS_OVERLAY` from **its own process** for
`overlay.variable`, which is why that check describes the shell you ran it from, not the one that
will launch the game.

### Package mode: naming the mod and the table

With one or more package arguments, `doctor` answers a different question: **which mod and which
table will break the game?** It reads folders or `.pkmod` files, reads the dump (`--dump` or
`PKP_ROMFS`), and takes geometry from the table registry. Nothing is written.

```bash
python pkp.py mod doctor <package.pkmod> [other/] --dump <container folder>
```

Each check names the mod by its `id` and addresses a cell as `#<table> fila <row> +<offset>`.
`FALLO`: unreadable package, table absent from the registry, geometry that does not match the
dump, a row outside `0..count-1`, a cell that crosses the stride, an unsupported type, or two mods
writing the same cell without `override`. `aviso`: checks that could not be made (for example, no
dump). It does not launch the game.

---

## 8. Recompia's own mods folder

Recompia does not read `DM_ROMFS_OVERLAY`. Its mod overlay is the `mods/` folder next to the
executable: `modtopia.dll` loads `*.pkmod` from there and `modtopia.toml` keeps `order` and
`disabled`. The dump used to validate and compile is read from `[fs] romfs` in `pkp.ini` (or
`nup_dump/base/romfs`); the kit never writes the dump or `pkp.ini`.

```bash
python pkp.py mod try build/pkmod/my-mod-0.1.0.pkmod --recompia <Recompia folder> [--seco]
python pkp.py mod uninstall my-mod --recompia <Recompia folder>
```

`try` validates the package (compiling it first if it is a folder), checks that Recompia and its
game are not running, copies the `.pkmod` into `mods/`, moves any other `.pkmod` with the same
`id` to `mods/_retirados/` and adds the id to `order` (removing it from `disabled`).
`uninstall --recompia` does the reverse and updates `modtopia.toml`; with `--dry-run` it says
what it would remove. `pkp mod aoc-ini <ini> --aoc-dir <dir> --copia <copy>` writes the add-on
path into a copy of a launcher ini for add-on tests; it never edits the original.

---

## 9. What the limits are

* The overlay replaces **whole files**; `doctor` does not look inside a payload to judge it.
* A declarative data mod (`[[edits]]`, `[[text]]`) is not served by the overlay path until it is
  compiled into a `.pkmod` (`pkp mod compile`), because the loader ignores manifest edits and
  serves files.
* The store is meant for one `RomFS.img`. If you switch images, `doctor` reports `mod.<mod>.img`
  as `FALLO`; repack against the new image and install again.
* `mod uninstall --sin-verificar` records that the original was not proven restored. It is a
  diagnostic escape hatch, not a normal workflow.

**Related:** [INSTALL-AND-DIAGNOSE.md](INSTALL-AND-DIAGNOSE.md) · [guide/install-mods.md](guide/install-mods.md) ·
[MAKE-A-MOD.md](MAKE-A-MOD.md) · [MOD-FORMAT.md](MOD-FORMAT.md) ·
[COMMANDS.md](COMMANDS.md) · [GLOSSARY.md](GLOSSARY.md)
