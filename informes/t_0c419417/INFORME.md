# t_0c419417 — Banco único 3.0.0 ronda 2: recomposición y validación en frío

20-dic-2026, worker. Repo de trabajo: `C:/Proyectos/dev/contentreform-kit` (HEAD `ae968ef`, árbol sin
commitear como el resto de tarjetas de hoy). Dump 3.0.0 solo lectura:
`C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`. Workspace:
`C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_0c419417`
(salidas `00_*.txt`..`16_*.txt`, scripts `verificar_invariantes.py`, `verificar_aplicado.py`).

No se instaló ni lanzó el juego; no se tocó Recompia ni el save real; sin commit/push.

## 0. Condición de arranque verificada

Las tres correcciones de la firma de Edu del 19-dic 22:45 están APTO antes de empezar:

- `t_7c2d6e45` (color Gyarados v2): APTO en este tablero (handoff de padre).
- `t_fb09fd5c` (H0 con canción real + copia del guardado): APTO en este tablero (handoff de padre).
- `t_f07c376f` (texto 3.0.0 ronda 2, tablero `pokopia-tools`): `tasks.status = done`,
  veredicto `VEREDICTO: APTO (ronda 2, lente Ejecución)` en `task_comments` (id 3983): #4919
  `shift_text_records` arreglado, hueco 0 lee «Baya de prueba», glifo `♪` en `text_ops`, validate
  0/0 y dry-run re-ejecutados.

## 0b. Ronda 2b (20-dic-2026, tras la prueba de arranque del asistente)

**Qué pasó.** El asistente probó el paquete r2 (`81cb3496…d599`, 2.864.251.815 B) el 20-dic
05:02-05:03 y **no pasó**: `mods: error banco-unico-3-0-0 0.1.0 [gameplay]: cannot unpack:
payload/motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb: a damaged entry` → `3 found, 1 on`, título a
75,6 s **sin mod**. El ZIP se lee entero con `zipfile` (CRC y sha256 de `root.rdb` correctos).

**Causa medida (hipótesis del asistente confirmada).**

- Estructura del r2 roto, leída del fichero que dejó el asistente en `mods/`
  (`17_pkmod_roto_estructura.txt`, es el mismo sha `81cb3496…d599`): EOCD `cd_off=2864251000`,
  `cd_size=717`, **hueco de 76 B antes del EOCD con `PK\x06\x06` (ZIP64 EOCD) + `PK\x06\x07`
  (locator)**; en el directorio central las 7 primeras entradas tienen `vneed=20` y `extra` vacío,
  pero `root.rdb` (offset real 2.863.161.183 B, la única ≥ 2 GiB porque es la última) tiene
  **`vneed=45`, `off=0xffffffff`, extra `010008005f5fa8aa00000000`** (campo ZIP64, offset de 64
  bits `0xaaa85f5f`). Es exactamente lo que emite `zipfile` al pasar su tope conservador
  `ZIP64_LIMIT = 2**31 - 1`.
- Lector de Modtopia 0.12.3 = ZIP escrito a mano (`mt_zip.c`, en
  `C:/Proyectos/dev/blocitto/runtime/third_party/modtopia/core/src/mt_zip.c`, idéntico al de
  `pokopia-tools/informes/t_054869a2/evidencia/mt_zip.c`, y sus cadenas son las del
  `modtopia.dll` v0.12.3 instalado): `mt_zip_open` solo rechaza ZIP64 por el EOCD
  (`count == 0xffff || cdoff == 0xffffffff`, línea 258) — el nuestro no cayó ahí; lee el offset de
  cada entrada como `u32` de la posición 42 del registro central **sin mirar el campo extra**
  (línea 271), o sea `0xFFFFFFFF`; y `mt_zip_read` comprueba
  `e->offset + 30 > z->size || u32(...) != 0x04034b50` y corta con
  `"%s: a damaged entry"` (línea 297). Encaja literal con el log. El lector sí admite ZIP clásico
  hasta 4 GiB y lee el fichero en bloques de 64 KB con `size_t` (`mt_read_file`, `mt_util.c:389`).
