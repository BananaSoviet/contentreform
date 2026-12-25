# Install a mod and diagnose why it does not load

**Who this is for:** someone holding a `.pkmod` (or a mod folder) who wants it inside a game
installation, and who needs to find out what is wrong when the game does not show it.

**One rule first:** **do not install into the dump.** Installing writes a store, a registry and,
for an overlay, a folder that the runtime serves *before* the `RomFS.img`. The kit refuses any
destination that falls inside `PKP_PROTECTED` or the game's own tree
(`almacen.protegido` / `destino protegido`), and there is a reason for that: the dump is the
pristine reference every mod is checked against.

**Before anything else**, close the game. `install` and `uninstall` refuse while `nxrt`, the game
or Recompia are running, because a file being copied under a running game is a half-written state
that looks like a mod bug.

---

## 1. Pick the route

| Your situation | Route | Section |
|---|---|---|
| Native runtime that reads `DM_ROMFS_OVERLAY`, package with `[[romfs]]` | **Overlay store**: `pkp mod install` | §2 |
| Recompia's launcher, `.pkmod` in its `mods/` | **Recompia**: `pkp mod try` | §6 |
| A copy of the container you edit and keep | **Apply**: `pkp mod apply` | §2.5 |
| Just checking a store that someone else built | `pkp mod doctor` | §4 |

The first three are different consumers: the overlay store is read by the native runtime
through `DM_ROMFS_OVERLAY`; Recompia reads `mods/*.pkmod` through Modtopia; `apply` is a plain
byte edit of a copy. Installing in one does not install in the others.

---

## 2. Overlay store: pack, install, launch

```bash
python pkp.py mod pack my-mod -o build/pkmod --img <RomFS.img>
python pkp.py mod install build/pkmod/my-mod-0.1.0.pkmod \
    --overlay <store> --crear --img <RomFS.img>
```

What `install` does, in order: it reads the package (or accepts the folder as-is), checks
`container_md5` against the container, compares each `[[romfs]]` entry's `size`/`sha256` with
your payload, checks `original_sha256` against the image for each path that is already there,
then copies the payload under `<store>/mods/<mod>/<path>`, writes `<store>/installed.json`, and
prints the variable to start the game with. `--crear` creates the store if it does not exist;
without it, a missing store is an error. `--primero` puts the new mod at the front of the order
(it wins a path conflict).

A walkthrough with the generated example (paths shortened; the package is deterministic, so the
`sha256` below is what you get):

```bash
python pkp.py mod example mi-ejemplo
python pkp.py mod pack mi-ejemplo -o paquetes
python pkp.py mod install paquetes/ejemplo-overlay-0.1.0.pkmod --overlay almacen --crear
```

```
mod: ejemplo-overlay@0.1.0
img: (sin --img: no se anota el original)
  cubre             23 B  sha256 66b4b919021f…  ruta motor_asset_re/KIDS_PLATFORM_OUNCE/system.rdx
                           original -
aviso: romfs[motor_asset_re/KIDS_PLATFORM_OUNCE/system.rdx]: sin --img no se puede anotar el original; uninstall no podra demostrar que vuelve
paquete: paquetes/ejemplo-overlay-0.1.0.pkmod
sha256 : <the sha256 of the file — it depends on the kit and its Python/zlib build>

mod: ejemplo-overlay@0.1.0  ->  <store>\mods\ejemplo-overlay
  cubre          23 B  sha256 66b4b919021f…  motor_asset_re/KIDS_PLATFORM_OUNCE/system.rdx
aviso: romfs[motor_asset_re/KIDS_PLATFORM_OUNCE/system.rdx]: sin --img no se anota el original: uninstall no podra demostrar que vuelve
servido: motor_asset_re/KIDS_PLATFORM_OUNCE/system.rdx -> overlay ejemplo-overlay
DM_ROMFS_OVERLAY=<store>\mods\ejemplo-overlay
relativo al cwd: almacen\mods\ejemplo-overlay
```

