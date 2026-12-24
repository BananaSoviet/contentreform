# Fila 4 `EditMap` completa — port de `paridad/p-cp`, geometría 3.0.0, demo de rejilla y banco

**Tarjeta:** `t_739db6cb` (`worker`) · **Fecha:** 2026-12-20 · **Repo:** `C:/Proyectos/dev/contentreform-kit`
(HEAD `cc0b8a7`; árbol de trabajo compartido con otras tarjetas: hay cambios ajenos sin commitear,
ver §7). **Base medida:** 3.0.0 (`LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`,
`LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`).
**Naturaleza:** dump y save **solo lectura**; todas las escrituras de prueba van sobre copias en el
workspace `C:\Users\eduar\AppData\Local\hermes\kanban\boards\pokopia-tools\workspaces\t_739db6cb`.
Sin commit, sin push, sin tocar `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md`.
No se ha instalado ni lanzado el juego.

> Sin contenido del juego: solo ids, offsets, tamaños, md5 y coordenadas. Los valores de la demo
> son propios (bloques 146/349, celdas elegidas por medición).

---

## 0. Resumen

- **Fila 4, la parte que faltaba, está portada y medida**: `pokopia/save/mapgrid.py` (rejilla y
  escritura segura de una zona) y `pokopia/mod/editmap_save.py` (`[[edit_map]]` con
  `Target = "STGDAT01".."STGDAT12"`: `MapProperties`, celda, copia `FromArea`/`ToArea` y huella de
  pieza), con CLI nuevo **`pkp save edit-map`**.
- El `[[edit_map]]` del lote K (target entero, `properties[]`) **sigue intacto**; el lector de
  rejilla ignora los `Target` numéricos y el lote K ignora los `Target` cadena (`area_edit.py:304`).
- **Medida la base 3.0.0**: la geometría de zona es la misma que 2.0.1a; las tablas cambian
  (`#1097` 6000×56 v3, `#44/#45/#46/#48`); el catálogo de bloques de 3.0.0 es el u16 `+12` de
  `#1097` (1454 ids; cubre 169 de 180 bloques no centinela observados).
- **Demo**: `ejemplos/editmap-rejilla-3-0-0/mod.toml` (y `.pkmod` mínimo con solo `mod.toml`)
  aplicada sobre copia del `STGDAT02` 3.0.0: **19 celdas** cambian (16 de una copia 4×4 de tierra
  sobre agua + 3 celdas de agua a tierra), `grid_md5 86ad0271… → 42c66812…`, fichero
  `6397983107… → 86e007e3…`, `roundtrip_ok`, backup + `pkp save undo` restaura el md5 original.
- **Validación en frío**: `mod validate` 0/0, `mod apply --dry-run` OK (nota de que la rejilla no se
  aplica al contenedor), `mod try --seco` OK, `save edit-map` dry-run/`--yes`/`undo` OK, reaplicar
  tras `undo` OK y **rechazo** al reaplicar sin `undo` (`ExpectGridMd5`). Suite: **1069 pasan, 57
  se saltan, 8 fallan** (los 8 son de otras tarjetas en vuelo, §6).
- **Estado de la fila 4**: código completo y ejercitado en frío en 3.0.0 → **lista para el banco**.
  Sigue 🟡 hasta que Edu la vea en Recompia (guion en §5). No hay ✅ nuevo declarado por mí.

---

## 1. Qué hay de código ahora (solo lo de esta tarjeta)

