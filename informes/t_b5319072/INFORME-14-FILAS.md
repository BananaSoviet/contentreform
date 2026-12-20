# Estado de las 14 filas de la 1.0 con el kit de hoy (3.0.0)

**Tarjeta:** `t_b5319072` (perfil `worker`) · **Fecha de la medición:** 2026-12-19 (UTC 20:02) [P: `date -u`]
**Repo medido:** `C:/Proyectos/dev/contentreform-kit`, rama `master`, HEAD `ae968ef134e032ae1ef0ecc53443b0119aea2764` + 33 entradas de `git status --short` a las 20:02 UTC (trabajo sin commitear de hoy, incluida la carpeta de este informe). **Aviso de árbol vivo:** a las 21:05 UTC el mismo repo tenía 34 entradas porque otra tarjeta creó `informes/t_50aebb94/` en paralelo; HEAD no cambió y ninguna de sus rutas es de este informe. Si el revisor ve más diferencias, se contrastan contra el HEAD `ae968ef`.
**Base activa:** 3.0.0 (12.897 entradas; `LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`, `pokopia/bases.py:81-97`, `docs/CENSO-3.0.0.md:3-8`).
**Naturaleza:** solo lectura. No se ha tocado el dump, ni Recompia, ni el juego. No hay commit, push ni cambios en `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md` ni en `docs/`. Único fichero nuevo: este informe.

> **Contenido:** no se escribe ningún texto del juego. Tablas, ids, offsets y hashes; los ejemplos citados son de `ejemplos/` del kit (valores propios).

---

## 0. Vara y estado de partida

- Vara de las 14 filas: `C:/Proyectos/dev/hermes-transicion/ESPEC-PARIDAD-CP-POKOPIA-2026-12-17.md` §B15 (medida 17-dic). ✅ = **un modder la usa y se ve en Recompia** (`CANON.md` §1.0: «Una fila es ✅ cuando un modder la usa y se ve en Recompia»).
- Regla de conteo: solo cuentan las firmas de Recompia desde el 23-nov; las firmas del port nativo antiguo (M4, H0) no son trofeos (`docs/PRUEBAS-DE-EDU.md:478-482`).
- **Único ✅ en 3.0.0 hoy (19-dic):** dos cosas, ambas de la fila 2 (`EditData`):
  - nombre por `[[edits]]` + `[[text]]` en `#4919` — firma 19-dic 15:41 (`docs/PRUEBAS-DE-EDU.md:498-504`, `ESTADO.md:12`);
  - descripción por textpool `#4910` (fila = `nameIndex`) — visto 19-dic 17:2x (`docs/PRUEBAS-DE-EDU.md:514`, `ESTADO.md:13`).
  - En la misma sesión: nombres `#4919` = **NO** por daño colateral (shift del pool, 10.308 registros); `text_ops` R3 (Append «✓» sobre `#4919`) = **NO**. Fix `t_c64d2584` APTO con `tables.shift_text_records` y test `tests/test_banco_lote_3_0_0_no_dano.py`; **re-firma pendiente** (`docs/PRUEBAS-DE-EDU.md:508-517`).
- El resto de las 14 filas: **nada visto en el juego en 3.0.0**.

Cómo se lee el estado de cada fila:

| Símbolo | Significado |
|---|---|
| ✅ | visto en juego en Recompia con base 3.0.0 (firma de Edu registrada) |
| 🟡 | código en el kit, sin ver en juego en 3.0.0 |
| 🔴 | no está (ni código ni capacidad) |

---

## 1. Tabla de las 14 filas con el kit de HOY

Módulos relativos a `C:/Proyectos/dev/contentreform-kit/pokopia/`.