(`<store>` is the absolute path of `almacen`; the tool prints it, so on Windows the value has
backslashes.) `pkp mod pack` without `--img` leaves `original_sha256` empty and says so in a
warning; with `--img` it records the digest of what the image serves at that path, which is what
makes `uninstall` able to prove the restore.

Start the game **from that shell** — the variable is inherited by the runtime — or put the same
value in whatever launcher you use. One folder per mod, joined by `:` in install order. On
Windows the separator is still `:` and an absolute path that starts with a drive letter is split
into two; use the relative form when the store and the game are not on the same drive (see
[MOD-OVERLAY.md](MOD-OVERLAY.md) §6).

### 2.1 `status`

```bash
python pkp.py mod status --overlay almacen [--img <RomFS.img>]
```

Real output with the walkthrough's store and no image:

```
almacen: <store>
0. ejemplo-overlay@0.1.0  (1 fichero(s), instalado <UTC timestamp, e.g. 2026-…T16:55:24Z>)
           23 B  motor_asset_re/KIDS_PLATFORM_OUNCE/system.rdx  sirve: overlay
conflictos: ninguno
DM_ROMFS_OVERLAY=<store>\mods\ejemplo-overlay
relativo al cwd: almacen\mods\ejemplo-overlay
```

`status` is the inventory: what each mod puts there, what the path resolves to (`overlay`, or
`img` when no mod serves it), and which paths two mods both serve. It never writes.

### 2.2 `uninstall`

```bash
python pkp.py mod uninstall <mod> --overlay <store> --img <RomFS.img>
```

For every file the mod put there it deletes the overlay copy, re-reads the path through the
remaining mods and the image, and compares the `sha256` with the `original_sha256` recorded at
pack time: `restaurado: <path> (original)` means the original is back, byte for byte. Then it
rewrites `installed.json` and prints the new variable. The image is never written.

Without `--img` the proof is impossible and the tool stops with exit code 1:

```
ERROR: <store>: sin --img (PKP_ROMFS_IMG) no se puede demostrar que el original vuelve: pasa la imagen o repite con --sin-verificar
```

`--sin-verificar` performs the removal and records that nothing was verified. A later `doctor`
shows `img.comprobado` and any `.ruta` warnings instead of claiming the restore was proven. This
is for recovery, not the normal workflow: with `--img`, `uninstall` fails (unless `--forzar`) when
the image no longer serves the recorded original, because then the mod cannot be shown to be the
thing you are removing.

### 2.3 What if there are two mods on the same path

`status` lists it as `conflictos`, with `gana` = the mod first in the install order. That is the
runtime's rule (`DM_ROMFS_OVERLAY` is searched left to right): not corruption, a choice. Change
it with `--primero` on reinstall, or uninstall one. `doctor` reports the same as
`mods.sin_conflictos` (`aviso` if `mismos_bytes`, with the detail that the bytes differ
otherwise).

### 2.4 Starting the game after install

The variable must be in the environment of the **runtime process**. In practice: export it in
the same shell that launches the game, or set it once in the launcher. The kit prints the exact
line at the end of `install`, `status` and `uninstall`. `doctor` shows what it sees in the shell
you run it from.

### 2.5 The other route: apply to a copy

No overlay, no image, no variable:

```bash
cp LD_C0_R.BIN LI_C0_R.IDX <copy>/          # from your own container
python pkp.py mod apply my-mod --container <copy>             # rehearsal
python pkp.py mod apply my-mod --container <copy> --yes       # write, with backup
python pkp.py mod apply my-mod --container <copy> --no-backup # no undo
```

Dry run is the default. `--yes` requires `--container`; a write never happens without a backup
folder (`<copy>/.pkp-backup/<YYYYMMDD-HHMMSS>/`) unless you ask for `--no-backup`. The real run
prints the two `cp` commands that undo it. `pkp mod apply` only accepts byte/text edits: a mod
with `[[romfs]]` is installed, not applied.