| Fichero | Estado | Qué aporta |
|---|---|---|
| `pokopia/save/mapgrid.py` | **nuevo** (270 l.) | `ZoneGrid` (abrir/validar `STGDATnn.BIN`, `cell_offset`, `get_cell`, `grid_md5`, `part_count`), `build_zone_raw`, `write_zone` (dry-run por defecto, `guard_writable`, `is_live_save`, backup + manifiesto + `undo`), constantes medidas |
| `pokopia/mod/editmap_save.py` | **nuevo** (693 l.) | `parse_grid_patches` / `validate_grid_patches` / `apply_grid_patches`, `GridBox`, `TileOp`, `PropertyOp`, `BlockCatalog` (3.0.0 `#1097`; 2.0.1a `#983`), `PartCatalog` (3.0.0 `#44/45/46/48`; 2.0.1a `#40/41/42/44`), `catalogs_from_container` |
| `pokopia/mod/manifest.py` | mod | campo `Mod.grid_maps: list[GridPatch]` (`:283-284`), parseo (`:483`), aviso de mod vacío lo cuenta (`:513`), `validate()` llama `validate_grid_patches` (`:1195-1200`) |
| `pokopia/mod/area_edit.py` | mod | `parse_map_patches` hace `continue` con `Target` cadena (`:304`: lo lee `editmap_save`); docstring actualizada |
| `pokopia/mod/apply.py` | mod | nota en `result["notes"]` si hay `grid_maps` (`:954-958`): no se aplican al contenedor |
| `pokopia/cli.py` | mod | `cmd_save_edit_map` (`:1269`), subcomando `save edit-map` (`:2962`) con `--save`, `--mod`, `--page`, `--dry-run`/`--yes`, `--level`, `--memlevel`, `--json` |
| `docs/MOD-FORMAT.md` | mod | **§19** (línea 1136+): las dos clases de `[[edit_map]]`, geometría medida, directivas, reglas, CLI y límites |
| `ejemplos/editmap-rejilla-3-0-0/mod.toml` | **nuevo** | demo (ver §3); validada por `test_ejemplos_del_repo_validan` (con dump) |
| `tests/test_paridad_p_editmap_grid.py` | **nuevo** (12 tests) | parseo mixto lote K/P, `Target` inválido, set/copia/huella (`cells_changed==8` en la sintética), rechazo de 2047 y bloque fuera de catálogo, `Expect`/tamaño de áreas, `PartCatalog` (dims y `bounds` 0 y 2), catálogo `#1097`, `write_zone` dry-run/copia/backup/`undo` y rechazo en save vivo, CLI extremo a extremo con zona sintética de longitud real (dry-run, `--yes`, releer, `undo`) |
| `informes/t_739db6cb/ESPEC-EDITMAP-P-3.0.0.md` | **nuevo** | especificación del lote P en 3.0.0 (geometría, operaciones, escritura, límites) |
| `informes/t_739db6cb/evidencia/*` | **nuevo** | salidas literales de las sondas y de cada comando de §4 y §5 |

Origen del port: `C:/Proyectos/dev/pokopia-tools`, rama `paridad/p-cp` (`mapgrid.py` 264 l.,
`editmap_save.py` 561 l., `SPEC-EDITMAP-P.md` 137 l., `test_paridad_p_editmap_grid.py` 331 l.),
extraídos con `git show paridad/p-cp:…` a `<workspace>/ref/` sin tocar el repo viejo.
Cambios frente a `p-cp` para que encaje en el contrato actual: base activa (`bases.current()` /
`bases.by_name`), tablas de 3.0.0, `Report`/`ModError` del kit, acceso a literales por
`catalogs_from_container` (contenedor `--container`/`PKP_ROMFS`), guardas de `save/writer.py`
(`is_live_save`, `backup_dir`, `md5_file`), `save undo` del kit y CLI en `cli.py`.

**Dónde está el código de rejilla en el árbol:** `find pokopia -name mapgrid.py -o -name editmap_save.py`
→ `pokopia/save/mapgrid.py`, `pokopia/mod/editmap_save.py`.

---

## 2. Geometría medida en 3.0.0 (solo lectura; detalle en `ESPEC-EDITMAP-P-3.0.0.md` §2)

Evidencia: `evidencia/geometria_zonas.txt` (sonda `probes/probe_demo_zona.py`),
`evidencia/geometria_cobertura.txt` (`probes/probe_cobertura300.py`).

