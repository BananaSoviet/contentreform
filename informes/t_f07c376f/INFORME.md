# t_f07c376f · Texto 3.0.0 ronda 2: hueco 0 «E prueba 2» y glifo `♪`

Fecha: 19-dic-2026 · perfil `worker` · sin commit/push · dump y save solo lectura.

**Repo de trabajo: `C:/Proyectos/dev/contentreform-kit`** (HEAD `ae968ef`, cambios sin commitear en
el árbol, igual que el resto de tarjetas de hoy). El tablero se llama `pokopia-tools`, pero
`C:/Proyectos/dev/pokopia-tools` es el repo archivado: la ronda 1 del revisor auditó ese por error.
Todo lo de este informe vive en `contentreform-kit` (rutas relativas a esa raíz).

## 1. Qué se pedía

1. **T1**: el hueco 0 (fila 63 de `#1097`) salía con el nombre «E prueba 2» en
   Recompia, con la descripción «Descripción de prueba» correcta; el hueco 1
   (fila 64) salía bien («Baya de prueba 2» / «Descripción de prueba 2»).
   Diagnosticar `#4919` (ids 2965, 2966 y 2282) y `#1097` filas 63/64.
2. **Arreglo** en el kit con test de invariante que reproduzca el caso.
3. **T3**: el sufijo `✓` no se pinta; cambiar la prueba a un glifo vanilla
   (`♪`) y documentar `✓` como ausente `[NP]` si no se puede probar la fuente.

## 2. Diagnóstico T1 — mecanismo exacto

### Modelo medido del juego (3.0.0, `#4919`, es)

Contrastado con la implementación de la comunidad: `berichan/PokoHex`
(GPL-3.0), `PokoHex.Parsing/GameItemDumper.cs:73-76`:

```
field  = 64 + nameIndex * 32
offset = field + int32[0]                 # singular; j-ésimo: field + 4*j + int32_j
```

La fórmula se verificó primero en 2.0.1a (`#4650`, `nameIndex` 4 → regalo de
Charmander; 2281 → baya atania; 2282 → baya safre) y después en 3.0.0 `#4919`:

- 4000 filas de 32 B (`64 + 32*r`), 6 punteros int32 por fila.
- 23995 chunks NUL-delimitados desde `pool_start = 128070`; la fila 0 apunta a
  los 6 B de separación `128064..128069`; las filas 1..3999 apuntan todas al
  inicio del chunk `6*(r-1)+j` (medido: 0 desalineados, 0 punteros duplicados).
- El pool está en orden de fila: el bloque de `text_id` del kit
  (`ordinal = 6*(t-4)`) es el de la fila `r = t - 3`; de ahí la convención
  `id = nameIndex + 3`. Por eso `[[text]] id 2966` escribe el bloque 17772 =
  fila 2963 (hueco 0 tras `nameIndex 2281→2963`), `id 2965` = 17766 = fila
  2962 (hueco 1 tras `2282→2962`) y `text_ops 4919.2282` = 13668 = fila 2279
  (hueco 2, `nameIndex` 2279 sin tocar). Los ids 2965/2966 del kit **no**
  chocan con los registros 2965/2966 de PokoHex (`set "papeles ..."`, filas
  2385/2386 de `#1097`): son filas distintas (2962/2963 en PokoHex).

### Fallo

`tables.shift_text_records` desplazaba los int32 con dos errores:

1. **Bloque equivocado**: recorría la fila `r` del payload pero calculaba el
   delta en el ordinal `6*(r-4)+j` (tres filas por detrás) en vez de
   `6*(r-1)+j` (el chunk al que apunta de verdad).
2. **Inclusivo en vez de exclusivo**: sumaba el delta del propio chunk; el
   puntero cae en el **inicio** del chunk, así que solo debe sumar los chunks
   anteriores.

Efecto en el artefacto antiguo (`build/t_f07c376f/copia`, BIN md5
`4fd3cada8d6176298ac0521e651214bd`, IDX md5
`d0395ccd578aa2b6e7695ed7b7552262`; evidencia `evidencia/antes_despues.txt`):