---

## 3. Which command do I need?

| Question | Command |
|---|---|
| Is this bundle complete and valid? | `python pkp.py mod validate <folder>` |
| What is inside the package? | `python pkp.py mod unpack <pkg.pkmod> -o <folder>` |
| Can it land on my container, and what does it change? | `python pkp.py mod apply <folder> --container <copy>` (dry run) |
| Install in the native overlay | `python pkp.py mod install <pkg> --overlay <store> --img <img>` |
| What is in the store and what serves each path | `python pkp.py mod status --overlay <store>` |
| Remove it and prove the originals are back | `python pkp.py mod uninstall <mod> --overlay <store> --img <img>` |
| Why does the game not load it? | `python pkp.py mod doctor --overlay <store> --img <img>` |
| Install in Recompia | `python pkp.py mod try <pkg> --recompia <folder>` |
| Convert a data mod into a Recompia package | `python pkp.py mod compile <folder> --container <copy>` |
| Check a package's table/row geometry against a dump | `python pkp.py mod doctor <pkg> --dump <container>` |

All of them accept `--json` for machine output. Exit codes: `0` ok (warnings included), `1`
invalid / mismatch / unverified removal, `2` usage error.

---

## 4. Diagnose: why does the game not load my mod?

### 4.1 Run the two checks

```bash
python pkp.py mod status --overlay <store> --img <RomFS.img>
python pkp.py mod doctor --overlay <store> --img <RomFS.img>
```

`doctor` prints one line per check, then `resultado: OK` / `sano con avisos` / `FALLIDO`, with
`fallo(s)` and `aviso(s)`. It exits non-zero only on `FALLO`. Without `--img` a store of zero
mods is still `OK`; with mods you get `img.comprobado` (`aviso`).

The full list of checks and their severity is in [MOD-OVERLAY.md](MOD-OVERLAY.md) §7. Read them
in this order:

1. **`almacen.existe`, `almacen.protegido`, `registro.legible`** — is there a store at all, and
   is `installed.json` readable? If `registro.legible` fails, nothing else can be checked.
2. **`overlay.variable` / `overlay.trampa_dos_puntos` / `overlay.separador`** — the most common
   cause after installation: the variable is not set in the game's environment, lists the mod
   folders in another order, or uses an absolute Windows path when the store is on another drive.
   `doctor` reads `DM_ROMFS_OVERLAY` **from the shell you run it in**; if that is right and the
   game still does not see the mod, the game was launched from another shell or launcher.
3. **`mod.<mod>.carpeta`, `mod.<mod>.formato`, `mod.<mod>.<path>`** — the folder is gone, the
   manifest format is from another kit generation, or the file inside the overlay does not match
   the hash recorded at install (someone edited or replaced it).
4. **`mod.<mod>.img`, `img.<path>`** — the store was built against another `RomFS.img`, or the
   image changed since: the mod was installed over bytes that are not there any more. Reinstall
   with the current image.
5. **`mod.<mod>.juego`** — the mod was made for another game build than the one you are
   validating against. This is `FALLO` only when you passed `--container`; with `PKP_ROMFS` it
   is an `aviso`, because the overlay loads by path regardless.
6. **`mod.<mod>.<path>.ruta`, `mods.sin_conflictos`, `almacen.sin_sobras`** — warnings: a path
   that does not exist in the image (new on purpose or a typo), two mods serving the same path,
   or a folder under `mods/` that the registry does not know. The last one is harmless to load
   but means something was copied there by hand or a previous install was interrupted.

### 4.2 A real `doctor` run

Store built from the generated example, `PKP_ROMFS` pointing at a container with the md5s the
manifest declares, no `--img`, and `DM_ROMFS_OVERLAY` not exported in this shell (paths shortened):