- **Zona** (`STGDATnn.BIN` del save; mismas constantes que 2.0.1a): cabecera `0x124` B
  (`magic 0x31227687`, versión `0x0300018b`, longitud declarada en `+0x10`), cuerpo zlib de
  **138.411.448 B** (`0x83FFDB8`), cola de 16 B. `CHUNK_MAP=0x58571B` (64×64 u16, `0xFFFF` libre),
  `CHUNK_COUNT=0x58771B`, `PART_COUNT=0x58771F`, `GRID=0x23FFEDC`; slot de `0x60000` B
  (`0x20000` celdas × 3 B); celda `GRID + (slot*0x20000 + ((y<<10)|((z&31)<<5)|(x&31)))*3`;
  3 B LE: 11 bits bajos = bloque, 13 altos = flags; `0` aire; `2047` centinela de objeto.
- **Las 4 zonas del save 3.0.0** (medidas, `evidencia/geometria_zonas.txt`):

| zona | tamaño | declarado | chunks | `part_count` | celdas | no-cero | ids ≠ 2047 |
|---|---|---|---|---|---|---|---|
| `G00/STGDAT01.BIN` | 3.455.206 B | 3.454.568 | 164 | 5.049 | 21.495.808 | 5.298.012 | 102 |
| `G00/STGDAT02.BIN` | 3.568.478 B | 3.564.170 | 178 | 7.004 | 23.330.816 | 5.963.909 | 106 |
| `G00/STGDAT03.BIN` | 3.690.203 B | 3.690.203 | 158 | 4.535 | 20.709.376 | 8.451.797 | 90 |
| `B00/STGDAT01.BIN` | 3.452.727 B | 3.452.727 | 164 | 5.027 | 21.495.808 | 5.279.575 | 103 |

- **Tablas 3.0.0** (medidas): `#1097` 336.064 B → 6000 filas × 56 B, v3 (la de 2.0.1a era `#983`
  4600×68); `#44` 344.128 B → 4096×84; `#45` 65.600 B → 4096×16, v3; `#46` 1.088 B → 255 filas de
  4 B; `#48` 409.664 B → 4096×100.
- **Catálogo de bloques destino**: `u16 +12` de `#1097` en 1..2046 → **1454 ids**; la unión de las
  cuatro zonas tiene **180** ids no centinela; **169** están en el catálogo; faltan **11**
  (1232, 1246, 1424, 1582, 1602, 2016, 2019, 2026, 2027, 2030, 2033) → rechazados como destino
  (`BlockCatalog.item`), no como origen de copia. `2047` aparece como centinela en las 4 zonas y
  nunca se acepta.
- **Catálogo de piezas** 3.0.0: 2.163 variaciones con pieza no vacía; variación → `partId` u16 `+4`
  de `#45` → item u16 `+6` de `#44` → `shape` u8 en `+0x5B` de `#48` → `(w,h,d)` de la fila
  `shape` de `#46` (0→1). Flag `soft` solo en 2.0.1a; en 3.0.0 queda `False` (sin verificar).
- **Campos de cabecera**: los 48 B iniciales de las 4 zonas son ceros (no llevan posición de
  jugador/cámara), así que la ubicación de la demo se da por coordenadas de rejilla.

---

## 3. Demo y caso de guardado de mapa

**Mod demo:** `ejemplos/editmap-rejilla-3-0-0/mod.toml` (`id = "editmap-rejilla-3-0-0"`,
generado con `toml_manifest.dumps`; `game = ["3.0.0"]`, md5 del contenedor 3.0.0). No lleva
assets, ni contenedor, ni textos. Contenido (`[[edit_map]]` P sobre `STGDAT02`):