| # | Fila (ESPEC §B15) | Código en `contentreform-kit` (módulo:línea) | Demo / ejemplo que la ejercita | Estado 3.0.0 | Qué falta para ✅ · de qué depende |
|---|---|---|---|---|---|
| 1 | `Load` | `mod/load.py:131` (`parse_loads`), `:184` (`validar_loads`), `:263` (`resolve_loads`); `mod/manifest.py:490`; `mod/apply.py:284-318` (ganador sustituye la entrada entera, con `leer(from_file)` en `:308-310`) | **ninguno** en `ejemplos/`; 12 tests en `tests/test_paridad_m_load.py` | 🟡 | Demo `.pkmod` con `[[load]]` sobre una entrada del contenedor (p. ej. una tabla de texto) + **banco** (1 arranque, Edu). Depende de **banco** y de un moddemo, no de código nuevo. Límite: `Load` y otras ediciones sobre la misma entrada se rechazan (`mod/apply.py:296-299`, `load.conflict`). |
| 2 | `EditData` (`edits`, `text`, `add`, `copy`) | `mod/apply.py:252` (`make_plan`), `:344` (C3 `add`/`copy`), `:410` (texto); `mod/addcopy.py`; `mod/apply.py:88` (`_apply_high_texts`); specs `tables/registry.py:150-163` (`#1097` `+34 u16 nameIndex`, `+16`, etc.), `:165-181` (descripciones textpool `#4905-#4913`) y `:182-195` (nombres `#4914-#4922`) | `ejemplos/editdata-nombre-es` (**✅** 19-dic 15:41); `ejemplos/banco-lote-3.0.0` (**✅** descripción 17:2x; nombres `#4919` NO y `text_ops` R3 NO, fix `t_c64d2584` con re-firma pendiente); otros ejemplos re-baselinados a 3.0.0 sin banco: `a1-texto-hueco0`, `a2-nameindex-hueco0`, `b3-texto-nuevo`, `editar-fila`, `editar-texto`, `escribir-fila`, `renombrar-texto`, `m3-add-copy` (su `mod.json` declara `game.version = "3.0.0"` y md5 3.0.0; ninguno firmado en 3.0.0) | ✅ (por `[[edits]]`+`[[text]]`; `banco-lote-3-0-0` re-firma pendiente) | Para **fila completa**: re-firma del banco con el fix (`t_c64d2584`) = **banco** (1 arranque, ya compilado, sha `a0938a7a33c5…`, arranca hasta el título). `add`/`copy` (fila nueva con texto propio, `addcopy.py`) siguen **🟡 sin ver** en 3.0.0: pide demo + banco. Un campo distinto de `nameIndex` no tiene nombre demostrado (`SPEC-ITEM-ROW.md`, `registry.py:150-163`). |
| 3 | `EditImage` | `mod/area_edit.py:172` (`parse_image_patches`), `:366` (`apply_image_patch`), `:316` (`composite_rgba`); `mod/apply.py:516-534`; `textures.py:176-200` (`encode_rgba`, rama `0x65` en `:183`) | **ninguno** en `ejemplos/`; `tests/test_paridad_k_editarea.py` (6) y `test_paridad_l_integracion.py` (1) | 🟡 | Demo + **banco**. Dos límites de código (no de banco): (a) `edit_image.target` es **una entrada del contenedor** (`apply.py:517-525` lee `buffers[patch.target]`): de las 17.905 texturas del dump, solo 70 entradas GT1G están en el contenedor; los 16.332 g1t de `.fdata` no se direccionan por esta vía (`docs/CENSO-3.0.0.md:373`); (b) BC6H rechazado en `area_edit.py:377-378` (ver §2). Tampoco hay sección de `edit_image`/`edit_map` en `docs/MOD-FORMAT.md` (solo mención en `:1078`). Sin extensión: solo mip 0, sin reescalado (`ESPEC` §B17.5). |
| 4 | `EditMap` | **Parcial**: `mod/area_edit.py:106` (`MapProperty`), `:213` (`parse_map_patches`), `:411` (`property_offset`), `:422` (`apply_map_patch`); `mod/apply.py:495-514`; `mod/manifest.py:280`. **No está**: `mapgrid.py`, `editmap_save.py` (ausentes del árbol: `find pokopia -name 'mapgrid.py' -o -name 'editmap_save.py'` → vacío). | **ninguno**; `tests/test_paridad_k_editarea.py:157,175` (parsea propiedades y rechaza áreas) | 🟡 (solo propiedades de tablas medidas) · **🔴** para áreas de mapa y guardado | Para ✅ de la fila como la define CP (`FromArea`/`ToArea` por tiles sobre mapa): **código que no está** (portar `mapgrid.py`/`editmap_save.py` desde `paridad/p-cp` del repo viejo, `ESPEC` §B15 y §B17.2) + medir geometría de mapa + **banco**. Hoy `FromArea`/`ToArea`/`PatchMode` sobre `[[edit_map]]` se **rechazan al cargar** con «geometria de mapa» (`area_edit.py:1-23`, `test_paridad_k_editarea.py:175-188`); `g1s` no es un mapa (`g1s.py:15`). Lo que sí se puede hacer hoy: `properties[]` sobre filas de tablas con spec (`#1097`, `#44`, `#45`, `#46`, `#47`, `#48`, `registry.py:120-163`). |
| 5 | `Include` | `mod/include.py:212` (`expand_includes`), `:321` (`validar_when`), `:99` (`sustituir`), `:189` (`_lee_json`); `mod/manifest.py:452` | **ninguno** en `ejemplos/`; `tests/test_paridad_g_include.py` (8) | 🟡 | Demo + **banco**. Incluye: `Changes` en JSON, includes anidados, herencia de `When`/`LocalTokens`, corte de ciclos y de rutas fuera del pack. |
| 6 | Tokens y condiciones | `mod/when.py:191` (`parse_tokens`), `:289` (`parse_context`), `:343` (`parse_aliases`), `:1001` (`parse_when`), `:1122` (`evaluate`), `:1140` (`effective`); `mod/include.py:41-42,99-117` (sustitución de `{{Token}}`); `mod/manifest.py:461-470`; `mod/apply.py:815-826` | **ninguno**; `tests/test_mod_when.py` (7), `tests/test_mod_paridad_i_tokens.py` (13), `tests/test_mod_lote_c_config_i18n.py` (11) | 🟡 | Demo + **banco**. Sin valores de partida propios: los tokens de contexto (tiempo/clima/relaciones) los **declara el pack** (`when.py:1-23`; `ESPEC` §B17.7); `Random` con semilla. |
| 7 | Player config (`ConfigSchema`) | `mod/config_i18n.py:163` (`parse_schema`), `:270` (`load_settings`), `:83-145` (`PackSettings`), `:367` (`check_tokens`); `mod/manifest.py:463-501`; `mod/apply.py:106-120,458-460` (resuelve el valor del jugador al aplicar); `mod/overlay.py:630-639` (empaqueta `config.json`) | **ninguno**; `tests/test_mod_lote_c_config_i18n.py` (11: default, config.json, clave desconocida, token sin declarar) | 🟡 | Demo + **banco** (el `config.json` viaja en el `.pkmod`; el kit lo aplica al compilar, no hay UI de GMCM — `ESPEC` §B16). |
| 8 | Translations (`i18n` + 9 idiomas) | `mod/config_i18n.py:100` (`translate`), `:109` (`resolve`), `:56` (`IDIOMAS`); `mod/overlay.py:633-639` (carpeta `i18n/` al paquete); 9 tablas: `tables/registry.py:67` (`NAMES_LANGS`), `:171-181` (desc `#4905-#4913`), `:182-195` (nombres `#4914-#4922`); `bases.py:89` (`text_desc_start=4905`, `text_names_start=4914`, `text_count=4000`) | **ninguno en 3.0.0**. Referencia del port nativo (no cuenta para Recompia): disco A6 con nombre en las 9 tablas (`docs/PRUEBAS-DE-EDU.md:263-264`). `editdata-nombre-es` escribe **un** idioma (es). | 🟡 | Demo en 3.0.0 con texto en 9 tablas o `i18n/` + **banco**. |
| 9 | Text operations | `mod/textops.py:34` (`OPERATIONS`), `:191` (`apply_operation`), `:240` (`resolver_grupo`), `:290` (`validate_text_ops`); `mod/apply.py:205` (`resolve_text_ops`), `:852-855` (idempotencia); `mod/manifest.py:856-926,1149` | `ejemplos/banco-lote-3.0.0` R3: `[[text_ops]] Append « ✓»` sobre `#4919` id 2282 → **NO en juego** (nombres rotos, sin ✓; `docs/PRUEBAS-DE-EDU.md:512-515`). `tests/test_paridad_h_textops.py` (9) | 🟡 (código; banco NO por daño de nombres) | **Banco** tras el fix `t_c64d2584` (re-firma del banco en lote, que ya incluye R3). Hueco de código: `pkp mod compile`/`try` **rechaza un mod solo-`text_ops`** («no declara ediciones», `mod/compile_payload.py:99-104`, medido en §2.7, hallazgo A); `pkp mod apply` sí lo aplica (`cli.py:722-723`). Contrato de idempotencia propio (`ESPEC` §B17.8). |
| 10 | Trigger actions (`MigrateIds`) | `mod/migrate_ids.py:30` (`SUPPORTED_TYPES=("Items",)`), `:64` (`parse_migrate_ids`), `:137` (`migrate_payload`); `mod/manifest.py:487`; `cli.py:1222` (`pkp save migrate-ids`) | **ninguno**; `tests/test_paridad_j_migrate_ids.py` (5) | 🟡 | Solo `Items` sobre el inventario del save (`save/layout.py`, `save/items.py`); no hay motor de triggers (`migrate_ids.py:1-16`); se ejecuta a mano sobre copia del save. Para ✅ como capacidad de mod: demo sobre copia de save + **banco** (o declarar límite). `catalogue` no se migra (`ESPEC` §B17.9). |
| 11 | Custom locations (`[[aoc]]`) | `mod/aoc.py:168` (`parse_aoc`), `:280` (`archivos_del_paquete`), `:351` (`escribir_ini_copia`); `mod/manifest.py:482`; `mod/overlay.py:686-706`; `cli.py:2765` (`pkp mod aoc-ini`) | **ninguno**; `tests/test_mod_aoc.py` (10) y `test_mod_aoc_zip_slip.py` | 🟡 | Mapa nuevo vía add-on del runtime (`aoc/<id>/romfs/`, índice ≥2) + `[fs] aoc_dir` en copia del ini. Para ✅: una rejilla `STGDATnn` propia + **banco**. CP las deprecia (`ESPEC` §B17.10). |
| 12 | Troubleshooting | `mod/f21_validate.py:497` (`validate_contract`), `:593` (`doctor_paquetes`); `mod/errors.py`; `cli.py:494` (`mod validate`), `:1008` (`mod doctor`), `:690` (`mod merge`), `:605` (`mod try`), `:2749` (`uninstall`); `mod/merge.py:52` (`check_pair`) | usado en frío en todo el trabajo 3.0.0 (`pkp mod try`, `validate`, `doctor`); ejemplos `docs/MOD-FORMAT.md:450-475,701-713`; tests `test_mod_validate*.py`, `test_mod_doctor*.py`, `test_mod_merge.py` | 🟡 (fila de herramienta: se comprueba por comando, no se «ve en pantalla») | No hay validador online tipo `smapi.io/json` (`ESPEC` §B17.13). Para la vara, es ✅ cuando un modder lo usa para llevar su mod al juego: ya ocurre con `editdata-nombre-es`, pero no se ha declarado así; no pide banco. Ojo: `mod merge` tiene los fallos de la fila 14. |
| 13 | Format version (`mod_format`, `container_md5`) | `mod/manifest.py:402-407` (`mod_format=1` obligatorio), `:514-542` (`game` + `container_md5` obligatorios), `:1095-1116` (`check_container_identity` contra md5 reales); `mod/f21_validate.py:33-39` (`CONTRACT="1"`, `KNOWN_BUILDS=(2.0.1, 3.0.0)`), `:506-522`; `bases.py:81-97` | ejercitado por `ejemplos/editdata-nombre-es` (`game=["3.0.0"]`, md5 `13b92e…`/`4b20a3…`) y por todos los tests con `helpers.base_doc`; `test_bases.py`, `test_mod_validate.py` | 🟡 (aplica y se comprueba en frío; no se «ve») | Nada de código para ✅; entra con cualquier demo que declare `game`+`container_md5` (ya es obligatorio). `game.version` es declarativo; la identidad la da `container_md5`. |
| 14 | `Update` y composición | `mod/include.py:40` (`UPDATE_RATES`), `:159` (`_update`); `mod/when.py:382` (`parse_update`), `:1077` (`update_key`), `:1122-1137` (`evaluate(..., cache)`) — **`apply.py:819` llama a `evaluate` sin `cache`**; composición `mod/merge.py:52` (`check_pair`), `:107` (`compose`), `:140` (`merge_mods`); `cli.py:690` | **ninguno**; `tests/test_mod_merge.py` (6), `test_mod_paridad_i_tokens.py:215` (`Update` con cache) | 🟡 frío, con **dos fallos medidos** en composición | `Update`: solo se valida y se memoiza con `cache` en `when.evaluate`; **no hay runtime** que reevalúe al amanecer/cambio (`ESPEC` §B17.12) → no puede «verse en juego» con el kit estático. Composición: ver §2.7 (merge rechaza mods con `contract`; y con ellos fuera, pierde secciones en silencio). |