```
ok    almacen.existe                                 <store>
ok    almacen.protegido                              no cae en el romfs del juego ni en PKP_PROTECTED
ok    registro.legible                               1 mod(s)
aviso img.comprobado                                 sin --img: no se comprueba que el img sea el mismo build ni que los originales sigan ahi
ok    mod.ejemplo-overlay.carpeta                    <store>\mods\ejemplo-overlay
ok    mod.ejemplo-overlay.formato                    mod_format 1
ok    mod.ejemplo-overlay.juego                      el mod se hizo para 2.0.1@ejemplo-overlay y tu contenedor es el mismo
ok    mod.ejemplo-overlay.motor_asset_re/KIDS_PLATFORM_OUNCE/system.rdx sha256 66b4b919021f…
ok    almacen.sin_sobras                             ninguna carpeta suelta
ok    mods.sin_conflictos                            ningun fichero compartido
aviso overlay.variable                               DM_ROMFS_OVERLAY no esta puesta en este proceso: si el juego arranca asi no vera ningun mod; usa almacen\mods\ejemplo-overlay (relativa al cwd) y arranca el juego con el cwd en <cwd>
ok    overlay.separador                              sin trampa de unidad
DM_ROMFS_OVERLAY=<store>\mods\ejemplo-overlay
relativo al cwd: almacen\mods\ejemplo-overlay
resultado: sano con avisos (0 fallo(s), 2 aviso(s))
```

The two warnings are expected: no `--img` was given, and the variable is not exported in this
shell. If `PKP_ROMFS` is **not** set either, `mod.ejemplo-overlay.juego` also becomes an `aviso`
(no container to compare against) and the total is 3 warnings — the store is still `sano con
avisos`, exit code 0. With `--img` and `DM_ROMFS_OVERLAY` exported before launching, the same
store reports `resultado: sano (0 fallo(s), 0 aviso(s))`.

### 4.3 Other frequent messages

| Message | Meaning | Fix |
|---|---|---|
| `ERROR: <store>: sin --img (PKP_ROMFS_IMG) no se puede demostrar que el original vuelve` | `uninstall` cannot compare against the image | pass `--img` (or `PKP_ROMFS_IMG`); `--sin-verificar` skips the proof |
| `falta --overlay <carpeta del overlay> (o PKP_OVERLAY)` | no store given | pass `--overlay` or set `PKP_OVERLAY` |
| `el almacen no existe` | `install` without `--crear` on a fresh path | add `--crear` |
| `destino protegido` | the store falls inside `PKP_PROTECTED` or the dump | choose a store outside the game tree |
| `Recompia o el juego estan en marcha` | `try`/`uninstall` while the runtime runs | close the game first |
| `falta la carpeta de Recompia` | `--recompia` not given and the default does not exist | pass `--recompia <folder>` or set `PKP_RECOMPIA` |
| `otro contenedor` / `el mod se hizo para 2.0.1 y tu contenedor es otro build` | `container_md5` differs from the container | get the mod built for your build |
| `no esta en el img; el juego no lo pedira por nombre` | the romfs path is not in the image (operator error) | check the path, its case and separators |
| `ya hay un mod instalado con ese id` | installing over an existing mod without `--forzar` | uninstall it first (or repack with another `version`) |
| `uninstall: el fichero del overlay no es el que se instalo` | the mod's file was edited after install | inspect; use `--forzar` only if you accept what the store then contains |
| `zlib X != 1.3.2 declarada` (`AVISO`) | repacking with another compressor | the output is valid, not byte-identical: see `--backend` in [COMMANDS.md](COMMANDS.md) |

---

## 5. When the game still does not show it

The kit verifies *what is served*, not *what the engine does with it*. If `doctor` is `OK` with
`--img` and the variable set: start the game from a shell where `echo $DM_ROMFS_OVERLAY` prints
the list `status` reports; check that the game version you launch is the one in the image; and
confirm the mod's payload was made for the same asset you are replacing (a texture, container or
`.srst`). A wrong texture encoding or a malformed asset is invisible to the overlay: it is valid
as a file and rejected by the engine. `pkp tex`, `pkp mod validate` and the `G1T` checks are where
that class of problem shows.

