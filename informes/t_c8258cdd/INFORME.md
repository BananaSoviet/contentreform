# t_c8258cdd — Fila 14 `Update` y composición (base 3.0.0)

**Estado:** las dos demos están construidas, compiladas y validadas en frío; listas
para el banco de Edu. **No** se ha instalado ni lanzado nada, **no** hay commit, y
el dump de 3.0.0 (`C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`, md5
`13b92e73…` / `4b20a316…`) solo se ha leído como `--container`.

Vara (`CANON.md` §1.0, `informes/t_b5319072/INFORME-14-FILAS.md`): una fila es ✅
cuando un modder la usa y **se ve en Recompia**. Aquí queda todo hecho y medido
salvo la firma de Edu; el guion para firmar es `GUION-BANCO.md` (este mismo
directorio).

---

## 1. Lo que pedía la tarjeta

1. `Update`: ver en juego un mod cuyo efecto **cambie cuando la condición se
   reevalúa**; si el kit no tiene con qué reevaluar en partida, implementar la
   pieza mínima (runtime, en el kit/empaquetado o como componente del `.pkmod`).
2. Composición: un `.pkmod` compuesto desde piezas con las herramientas del kit
   que **conserve todas las secciones** y funcione; demo propia y su predicción.
3. Validar en frío (`validate` 0/0, `apply --dry-run`, `try --seco`), suites sin
   bajar, `INFORME.md` (qué se ve y cómo firmar) + guion breve.

---

## 2. `Update`: qué había y qué faltaba

Lo que ya había (y era solo tiempo de compilación del kit):

- `pokopia/mod/include.py:40` `UPDATE_RATES` (frecuencias de Content Patcher:
  `OnDayStart`/`OnLocationChange`/`OnTimeChange`), `:159 _update`.
- `pokopia/mod/when.py:382 parse_update`, `:1077 update_key`,
  `:1122-1137 evaluate(..., cache)`: memoiza el veredicto por clave, pero
  `apply.py:969` llama a `evaluate` sin `cache`, así que el kit decide una vez
  con el valor del `token_context` y escribe ese texto en el contenedor.

Por qué el kit solo no puede hacerlo visible: Recompia compone el RomFS **una
vez al montar** (`refs/recompia/runtime/src/mods/modtopia_host.cpp`: `lay_overlay`
antes de `loader_start`). Un `.pkmod` de datos que cambie a mitad de partida no
existe: hay que reescribir el hueco **vivo** en memoria. Modtopia 0.12.3
(el de Recompia 0.25.5) permite hacerlo desde un **mod de código**: eventos
(`SaveLoaded`, `AreaEntered`, `FrameStart`), `mem_read`/`mem_write`,
`call_guest`, `draw_text`/`notify` (`refs/modtopia-0.12.3/docs/api.md`,
`docs/HOST.md`, `sdk/include/modtopia/modtopia.h`).

### La pieza construida (esta tarjeta)

| fichero | papel |
|---|---|
| `tools/update_runtime/update_runtime.c` (607 ln) | runtime Modtopia (componente `bin/windows-x64/mod.dll`); sin hooks (`hooks built: 0`) |
| `tools/update_runtime/sim.c` (60 ln) | banco en frío: mismo `update_runtime.c` con `#define CRF_RUNTIME_SIM`; lee estados `area<TAB>hora<TAB>dia` por stdin y saca `STATE/ACTIVE/EVALS/SLOT` |
| `tools/update_runtime/build.py` (139 ln) | compila DLL + simulador con MSVC BuildTools a `build/runtime/` (artefactos, no en repo) |
| `pokopia/mod/update_runtime.py` (355 ln) | reglas del plan, `runtime.toml` (`[source]`), `ruta_dll`, `largos_en` (mide el largo del hueco en `#4919` del contenedor), `simular` (predicción) |
| `pokopia/mod/compile_payload.py` (mod.) | si el mod trae `runtime.toml`, genera `update_plan.txt`, mete `bin/windows-x64/mod.dll` y los declara; sin reglas → `update.runtime.vacio`; condición no traducible → `update.runtime.condicion`; si no, el `.pkmod` llevaría un `Update` que no se reevalúa en silencio |
| `pokopia/mod/when.py` (mod., l. 744) | fix `neq`: `ok = (a != b) if kind == "neq" else (a == b)` (antes `neq` comparaba por igualdad) |