- Por qué r1 pasó y r2 no: r1 pesaba 1.967.159.046 B < 2 GiB → ningún offset cruzaba el tope y no
  había ZIP64. r2 salta a 2.864 GB porque el H0 nuevo cambia el srst `0x9d464c3c` (50,9 MB) por
  `0x272c6efb` (954,4 MB, 145 pistas de la biblioteca; las 2 canciones reales solo añaden
  7.749.472 B al srst, → 3.832.360 y 3.917.032 B en KA1A) y el banco `0x3a160928` de
  `0x05d525ae.fdata` (914 MB comprimido) es el único de los 5 de ese `.fdata` con hueco para los
  2 streams nuevos.

**Arreglo (sin tocar ni una celda de la receta).** `pokopia/mod/overlay.py`: contexto `_ZipClasico`
que sube `zipfile.ZIP64_LIMIT` a `2**32 - 1` mientras `_zip_determinista` escribe el `.pkmod` y lo
restaura al salir (el ZIP clásico admite offsets y tamaños de 32 bits hasta 4 GiB; el formato solo
exige ZIP64 a partir de ahí). Con el tope subido, `zipfile` no emite ni el extra de `root.rdb` ni
los EOCD ZIP64. Test nuevo `tests/test_mod_zip_sin_zip64.py`: baja `ZIP64_LIMIT` a 64 B (no hicieron
falta 2 GiB reales) y comprueba que `_zip_determinista` no deja firmas ZIP64, ni `0xFFFFFFFF`, ni
extra 0x0001, y que cabeceras locales y CRC cuadran; el test de control demuestra que `zipfile` a
secas con el mismo tope sí emite ZIP64; otro test comprueba que el tope se restaura.
`python3.11 -m pytest -q tests/test_mod_zip_sin_zip64.py tests/test_mod_compiled_package.py
tests/test_mod_compile_payload.py` → **15 passed**.

**Paquete r2b.** Recompilado con la misma orden (`18_compile_r2b.txt`, exit 0, 129 s; mismos 7
ficheros y sha256 por contenido; solo cambia el contenedor ZIP):

| | r2 (roto) | **r2b (vigente)** |
|---|---|---|
| Tamaño | 2.864.251.815 B | **2.864.251.727 B** (88 B menos = 12 B de extra + 76 B de EOCD ZIP64) |
| sha256 | `81cb3496f3a80a09b695c56c012c9f478313fc0c6112dca41cda7cfdd573d599` | **`60a4994bb4ac7f4c688d135a93400b68f6c9efac34d8a8ee8495611172d8cd08`** |
| CD | `cd_size=717`, hueco 76 B, `root.rdb` `vneed=45 off=0xffffffff` + extra ZIP64 | `cd_size=705`, sin hueco, `root.rdb` `vneed=20 off=2863161183 (0xaaa85f5f)` `extra=0B` |

`verificar_zip_pkmod.py` (`20_zip_estructura.txt`, 21 s, exit 0): `fichero 2864251727 B (2.668
GiB)`; EOCD `entradas=8 cd_off=2864251000 cd_size=705 comentario=0`; sin `PK\x06\x06`/`PK\x06\x07`
en la zona entre CD y EOCD; las 8 entradas `vneed=20`, `extra=0B`, `off<0xFFFFFFFF`, cabecera local
en su offset con `PK\x03\x04` y nombre igual, y descomprimidas en flujo dan CRC32, tamaño y sha256
declarados → `RESULTADO: OK`.

