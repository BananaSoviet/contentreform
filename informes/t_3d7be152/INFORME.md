# t_3d7be152 — docs/ALCANCE-1.0.md viaja en la release

## Hecho
- `tools/build_release.py`: `docs/ALCANCE-1.0.md` añadido a `WHITELIST` (junto a los otros `docs/*.md`) y a `MD_PERMITIDOS`; la segunda es obligatoria porque `comprobar_estructura` rechaza todo `.md` no declarado (build_release.py:243).
- `tests/test_check_repo.py`: `test_el_alcance_de_la_1_0_viaja_en_la_release` exige el fichero en `WHITELIST` y `MD_PERMITIDOS`, que todo `.md` de la lista blanca esté declarado y que `comprobar_estructura` acepte la carpeta.

## Medido (.venv Python 3.11.15, zlib 1.3.2)
- `build_release.py --list`: `docs/ALCANCE-1.0.md 1 fichero(s)`; total versionado en HEAD 258 -> 259 (+1 exacto).
- `check_repo.py --quiet`: 9 hallazgos previos (todos en `tests/test_mixtapes_*.py`), 0 nuevos; omitidos 1407 -> 1406, `docs/` 11 -> 10; 0 cadenas prohibidas de `check_contenido_juego` en el documento.
- Test negativo: quitando las líneas de `build_release.py` falla; restaurado byte a byte, pasa.
- `run-tests.py -q`: antes 7 failed / 1236 passed / 136 skipped; después 7 failed / 1237 passed / 136 skipped (mismos 7 ajenos).

## Límites
- `python tools/build_release.py` no completa la release en este árbol: otras 14 entradas de la lista blanca (CHANGELOG.md, docs/COMMANDS.md, patches, pkp…) no existen en HEAD; previo a esta tarjeta, no tocado.
- Sin push. Commit local en `master` con los 3 ficheros de la tarjeta.
