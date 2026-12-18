# ContentReForm

Toolkit for data mods of Pokémon Pokopia: read and repack the game's container byte-identically and
package your changes as declarative `.pkmod` mods.

- **Requisitos**: Python 3.11 y tu propio dump del juego (solo lectura).
- **Instalar**: `pip install -e .` desde esta carpeta.
- **Primer comando**: `pkp info` con `PKP_ROMFS` apuntando a tu dump.

## Bases soportadas

El kit reconoce la base por el tamaño/nº de entradas del contenedor y confirma con los md5:

| base | entradas | `LI_C0_R.IDX` | `LD_C0_R.BIN` |
|---|---:|---|---|
| `2.0.1a` (compatibilidad) | 12298 | 393536 B · `7e056a097f28a62f002ad961a611edf8` | 247317504 B · `358a672d506ce2b0399149ede64a6760` |
| `3.0.0` (principal) | 12897 | 412704 B · `4b20a3165d10e7eb672d527754a5e328` | 281570304 B · `13b92e73cb22de116762d9a838a7e4a3` |

`pkp info` imprime la base detectada. Las tablas se sirven según la base activa
(`pokopia/bases.py` + `pokopia/tables/registry.py`).

## Comandos

| comando | qué hace |
|---|---|
| `pkp info` | qué hay en el contenedor (y qué base es) |
| `pkp mod new` · `pkp mod example` | esqueleto de `mod.toml` · mod de ejemplo |
| `pkp mod validate` | esquema, rangos, md5 y `expect` |
| `pkp mod apply` | aplica a una copia (dry-run por defecto) |
| `pkp mod pack` · `unpack` · `compile` | paquete `.pkmod` |
| `pkp mod install` · `uninstall` · `status` · `doctor` | overlay y almacén, sin tocar el `img` |

Documentación: `CANON.md` (qué es y qué no), `docs/QUICKSTART.md`, `docs/MOD-FORMAT.md`.
Licencia: GPLv3 (`LICENSE`).