**Totales con el kit de hoy (3.0.0):** **1 fila ✅** (fila 2, y solo por `edits`+`text`; su `add`/`copy` sigue 🟡) · **12 filas 🟡** · **1 fila mixta 🟡/🔴** (fila 4: propiedades de tablas medidas en frío; áreas de mapa y guardado no están) · **0 filas ausentes por completo**. Ninguna fila además de la 2 se ha visto en el juego con 3.0.0.

---

## 2. Verificación de lo que se sabía dudoso

### 2.1 `EditMap` — ¿está en el kit? ¿dónde?

- **No es el `EditMap` de la rama `paridad/p-cp`.** `mapgrid.py` (estaba en `pokopia/save/`) y `editmap_save.py` (en `pokopia/mod/`) **no existen** en el kit:
  ```
  $ find pokopia -name 'mapgrid.py' -o -name 'editmap_save.py'        # (vacío)
  $ grep -rn -i editmap --include=*.py --include=*.md . | grep -v ^./build/
  pokopia/g1s.py:15: ...no se puede ofrecer `EditMap` desde aqui.
  pokopia/mod/area_edit.py:1:"""Lote K — `EditImage`/`EditMap` declarativos ...
  pokopia/mod/area_edit.py:5:``action-editmap.md`` (``MapProperties``, ``FromArea``/``ToArea`` por tiles).
  pokopia/mod/manifest.py:280:    maps: list[MapPatch] = ... # Lote K: EditMap
  tests/test_paridad_k_editarea.py:1:...
  ```