**En frío, r2b** (salidas `21_*`..`27_*` en el workspace): `mod validate` fuente 0 errores/0 avisos
(`21`); `mod validate` `.pkmod` 0/0 (`22`); `mod apply --dry-run` `resultado: OK`, `dry-run: no se
ha escrito nada`, md5 del dump antes = después `13b92e73…`/`4b20a316…` (`23`); `mod try --seco` OK,
`instalaria … (reemplazar; mods/ existe)`, mismas celdas (`24`); `mod doctor` `sano (0 fallo(s), 0
aviso(s))` (`25`); invariantes `RESULTADO: OK (0 fallo(s))` — `root.rdb` 65017/65017, `0x738d2a35`
7.711/7.711, `0x00011c54` 7.872/7.872, tamaños = dump, srst +7.749.472 B (`26`); `componer.py`
idempotente, `mod.toml` 21.830 B sha `7b4c16e3…cd89` (`27`). El contenido del payload es
byte-identico al r2 (mismos sha256 de las 8 entradas en `20_zip_estructura.txt` que los del r2),
así que lo medido en `12_apply_copia.txt`/`13_aplicado.txt` sobre la copia aplicada sigue valiendo.

**Si el arranque de r2b también fallara** (no debería: el fallo era exactamente la rama
`mt_zip.c:297` por offset `0xFFFFFFFF`), los planes B medidos son: (a) partir el banco en **dos
`.pkmod`** que se instalan juntos y no comparten celdas — base texto+Gyarados (1,00 GB: `LD`/`LI`
150 MB + `0x00011c54` 138 MB + `0x738d2a35` 712 MB) y pieza H0 (2,01 GB: `LD`/`LI` 150 MB +
`0x05d525ae` 914 MB + srst 948 MB + `root.rdb` 1 MB), ambos < 2 GiB sin ZIP64; (b) si fuera
memoria (Modtopia carga el paquete entero en RAM, ~2,9 GB + hasta 0,95 GB al inflar), el mismo
reparto en dos; (c) volver al srst de 50 MB no es posible con la receta de hoy: su banco
(`0xb02fe669`) no tiene hueco ni para una pista (3 B corto) y el único con hueco es `0x3a160928`
→ `0x272c6efb`.

## 0c. Prueba de arranque r2b — PASA (asistente 20-dic 05:21-05:22; verificado en frío por el worker)

Comentario del asistente del 20-dic 05:23: **PASA**. El worker no instala ni lanza el juego; lo que
sigue es la comprobación en solo lectura de lo que quedó en `C:/games/switch2/Recompia-0.25.5`
(evidencia literal en `evidencia/29_arranque_r2b.txt`):

- `mods/banco-unico-3-0-0-0.1.0.pkmod` = **2.864.251.727 B**, sha256
  `60a4994bb4ac7f4c688d135a93400b68f6c9efac34d8a8ee8495611172d8cd08` (el r2b entregado);
  `mods/modtopia.toml` `order = ["community_achievements", "fs-retirados", "banco-unico-3-0-0"]`,
  `disabled = []`; payload desempaquetado en `mods/.modtopia/banco-unico-3-0-0-0.1.0-60a4994bb4ac/`.
- `pkp.log` (mtime 20-dic 05:22, 591.311 B):
  - l.174 `mods: on banco-unico-3-0-0 0.1.0`; l.177 `3 found, 2 on, 0 code`;
    **0** líneas `mods: error`, `cannot unpack` o `damaged` (el fallo del r2 desapareció);
  - l.209 `fs: RomFS: 7 of the 53 files come from the mods' folder
    …\mods\.modtopia\banco-unico-3-0-0-0.1.0-60a4994bb4ac\payload, 7 of them replace a game file`;
  - l.8 `save data in 'C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/save-copia'` (copia);
  - l.757 `a save loaded` a 42,16 s; l.958 `j.travel: solo past the title` a 64,09 s (1.602
    repeticiones en el log actual); 1 `FREEZE` de carga inicial (l.142, sin frame aún; no cuelga).
- Save real intacto: `…/020000000000000070636552484e4341/G00/CMNDAT.BIN` md5
  `90d86e8bfbeb4f0c8cc5d7069772cc1f`; la copia sigue en `6131104cf881174b323f2966f2d9ab9b`.