Comportamiento del runtime (fuente: `update_runtime.c`):

- `mt_mod_init`: exige `host->game_version == "3.0.0"`; lee
  `<host->mod_dir(mod)>/update_plan.txt`; `resolve("SaveRoot")` y
  `resolve("Item::GetItemNameText")`; se suscribe a `SaveLoaded`, `AreaEntered`,
  `FrameStart`; log `"Update runtime: %d reglas, %d huecos, %d fuentes"`.
- Clave por tasa: `OnLocationChange` → `area` (evento `AreaEntered`, campo
  `area`); `OnDayStart` → `day` (contador del runtime: 1 al cargar la partida,
  +1 si el reloj retrocede > 600 s; **no** es un `Save.day` confirmado);
  `OnTimeChange` → `clock` (`Save.time_of_day` en `*(SaveRoot)+0x1400b04`, float
  segundos desde medianoche, medido en mappings 3.0.0). Solo se reevalúa cuando
  cambia la clave de la tasa activa (no cada frame).
- Aplica la primera regla activa del hueco y **solo** escribe si la longitud
  viva (`Item::GetItemNameText(nameIndex, form)`) coincide con el `largo`
  anotado en el plan y el texto cabe; si ninguna regla está activa, restaura el
  texto del paquete; HUD `draw_text` arriba a la izquierda y `notify` cuando
  cambia el conjunto activo.

`tests/test_mod_update_runtime.py` (404 ln, 17 tests): reglas y plan, errores
(`update.runtime.vacio/.condicion`), `neq`, `simular`, compilación con DLL falsa
(sha de paquete/plan/DLL, 2 reglas, `largos == {"2963.0": 7}`), y **binomio C ↔
Python** con el `update_runtime_sim.exe` real sobre el plan de la demo.

---

## 3. Demo A — `ejemplos/update-zona-3-0-0`

Mod `demo-update-zona@0.1.0`: el objeto del **hueco 0** de la bolsa (id 63) se
llama «Baya de prueba»/«Bayas de prueba» en la zona 4 y
«Baya de noche»/«Bayas de noche» en la zona 12; al cambiar de zona el runtime
reevalúa `when` y reescribe el hueco vivo.

- `mod.toml`: 1 `[[edits]]` (`#1097` fila 63 `+34 u16` `nameIndex` 2281 → 2963)
  y 8 `[[text]]` sobre `#4919` id 2966 (`2963 + 3`), slots 0/2/3/5, en pares
  `when = { zona = ["4"] }` / `when = { zona = ["12"] }` con
  `update = "OnLocationChange"`, `expect_sha256` vacío (`e3b0c442…`).
  `[[token_context]] zona` con valor `"4"` es lo que ejecuta el kit al compilar.
- `runtime.toml`: `[source] zona = "area"` (las tres fuentes posibles son
  `area`, `clock`, `day`; comentario con los offsets medidos).
- Zona 4: el log de Recompia (`pkp.log`, solo lectura) da `stage=4` en la carga
  de partida y niveles con stages 1..5 y 12 (`evidencia/area-log.txt`). El HUD
  del runtime pinta el id vivo (`zona=4`), así que Edu no depende de nombres.

Cadena medida: hueco 0 → id 63 → `#1097` fila 63 `+34` u16 `nameIndex` 2281 →
texto `2281+3=2284`; el mod lo sube a 2963 → texto `2966` (bloque vacío en
3.0.0); descripción del hueco 0 = `#4910` fila 2281 (sin tocar).

### Paquete compilado

`build/t_c8258cdd/demo-update-zona-0.1.0.pkmod`
sha256 `5d4034c85f0a27b884ec80f263efafbb07f4faf5da98ab33ddfa52b0519f67fe` (150 355 336 B):