| orden | operación | qué hace | celdas |
|---|---|---|---|
| — | `mapproperties` `PartCount` 7004 → 7004, `ChunkCount` 178 → 178 | **identidades**: validan `expect` y que `ChunkCount` cuadra con los chunks; `properties_changed = 0` | 0 |
| 1 | `maptiles` copia `FromArea` (924,31,854, 4×1×4) → `ToArea` (916,31,858, 4×1×4), `Replace` | copia 16 celdas de tierra (bloque 146, flags 0) sobre agua (bloque 349, flags 18) | 16 |
| 2–4 | `maptiles` celdas (934,31,856), (935,…), (936,…) `block=146 expect=349` | 3 celdas de agua pegadas a la orilla → tierra | 3 |

Guardas de la demo: `expectgridmd5 = 86ad0271e670289b34e213dac830e32f` (el del `STGDAT02` original
de la copia), `expect` por celda (349) y `expect` de propiedades. Se aplica **una vez**; si se
intenta dos veces sin deshacer, rechaza (ver §4).

**Paquete `.pkmod` mínimo:** `demo/editmap-rejilla-3-0-0-0.1.0.pkmod`
(sha256 `05a197eb469d1db93c4a52ba98a2d362ba12be3359b0943a9e78448c81cec450`, ZIP determinista de
1.090 B con `mod.toml` en la raíz; creado con `_zip_determinista`).
`pkp mod pack` **no** lo produce a propósito (rechaza un mod sin contenido de contenedor; un mod
de solo-save se aplica con `pkp save edit-map`). El `.pkmod` sirve para `--mod <fichero>.pkmod` y
`pkp mod validate`; en Modtopia sería inerte (no lleva `payload/`).

**Copia de trabajo:** `copia-save/` = copia literal de `save/G00/STGDAT01..03` y
`save/B00/STGDAT01` de `C:/games/switch2/Recompia-0.25.5` (md5 `STGDAT02`:
`6397983107e5b4379576197924f6cd48`, idéntico al `banco-u1-20261216/save/G00/STGDAT02.BIN`).
`copia-demo/` = esa copia con la demo aplicada (resultado en §4).

**Medición del resultado** (`evidencia/08_celdas.txt`, releído del fichero):
`copia-demo/G00/STGDAT02.BIN` md5 `86e007e30028e13d5c012d7180fd203c`, `grid_md5`
`42c66812ba8a212f3e0da8f41eee1f6d` (antes `86ad0271e670289b34e213dac830e32f`), 178 chunks,
7004 partes; **19 celdas distintas en toda la rejilla** (16 de la copia en 916..919 / z 858..861 /
y 31, todas bloque 146; 3 en x 934..936 / z 856 / y 31, bloque 146); origen (924..927, z 854..857)
sigue 146; vecinas intactas (915,31,858)=349, (920,31,861)=349, (937,31,856)=349.

---

## 4. Evidencia literal (comandos y salidas en `evidencia/`)

Entorno de todos los comandos: `PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`,
intérprete declarado `C:/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe`
(python 3.11.15, zlib 1.3.2, pytest 9.2.0, numpy 2.4.6), cwd del repo.
`PKP_BACKUP_DIR=<workspace>/backups` en las escrituras.

