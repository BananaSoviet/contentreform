# Informe `t_d88cca6a` — por qué el disco nuevo de la ronda 5 no era disco

**Causa medida: el builder r5 asignaba al disco nuevo el ordinal 0 de `#537`
(la fila 0 de `#537` es «sin disco») y filas de `#23` desde la 0 (en las listas
A/B/C de `#537` el 0 es «sin fila»).** El fallo no lo causa el icono: los dos
packs recientes de Edu (`sh2hits-0.1.0` con cabeza 3684 y `sh2hits-0.2.0` con
cabeza 3676) tienen exactamente el mismo defecto (`+39 = 0`, `#537` fila 0 y
`#23` filas 0/2/4…).

Etiquetas: **[P]** medido en el dump 3.0.0 o en los packs; **[I]** inferencia
de datos; **[H]** hipótesis; **[NP]** no probado aquí (la prueba en partida la
hace Edu).

---

## 1. La regla que cumple todo disco vanilla [P]

En las 58 filas de disco de `#1097` (las que tienen `u32@20 == 48`):

| Comprobación en `#1097` / `#537` / `#23` | Valor en vanilla 3.0.0 |
|---|---|
| `+39` (ordinal, byte alto de `u16@38`) | mínimo **1**; ningún disco con 0 |
| fila `#537[ordinal]` | no vacía para los 58 discos; la **fila 0 de `#537` es todo ceros** |
| listas A/B/C de cada fila `#537` | prefijo de filas `#23` **≥ 1**, después ceros de relleno: **0 casos** con un 0 delante de un valor no nulo (216 ceros, todos al final) |
| filas de `#23` referenciadas por discos | mínimo **126**; la fila 0 de `#23` no la usa ningún disco |

Medido con `build/t_d88cca6a/check_ords_cues.py` (salida en
`evidencia/reglas_537_23.txt`): 60 filas no vacías en `#537`, mínimo 1, la
fila 0 todo ceros, 0 listas con 0 antes de un no-cero, 0 discos con `+39 = 0`.

El propio catálogo del kit (`tools/mixtapes/inventario.py:287-289`) reconoce un
disco nuevo sólo si `ordinal in self.ord_rows`, y `ord_rows` excluye las filas
todo-ceros. Un ítem con `+39 = 0` **no entra ni en la lista de discos del
catálogo**: es coherente con que el juego no lo trate como disco [I].

## 2. Lo que hacía el builder r5 [P]

En `mods/sh2hits-0.1.0.pkmod` y `mods/sh2hits-0.2.0.pkmod` (solo lectura):

- `#1097` fila 1: bytes `+38..+39` = `06 00` → **ordinal 0**.
- `#537` fila **0**: `000006000c00020008000e0004000a001000020202000000`
  → A=`[0,6,12]`, B=`[2,8,14]`, C=`[4,10,16]`: la primera fila de cada lista
  es la **0** (en `#537` el 0 significa «sin fila») y el ordinal es la fila 0
  (todo ceros en vanilla).
- `#23` filas `0,2,4,6,8,10,12,14,16` (empiezan por 0).
- Los dos packs sólo difieren en `+26` (`14922` = cabeza 3684 en 0.1.0;
  `14914` = cabeza 3676 en 0.2.0) y en metadatos; `LI_C0_R.IDX` idéntico.
  → **el fallo es independiente del icono**: ambos usan la misma asignación 0.

Contraste con el disco H0 que sí se probó (informe `t_edf6ef56`): fila 54,
ordinal **75**, `#23` 619/620 — todo ≥ 1.

## 3. ¿Qué diferencia hay entre las cabezas propias 3684..3693 y las usadas? [P]

Ninguna diferencia funcional en los datos; sólo el número de familia `+26`:

- `#1097` filas 3674..3693: **idénticas byte a byte salvo `+26`** (y el 3748
  usado también difiere en `+32/+42`, es de otro grupo). Las 20 filas
  canónicas (poniendo `+26..+27` a 0) son iguales (`evidencia/cabezas_1097.txt`).
- Sprites `item_3674..item_3693` en la **misma tabla** `0xb4b1fe49`, mismo
  `.fdata` `motor_asset_re/KIDS_PLATFORM_OUNCE/0x00011c54.fdata`, página 1,
  mismo g1t `0xa0ce9914`; son una tira contigua de 20 iconos:
  3683 UV x `0.2969..0.332`, 3684 `0.334..0.3691`, …, 3693
  `0.668..0.7031` (`evidencia/cabezas_sprites.txt`). 3674..3683 (usadas) y
  3684..3693 (propias) son la misma clase de icono.
- `#44..#48` en las filas de cabeza: mismo patrón; `#47` sólo codifica el
  índice de la propia fila (3684→2069, 3683→2068).
- `kidsobjdb` `0x52482d03.fdata` entrada 5: 294.939 registros, 0 aciertos con
  ids de fila/cabeza/familia.
- 3694, 3695, 3700 siguen fuera del catálogo (no tienen fila de cabeza con la
  forma común / sprite): sin cambios respecto a `t_db6b111a`.

**Conclusión sobre iconos**: los 21 iconos del catálogo (11 apariencias usadas
+ 10 propios) son válidos como icono; la elección del icono sólo cambia
`+26` de la fila `#1097`. No hay dato que convierta el ítem en otro objeto. La
observación de Edu («no era disco») se explica por el ordinal/fila 0 de la
ronda 5, no por el icono [I]; confirmación en partida: Edu [NP].