```
mod.toml (4551 B)  payload/LD_C0_R.BIN (281570304 B, sha256 3b06ca5a36f7…)
payload/LI_C0_R.IDX (412704 B, sha256 09f59375f284…)  update_plan.txt (693 B)
bin/windows-x64/mod.dll (155136 B)
```

`update_plan.txt` sha256 `d42a361148e5f425bd197748beeac8653159e0a75c1b69209a9dcb1abe5eafea`;
DLL `build/runtime/update_runtime.dll` sha256
`664e8ce111d3946e57e67ccf9fc46823b1e0dbb8f537af267a5e43cdd2a1c4af`;
simulador `update_runtime_sim.exe` sha256
`b9b8936ff9dcb7eec40bd71106b25a0e07c56f90e06fe44f8953d54f181e1881`.
Dos compilaciones seguidas dan el mismo sha256 (`evidencia/reproducibilidad.txt`).

### Predicción (medida en frío, `evidencia/prediccion-update.txt`)

`prediccion_update.py` saca el plan real del `.pkmod`, lo pasa por el simulador
C y por `update_runtime.simular` (Python) y comprueba que coinciden paso a paso:

| paso | estado | reglas activas | nombres 2963.0/2/3/5 | evaluaciones |
|---|---|---|---|---|
| 1 | zona 4, 09:00, día 1 | `2966.0@zona=4 … 2966.5@zona=4` | Baya de prueba / Bayas de prueba / Baya de prueba / Bayas de prueba | 1 |
| 2 | zona 12 | `2966.0@zona=12 … 2966.5@zona=12` | Baya de noche / Bayas de noche / Baya de noche / Bayas de noche | 2 |
| 3 | zona 12 otra vez | igual | igual | 2 (no reevalúa) |
| 4 | vuelta a zona 4 | `…@zona=4` | como paso 1 | 3 |

Qué se ve y cómo se firma: `GUION-BANCO.md` y `ejemplos/update-zona-3-0-0/LEEME.md`.
Aviso de código: el `.pkmod` lleva `mod.dll`; Recompia lo marca `[new code]` y,
si hay código activo sin permiso, **retiene todos los mods de código ese
arranque** (`refs/recompia/runtime/src/mods/modtopia_host.cpp`: `code_held`;
`refs/recompia/launcher/src-tauri/src/mods.rs`: `trust_mod` escribe
`mods/.modtopia/known-code.toml`). Edu acepta el permiso en la página de Mods del
lanzador al activarlo.

---

## 4. Composición — `ejemplos/compuesto-merge-3-0-0`

Estado de `merge`: `pokopia/mod/merge.py` (en HEAD `cc0b8a7`) compone `edits`,
`text` y `files` (+ `merged_from`) y **se niega** a descartar secciones:
`SECCIONES_NO_COMPONIBLES` (`text_ops`, `load`, `include`, `token_context`,
`config.json`/`i18n`, `edit_image`/`edit_map`, `aoc`, `migrate_ids`, `add`/`copy`)
→ `merge.<seccion>`; celdas F19 (`contract`/`[[set]]`/`[[add]]`) → `merge.f19`;
colisión de celdas → `merge.conflict`; `doctor`/`container` → `merge.container_md5`;
documentado en `docs/MOD-FORMAT.md` §4 (tabla y guardas, l. 374-400 y 818).

Demo propia (piezas kit-nativas, sin `contract`, con las celdas del hueco 1):

- `pieza-nombre/mod.toml`: `#1097` fila 64 `+34 u16` 2282 → 2962 + 4 `[[text]]`
  `#4919` id 2965 slots 0/2/3/5.
- `pieza-desc/mod.toml`: `#4910` id 2962 slot 0 → «Descripción de prueba 2».

Resultado real de las herramientas (`evidencia/compuesto-*.txt`):