- **Lo que hay hoy** es `[[edit_map]]` con `properties[]`: escribir campos por `(tabla, fila, offset)` en tablas con geometría medida (`area_edit.py:106-135,411-441`; `apply.py:495-514`; test `test_pack_declarativo_se_aplica_a_copia_con_diff`).
- **Lo que no hay**: `FromArea`/`ToArea`/`PatchMode` por tiles sobre un mapa → se aceptan en el manifiesto y **se rechazan al cargar** con «geometria de mapa» (`area_edit.py:11-23`, test `test_edit_map_sin_geometria_rechaza_areas`), porque `g1s` es un shader y la colocación en el mundo no está en el contenedor (`g1s.py:1-15`).
- **Conclusión:** `EditMap` = 🟡 propiedades / 🔴 áreas y guardado de mapa (depende de código que no está: porte desde `paridad/p-cp` + medición de geometría + banco).

### 2.2 `BC6H` (`textures_bc6h.py` frente al g1t BC6H del censo 3.0.0)

- **Lo medido el 19-dic (censo, no se re-mide):** en 3.0.0 hay **23 texturas BC6H `0x65` en `.fdata`** (0,14 %), 0 en el contenedor; `encodable()` = `no`; `ENCODABLE_BC` no lo incluye (`docs/CENSO-3.0.0.md:389,398-402`). El censo dice: «`textures_bc6h` existe como módulo opcional llamado por `encode_rgba`, pero **no se ha probado un round-trip**. Cerrar: probar encode/decode BC6H con el helper disponible» (`docs/CENSO-3.0.0.md:632`). `ESTADO.md:16` anota «BC6H existe (1 g1t de Ditto)» en el mapa C10; el hash de ese g1t **no consta** en las fuentes citadas y no se ha re-medido aquí.
- **Lo que hay en el código:** `textures_bc6h.py` completo: `encode_blocks` (`:125`), `decode_blocks` (`:130`), `available()` (`:71`), `status()` (`:80`), `ENV = "PKP_BC6H_HELPER"` (`:26`), `HELPER_SHA256` fijado (`:30`). `textures.encode_rgba` despacha `0x65` a ese módulo (`textures.py:183-194`).
- **Lo que falta para que cubra el g1t:** **el helper no existe en el repo**. `git ls-files | grep -c '^vendor/'` → `0`; `vendor/bc6h_enc/harness.cpp` no está (el módulo lo referencia en el mensaje de error: `textures_bc6h.py:49-51`); `PKP_BC6H_HELPER` está vacío en este entorno. Medido:
  ```
  $ python -c "from pokopia import textures_bc6h; print(textures_bc6h.status())"
  {'available': False, 'sha256': '764cadba38017c1f59dbb0ae596d9f898d5734fac0c02c7c9a17055c40a80f0b',
   'reason': 'falta el compilador BC6H (formato 0x65): compila vendor/bc6h_enc/harness.cpp con MSVC
    y define PKP_BC6H_HELPER con la ruta del ejecutable; el binario no viaja en el wheel'}
  ```
  El test de integración se **salta** sin helper (`tests/test_bc6h_integracion.py:47-50`); solo los dos bloques sintéticos (decode) corren.
- **Y aunque el helper existiera, `EditImage` no toca BC6H hoy:** `area_edit.py:377-378` lanza `TextureEditError("BC6H (0x65): sin codificador disponible en este kit")` (test `test_bc6h_queda_documentado_como_sin_codificador`, `test_paridad_k_editarea.py:230-238`). El bloque de cabecera de `area_edit.py:11-12` afirma justamente eso.
- **Además**, el g1t BC6H del censo vive en `.fdata` (los 23 son de `.fdata`, 0 en contenedor: `docs/CENSO-3.0.0.md:389`), y `edit_image` solo direcciona entradas del contenedor (§2.5).
- **Respuesta:** `textures_bc6h.py` **está escrito pero no cubre hoy** el g1t BC6H: falta el helper compilado (y su fuente `vendor/bc6h_enc/` no está en este repo), nunca se hizo round-trip, y `area_edit` lo rechaza por diseño. Para el piloto C10 el camino es el de `docs/GUION-BANCO-SHINYDEX-GYARADOS-3.0.0.md` (reescritura de g1t DXT1 en su ranura de `.fdata`, no BC6H).

