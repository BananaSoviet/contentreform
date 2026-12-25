# Install a mod

A short guide to putting a `.pkmod` mod into the game, using the runtime's overlay. The detailed
version, with every message and every diagnostic, is
[INSTALL-AND-DIAGNOSE.md](../INSTALL-AND-DIAGNOSE.md).

**You need:** Python 3.11, the kit, your own copy of the game's files (never the dump itself as a
destination), and the mod (a `.pkmod` package or its working folder).

**Close the game first.** Installing refuses while the game or its runtime is running.

---

## 1. Choose a store

The mod is not written into the game files. It goes into a **store**: an ordinary folder holding
`installed.json` and one folder per mod (`mods/<mod>/`). The store must be **outside** the game's
dump and outside any folder in `PKP_PROTECTED`.

```
my-store/
  installed.json
  mods/
    my-mod/...
```

## 2. Install

```bash
python pkp.py mod install my-mod-0.1.0.pkmod --overlay my-store --crear --img RomFS.img
```

* `--crear` creates `my-store` on the first install.
* `--img` is the game's `RomFS.img`. It is opened **read-only**, to record what the game serves at
  each replaced path, so that uninstalling can prove the original came back. If you leave it out,
  the install still works but prints a warning: removing the mod later will not be able to prove
  anything.
* `--primero` puts this mod first when two mods replace the same file.

The command ends by printing the line the game needs:

```
DM_ROMFS_OVERLAY=<where>\my-store\mods\my-mod
relativo al cwd: my-store\mods\my-mod
```

## 3. Start the game with the variable set

The runtime reads `DM_ROMFS_OVERLAY` — a list of folders separated by `:`, searched before
`RomFS.img` — and serves the file from there if it exists. Start the game from the shell where
you set it:

```bash
export DM_ROMFS_OVERLAY=/path/to/my-store/mods/my-mod    # or use the line install printed
```

On Windows the value printed by the tool is enough when the store is on the same drive as the
game. If it is on another drive, or the game does not see the mod, use the relative form printed
under `relativo al cwd:` and start the game from that folder (the runtime splits on `:` even in a
Windows path).

## 4. Check what is installed

```bash
python pkp.py mod status --overlay my-store --img RomFS.img
```

It lists each mod, each file, which source serves each path (`overlay` or `img`), any path two
mods both replace, and the value of `DM_ROMFS_OVERLAY`.

If the game starts but the mod is not there, run:

```bash
python pkp.py mod doctor --overlay my-store --img RomFS.img
```

Each line is one check. `FALLO` means the game will not load what the store promises; `aviso`
means something to look at that does not stop loading. The most common ones:

| Message | What to do |
|---|---|
| `aviso overlay.variable: DM_ROMFS_OVERLAY no esta puesta` | the game was not started with the variable set |
| `aviso overlay.trampa_dos_puntos` / `aviso overlay.separador` | use the relative form and start from the store |
| `FALLO mod.<mod>.img` | the store was built for another `RomFS.img`; install again with the current one |
| `aviso img.comprobado` | you ran `doctor` without `--img`; add it |

## 5. Remove it

```bash
python pkp.py mod uninstall my-mod --overlay my-store --img RomFS.img
```

This deletes the mod's files from the store and re-reads each path through the remaining mods
and the image to confirm the original is served again, byte for byte. Without `--img` it stops
and asks for the image (`--sin-verificar` skips the proof and records that nothing was verified).

---

## Recompia instead of the overlay

Recompia's launcher reads `.pkmod` files from its own `mods/` folder instead of
`DM_ROMFS_OVERLAY`:

```bash
python pkp.py mod try my-mod-0.1.0.pkmod --recompia "C:/path/to/Recompia"
python pkp.py mod uninstall my-mod --recompia "C:/path/to/Recompia"
```

`try` checks the package against Recompia's dump, copies it into `mods/`, and updates
`modtopia.toml`. A data mod (only `[[edits]]` / `[[text]]`, no payload) does nothing until it is
compiled into a package that carries the edited container (`pkp mod compile`); that package
contains game files and is for your own machine only.

---

**More:** [MAKE-A-MOD.md](../MAKE-A-MOD.md) (what a mod is) ·
[MOD-OVERLAY.md](../MOD-OVERLAY.md) (how the overlay and its diagnostics work) ·
[COMMANDS.md](../COMMANDS.md) (every command) · [GLOSSARY.md](../GLOSSARY.md) (terms)