```text
$ pkp.py mod merge .../pieza-nombre .../pieza-desc -o build/t_c8258cdd/compuesto \
      --name compuesto-merge-3-0-0 --container <romfs 3.0.0>
merge OK: compuesto-merge-3-0-0 (1 ediciones, 5 textos)   rc=0
```

`compuesto/mod.toml` sha256 `b73e104cdd2cb5ff5383855460bac514dcf02a7a1b337ecd3ea72f8296c580e4`;
compilado a `build/t_c8258cdd/pkmod/compuesto-merge-3-0-0-0.1.0.pkmod` sha256
`efdebdf031bd0e524b44ab786c6dea26e9e1afde6e1f04fb9ec41e84f569ca8f`
(150 271 457 B; `payload/LD_C0_R.BIN` 281570048 B, `payload/LI_C0_R.IDX` 412704 B;
6 ediciones en tablas `#1097`, `#4910`, `#4919`; sin código). Reproducible: dos
compilaciones, mismo sha (`evidencia/reproducibilidad.txt`).

Guardas verificadas contra ejemplos del repo (rc=1, no descarta nada):

| par | error |
|---|---|
| pieza + mod temporal con `[[text_ops]]` | `declara text_ops: merge no compone esa seccion y no la descarta en silencio (componerla es M8)` |
| pieza + `ejemplos/update-zona-3-0-0` (`contract`/`token_context`) | `declara celdas (F19): componerlas entre mods es M8…` |
| pieza + `ejemplos/objeto-nuevo-3-0-0` (`add`/`copy`) | `declara add/copy: la composicion de filas nuevas no esta definida en F19-C3 (hito M8)…` |

Nota: el banco único de 3.0.0 sigue componiéndose **en origen** con
`tools/banco_unico/componer.py` (sus piezas llevan `romfs[]`, que `merge` no
acepta: `merge.romfs`, `docs/MOD-FORMAT.md:818`); esta demo es la vía `merge`
para mods sin `romfs`.

Predicción: hueco 1 (id 64) → «Baya de prueba 2»/«Bayas de prueba 2» y Detalle
«Descripción de prueba 2»; el nombre y sus 4 slots vienen de la pieza 1 y la
descripción de la pieza 2; el resto de la bolsa igual. Comparte celdas con
`ejemplos/banco-lote-3.0.0` (R2): no instalar juntos. Qué se ve y cómo firmar:
`GUION-BANCO.md`.

---

## 5. Validación en frío (evidencia literal en `evidencia/`)

| comando | resultado | fichero |
|---|---|---|
| `mod validate ejemplos/update-zona-3-0-0 --container <romfs>` | `OK (0 errores, 0 avisos)` | `update-validate-apply-try.txt` |
| `mod apply ejemplos/update-zona-3-0-0 --dry-run` | OK; `when` da APLICA a los 4 textos de zona 4 y NO APLICA a los 4 de zona 12; `#1097` 2 B y `#4919` slots 17772/17774/17775/17777 (14/15 B); `dry-run: no se ha escrito nada` | idem |
| `mod try ejemplos/update-zona-3-0-0 --seco` | OK; instalaria `mods/demo-update-zona-0.1.0.pkmod` | idem |
| `mod validate demo-update-zona…pkmod` | `OK (0 errores, 0 avisos)` (2 ficheros de overlay: plan + dll) | `update-pkmod.txt` |
| `mod doctor demo-update-zona…pkmod` | `sano (0 fallo(s), 0 aviso(s))` | idem |
| `mod try demo-update-zona…pkmod --seco` | OK | idem |
| `mod merge pieza-nombre pieza-desc` | `merge OK: compuesto-merge-3-0-0 (1 ediciones, 5 textos)` | `compuesto-merge-validate-apply-try.txt` |
| `mod validate build/t_c8258cdd/compuesto --container` | `OK (0 errores, 0 avisos)` | idem |
| `mod apply …/compuesto --dry-run` | OK: `#1097` 2 B, `#4910` slot 2962 0→24 B, `#4919` slots 17766/17768/17769/17771 | idem |
| `mod try …/compuesto --seco` | OK | idem |
| `mod compile …/compuesto` | OK, `6 ediciones`, `#1097`, `#4910`, `#4919` | idem |
| `mod validate` / `doctor` / `try --seco` pkmod compuesto | OK / sano / OK | `compuesto-pkmod.txt` |
| `prediccion_update.py` (C vs Python) | `coincide … OK` | `prediccion-update.txt` |
| `tools/check_repo.py` | 4 problemas, todos `tests/test_mixtapes_*` (otra tarjeta); los 2 que había metido en mis LEEME.md corregidos | `check-repo.txt` |