- **Conclusión**: la causa medida (`mt_zip.c:271,297` leyendo el offset de `root.rdb` como `u32`
  con `0xFFFFFFFF` del extra ZIP64) era la correcta y el arreglo `_ZipClasico` (ZIP clásico de 32
  bits, sin ZIP64) funciona en Modtopia 0.12.3. Queda pendiente **solo la firma visual de Edu**
  (filas T1–T3, D1–D2, G1–G3, N1, R del guion). No he instalado ni lanzado nada, ni escrito en
  Recompia: solo `ls`, `cat`, `md5sum`, `sha256sum` y `grep` de lectura.

## 1. Entregables

| Qué | Ruta | Tamaño | sha256 |
|---|---|---|---|
| **Paquete vigente (r2b)** | `build/pkmod/banco-unico-3-0-0-0.1.0.pkmod` | **2.864.251.727 B** | `60a4994bb4ac7f4c688d135a93400b68f6c9efac34d8a8ee8495611172d8cd08` |
| ~~Paquete r2 (obsoleto: ZIP64)~~ | mismo fichero, antes de recompilar | 2.864.251.815 B | `81cb3496f3a80a09b695c56c012c9f478313fc0c6112dca41cda7cfdd573d599` |
| Manifiesto fuente | `build/banco-unico-3.0.0/mod.toml` | 21.830 B | `7b4c16e39d0944fa137484df3141467eb1125a960758fc6749b7044e66b2cd89` |
| Guion vigente | `docs/GUION-BANCO-UNICO-3.0.0.md` | ver `15_shas_finales.txt` / `28_shas_finales.txt` | ver `28_shas_finales.txt` |

El paquete sustituye al de la ronda 1 (`1.967.159.046 B`, sha `f1c6cf19…0dd1`). Tiene 8 entradas:
`mod.toml` (23.800 B) + `payload/` con `LD_C0_R.BIN`, `LI_C0_R.IDX`, `0x00011c54.fdata`,
`0x05d525ae.fdata`, `0x738d2a35.fdata`, `data/0x272c6efb.file`, `root.rdb` (7 overlays).

Fuentes leídas (intactas): `ejemplos/banco-lote-3.0.0/mod.toml` sha `3636ace3976f…`,
`build/guion-h0-disco-3.0.0/mod.toml` sha `ce38849e8e16…`, `build/shinydex-gyarados/mod.toml` sha
`e0476a2f620c…`.

Antes de recomponer se retiró de `build/banco-unico-3.0.0/audio/` el derivado obsoleto
`0x9d464c3c.file` (pista sintética de la ronda 1, 50.932.904 B): el H0 nuevo usa el srst
`0x272c6efb` y el banco `0x3a160928`, y no lo referencia.

## 2. Composición y compilación

- `python3.11 tools/banco_unico/componer.py` (`01_componer.txt`, exit 0):
  `edits: 6 (lote 2 + H0 4)  celdas disjuntas: si`; `text: 54 (lote 10 + H0 44)  celdas disjuntas: si`;
  `text_ops: 4 (lote); no pisa ningun text: si`; `romfs: 5` (3 de H0 + `0x738d2a35` +
  `0x00011c54`; + LD/LI del contenedor = 7 overlays); `mod.toml: 21830 B sha256 7b4c16e3…cd89`.
  Re-ejecución idempotente (`16_idempotencia.txt`): los 5 derivados `reutilizado`, mismo sha de
  `mod.toml`.
- `python3.11 pkp.py mod compile build/banco-unico-3.0.0 --container <dump> -o build/pkmod
  --work build/compilados` (`06_compile.txt`, exit 0, **141 s**): `ediciones: 64  tablas: #23, #537,
  #1097, #4905..#4922`; `game: 3.0.0`; 7 ficheros:
  `LD_C0_R.BIN 281570560 sha 8b794ae54718…`, `LI_C0_R.IDX 412704 sha 554ca277a53c…`,
  `0x00011c54.fdata 142246378 sha 352787a43c34…`, `0x05d525ae.fdata 918225824 sha 60dca3389427…`,
  `0x738d2a35.fdata 719767549 sha 5f0a8d08e8a7…`, `data/0x272c6efb.file 954356408 sha 74719646cebf…`,
  `root.rdb 6156592 sha 8431a50a8507…`. Avisos: solo los 3 de `sin --img` para los overlays de H0.
  Paquete sha256 `81cb3496…d599`.