### 2.3 `Load`

`[[load]]` está entero: parseo (`load.py:131`), validación (`:184`), precedencia CP con niveles `Low/Medium/High/Exclusive` y empate a favor del primero (`:27-29,76-104,263-306`), `TargetLocale` sobre familias medidas (`:222`), `FromFile` leído con `leer` del mod (`apply.py:303-318`). El ganador sustituye la entrada completa y no se combina con otras ediciones sobre la misma entrada (`apply.py:284-299`, error `load.conflict`). **No hay demo** en `ejemplos/`; 12 tests. Lo que falta para ✅ es demo + banco.

### 2.4 `Include` / `tokens` / `when`

- `include.py` entero (212 líneas de lógica + validación): `expand_includes` (`:212`), `validar_when` (`:321`), `Include.Update` (`:40,159`), `LocalTokens` heredados (`:117-130`), ciclos cortados con `include.cycle` y rutas fuera del pack con `include.path` (`:1-23`). Enganchado en `manifest.py:452`; `mod.toml` no cambia.
- `when.py`: 14 categorías CP declarables con cita (`:51-66`), tokens de celda medida (`text` incluido, `:43`), `Query` (`:776`), `Random` determinista (`:615`), alias (`:343`), `When` por edición (`:1001`) y evaluación contra el payload **prístino** antes de validar `expect` (`apply.py:815-819`).
- Todo esto es **frío**: 8 + 7 + 13 tests, ningún ejemplo en `ejemplos/` y nada visto en juego en 3.0.0.

### 2.5 `EditImage`

Es la fila con más «sí pero»:
- Sí: composición por área `Replace`/`Overlay`/`Mask` sobre RGBA (`area_edit.py:316-349`), PNG RGBA propio (`:351`), aplicado a copia con diff y verificado (`test_paridad_k_editarea.py:190-228`).
- No: (1) **solo entradas del contenedor** (`apply.py:517-534`): 70 g1t de 17.905 viven ahí; el resto (`.fdata`) queda fuera de `edit_image` (los `.fdata` tienen su propia vía, `fdata.slot_entry`, que es la que usa el piloto C10); (2) **BC6H rechazado** (`:377-378`); (3) mip 0 sin reescalado; (4) **sin sección en `docs/MOD-FORMAT.md`**; (5) sin ejemplo en `ejemplos/`.
- El piloto C10 (Shinydex) no usaba `edit_image`: `docs/GUION-BANCO-SHINYDEX-GYARADOS-3.0.0.md:47-65,85` reescribe g1t DXT1 en su ranura de `.fdata`. Ese camino además **no arranca** con el `.fdata` reempaquetado en crudo (`docs/PRUEBAS-DE-EDU.md:521-527`, fix en `t_f6fb45e7`).

### 2.6 `config` / `i18n`

`config_i18n.py`: `ConfigSchema`/`config` (`parse_schema:163`), `config.json` del jugador (`load_settings:270`), `i18n/<lang>.json` (`translate:100`, `resolve:109`, `IDIOMAS:56`), tokens de config (`check_tokens:367`), resolución al aplicar (`apply.py:106-120,458-460`), empaquetado de `config.json` e `i18n/` como `settings_files` (`overlay.py:630-639,703`). Tests: `test_mod_lote_c_config_i18n.py` (11, uno de ellos `test_pack_i18n_sobre_las_nueve_tablas_reales`). Sin demo en `ejemplos/` y sin ver en juego en 3.0.0. La longitud de `IDIOMAS` y las 9 tablas están medidos (`registry.py:67`).

### 2.7 `text_ops` (y dos hallazgos de `merge` / `compile` medidos hoy)

- `text_ops` cubre `Append`, `Prepend`, `RemoveDelimited`, `ReplaceDelimited`, modos `First/Last/All`, `target` en las tres formas (`textops.py:34-36,118-153`), rechazo de operaciones no idempotentes (`:290-323`), y en `apply.py` se comprueba que reaplicar no escribe (`apply.py:852-855`). El único banco en 3.0.0 con `text_ops` (R3 de `banco-lote-3-0-0`) salió **NO** por el daño de nombres de `#4919`, no por `text_ops` en sí (`docs/PRUEBAS-DE-EDU.md:512-515`).
- **Hallazgo A — `pkp mod compile`/`try` rechaza mods que solo tengan `text_ops` (o `edit_image`/`edit_map`).** `compile_payload.py:99-104` cuenta solo `edits+texts+high_texts+adds+copies`. Medido con un mod de solo `text_ops` en el temporal del sistema (`$TMPDIR/merge_probe/m3`, borrado al terminar):
  ```
  $ python -c "from pokopia.mod import compile_payload as cp; cp.compilar(m3)"
  ModError : ...\m3: m3 no declara ediciones: no hay nada que compilar (para un overlay sin edits usa `pkp mod pack`)
  ```
  `pkp mod apply` sí lo aplica (`cli.py:722-723` → `apply_mod`). Consecuencia práctica: para llevar a Recompia un mod monotexto-operaciones hay que meterle además una `[[edits]]` o pasar por `apply` + repack.