| # | comando | resultado | fichero |
|---|---|---|---|
| 1 | `pkp mod validate ejemplos/editmap-rejilla-3-0-0` | `resultado: OK (0 errores, 0 avisos)` | `evidencia/01_mod_validate.txt` |
| 2 | `pkp mod apply ejemplos/editmap-rejilla-3-0-0 --dry-run` | OK; línea `edit_map de save: 1 bloque(s) con Target STGDATnn no se aplican al contenedor; se ejecutan sobre una copia del save con 'pkp save edit-map'`; md5 dump sin tocar | `evidencia/02_apply_dryrun.txt` |
| 3 | `pkp mod try ejemplos/editmap-rejilla-3-0-0 --seco` | `[seco] validado … base 3.0.0`, `compilaria build/pkmod/editmap-rejilla-3-0-0-0.1.0.pkmod`, no escribe | `evidencia/03_try_seco.txt` |
| 4 | `pkp save edit-map --save copia-… --page G00 --mod ejemplos/editmap-rejilla-3-0-0 --json` (sin `--yes`) | `ok: true`, `dry_run: true`, `cells_changed: 19`, `properties_changed: 0`, `md5_before 6397…`, `md5_after 86e0…`, `grid_md5 86ad… → 42c6…`, `roundtrip_ok: true`, `wrote: false`; md5 del fichero en disco sin cambiar | `evidencia/04_save_editmap_dryrun.json` |
| 5 | igual con `--yes` | `wrote: true`, `backup: …/backups/<ts>-STGDAT02.BIN`, manifiesto `.json` (`grid_md5_after 42c6…`, `undo: pkp save undo <backup> --yes`), `written: [<copia>/G00/STGDAT02.BIN]` | `evidencia/05_save_editmap_yes.json`, `evidencia/05_manifest_backup.json` |
| 6 | `pkp save undo <backup de esa copia> --yes --json` | `safe_to_undo: true`, `restored: true`, `md5_target_after_undo: 6397…`; `md5sum` del fichero = `6397983107e5b4379576197924f6cd48` | `evidencia/05b_yes_copia_undo.json`, `evidencia/06_save_undo.json` |
| 7 | reaplicar tras `undo` (`--yes`) | OK: `md5_before 6397… → md5_after 86e0…`, `cells_changed: 19`, `wrote: true` | `evidencia/07_reaplicar_tras_undo.json` |
| 8 | reaplicar **sin** `undo` | **rechazo** (exit 1): `ERROR: edit_map[0]: ExpectGridMd5 no coincide con la rejilla actual (md5 42c668…); no se escribe` | texto en §4.1 |
| 9 | `pytest tests/test_paridad_p_editmap_grid.py -q` | `12 passed in 20.69s` | `evidencia/10_test_editmap_grid.txt` |
| 10 | `run-tests.py -q` (suite completa, con `PKP_ROMFS`) | `8 failed, 1069 passed, 57 skipped in 257.58s`; los 8 son ajenos (§6) | `evidencia/09_suite_completa.txt` |
| 11 | `pytest tests/test_mod_merge.py tests/test_mod_when.py tests/test_paridad_p_editmap_grid.py -q` | `41 passed in 19.28s` | `evidencia/11_merge_when_grid.txt` |
| 12 | `pytest tests/test_mod_validate.py -k "editmap or ejemplos" -q` | `11 passed, 1 skipped, 18 deselected in 6.79s`; incluye `test_ejemplos_del_repo_validan[editmap-rejilla-3-0-0]` con dump real | `evidencia/12_validate_ejemplos.txt` |
| 13 | `PKP_SAVE=<copia> pkp save edit-map --save <copia> … --yes` | **rechazo** (exit 2): `destino dentro del save configurado (solo lectura): …STGDAT02.BIN — copia la zona a una carpeta de trabajo y pasa --save <copia>`; md5 del fichero sin cambiar | `evidencia/13_rechazo_save_vivo.txt` |

### 4.1 Rechazo al reaplicar sin deshacer (salida literal)

```
$ pkp save edit-map --save copia-demo --page G00 --mod ejemplos/editmap-rejilla-3-0-0 --yes
ERROR: edit_map[0]: ExpectGridMd5 no coincide con la rejilla actual (md5 42c66812ba8a212f3e0da8f41eee1f6d); no se escribe
rc=1
```