## 3. Validación en frío (salidas literales en el workspace, copiadas a `evidencia/`)

| Check | Fichero | Salida |
|---|---|---|
| `mod validate build/banco-unico-3.0.0 --container <dump>` | `03_validate_source.txt` | `mod: banco-unico-3-0-0@0.1.0  (6 ediciones de bytes, 54 de texto, 5 fichero(s) de overlay)` … `resultado: OK (0 errores, 0 avisos)`, EXIT=0 |
| `mod apply --dry-run` sobre copia pristina (`build/banco-unico-3.0.0-copia-contenedor`, md5 BIN `13b92e73…` / IDX `4b20a316…`) | `04_apply_dryrun.txt` | `resultado: OK`, `dry-run: no se ha escrito nada`; md5 copia antes = después (`02_apply_antes_md5.txt` / `05_apply_despues_md5.txt`); `#1097` filas 54/63/64, `#537` 75, `#23` 619/620, `#4905..#4913` 158, `#4910` 2962/2963 y `#4919` **356232 → 356428 B** con `registros de texto: ok` |
| `mod compile` | `06_compile.txt` | exit 0, 141 s, 7 ficheros, sha del paquete `81cb3496…d599` |
| `mod validate <pkmod> --container <dump>` | `08_validate_pkmod.txt` | `mod: banco-unico-3-0-0@0.1.0  (6 ediciones de bytes, 54 de texto, 7 fichero(s) de overlay)` … `resultado: OK (0 errores, 0 avisos)`, EXIT=0 |
| `mod try <pkmod> --recompia … --seco` | `09_try_seco.txt` | `[seco] validado: banco-unico-3-0-0@0.1.0 base 3.0.0`; `[seco] usaria el paquete: …banco-unico-3-0-0-0.1.0.pkmod`; `order += "banco-unico-3-0-0"; disabled -= "banco-unico-3-0-0" (no se escribe nada)`; celdas: `#4919 id 2282 slots 0,2,3,5 Append value='♪'`, `id 2965 -> Baya de prueba 2/Bayas de prueba 2`, `id 2966 -> Baya de prueba/Bayas de prueba`, `#23` 619 `01eeffc0d500…`, 620 `02eeffc0da00…`, `#537` 75 `6b026c02…`, `#1097` fila 54 `nameIndex 158` |
| `mod doctor <pkmod> --dump <dump>` | `10_doctor.txt` | `resultado: sano (0 fallo(s), 0 aviso(s))` |

**Celdas disjuntas** (aserción de `componer.py`, exit 0): `#1097` filas 54/63/64; `#4919` ids
161/2282/2965/2966; `#4910` filas 158/2962/2963; `#537` fila 75; `#23` filas 619/620; 7 rutas de
overlay únicas.

### Invariantes (`11_invariantes.txt`, exit 0)

- `root.rdb`: dump 6.156.592 B (65017 declaradas = 65017 leídas), derivado 6.156.592 B
  (65017/65017); **solo 2 entradas con bytes distintos**, `0x272c6efb` y `0x3a160928`.
- `0x738d2a35.fdata`: 719.767.549 B **= dump**; **7.711/7.711** entradas coinciden con `root.rdb`
  (índice 24) en `(fdata_offset, entry_size, name_hash, tkid, file_size)`.
- `0x00011c54.fdata`: 142.246.378 B **= dump**; **7.872/7.872** contra `root.rdb` (índice 0).
- `0x05d525ae.fdata` 918.225.824 B **= dump**; `root.rdb` 6.156.592 B **= dump**; srst
  `0x272c6efb.file` 954.356.408 B frente a 946.606.936 B del dump (+7.749.472 B; crece con las 2
  pistas, esperado).