- **Hallazgo B — `merge` no compone los mods del kit de hoy.** `merge_mods` rechaza cualquier mod que declare `contract` (todos los ejemplos actuales), `set`, `add` o `romfs` (`merge.py:160-183`), con «merge.f19 / merge.c3 / merge.romfs».
  ```
  $ python - <<'PY'   # merge_mods(m1, m2) con contract = "1"
  merge ok: False issues: ['[ERROR] m1@0.1.0 y m2@0.1.0 declara celdas (F19): componerlas entre mods es M8, por ahora merge no puede escribirlas sin dejar unas fuera']
  ```
- **Hallazgo C — sin `contract`, `merge` pierde secciones en silencio.** `compose()` (`merge.py:107-139`) solo copia `edits`, `text` y `files`. Medido con el mismo par de mods (m1 = 1 `[[text_ops]]` + 1 `[[text]]` de alto nivel; m2 = 1 `[[edits]]`), quitando `contract`:
  ```
  merge ok: True issues: []
  claves del doc compuesto: ['authors','description','display_name','edits','files','game','merged_from','mod_format','name','requires','text','version']
  edits: 1 | text: [] | text_ops en doc: False
  ```
  Es decir: `ok=True`, sin aviso, y **desaparecen** `text_ops`, `high_texts`, `images`, `maps`, `loads`, `includes`, `aoc`, `migrate_ids`, `ConfigSchema`, `tokens`, `token_context` y `aliases`. Lo único que sobrevive aparte de `edits`/`text`/`files` es el `when`/`update` que viaja dentro de cada `edit`/`text` (`manifest.py:120,171`). `check_pair` solo compara `edits` y `texts` (`merge.py:52-89`). Esto es un defecto de la fila 14: o `merge` para en vez de perder secciones, o las compone.

---

## 3. Evidencia reproducible (comandos literales)

```bash
cd C:/Proyectos/dev/contentreform-kit
date -u +%Y-%m-%dT%H:%M:%SZ                      # 2026-12-19T20:02:34Z
git log -1 --format='%H'                          # ae968ef134e032ae1ef0ecc53443b0119aea2764
git status --short | wc -l                        # 33 (trabajo sin commitear + este informe)
git branch --show-current                         # master
git ls-files | grep -c '^vendor/'                 # 0
```

**Inventario de módulos (la prueba de «está / no está»):**
```bash
find pokopia -name '*.py' | sort        # 68 ficheros; NO aparecen mapgrid.py ni editmap_save.py
ls pokopia/mod                          # 23 ficheros (con `__init__.py`): load, include, when, textops, migrate_ids, aoc, area_edit, config_i18n, merge, ...
grep -rn -i "editmap\|mapgrid" --include=*.py --include=*.md . | grep -v ^./build/   # 6 líneas (§2.1)
```

**Puntos de anclaje por fila (los de la tabla):**
```bash
grep -n "def parse_loads\|def resolve_loads" pokopia/mod/load.py              # 131, 263
grep -n "def expand_includes\|UPDATE_RATES =" pokopia/mod/include.py          # 212, 40
grep -n "def parse_when\|def evaluate\|def parse_tokens" pokopia/mod/when.py  # 1001, 1122, 191
grep -n "def parse_schema\|def load_settings\|def check_tokens" pokopia/mod/config_i18n.py  # 163, 270, 367
grep -n "OPERATIONS =\|def apply_operation\|def validate_text_ops" pokopia/mod/textops.py  # 34, 191, 290
grep -n "SUPPORTED_TYPES =\|def parse_migrate_ids\|def migrate_payload" pokopia/mod/migrate_ids.py  # 30, 64, 137
grep -n "def parse_aoc\|def escribir_ini_copia" pokopia/mod/aoc.py            # 168, 351
grep -n "def apply_image_patch\|def apply_map_patch\|BC6H" pokopia/mod/area_edit.py  # 366, 422, 37-38, 377-378
grep -n "def compose\|def merge_mods\|def check_pair" pokopia/mod/merge.py    # 107, 140, 52
```

**Dónde se enganchan en el pipeline:**
```bash
grep -n "expand_includes\|parse_loads\|parse_schema\|parse_aoc\|parse_migrate" pokopia/mod/manifest.py
#   452 includes | 482 aoc | 487 migrate_ids | 490 loads | 498 parse_schema
grep -n "plan.loads\|Lote K\|resolve_text_ops\|evaluate(" pokopia/mod/apply.py
#   205 resolve_text_ops | 289 loads | 494 Lote K | 819 evaluate
grep -n "declaradas = " -A 3 pokopia/mod/compile_payload.py    # 99-104 (solo edits/texts/high_texts/adds/copies)
grep -n "config.json\|i18n" pokopia/mod/overlay.py             # 630-639, 703
```

**Censo de tests por fila (presencia; no se ha ejecutado la suite en esta tarjeta):**
```bash
for f in tests/test_paridad_m_load.py tests/test_paridad_g_include.py tests/test_paridad_h_textops.py \
         tests/test_paridad_j_migrate_ids.py tests/test_paridad_k_editarea.py tests/test_paridad_l_integracion.py \
         tests/test_mod_paridad_i_tokens.py tests/test_mod_lote_c_config_i18n.py tests/test_mod_aoc.py \
         tests/test_mod_when.py tests/test_mod_merge.py tests/test_bc6h_integracion.py; do
  printf "%s %s\n" "$(grep -c '^def test_' $f)" "$f"; done
# 12 test_paridad_m_load.py | 8 test_paridad_g_include.py | 9 test_paridad_h_textops.py | 5 test_paridad_j_migrate_ids.py
# 6 test_paridad_k_editarea.py | 1 test_paridad_l_integracion.py | 13 test_mod_paridad_i_tokens.py
# 11 test_mod_lote_c_config_i18n.py | 10 test_mod_aoc.py | 7 test_mod_when.py | 6 test_mod_merge.py | 6 test_bc6h_integracion.py
```

