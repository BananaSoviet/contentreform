# t_65aa4734 — Paridad 🟡 lote datos/texto: filas 1, 5, 6, 7 y 8 en 3.0.0

Fecha: 2026-12-20 · Perfil: worker · Base: **3.0.0** · Dump: `C:\games\switch2\Recompia-0.25.5\nup_dump\base\romfs` (solo lectura).

## Entregable

- **Paquete:** `C:\Proyectos\dev\contentreform-kit\build\pkmod\paridad-lote-datos-3-0-0-0.1.0.pkmod`
  - tamaño: **150.325.649 B** (150,3 MB)
  - sha256: `521af1b494971ffb50443a6d1df3e0add42cb2172e653c66f83c6abdf80fdd21`
  - id/versión: `paridad-lote-datos-3-0-0@0.1.0` · base 3.0.0 · payload compilado (10 tablas distintas).
- **Fuente del mod** (carpeta, sin texto del juego salvo el payload derivado de `#4910` en `build/`): `C:\Proyectos\dev\contentreform-kit\build\t_65aa4734\mod-lote-datos\`
- **Evidencia:** `C:\Proyectos\dev\contentreform-kit\build\t_65aa4734\evidencia\` (listado al final).
- **No se ha instalado ni lanzado Recompia/juego**, ni escrito en el dump ni en el save. No hay commit/push.

## Qué hace el demo (celdas separadas)

Todos los efectos están en **huecos de la bolsa del save activo** (`save\account\020000000000000070636552484e4341\G00`), comprobados ocupados con los ids de abajo (`00-save-huecos.txt`).

| Fila | Hueco | id objeto | Fila `#1097` | id de texto | Efecto visible al aplicar |
|---|---:|---:|---:|---:|---|
| 1 `Load` | **32** | 1320 | 1320 | descripción fila 1851 | la **descripción** del objeto pasa a `Descripción Load: entrada #4910 sustituida entera (hueco 32)`; el nombre no cambia |
| 5 `Include` | **33** | 1333 | 1333 | 2351 | nombre `Include anidado: hueco 33` (include → include hijo → `LocalTokens` y `When` heredados) |
| 6 `When` A | **34** | 1515 | 1515 | 1568 | nombre `When A: fichas=6000 y version=3 (hueco 34)` (condición cierta: aplica) |
| 6 `When` B (control) | **35** | 1364 | 1364 | 2382 | **no debe cambiar**: su condición `Query {{fichas}} <> 6000` es falsa |
| 6 `When` A2 (control) | **36** | 2048 | 2048 | 1100 | **no debe cambiar**: su condición `fichas=9999` es falsa |
| 6 `When` B2 | **37** | 1528 | 1528 | 1661 | nombre `When B2: rama si no de una condicion falsa (hueco 37)` (condición `Query {{fichas}} <> 9999` cierta: aplica) |
| 7 `ConfigSchema` | **38** | 1324 | 1324 | 2281 | nombre `Objeto config: DEMO-ENCENDIDO (hueco 38)`; viene de `config.json` (`modo_demo = DEMO-ENCENDIDO`). Con el `Default` (`DEMO-APAGADO`) se leería `DEMO-APAGADO` |
| 8 `i18n` | **40** | 1681 | 1681 | 1892 | en español: `Texto i18n en español (ES; hueco 40)`; en las otras 8 tablas: `Texto i18n por defecto (8 idiomas; hueco 40)` |

Otros huecos de la bolsa no se tocan. La bolsa actual de Edu es la del `account/020000...` (modificada 19-dic 22:45); el `save/G00` de la raíz es otro perfil antiguo y no se usa.

### Guion breve de firma (lo ejecuta Edu / coordinación)

1. Instalar el `.pkmod` en el banco aislado (no lo hace este worker). Con el save activo `account/020000...`, abrir la **bolsa**.
2. Mirar los huecos **32, 33, 34, 35, 36, 37, 38 y 40**:
   - **Fila 1:** abrir detalle del hueco **32** → descripción `Descripción Load: ... (hueco 32)`. Su nombre no cambia.
   - **Fila 5:** hueco **33** → `Include anidado: hueco 33`.
   - **Fila 6:** huecos **34** y **37** cambian a sus textos `When A...` / `When B2...`; huecos **35** y **36** conservan su nombre actual (controles de condición falsa).
   - **Fila 7:** hueco **38** → `Objeto config: DEMO-ENCENDIDO (hueco 38)`.
   - **Fila 8:** con idioma español, hueco **40** → `Texto i18n en español (ES; hueco 40)`; si se cambia el idioma a cualquiera de los otros 8, debe decir `Texto i18n por defecto (8 idiomas; hueco 40)`.