### Aplicado sobre copia (`12_apply_copia.txt`, `13_aplicado.txt`; exit 0)

`apply --yes --no-backup` sobre copia del contenedor pristina → md5 BIN `07e0a26d548d8e3b…`,
IDX `fc1266d28029d9d0…`. Lectura del contenedor aplicado:

- `nameIndex` de `#1097`: `{54:158, 61:2279, 63:2963, 64:2962}` (fila 54 = 158, +38 = 19206,
  +39 = 75).
- Hueco 0 (registro 2963): `['Baya de prueba', '', 'Bayas de prueba', 'Baya de prueba', '',
  'Bayas de prueba']`.
- Hueco 1 (registro 2962): `['Baya de prueba 2', '', 'Bayas de prueba 2', 'Baya de prueba 2', '',
  'Bayas de prueba 2']`.
- Hueco 2 (registro 2279): slots 0/2/3/5 = pristino + `' ♪'` (4 B; longitudes 10/11 → 14/15),
  slots 1/4 iguales.
- `#4919` aplicado: punteros al inicio del chunk `6*(r-1)+j` **23.994/23.994**; delta del pool
  +196 B (356.232 → 356.428 B).
- `#537[75]` = `6b026c0200006b026c0200006b026c020000020000000000`; `#23[619]` =
  `01eeffc0d500000000010000`; `#23[620]` = `02eeffc0da00000000010000`.

## 4. Guion actualizado (`docs/GUION-BANCO-UNICO-3.0.0.md`)

Reescrito con la ronda 2 y actualizado en la 2b: tabla por capacidad (texto R1–R3 con `♪`; disco H0 con 2 versiones, srst
`0x272c6efb`, banco `0x3a160928`, cues `0xC0FFEE01/02`; Gyarados receta v2 e iconos), reparto de la
canción real, celdas disjuntas, sección de receta v2, compose/compile con cifras nuevas, cómo
instalar y **cómo arrancar con la copia del guardado** (`build/h0-banco-3.0.0/Jugar-con-copia.bat`,
`save-copia` md5 `6131104c…ab9b`, save real `90d86e8b…` intacto), pasos de sesión, predicciones
literales por fila (T1 «Baya de prueba», T2 «Baya de prueba 2», T3 sufijo ` ♪`, D1 `♪H0-NUEVO♪`,
D2 canción real v1/v2, G1–G3 colores v2, N1, R) y evidencia de esta ronda. Bloque nuevo «Por qué
hay ronda 2b» (ZIP64 de `root.rdb`, `mt_zip.c`, `_ZipClasico`), paquete vigente `60a4994b…cd08`,
prueba de arranque ronda 2 = **NO PASA** (ZIP64) y ronda 2b = **PASA** (20-dic 05:21-05:22,
comentario del asistente y `29_arranque_r2b.txt`). El bloque de arranque del guion lleva las
líneas literales del `pkp.log`.

## 5. Límites / pendiente

- **Prueba de arranque ronda 2b** (`60a4994b…cd08`) — hecha por el asistente y **PASA** (§0c).
  Pendiente solo la **firma visual de Edu** (T1–T3, D1–D2, G1–G3, N1, R), que no es del worker.
- En Recompia `mods/` está ya el r2b (`60a4994b…cd08`, instalado con `mod try` el 20-dic 05:21;
  `mods/.modtopia/banco-unico-3-0-0-0.1.0-60a4994bb4ac/`); el r2 roto ya no está. El worker no ha
  escrito en Recompia.
- `mod validate`, `apply --dry-run`, `try --seco`, `doctor` e invariantes se re-ejecutaron con el
  paquete r2b; `apply --yes` sobre copia (`12`/`13`) no se repitió porque el payload es byte a byte
  el mismo (mismos sha256 por entrada).
- `docs/PRUEBAS-DE-EDU.md` no se toca (hoja del asistente/Edu).
- Gyarados: la boca pasa de menta a violeta H298 por el giro continuo del mapa de sombreado
  (parámetro abierto documentado en `t_7c2d6e45`); la corona se oscurece por sombreado, no por
  repintado extra. Confirmación visual pendiente de Edu.

