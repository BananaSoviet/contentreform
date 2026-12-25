# t_a46fdbdc — Docs públicos 1.0 (1/2)
**Entrega:** commit `4d10f96` en `master` (sin push), solo los 6 ficheros: `docs/COMMANDS.md` (137 líneas), `docs/GLOSSARY.md` (388), `docs/MAKE-A-MOD.md` (340), `docs/INSTALL-AND-DIAGNOSE.md` (350), `docs/MOD-OVERLAY.md` (267), `docs/guide/install-mods.md` (118) = 1600 líneas. Inglés, bases 2.0.1a y 3.0.0, sin marcas de proceso.
**Evidencia**
- `git show --stat HEAD`: `6 files changed, 1600 insertions(+)`; `git status` sin cambios en esos 6.
- `python tools/check_repo.py` → `FAIL - 9 problema(s)`: los mismos 9 previos (rutas con letra de unidad en `tests/test_mixtapes_{biblioteca,iconos,reinstalar,ui}.py`); 0 hallazgos nuevos.
- Enlaces relativos de los 6 docs: `enlaces 68 malos 0` (script propio sobre fichero y ancla).
- `python run-tests.py -q`: `3 failed, 1256 passed, 129 skipped in 90.43s`. Ajenos y previos: `test_check_repo.py::{test_arbol_por_defecto_solo_audita_lo_publicable,test_el_arbol_publicable_no_tiene_avisos}` por las 9 rutas de `tests/test_mixtapes_*`; `test_check_contenido_juego.py::test_los_tests_que_viajan_no_contienen_las_semillas` por `test_mixtapes_ui.py:258: 'restos'`. (La tarjeta anotaba 7; hoy medido: 3.)
- Flujo real remedido en scratch `demo-2`: `mod example` → `validate` → `pack` → `install --overlay almacen --crear` → `status` → `doctor` (0 fallos, 2 avisos con `PKP_ROMFS`; 3 si no hay contenedor) → `uninstall` sin `--img` (`rc=1`, `sin --img (PKP_ROMFS_IMG) no se puede demostrar que el original vuelve`). Transcripciones literales de esa ejecución (rutas y timestamp acortados).
- Corregido al releer el código: `doctor` ordena `img.comprobado` antes de los mods; `overlay.variable` sin definir es `aviso`; `mod.<mod>.juego` es `FALLO` solo con `--container`; el sha256 del `.pkmod` no es constante entre intérpretes/zlib (no se publica hash fijo; «byte for byte» solo con mismo kit+intérprete).
**Límites**
- `README.md` no enlaza aún los docs nuevos (la tarjeta pide `git add` solo de estos 6); queda para la otra tarjeta.
- No se ha lanzado el juego ni tocado Recompia: `mod try`/`uninstall --recompia` se describen desde `cli.py`/`recompia.py`.
- Dump intacto (todo en scratch del perfil).