3. Firmar fila a fila con lo que se vea. Si algún hueco no coincide, parar y anotar fila/hueco/texto esperado.

## Medido (evidencia)

- **Tokens de `#1097`** (fila 0): `count = 6000` en +0 y `version = 3` en +4; `#1097` queda intacto en el payload compilado. `00-save-huecos.txt`, `02-apply-dry-run.txt`, `06-verificacion-payload.txt`.
- **`Load` #4910:** payload completo de la tabla de descripciones `es` (3.0.0) guardado como `assets/load_4910_es.bin` (193.235 B, sha256 `836784120f97a51b49f5a8332c4c58cab4adda6d56d0769b8bfc13023c6124c6`). Se generó aplicando **solo** la edición de descripción de la fila 1851 sobre una copia del dump y verificando que el único cambio era `#4910`. En el payload final, la entrada `#4910` es byte a byte ese asset (`06-verificacion-payload.txt`), sin tocar otras tablas de descripciones.
- **Celdas de `#4919`** (es): solo cambian 5 slots → ids **1568** (A), **1661** (B2), **1892** (i18n es), **2281** (config), **2351** (include). **1100** y **2382** no cambian (controles). `06-verificacion-payload.txt`.
- **i18n:** las 9 tablas de nombres `#4914`–`#4922` cambian en el slot de id 1892; solo `es` lleva el texto español y las otras 8 el `default.json`. `06-verificacion-payload.txt`.
- **`config.json`:** `{"modo_demo": "DEMO-ENCENDIDO"}` viaja en el `.pkmod` y se leyó al compilar (el nombre del hueco 38 sale con `DEMO-ENCENDIDO`; sin `config.json` se usaría `DEMO-APAGADO`).
- **When en `apply --dry-run`:** `1568` cumple por `fichas=6000` y `version=3`; `1661` cumple por `Query {{fichas}} <> 9999`; `2382` no cumple por `Query {{fichas}} <> 6000`; `1100` no cumple por `fichas=9999`; `2351` (include) cumple `version=3` heredado. `02-apply-dry-run.txt`.

## Cambios en el kit necesarios para este lote

1. **`pokopia/mod/load.py`**: `TargetLocale` sobre las **descripciones** (`kind="textpool"`) se rechazaba por `load.locale` (la familia solo aceptaba `kind="text"`). Ahora `_familia` incluye `textpool` y `load.locale.match` también se aplica a descripciones. Test nuevo `test_target_locale_sobre_descripciones_textpool` en `tests/test_paridad_m_load.py`.
2. **`pokopia/mod/when.py`**: `Query ... <> ...` / `!=` evaluaba como `==` (NotEq ignorado). Corregido; aserciones añadidas en `test_query_operadores_aritmeticos_logicos_in_y_like` (`tests/test_mod_paridad_i_tokens.py`).
3. **`pokopia/mod/compile_payload.py`**: `compile` no copiaba al empaque los adjuntos que `empaquetar` relee (`[[include]]` JSON, `FromFile` de `[[load]]`, `config.json`, `i18n/*.json`): con un `[[include]]` fallaba al compilar y config/i18n se perdían del `.pkmod`. Corregido; test `test_compilado_lleva_includes_carga_config_e_i18n` (`tests/test_mod_compile_payload.py`).
4. **`pokopia/mod/config_i18n.py`, `manifest.py`, `overlay.py`**: cargar un `.pkmod` sin descomprimir no leía `config.json` ni `i18n/*.json` del ZIP (`load_settings` solo miraba carpeta), provocando `aviso: ... sin traduccion en i18n/`. Ahora `load_settings` lee ZIP, `parse_mod(settings_path=...)` y `Origen.leer_manifest()` pasan la ruta del paquete. Regresión en `test_pack_incluye_config_e_i18n_y_es_reproducible` (`tests/test_mod_lote_c_config_i18n.py`).