## 6. Ficheros tocados (sin commit)

- `pokopia/mod/overlay.py` — `_ZipClasico` + `_zip_determinista` en ZIP clásico (sin ZIP64) hasta
  4 GiB; **código nuevo de la ronda 2b** (no se tocó en la ronda 2).
- `tests/test_mod_zip_sin_zip64.py` — test nuevo (3 casos); `pytest` de
  `test_mod_zip_sin_zip64` + `test_mod_compiled_package` + `test_mod_compile_payload` → 15 passed.
- `docs/GUION-BANCO-UNICO-3.0.0.md` (actualizado con la 2b y la prueba de arranque PASA; sha
  final en `30_shas_finales.txt`).
- `informes/t_0c419417/INFORME.md`, `informes/t_0c419417/evidencia/` (copias de las salidas,
  `verificar_zip_pkmod.py` y scripts de verificación).
- `build/banco-unico-3.0.0/` (recompuesto: `mod.toml`, `audio/`, `gyarados/`),
  `build/pkmod/banco-unico-3-0-0-0.1.0.pkmod` (r2b, 2.864.251.727 B) — `build/` ignorado por git.
- `tools/banco_unico/componer.py` no necesitó cambios.
- No tocados: `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md`, dump, saves, Recompia.

## 7. Reproducir

```sh
cd C:/Proyectos/dev/contentreform-kit
PY=/c/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe
ROMFS="C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
$PY tools/banco_unico/componer.py
$PY pkp.py mod validate build/banco-unico-3.0.0 --container "$ROMFS"
$PY pkp.py mod apply build/banco-unico-3.0.0 --container "$ROMFS" --dry-run
PKP_ROMFS="$ROMFS" $PY pkp.py mod compile build/banco-unico-3.0.0 --container "$ROMFS" \
    -o build/pkmod --work build/compilados
$PY pkp.py mod validate build/pkmod/banco-unico-3-0-0-0.1.0.pkmod --container "$ROMFS"
$PY pkp.py mod try build/pkmod/banco-unico-3-0-0-0.1.0.pkmod --container "$ROMFS" \
    --recompia C:/games/switch2/Recompia-0.25.5 --seco
$PY <workspace>/verificar_zip_pkmod.py build/pkmod/banco-unico-3-0-0-0.1.0.pkmod
$PY <workspace>/verificar_invariantes.py
```

## 8. Prueba de arranque (cerrada: PASA) y predicciones para Edu

1. Hecho por el asistente el 20-dic 05:21-05:22: `mod try` del r2b (`60a4994b…cd08`) → instalado y
   activo; arranque con `NXRT_FS_SAVE_DIR=…\build\h0-banco-3.0.0\save-copia`. Ver §0c y
   `29_arranque_r2b.txt`. Resultado: **PASA** (`mods: on banco-unico-3-0-0 0.1.0`,
   `RomFS: 7 of the 53 files … -60a4994bb4ac\payload, 7 of them replace a game file`,
   `a save loaded` 42,16 s, `j.travel: solo past the title` 64,09 s, cero errores de mods).
2. Para la prueba visual de Edu, el estado de `mods/` ya es el correcto: no hace falta reinstalar;
   basta abrir el juego con la copia (`build/h0-banco-3.0.0/Jugar-con-copia.bat`).
3. Predicciones para Edu: hueco 0 «Baya de prueba» + Detalle «Descripción de prueba»; hueco 1
   «Baya de prueba 2»; hueco 2 con sufijo ` ♪`; disco en bolsa pág. 4 fila 3 pos. 8 «♪H0-NUEVO♪»;
   al reproducirlo suena la canción real (v1 «Pasa el canutito (completa)» o v2 «telemist - EL
   TURBOCANUTO (completo)»); Gyarados con cuerpo/cabeza de un solo rojo, corona/aletas rojas (no
   naranja), vientre crema intacto, iconos rojos en la Pokodex.