---

## 6. Suites

Runner: `C:/Users/eduar/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe`
(3.11.16, pytest 9.2.0), `PKP_ROMFS=<romfs 3.0.0>`, `basetemp` y `TMP` en
`scratch` del worker. Resumen en `evidencia/suites-resumen.txt`; logs completos
en `build/t_c8258cdd/suite-actual.txt` y `build/t_c8258cdd/suite-HEAD.txt`.

- Dirigidas: `tests/test_mod_update_runtime.py tests/test_mod_merge.py` →
  **39 passed**; con `tests/test_mod_validate.py` → 72 passed, 2 skipped
  (`evidencia/tests.txt`, repetidas tras el último cambio de fuente).
- Suite completa, **árbol de trabajo** (compartido, `cc0b8a7` + cambios sin
  commitear de varias tarjetas): **16 failed, 1171 passed, 59 skipped** (200 s).
- Suite completa, **base limpia** (worktree detached en `cc0b8a7`, copiados
  `vendor/` y `fixtures/`): **3 failed, 1051 passed, 57 skipped** (214 s).

Los 3 fallos de la base son de entorno: `tests/test_mod_try.py` (3) aborta con
`ERROR: Recompia o el juego estan en marcha (recompia.exe)` — Recompia está
abierto en el PC durante la medición. Los 13 fallos extra del árbol de trabajo
son de cambios sin commitear **de otras tarjetas**:

| fallos | causa observada |
|---|---|
| `test_check_repo` (2) | rutas absolutas con letra de unidad en `tests/test_mixtapes_biblioteca.py:25`, `test_mixtapes_iconos.py:14,15`, `test_mixtapes_ui.py:289` |
| `test_mixtapes_iconos` (2), `test_mixtapes_ui` (1) | tarjeta de mixtapes |
| `test_mod_compile_payload` (3), `test_mod_compiled_package` (3) | `f21.set.table: la tabla #1097 no está en el índice del kit` en fixtures con `contract`/`[[set]]`; viene de cambios ajenos en `pokopia/tables/registry.py`, `pokopia/mod/manifest.py` y esos tests (a HEAD pasan) |
| `test_paridad_k_editarea::test_bc6h_con_helper_se_edita_y_relee` (1) | tarjeta de edición BC6H/edit_image |
| `test_shinificar_regresion::test_tabla_anatomica_rgb_en_rango…` (1) | `tools/modelos/shinificar.py`, tarjeta de Gyarados |

Ninguno de esos fallos toca `update_runtime`, `merge` ni los ficheros de esta
tarjeta; los 17 tests nuevos están dentro de los 1171 passed.

---

## 7. Límites, avisos y cosas no verificadas

- **Sin firmar por Edu**: el ✅ de la fila 14 depende de que en el banco se vea
  el cambio de nombre al cambiar de zona. No he instalado ni lanzado el juego.
- **`known-code.toml`**: el texto exacto del aviso del lanzador no está en los
  refs (solo la lógica `mods.rs`/`modtopia_host.cpp`); el guion describe lo que
  hace el lanzador (pedir permiso y escribir `mods/.modtopia/known-code.toml`).
- **Alcance del runtime**: base 3.0.0; solo nombres de `#4919` (`[[text]]` con
  `when` + `update`); fuentes `area`/`clock`/`day`; `day` es contador del
  runtime; solo escribe si el largo vivo coincide con el plan y cabe el texto.