También comprobado durante la sesión: `save undo` sobre un destino cuyo fichero ya no es el que
dejó la escritura responde `"safe_to_undo": false, "restored": false` ("el fichero actual no es el
que dejo la escritura; no se restaura para no pisar cambios posteriores"). No se guardó salida de
ese caso; se repite con un `undo` de un backup cuyo destino se hayan cambiado a mano.

---

## 5. Guion breve para el banco (lo coordina el asistente; yo no lanzo ni instalo)

Objetivo: ver en Recompia 3.0.0 (U1) la rejilla editada y poder deshacerla.

1. **Sin tocar el save configurado del emulador**: sobre una copia (la del banco U1 sirve:
   `C:/games/switch2/pokopia/recomp/banco-u1-20261216/save/G00/STGDAT02.BIN` tiene md5
   `6397983107e5b4379576197924f6cd48`), ejecutar:
   ```sh
   PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
   PKP_BACKUP_DIR=<dir-de-backups-del-banco> \
   python pkp.py save edit-map --save <copia-del-banco>/save --page G00 \
       --mod <kit>/ejemplos/editmap-rejilla-3-0-0 --json --dry-run   # ensayo
   # y cuando el asistente dé el paso: --yes
   ```
   (o copiar `copia-demo/G00/STGDAT02.BIN`, md5 `86e007e30028e13d5c012d7180fd203c`, encima del
   `STGDAT02.BIN` de la copia del banco).
2. **Lanzar Recompia 0.25.5 del banco** (paso del asistente/Edu; es el único que abre el juego) y
   **mirar el mapa 02** (`STGDAT02`) en la zona de costa alrededor de `x≈916..936, z≈836..861`,
   nivel `y=31`:
   - un **cuadrado de tierra 4×4** (bloque 146) dentro del agua en `x 916..919, z 858..861` donde
     antes había agua (bloque 349) — 8 celdas al oeste del trozo de tierra original
     (`x 924..927, z 854..857`, que sigue igual);
   - un **tramo de 3 tiles de tierra** (`x 934..936, z 856`) pegado a la orilla, donde antes había
     agua.
3. **Firma**: sacar captura del mundo en esa zona y anotar en `docs/PRUEBAS-DE-EDU.md` (eso lo
   lleva el asistente/Edu, no yo). Si no se puede llevar al jugador a esas coordenadas, la firma
   tendrá que esperar a una demo en la zona donde arranque la partida; dímelo y la recoloco con
   coordenadas medidas.
4. **Deshacer**: en la copia del banco, `pkp save undo <backup> --yes` (o restaurar el
   `STGDAT02.BIN` original, md5 `6397983107e5b4379576197924f6cd48`), cerrar el juego antes de
   cambiar el fichero (sin autoguardado fiable: gate humano).

---

## 6. Suite completa y los 8 fallos (ajenos a esta tarjeta)

`run-tests.py -q` → `8 failed, 1069 passed, 57 skipped in 257.58s` con `PKP_ROMFS` al dump 3.0.0.
Los 8 fallos están en rutas de **otras tarjetas en vuelo** del mismo árbol (no tocan rejilla ni
`edit_map`):

- `tests/test_paridad_k_editarea.py::test_bc6h_con_helper_se_edita_y_relee` →
  `pokopia.textures.TextureBackendMissing: falta imagecodecs` en `textures.decode_rgba`
  (el extra `[textures]` no está instalado en este intérprete; `tools/bc6h_enc/` y
  `textures_bc6h.py` son de otra tarjeta).
- 7 en `tests/test_shinificar_regresion.py` → `tools/modelos/shinificar.py:518` ("umbral
  desconocido" al validar recetas); `tools/modelos/shinificar.py` y `tools/modelos/piezas.py`
  están modificados sin commitear por otra tarjeta.

Verificación cruzada: `tests/test_paridad_p_editmap_grid.py` (12) y
`tests/test_mod_merge.py`+`test_mod_when.py`+`test_paridad_p_editmap_grid.py` (41) pasan. No he
tocado esos ficheros ajenos ni he debilitado ningún test para que pasen.

---

## 7. Árbol compartido y trazabilidad

`git status --short` del repo (20-dic, 16:30 UTC) tiene cambios sin commitear de **otras
tarjetas** en `pokopia/mod/{compile_payload,load,when}.py`, `pokopia/textures_bc6h.py`,
`tests/test_{bc6h_integracion,mod_compile_payload,mod_paridad_i_tokens,paridad_k_editarea,paridad_m_load}.py`,
`tools/mixtapes/{construir,inventario,app}.py`, `tools/modelos/{shinificar,piezas}.py`, `vendor/`,
`tools/bc6h_enc/`, `informes/t_{308c246b,e2e9b03f,eac0e123,edf6ef56}/`,
`docs/GUION-BUILDER-MIXTAPES-1.0.md`.

Ficheros de **esta** tarjeta (para el revisor): los nuevos `pokopia/save/mapgrid.py`,
`pokopia/mod/editmap_save.py`, `ejemplos/editmap-rejilla-3-0-0/mod.toml`,
`tests/test_paridad_p_editmap_grid.py`, `informes/t_739db6cb/**`; y los añadidos en
`pokopia/cli.py` (`cmd_save_edit_map` + subcomando `save edit-map`), `pokopia/mod/manifest.py`
(`grid_maps`), `pokopia/mod/apply.py` (nota `:954-958`), `pokopia/mod/area_edit.py` (`:304`) y
`docs/MOD-FORMAT.md` (§19). En `apply.py` y `area_edit.py` conviven cambios de otras tarjetas:
lo mío es solo lo citado.

---

## 8. Límites y lo no verificado

- **No hay firma de Recompia** para esta demo: la fila 4 sigue 🟡 hasta que Edu la vea (§5).
- `PartCount`: el kit lo permite cambiar como número, pero **su efecto en juego no está medido**;
  la demo lo usa como identidad (7004→7004). No se ha tocado el pool de objetos
  (`PartPool`/`Points`): la huella de pieza escribe bloques, no crea registros de objeto.
- Flag de mobiliario `soft`: solo se calcula para 2.0.1a; en 3.0.0 queda `False` (sin verificar).
- Catálogo de bloques: `#1097` `+12` cubre 169/180 de lo observado; 11 bloques observados no son
  destinos válidos (y no deberían serlo si son fluidos o centinelas especiales: no verificado por
  qué faltan).
- `ExpectGridMd5`, `expect` de celdas y valores de `MapProperties` se comprueban al abrir la zona
  (`save edit-map`), no en `pkp mod validate` (que sí comprueba bloques/variaciones contra el
  contenedor).
- El `.pkmod` de la demo es un ZIP mínimo con solo `mod.toml`; no lleva contenedor (D-020) y
  Modtopia lo ignoraría. `pkp mod pack` no empaqueta mods de solo-save (se dice en la doc §19).
- `pkp save edit-map` aplica a una copia; el destino dentro del save configurado (`PKP_SAVE`) se
  rechaza y no hay `--allow-live-save`. No se ha abierto el emulador ni el juego.
- Otros límites de la fila 4 en el kit: `FromArea`/`ToArea` sobre `Target` numérico (lote K) siguen
  rechazados; no hay redimensionar rejilla.

---

## 9. Créditos y licencias

- Geometría de rejilla y `bounds`: `cycalo/Pokopia-Editor` (`pokopia_island.py`,
  `tools/extract_block_table.py`, GPL-3.0) y `berichan/PokoHex` (`StageSave.cs`,
  `GameMapDumper.cs`, `MapPartInfo.cs`, GPL-3.0). El kit es GPL-3.0-or-later; los textos citados
  son constantes y fórmulas de addressamiento, no código copiado literal.
- `EditMap` (`MapProperties`, `FromArea`/`ToArea`, `MapTiles`, `PatchMode`
  `Replace`/`ReplaceByLayer`, `ExpectGridMd5`): semántica de Content Patcher 2.9.0, adaptada a la
  rejilla voxel de Pokopia; `SPEC-EDITMAP-P-3.0.0.md` §1 y `docs/MOD-FORMAT.md` §19.
- El port de partida (rama `paridad/p-cp` de `C:/Proyectos/dev/pokopia-tools`) es del propio
  proyecto.