## 4. Reproducir con datos (antes / después) [P]

`build/t_d88cca6a/verificar_arreglo.py` construye dos packs sin audio, uno con
apariencia vanilla (3676) y otro propio (3684), con el builder corregido
(`evidencia/verificar_arreglo.out`, `evidencia/pack_*_mod.toml`):

| Campo | antes (r5, ambos packs) | después (vanilla 3676) | después (propia 3684) |
|---|---|---|---|
| `#1097` fila 1 `+26` | 14922 / 14914 | 14914 | 14922 |
| `+38..+39` (ordinal) | `06 00` → **0** | `06 2c` → **44** | `06 2c` → **44** |
| `#537` fila | **0** (`A=[0,6,12]…`) | **44**: `[2,0,0,4,0,0,6,0,0, 1,0,0]` | igual |
| `#23` filas | 0,2,4,6,8,… | **2,4,6** | 2,4,6 |

Bytes distintos de la fila `#1097` entre el pack vanilla y el propio: **sólo
el byte 26** (`+26`). Capacidad tras el arreglo: 139 ordinales libres
(`44,45,…`), 555 filas `#23` libres (`2,4,6,…`), 1820 filas `#1097` (`1,2,…`).

## 5. Arreglo

- `tools/mixtapes/construir.py`:
  - `ords_libres` y `cue_libres` ahora empiezan en **1** (antes en 0).
  - `validar_asignacion`: rechaza `ordinal < 1` («ordinal 0 de #537 es «sin
    disco»») y fila `#23 < 1` («fila 0 de #23 es «sin fila»: en las listas de
    #537 el 0 no vale»).
  - docstrings y comentario de asignación actualizados.
- `tools/mixtapes/inventario.py` (`capacidad()`): en 3.0.0 no cuenta fila 0 de
  `#537` ni de `#23` (capacidad 139 / 555); 2.0.1a sin cambios.
- `tests/test_mixtapes_id_disco.py`: expectativas actualizadas (ordinal 44/45,
  filas `#23` ≥ 1, capacidad 555, primeros ordinales `[44,45]`, primeras filas
  `#23` `[2,4]`), y dos tests nuevos:
  `test_ordinal_0_es_sin_disco`, `test_fila_23_0_es_sin_fila`.
- `docs/GUION-BUILDER-MIXTAPES-1.0.md`: sección «Novedades: discos nuevos con
  pistas válidas» (texto de usuario) y límites 555 / 139.
- `.exe` reconstruido en `build/builder-exe-r6/` (sha256 exe
  `54256eb828804ae3bebd56a3fec79139a65a86571ef0ef5a19a54fc9398fe624`, zip
  `ea36859bbf3bd48f2ca26abebe6ac7973a151f43b0994e4d69829378b8353bd9`,
  46,7 s), `--diagnostico` OK (`evidencia/diag_r6.json`).

## 6. Pruebas

- `PKP_ROMFS=… py -3.12 -m pytest -q tests/test_mixtapes_*.py`
  → **96 passed** (`evidencia/pytest_mixtapes.txt`).
- `tests/test_check_repo.py`: 2 fallos **preexistentes** (6 rutas absolutas con
  letra de unidad en tests, ya descritos en `t_db6b111a`), ninguno de este
  cambio; los tests de mixtapes no añaden rutas absolutas.
- Suite completa (`py -3.12 -m pytest -q`): **7 failed, 1216 passed, 60
  skipped, 2 errors** en 241,97 s (`evidencia/pytest_full_resumen.txt`). Los
  fallos son ajenos a mixtapes y estaban en el árbol sucio previo:
  `test_check_repo` (2, rutas absolutas en tests), `test_check_contenido_juego`
  (marca «restos» en `tests/test_mixtapes_ui.py:258`, fichero no tocado por
  este cambio), `test_entorno` (1, intérprete declarado), `test_mod_try` (3) y
  `test_nso_pack` (2 errores). Los 96 tests de `tests/test_mixtapes_*.py`
  pasan.

## 7. Límites y pendiente

- Dump en solo lectura: md5 de `LD_C0_R.BIN` `13b92e73cb22de116762d9a838a7e4a3`
  y de `LI_C0_R.IDX` `4b20a3165d10e7eb672d527754a5e328`, iguales antes y
  después (`evidencia/md5_dump.txt`).
- Sin commit ni push; sin tocar `ESTADO.md`, `LECCIONES.md`, `CANON.md`,
  `PRUEBAS-DE-EDU.md`.
- **Pendiente de Edu**: probar en partida un pack reconstruido con el `.exe` r6
  (o el builder desde el fuente). Si con un «Icono propio» el disco entra ya en
  el reproductor/Rotom, el diagnóstico queda confirmado; si siguiera sin
  entrar, habría que retirar los 10 iconos propios del catálogo y rehacer la
  medida (no hay evidencia de datos que lo justifique ahora mismo).
- Discrepancia del enunciado: la tarjeta dice que el pack de Edu usa «la
  apariencia 3683», pero `sh2hits-0.1.0` usa 3684 y `sh2hits-0.2.0` usa 3676;
  ningún pack reciente usa 3683 (los `_retirados/sh2hits-0.1.pkmod` no se
  inspeccionaron). No cambia el diagnóstico: ambos recientes tienen ordinal 0.
