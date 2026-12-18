# ContentReForm

Toolkit for data mods of Pokémon Pokopia: read and repack the game's container byte-identically and
package your changes as declarative `.pkmod` mods.

- **Requisitos**: Python 3.11 y tu propio dump del juego (solo lectura).
- **Instalar**: `pip install -e .` desde esta carpeta.
- **Primer comando**: `pkp info` con `PKP_ROMFS` apuntando a tu dump.

## Comandos

| comando | qué hace |
|---|---|
| `pkp info` | qué hay en el contenedor |
| `pkp mod new` · `pkp mod example` | esqueleto de `mod.toml` · mod de ejemplo |
| `pkp mod validate` | esquema, rangos, md5 y `expect` |
| `pkp mod apply` | aplica a una copia (dry-run por defecto) |
| `pkp mod pack` · `unpack` · `compile` | paquete `.pkmod` |
| `pkp mod install` · `uninstall` · `status` · `doctor` | overlay y almacén, sin tocar el `img` |

Documentación: `CANON.md` (qué es y qué no), `docs/QUICKSTART.md`, `docs/MOD-FORMAT.md`.
Licencia: GPLv3 (`LICENSE`).