- **`pkp mod merge` no compone todavía**: `text_ops`, `load`, `include`,
  `token_context`, `edit_image`/`edit_map`, `aoc`, `migrate_ids`, `add`/`copy`,
  F19 (`contract`/`[[set]]`), `ConfigSchema`, `config.json`/`i18n`, ni mods con
  `romfs[]`. Se niega con `merge.<seccion>`/`merge.f19`/`merge.romfs`; no
  descarta en silencio. Componerlas es M8.
- **Árbol compartido**: `pokopia/mod/compile_payload.py` y `docs/MOD-FORMAT.md`
  llevan cambios de esta tarjeta y de otras sin commitear; el worktree
  `t_af82d719` está en otra rama. `build/` no viaja en la release; los `.pkmod`
  compilados viven ahí (150 MB cada uno).
- **`docs/`**: intactos (siguen 7 ficheros vivos). El guion va en
  `informes/t_c8258cdd/GUION-BANCO.md`.
- **Recompia abierto** durante las suites → `test_mod_try` falla por diseño
  (`recompia.exe` en marcha), igual en HEAD y en el árbol.
- **Sin texto del juego** en ejemplos ni informes (D-020); los textos son
  propios y los bloques `#4919`/`#4910` usados están vacíos en la base
  (`expect_sha256 e3b0c442…`).

---

## 8. Reproducir

```bash
cd C:/Proyectos/dev/contentreform-kit
PY=C:/Users/eduar/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe
ROM=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs
OUT=build/t_c8258cdd

# Update: demo + simulador + paquete + prediccion
$PY tools/update_runtime/build.py
$PY pkp.py mod validate ejemplos/update-zona-3-0-0 --container "$ROM"
$PY pkp.py mod compile  ejemplos/update-zona-3-0-0 --container "$ROM" -o $OUT --work build/compilados-t_c8258cdd
$PY informes/t_c8258cdd/prediccion_update.py $OUT/demo-update-zona-0.1.0.pkmod

# Composicion: merge de las dos piezas + paquete
$PY pkp.py mod merge ejemplos/compuesto-merge-3-0-0/pieza-nombre \
    ejemplos/compuesto-merge-3-0-0/pieza-desc -o $OUT/compuesto \
    --name compuesto-merge-3-0-0 --container "$ROM"
$PY pkp.py mod validate $OUT/compuesto --container "$ROM"
$PY pkp.py mod compile  $OUT/compuesto --container "$ROM" -o $OUT/pkmod --work build/compilados-t_c8258cdd

# Tests
PKP_ROMFS="$ROM" $PY -m pytest -q tests/test_mod_update_runtime.py tests/test_mod_merge.py
```

## 9. Ficheros de esta tarjeta

- Nuevos: `pokopia/mod/update_runtime.py`, `tests/test_mod_update_runtime.py`,
  `tools/update_runtime/{update_runtime.c,sim.c,build.py}`,
  `ejemplos/update-zona-3-0-0/{mod.toml,runtime.toml,LEEME.md}`,
  `ejemplos/compuesto-merge-3-0-0/{LEEME.md,pieza-nombre/mod.toml,pieza-desc/mod.toml}`,
  `informes/t_c8258cdd/{INFORME.md,GUION-BANCO.md,prediccion_update.py,evidencia/*}`.
- Modificados: `pokopia/mod/compile_payload.py` (runtime/plan/DLL en el `.pkmod`),
  `pokopia/mod/when.py` (`neq`), `docs/MOD-FORMAT.md` (§4 merge),
  `pokopia/mod/merge.py` (guardas, ya en HEAD `cc0b8a7`).
- Artefactos (en `build/`, no viajan): `build/runtime/{update_runtime.dll,update_runtime_sim.exe}`,
  `build/t_c8258cdd/demo-update-zona-0.1.0.pkmod`,
  `build/t_c8258cdd/pkmod/compuesto-merge-3-0-0-0.1.0.pkmod`,
  `build/t_c8258cdd/compuesto/mod.toml`, logs de suite.