> Nota de árbol compartido: `pokopia/mod/compile_payload.py`, `tests/test_mod_compile_payload.py`, `apply.py` y otros ficheros tienen cambios de otras tarjetas en curso (p. ej. `fdata`/`edit_image`); este informe solo atribuye a t_65aa4734 los hunks descritos arriba. No se hizo commit.

## Validación y tests

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `pkp mod validate <carpeta> --container <dump>` | **OK (0 errores, 0 avisos)** | `01-validate-mod.txt` |
| `pkp mod validate <pkmod> --container <dump>` | **OK (0 errores, 0 avisos)** | `04-validate-pkmod.txt` |
| `pkp mod apply <carpeta> --dry-run` | **OK** (no escribe) | `02-apply-dry-run.txt` |
| `pkp mod try <carpeta> --recompia ... --seco` | **EXIT 0**, validaría/compilaría/instalaría en `mods/` (no escribe) | `03-try-seco.txt` |
| Verificación del payload del `.pkmod` | **VERIFICADO OK**: 10 tablas [4910, 4914..4922]; #4910 == asset; i18n 9 tablas; config; #1097 intacto | `06-verificacion-payload.txt` |
| Pruebas de la capa tocada | **93 passed, 1 skipped** | `08-pruebas-capa.txt` |
| Suite 3.0.0 con `PKP_ROMFS=<dump>` | **1084 passed, 57 skipped, 5 failed** | `05-suite-3.0.0.txt` |
| Suite 3.0.0 sin los ficheros ajenos en vuelo (`--ignore=test_shinificar_regresion.py` y `--deselect` del test BC6H que pide `imagecodecs`) | **1066 passed, 55 skipped, 0 failed** (pasada previa; el árbol compartido suma tests de otras tarjetas) | `05b-suite-3.0.0-sin-ajenos.txt` |
| `python tools/check_repo.py` | **OK** (192 ficheros revisados) | `07-check-repo.txt` |

Los 5 fallos de la última pasada completa son **ajenos a este lote** y no se tocaron sus ficheros: 4 en `tests/test_shinificar_regresion.py` (recetas/reglas de otra tarjeta en curso, p. ej. `conservar_boca_dientes`) y 1 en `tests/test_paridad_k_editarea.py::test_bc6h_con_helper_se_edita_y_relee` (falta el extra opcional `imagecodecs` en este intérprete). La suite filtrada por esos dos ajenos queda **0 failed** y por encima de la línea base 1038/54/0.

## Límites y notas

- No se instaló el `.pkmod` ni se lanzó Recompia/juego; la instalación y la firma son de Edu/coordinación.
- `build/` está gitignorado: el payload derivado `load_4910_es.bin` y el paquete (150 MB) no se han añadido al repo.
- `pkp mod try --seco` imprime las celdas declaradas sin resolver tokens/condiciones (texto crudo); la resolución real está en `02-apply-dry-run.txt` y `06-verificacion-payload.txt`.
- `pkp mod validate <pkmod> --no-container` da 1 aviso esperado por no comprobar el contenedor (`04b-validate-pkmod-sin-container.txt`); con `--container` da 0/0.

## Evidencia (rutas absolutas)

`C:\Proyectos\dev\contentreform-kit\build\t_65aa4734\evidencia\`
- `00-save-huecos.txt` — huecos 32–38 y 40 del save activo
- `01-validate-mod.txt` — validate de la carpeta
- `02-apply-dry-run.txt` — when y cambios planificados
- `03-try-seco.txt` — try seco completo
- `04-validate-pkmod.txt` / `04b-validate-pkmod-sin-container.txt`
- `05-suite-3.0.0.txt` / `05b-suite-3.0.0-sin-ajenos.txt`
- `06-verificacion-payload.txt` — lectura del payload compilado
- `07-check-repo.txt`
- `08-pruebas-capa.txt`

Scripts de la tarjeta (en `build/t_65aa4734/`, gitignorado): `generar.py` (solo lectura del dump; crea el mod y el asset) y `verificar.py` (comprueba el `.pkmod`).