- Fila 63 → `nameIndex` 2963 → registro 2963 (campo 94944). Sus punteros
  quedaron en `337102..337107`; «Baya de prueba 2» ocupa `337096..337111`.
  Slot 0 = `e prueba 2` (10 B) — literal; slots 1..5 = ` prueba 2`,
  `prueba 2`, `rueba 2`, `ueba 2`, `eba 2`.
- Fila 64 → `nameIndex` 2962 → registro 2962: salió bien **por casualidad**
  (el ordinal usado, 17748, cae antes de los bloques nuevos → delta +72 =
  exactamente el inicio `337096` de «Baya de prueba 2»).
- Hueco 2 (registro 2279): el texto se anexó correctamente en el pool pero
  solo el slot 0 quedó bien; los slots 1..5 apuntaban dentro de la cadena.
- Daño colateral medido en el artefacto antiguo: **13 registros** con algún
  slot distinto (158, 159, 160, 161, 2279, 2280, 2281, 2282, 2962, 2963, 2964,
  2965, 2966); 3 son los declarados (2279, 2962, 2963) y 10 son colaterales.
  `#1097` referencia **12** de esos 13 registros (pristino o aplicado) desde
  **10** filas distintas: 54, 61, 63, 64, 2384, 2385, 2386, 4154, 4155, 4156
  (las filas 63 y 64 cuentan dos veces: `nameIndex` pristino 2281/2282 y
  aplicado 2963/2962) → regla 18 incumplida en el artefacto antiguo
  (`evidencia/ronda2/dano_antiguo.txt`; la cifra vieja «10 … de los que 7» de
  la ronda 1 era errónea).

## 3. Arreglo en el kit

- `pokopia/tables/registry.py::shift_text_records`: reescrito con el modelo
  medido. Traduce **por dirección**: inicio de chunk viejo → inicio del mismo
  chunk nuevo, con base vieja opcional (`old_pool_start`) para cuando el pool
  se adelanta 32 B por fila nueva. Los registros 1..count-1 se traducen; los
  punteros que no caen en inicio de chunk (fila 0, contenedores sintéticos a
  cero) quedan intactos. Docstring cita PokoHex y la fórmula.
- `pokopia/mod/apply.py`:
  - verificación `verify_plan` (`kind="text"`): comprueba los registros contra
    la traducción de punteros; con `growth` compara el tramo de registros del
    payload nuevo y modela las filas nuevas como copia de la última.
  - rama de id nuevo (`_apply_high_texts`): añade el desplazamiento de base
    (+32 B) que antes faltaba; la fila nueva conserva los punteros traducidos
    de la última.
- `pokopia/mod/addcopy.py::new_text_payload`: pasa `old_pool_start` (la base
  vieja) y deja la fila nueva igual a la última ya traducida.
- `tests/test_banco_lote_3_0_0_no_dano.py`: el test viejo congelaba la fórmula
  errónea (ordinal `6*(r-4)` inclusive). Sustituido por:
  - `test_los_punteros_de_cada_registro_caen_en_el_mismo_texto`: los 6 int32
    de las 4000 filas con la fórmula del juego; solo 3 registros cambian de
    texto (2279, 2962, 2963); el sufijo del hueco 2 es exactamente ` ♪` y los
    slots 1/4 quedan intactos.
  - `test_hueco_0_y_1_no_leen_la_cola_de_otro_nombre`: reproduce el caso de la
    ronda 1 (fila 63 → 2963 → «Baya de prueba»; fila 64 → 2962 → «Baya de
    prueba 2»; nunca `e prueba…`).
- `ejemplos/banco-lote-3.0.0/mod.toml` (fuente del banco; `componer.py` la lee):
  - R3 `value = "♪"` (U+266A) en las 4 celdas `text_ops`; `expect_sha256`
    sigue siendo el del bloque **pristino** (`7c697f55…f952`), que es lo que
    valida `text_ops`; el bloque resultante cambia (hash `e21c5469…7d0b8`).
  - Descripción/`why`/comentarios actualizados a `♪` y nota de glifo.

## 4. T3 — glifo