---

## 6. Recompia: install into its `mods/` folder

Recompia's launcher reads `*.pkmod` from `mods/` (next to the executable) through Modtopia, and
keeps order and disabled state in `modtopia.toml`. It does **not** read `DM_ROMFS_OVERLAY`.

```bash
python pkp.py mod try build/pkmod/my-mod-0.1.0.pkmod --recompia <Recompia folder> --seco
python pkp.py mod try build/pkmod/my-mod-0.1.0.pkmod --recompia <Recompia folder>
python pkp.py mod uninstall my-mod --recompia <Recompia folder>
```

`try` validates the package (or compiles the folder), runs the package's geometry check against
the Recompia dump, refuses if Recompia or the game is running, then:

* copies the `.pkmod` to `mods/`;
* moves any other `.pkmod` with the same `id` to `mods/_retirados/`;
* updates `modtopia.toml` (`order` adds the id, `disabled` removes it) and prints the command to
  revert.

`uninstall --recompia` moves the `.pkmod` out and edits `modtopia.toml`; with `--dry-run` it
only says what it would do. The dump it checks against comes from `[fs] romfs` in `pkp.ini` or
`nup_dump/base/romfs` under the Recompia folder; it is read, never written.

Two things to remember about this route:

* **`try` installs a package whose files it has not evaluated.** Modtopia serves the package's
  `data` folder; a data mod created by `pkp mod new` has no `data` payload and does nothing until
  `pkp mod compile` produces the `.pkmod` carrying the edited container. The compile step is
  what makes the edits real, and the result carries the container: **local only**.
* **A `.pkmod` without `romfs[]` is only useful after compiling.** `try` installs it, but the
  loader will have nothing to mount.

---

## 7. Package diagnostics: `doctor <package>`

A different subcommand from the store `doctor`, same name:

```bash
python pkp.py mod doctor <pkg.pkmod> [other.pkmod …] --dump <container folder>
```

It reads each package (or folder) and the dump (`--dump`, else `PKP_ROMFS`), pulls table
geometry from the registry and checks every declared byte cell: type size, table known, geometry
matching the dump, `row < count`, `offset + size <= stride`, and that two mods writing the same
cell agree via `override`. Each problem names the mod and the cell, e.g.:

```
FALLO celda.m7-malo.set[0]  mod 'm7-malo': #983 fila 63 +67 u16 cruza el stride de 68 B de la tabla #983
resultado: FALLIDO (1 fallo(s), 0 aviso(s))
```

This is the check `pkp mod try` runs on every pack: a package whose cells cannot land on the
real rows is rejected before anything reaches Recompia.

---

## 8. Undo everything

| You did | Undo with |
|---|---|
| `mod install` into an overlay | `mod uninstall <mod> --overlay <store> --img <img>` (or delete the folder and drop it from the variable; the registry would then be stale) |
| `mod try --recompia` | `mod uninstall <mod> --recompia <folder>` |
| `mod apply --yes` | the two `cp` lines it printed (or `pkp save undo` is for saves, not container copies) |
| `save write --yes` | `python pkp.py save undo <backup folder>` — refuses if the file changed since; `--yes` to confirm |

Nothing the kit does is irreversible except `--no-backup` on `apply` (and `--forzar`). Keep the
`pack --img` output: the `original_sha256` recorded there is the only evidence that an uninstall
returned your pristine file.

**Related:** [MOD-OVERLAY.md](MOD-OVERLAY.md) · [MAKE-A-MOD.md](MAKE-A-MOD.md) ·
[guide/install-mods.md](guide/install-mods.md) · [COMMANDS.md](COMMANDS.md) ·
[GLOSSARY.md](GLOSSARY.md) · [MOD-FORMAT.md](MOD-FORMAT.md)
