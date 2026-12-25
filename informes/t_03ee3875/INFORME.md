# t_03ee3875 — Docs públicos 1.0 (2/2): SPEC-CONTAINER.md y SPEC-NAMES.md

**Entrega:** commit en `master` (sin push), solo 2 ficheros nuevos: `docs/SPEC-CONTAINER.md` (705 líneas, 42.199 B, sha256 `92b3e1fd…`) y `docs/SPEC-NAMES.md` (784 líneas, 44.717 B, sha256 `ca28f37f…`). Inglés; revisión 2 normativa para 3.0.0 con columna 2.0.1a; §12.1 / §13 listan las cifras corregidas frente a la edición que sólo cubría 2.0.1a. Sin marcas de proceso ni rutas absolutas (grep: 0).
**Evidencia (medido hoy en frío, dump sólo lectura)**
- `pkp info --container <romfs 3.0.0>`: literal igual a §13 (`12.897` entradas, flags `{0: 4430, 1: 8467}`, `9.351` bloques comprimidos / `20` crudos, `602.619.398 B`, `problemas: 0`).
- `.venv/Scripts/python.exe pkp.py repack <out> --recompress` (3.11.15, stock zlib 1.3.2): BIN e IDX `IDENTICO`, exit 0, 39,3 s. Con 3.14 (zlib-ng 1.3.1) y `--backend stdlib`: `DISTINTO` ambos, exit 1, BIN 281.381.120 B md5 `3080e0f7…`, IDX md5 `c367a57a…`.
- Diff de ambos repacks por registro/entrada: 4.182 entradas con slot distinto, 12.851 registros, 12.842 offsets, 244 `rawSize/packedSize`, delta BIN 189.184 B, 0 entradas `flag=0` distintas → §10.
- Recorrido propio (script de 40 líneas, sin el kit): los 12 vectores de `SPEC-CONTAINER` §11 reproducen `sha256(payload)` y `sha256(slot)` exactos; `pkp row 4919 4` da el bloque `1c9a9d1a…` de `SPEC-NAMES` §12.1.
- `probe_container.py`, `probe_names.py`, `probe_extra.py` relanzadas sobre los dos dumps: JSON nuevos idénticos byte a byte a los guardados aquí (diff sin salida).
- Script propio sobre el dump: `es` 3.0.0 count 4.000, chunks 23.995, con nombre 2.515, último 3.344; `#1097` 6.000×56 B v3, `nameIndex` 0 en 1.989 filas, ≠0 en 4.011, 2.554 distintos, máx 3.341, filas→nombre 3.919, →sin nombre 92, huérfanos 20; 2.0.1a 2.269 / 3.000, 4.600 filas (`#983`), 925 / 3.675, huérfanos 21 → §6.3 y §8.
- Save 2.0.1a (`pkp save read --all --page B00/G00`): B00 37/130, 37 distintos, 4 registros con bits altos (slots 6/24/122/123; u16 crudos 42.546 / 10.208 / 42.548 / 34.278 → 1.586 / 2.016 / 1.588 / 1.510); G00 80/77, id máx 3.994 → §9 y §12.3.
- Payloads de las 18 tablas en ambas bases y `blockSize` hist (§6.4: 7.988 / 7 / 72) confrontados con el índice: coinciden. Enlaces 6 + 9, 0 rotos.
- `check_repo.py`: los mismos 9 problemas previos (`tests/test_mixtapes_*.py`), 0 nuevos. `run-tests.py` (3.11.15): `3 failed, 1256 passed, 129 skipped`, los 3 ajenos y previos (igual que la tarjeta 1/2).
**Corregido al verificar**
- `SPEC-CONTAINER` §13 decía que con intérprete zlib-ng «el mismo comando» da `DISTINTO`: con `--backend auto` prefiere el stock del `PATH` y da `IDENTICO` (medido con 3.14). Ahora nombra `--backend stdlib` y da tamaño/md5.
- `SPEC-NAMES` §10.1 remitía a «§11.2 de la nota de formato» (no existe): corregido a `MOD-FORMAT.md` §3.
**Límites**
- `docs/MOD-FORMAT.md:233` aún dice que los seis `int32` «no apuntan a inicios de slot»; §13 de `SPEC-NAMES` lo marca como incorrecto, pero ese fichero es de otra tarjeta y no se toca.
- Cifras de idiomas ≠ `es` en 2.0.1a salen de las sondas, no de recorrido propio. Tiempos de §10: 48/16 s en la medición previa, hoy 39,3/15,4 s.