- Censo de las 18 tablas de texto declaradas de 3.0.0 (`evidencia/glifos.txt`):
  `U+2713` (`✓`) aparece **0 veces**; `U+266A` (`♪`) aparece **2842 veces**,
  repartido en las 9 tablas de nombres (p. ej. `#4919` es 464) y 0 en las 9
  de descripción. No hay ficheros de fuente en `romfs` (`LD_C0_R.BIN`,
  `LI_C0_R.IDX`, `motor_asset_re`, `movie_asset`) ni mapa de glifos localizable
  sin abrir los 12.897 payloads del contenedor.
- Conclusión: `♪` está probado en pantalla en nombres por la ronda 5 de H0
  (2.0.1a) y es el glifo dominante de los nombres vanilla; `✓` no se usa en
  ningún texto del juego. Cobertura real de la fuente para `U+2713`: `[NP]`
  (no verificada; no se ha podido abrir la fuente).
- El artefacto antiguo sí escribió `✓` en el slot 0 del hueco 2 (registro
  2279: 14 B frente a 10 B de origen); que no se pintara es consistente con
  glifo ausente. Con `♪` la cadena queda «<nombre del juego> ♪» en los 4 slots
  (delta +4 B por slot; 16 B en el bloque; `evidencia/aplicar_ejemplo.txt`).

## 5. Evidencia (comandos y salidas)

Ronda 2 (re-medido en `contentreform-kit` el 19-dic-2026 22:42–22:49 UTC, con el árbol en
HEAD `ae968ef` + cambios sin commitear). Las salidas literales están en `evidencia/ronda2/`:

| Qué | Fichero | Salida |
| --- | --- | --- |
| `pkp.py mod validate ejemplos/banco-lote-3.0.0` contra el dump 3.0.0 | `evidencia/ronda2/validate.txt` | `resultado: OK (0 errores, 0 avisos)`, `EXIT=0` |
| `pkp.py mod apply ejemplos/banco-lote-3.0.0 --dry-run` contra el dump 3.0.0 | `evidencia/ronda2/dry_run.txt` | `#4919: 356232 -> 356372 B`, `registros de texto: ok`, `dry-run: no se ha escrito nada`, `resultado: OK` |
| `python3.11 -m pytest -q tests/test_banco_lote_3_0_0_no_dano.py` | (salida en la sesión; 22:42 UTC) | `5 passed in 15.52s` |
| Censo de glifos + offsets literales de #4919 (pristino, artefacto viejo y arreglado) | `evidencia/ronda2/diagnostico.txt` | `total U+2713=0 total U+266A=2842`; `nameIndex` pristino filas 61/63/64 = 2279/2281/2282; slot 0 del registro 2963 en el viejo: `abs=337102..337112 'e prueba 2'` frente a `'Baya de prueba 2'` en `337096..337112` |
| Antes (pristino) / artefacto viejo / arreglado | `evidencia/ronda2/antes_despues.txt` (y `evidencia/antes_despues.txt`) | hueco 0 arreglado `['Baya de prueba', '', 'Bayas de prueba', 'Baya de prueba', '', 'Bayas de prueba']`; hueco 1 `Baya de prueba 2` |
| `apply` del ejemplo sobre copia prístina (`build/t_f07c376f/copia3`): 3 registros cambiados, 0 punteros fuera de inicio de chunk | `evidencia/ronda2/aplicar_ejemplo.txt` | BIN md5 `f8bac9048787524c09e7f860bc540530`, IDX md5 `1962fd0757ba06a7b8e41b2d19068d90`; sufijo ` ♪` en 0/2/3/5, delta 16 B |
| Daño del artefacto viejo (13 registros; 12 referenciados por #1097 desde 10 filas) | `evidencia/ronda2/dano_antiguo.txt` | literal en el fichero |
| Suite 3.0.0 completa | `evidencia/ronda2/suite-3.0.0.txt` | `3 failed, 1039 passed, 54 skipped in 165.46s` |
| Suite 2.0.1a completa (copia `build/dump-2.0.1a/romfs`) | `evidencia/ronda2/suite-2.0.1a.txt` | `6 failed, 995 passed, 90 skipped, 5 errors in 86.95s` |

`ejemplos/banco-lote-3.0.0/mod.toml` (sha256 `3636ace3976f2c52dcf3b8dbe99c6c99b16b4201dff3cbeba8ab5ba0d7d05942`):
en la ronda 2 se corrige el `why` de R3 para declarar el glifo ausente como `[NP]` («✓ U+2713 no
aparece en los textos vanilla (0 usos; cobertura de la fuente [NP], no probada)») en vez de afirmar
que no se pinta; `expect_sha256` y el resto del TOML no cambian.

Las copias de `evidencia/` sin `ronda2/` son las salidas vigentes de la ronda 2 (copiadas de
`evidencia/ronda2/`); `evidencia/glifos.txt` es el censo de la ronda 1 y su resultado coincide con
`evidencia/ronda2/diagnostico.txt`. La cifra de `dano_antiguo.txt` de la ronda 1 (10 referencias /
7 filas) estaba mal: se sustituye por `evidencia/ronda2/dano_antiguo.txt` (12 referencias / 10
filas).

Sondas en `build/t_f07c376f/` (scratch ignorado por git): `probe_items.py`,
`probe_chunks.py`, `antes_despues.py`, `aplicar_ejemplo.py`, `verificar_fix.py`,
`hash_nuevo.py`, `probe_text.py`, `probe_pokohex300.py`, `ronda2_diag.py`, `ronda2_dano.py`.

### Suites (ronda 2, 19-dic-2026 22:43–22:49 UTC)

- **3.0.0** (`PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs python3.11 -m pytest -q`,
  `evidencia/ronda2/suite-3.0.0.txt`): **1039 passed, 54 skipped, 3 failed** en 165.46 s.
  Los 3 fallos son de `tests/test_mod_try.py` (`test_try_instala_en_mods_y_es_idempotente`,
  `test_uninstall_recompia_dry_run_no_toca`, `test_try_paquete_existente_se_instala`) y son
  **ambientales**: `Recompia.exe` está en marcha (PID 18124) y `pokopia/mod/recompia.py:33,194`
  rechaza tocar `mods/` con el proceso vivo (`ERROR: Recompia o el juego estan en marcha
  (recompia.exe)`). No se cierra el emulador (límite de la tarjeta / partida sin guardar).
  El número de `passed` iguala la meta (1039) y los 54 skips se mantienen; con el juego cerrado
  esos 3 pasan a verde.
- **2.0.1a** sobre copia del contenedor `build/dump-2.0.1a/romfs` (md5
  `358a672d506ce2b0399149ede64a6760` / `7e056a097f28a62f002ad961a611edf8`, iguales a la base
  2.0.1a; el hook M5 bloquea el acceso al dump 2.0.1a original):
  **995 passed, 90 skipped, 6 failed, 5 errors** en 86.95 s. Todos ambientales:
  - 3 de `test_mod_try` (Recompia en marcha, arriba);
  - 2 de `test_recetas` + 1 de `test_snd` y los 5 `ERROR` de `test_resolver_item_asset`
    por `FdataError: no hay ningun .fdata bajo .../build/dump-2.0.1a/romfs` (la copia solo
    tiene el contenedor, sin `motor_asset_re`).

## 6. Pendiente de coordinación

- **Recomponer el banco único** `build/banco-unico-3.0.0` con
  `python3.11 tools/banco_unico/componer.py` (lee la celda actualizada) y
  recompilar el `.pkmod`; la ronda 2 del banco la vuelve a probar Edu.
- `docs/GUION-BANCO-EDITDATA-3.0.0.md` describe la regla vieja («hasta el fin
  de su slot»); es doc vivo y no se ha tocado: la regla vigente es la de este
  informe (puntero al inicio del chunk `6*(r-1)+j`, delta exclusivo).
- `docs/GUION-BANCO-UNICO-3.0.0.md` y `docs/PRUEBAS-DE-EDU.md` mencionan `✓`
  en la celda R3; no se tocan por límite de la tarjeta.
- El path de `copy`/`add` con nombres reales no se ha vuelto a verificar en
  pantalla en 3.0.0; los tests sintéticos y los de contenedor pasan, y la
  verificación de punteros los cubre en memoria.

## 7. Ficheros tocados

- `pokopia/tables/registry.py`
- `pokopia/mod/apply.py`
- `pokopia/mod/addcopy.py`
- `tests/test_banco_lote_3_0_0_no_dano.py`
- `ejemplos/banco-lote-3.0.0/mod.toml`
- `informes/t_f07c376f/INFORME.md` y `informes/t_f07c376f/evidencia/*`
