# t_c509d88f — release 1.0.0 construida y verificada (sin publicar)

Fecha: 25-dic-2026. Interprete: CPython 3.11.15 (uv). Commit de construccion: 48e25c7 (`master`, sin push).

## Correcciones minimas al arbol para pasar las compuertas
- `tools/build_release.py`: los 4 `LEEME.md` nuevos de `ejemplos/*-3-0-0/` declarados en `MD_PERMITIDOS` (fe73091).
- Tests mixtapes sin rutas de maquina: `PKP_ROMFS_300`/`PKP_ROMFS_201A` por entorno, resto de rutas falsas relativas; `docs/SPEC-NAMES.md` sin los 2 enlaces a docs internos que no viajan (a59e78d).
- `tests/test_mixtapes_ui.py`: test renombrado (`restos` -> `residuos`) por colision con la lista T10 (d3448ac).
- `tests/conftest.py`: 12 modulos que importan `tools/` o `informes/` omitidos solo dentro del artefacto (48e25c7).

## Evidencia
- `--list` (01-list.txt): 27 entradas, 274 ficheros, 0 `NO VERSIONADO`, version 1.0.0.
- Construccion (04-build.txt): guardian OK 274, contenido OK 271/0, suite 901 passed / 87 skipped, `OK - release 1.0.0 escrita ... (274 ficheros)`, exit 0.
- En frio sobre `build/release/1.0.0`: check_repo OK 274; check_contenido_juego OK; suite sin `PKP_ROMFS`/`PYTHONPATH` 901 passed, 87 skipped.
- Artefacto: 274 ficheros, 3.093.733 bytes; lista en 02-ficheros.txt; sha256 por fichero en 03-sha256sums.txt (manifiesto: dc32bf9a0f996e5f5f298537e99a2d17b25ea9661ee78c3e5ac0599dd9d6cba5).

## No hecho
- Sin tag, release de GitHub, push ni publicacion: gate `G-RELEASE-1.0` de Edu.