**Ejemplos que ejercitan cada fila:**
```bash
ls ejemplos
# a1-texto-hueco0 a2-nameindex-hueco0 a7-cantidad-hueco0 b3-texto-nuevo banco-lote-3.0.0 editdata-nombre-es
# editar-fila editar-texto escribir-fila m3-add-copy renombrar-texto
grep -rln "edit_image\|edit_map\|\[\[include\]\]\|\[\[load\]\]\|migrate_ids\|ConfigSchema\|\[\[aoc\]\]\|text_ops" ejemplos/
# ejemplos/banco-lote-3.0.0/mod.toml        # solo text_ops
```

**BC6H:**
```bash
python -c "from pokopia import textures_bc6h; print(textures_bc6h.status())"   # available: False (§2.2)
```

**Base 3.0.0 — tablas de texto (leído con el kit, sin dump):**
```bash
python -c "from pokopia import tables; tables.activate('3.0.0'); print([(i, tables.get(i).kind, tables.get(i).stride, tables.get(i).count, tables.get(i).pool_start) for i in (4905,4910,4919,1097,45)])"
# 4905 textpool (8, 4000, 32064) | 4910 textpool (8, 4000, 32064) | 4919 text (32, 4000, 128070)
# 1097 records (56, 6000, None)  | 45 records (16, 4096, None)
```
Nota de contraste: `docs/CENSO-3.0.0.md:632` da las descripciones `#4905-#4913` como deuda del kit (stride 32 / pool 128.064); en el árbol de hoy `tables.get(4910)` devuelve `textpool (8, 4000, 32064)` (`registry.py:165-181`). La deuda del censo está corregida en el árbol sin commitear; el documento no se ha tocado (límite de esta tarjeta).

**Sondas de `merge`/`compile` (hallazgos A/B/C):** mods mínimos en `$TMPDIR/merge_probe/{m1,m2,m3}` (temporales, ya borrados); salidas literales en §2.7. Solo se escribió en el temporal del sistema; nada en el repo.

---

## 4. Qué hay hoy en `docs/PRUEBAS-DE-EDU.md` (relevante para las 14 filas)

- **`EditData` 3.0.0 = ✅** (19-dic 15:41): cita literal de Edu «el mod cargó correctamente y funcionó correctamente»; `.pkmod` `editdata-nombre-es-0.1.0` (150.271.465 B); `container_md5` = dump 3.0.0; bolsa con el resto de nombres intactos (`:498-504`).
- **Descripción por textpool `#4910` = SÍ** (19-dic 17:2x): R1/R2 «Descripción de prueba» / «Descripción de prueba 2» correctas; **nombres `#4919` = NO con daño colateral**; `text_ops` R3 (`Append` « ✓» sobre `#4919`) = **NO**; el APTO del revisor `t_c4ec96ba` (17:05) fue **incompleto** (no midió no-daño a los demás ids); fix `t_c64d2584` APTO (ronda 2), banco recompilado e instalado (150.271.971 B, sha `a0938a7a33c5…`), arranque hasta el título 25,85 s; **re-firma pendiente** (`:508-517`).
- **Shinydex Gyarados 3.0.0 = NO** (19-dic 19:32-19:35): el `.pkmod` de 712 MB no pasa del título; causa el `.fdata` `0x738d2a35` con 5 g1t en crudo y +3.046.784 B; arreglo en `t_f6fb45e7` (`:521-527`).
- **Regla de conteo** (23-nov): solo cuentan las firmas de Recompia; las antiguas del port nativo no son trofeos (`:478-482`). Por eso las firmas 2.0.1a (M4-es 22-nov, H0-ficha 23-nov, discos A6/B/C 15-16-nov, A1/A2/A7/B1/B3 del 12-13-nov) **no** cuentan como ✅ de ninguna fila en 3.0.0.
- `docs/MOD-FORMAT.md` documenta: `edits` (§2), `text` y `expect_sha256` (§3.1), `text_ops` (§3.2), `merge` (§4), `validate` (§6), `romfs[]` (§11), `tokens`/`when` (§13), `[[include]]` (§14), tokens avanzados y `Update` (§15), `migrate_ids` (§16), `[[load]]` (§17), `compiled_payload` (§18). **No tiene sección** para `[[edit_image]]`, `[[edit_map]]`, `[[aoc]]` ni `ConfigSchema` (solo menciones en `:947` y `:1078`).

---

## 5. Lo mínimo para el 27-dic (domingo)

Por coste y por lo que desbloquea, en este orden:

1. **Re-firma del banco en lote 3.0.0 con el fix `t_c64d2584`** (ya compilado; 1 arranque). Desbloquea: nombres `#4919` y `text_ops` R3 → deja la fila 2 completa (nombre + descripción + nombres de los demás intactos) y acerca la 9. **Depende solo de banco.**
2. **Re-firma de `EditData` en su parte `add`/`copy`** (fila nueva con texto propio en 3.0.0) si el tercer demo la usa: 1 demo `.pkmod` (`ejemplos/m3-add-copy` ya declara 3.0.0, sin banco) + 1 arranque.
3. **`EditImage` con lo que ya hay**: demo `[[edit_image]]` sobre una de las 70 entradas GT1G del contenedor (no `.fdata`, no BC6H), + 1 arranque. Cierra 🟡→✅ de la fila 3 con su límite escrito. Antes o a la vez: **añadir la sección a `docs/MOD-FORMAT.md`** y corregir el `compile` para que no rechace un mod solo-`edit_image` (hallazgo A).
4. **Fila 14 mínima honesta**: (a) hacer que `merge` **pare** ante secciones que no compone (`merge.py:107`), o componerlas — hoy pierde `text_ops`/`high_texts`/etc. en silencio con `ok=True`; (b) declarar `Update` como límite sin runtime en lugar de prometerlo; (c) un demo de composición de dos mods de esta base es imposible mientras `contract` bloquee `merge` (`merge.f19`): o se permite componer con `contract` (las celdas del kit ya son `edits`/`text`) o se documenta que `merge` es solo para `mod.json` legado.
5. **Tres demos publicables (1.0)**: con lo que hay, los tres candidatos que ya tocan filas ✅/🟡 son los que ya nombra `ESTADO.md:20-23` (GBSound Mixtapes H0 → desbloquea H0 + disco; Shinydex Gyarados → depende de `t_f6fb45e7`; tercero sin elegir). Cuidado con **D-020**: hoy cualquier demo que se ve en Recompia viaja como `payload/LD_C0_R.BIN` dentro del `.pkmod` (`compile_payload.py:127-135,172-180`), y **D-020 prohíbe publicar** un `.pkmod` con `LD_C0_R.BIN`/`LI_C0_R.IDX`/`.fdata` (`docs/MOD-FORMAT.md:767`). Antes del 27 hay que decidir con Edu qué se publica (payload local + guion, o buscar la vía distribuible, `ESPEC` §B17.14).
6. **Fila 12 y 13**: declararlas ✅ por uso (un modder las usa para llevar su mod a Recompia; `editdata-nombre-es` ya lo hizo) o dejarlas 🟡 con nota. No piden banco ni código.

## 6. Lo que NO llega al 27-dic

- **`EditMap` con áreas de mapa y guardado** (fila 4, 🔴): exige portar `mapgrid.py`/`editmap_save.py` desde `paridad/p-cp`, medir geometría de mapa y banco. Fuera de plazo.
- **`Update` visto en juego** (fila 14): el kit no tiene runtime; solo se valida y se memoiza con `cache` en `when.evaluate`. No puede cerrarse sin un runtime que reevalúe (no es trabajo del kit).
- **`MigrateIds` con triggers** (fila 10): solo `Items` del inventario y a mano sobre copia del save; sin motor de triggers.
- **Custom locations en juego** (fila 11): exige una rejilla `STGDATnn` propia y `[fs] aoc_dir`; demo posible pero no está empezada y el banco es caro.
- **BC6H** (fila 3): el g1t BC6H del censo sigue sin codificador utilizable — no hay helper ni `vendor/bc6h_enc/` en el repo, `available()` = False, y `area_edit` lo rechaza. Y aunque hubiera helper, ese g1t está en `.fdata`, fuera de `edit_image`.
- **`EditImage` sobre g1t de `.fdata`** (los 16.332): el `edit_image` del kit solo direcciona entradas del contenedor. La vía `.fdata` es otro camino (el del piloto C10) y es el que está roto en `t_f6fb45e7`.
- **`[[include]]`, `[[when]]`/tokens, `config`/`i18n`, `[[load]]` vistos en juego**: código completo y probado en frío, pero sin demo ni arranque en 3.0.0. Entran solo si hay banco para ellos; cada uno pide su demo y su arranque.
- **Vía distribuible sin contenedor**: no existe todavía (D-020, `ESPEC` §B17.14).

---

## 7. Cómo se refuta cada afirmación (para el revisor)

| Afirmación | Comando / fichero que la tumba |
|---|---|
| `mapgrid.py` y `editmap_save.py` no están en el kit | `find pokopia -name 'mapgrid.py' -o -name 'editmap_save.py'` (si devuelve algo, es falso) |
| `EditMap` rechaza `FromArea`/`ToArea` | `pytest tests/test_paridad_k_editarea.py::test_edit_map_sin_geometria_rechaza_areas` o `sed -n '11,23p' pokopia/mod/area_edit.py` |
| BC6H no tiene helper utilizable | `python -c "from pokopia import textures_bc6h; print(textures_bc6h.status())"`; `git ls-files vendor` |
| `edit_image` rechaza BC6H | `sed -n '375,379p' pokopia/mod/area_edit.py`; `test_bc6h_queda_documentado_como_sin_codificador` |
| `edit_image` solo direcciona el contenedor | `sed -n '516,534p' pokopia/mod/apply.py` (lee `buffers[patch.target]`); `docs/CENSO-3.0.0.md:373` (70 GT1G en contenedor de 17.905) |
| `compile`/`try` rechaza un mod solo-`text_ops` | `sed -n '99,104p' pokopia/mod/compile_payload.py`; reproducir §2.7 con un `mod.toml` de solo `[[text_ops]]` |
| `merge` rechaza mods con `contract` | `pytest tests/test_mod_merge.py` (no cubre `contract`); crear dos `mod.toml` con `contract = "1"` y correr `merge_mods` (§2.7) |
| `merge` pierde `text_ops`/`high_texts` en silencio | `sed -n '107,139p' pokopia/mod/merge.py` (`compose` solo copia `edits`, `text`, `files`) |
| Solo hay 2 cosas vistas en juego en 3.0.0 | `sed -n '496,527p' docs/PRUEBAS-DE-EDU.md` |
| `Update` no se usa con `cache` en `apply` | `grep -n "evaluate(" pokopia/mod/apply.py` → línea 819 sin `cache` |
| La tabla de descripciones ya está corregida en el árbol | `python -c "from pokopia import tables; tables.activate('3.0.0'); print(tables.get(4910))"` → `textpool (8, 4000, 32064)`; contrastar con `docs/CENSO-3.0.0.md:632` |

## Cómo se deshace

Borrar `informes/t_b5319072/` (`rm -rf informes/t_b5319072`) y, si se limpió a mano, `$TMPDIR/merge_probe` (temporal del sistema). No hay commit, push, ni cambio en código, dump, save, Recompia ni documento del repo.
