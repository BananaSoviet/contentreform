# t_c64d2584 — Arreglar escritura de nombres `#4919` en 3.0.0 (+ `text_ops`) y test de invariante de no-daño

Fecha: 19-dic-2026. Repo: `C:/Proyectos/dev/contentreform-kit` (master `ae968ef` + cambios sin commitear de
las tarjetas anteriores; **sin commit ni push**). Copias de trabajo, nunca el dump ni el emulador:

- dump 3.0.0 (solo lectura): `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
  (`LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`, `LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`)
- copia prístina: `build/t_c64d2584/orig/`; copia con el código viejo: `build/t_c64d2584/romfs3/`;
  copia con el arreglo: `build/t_c64d2584/romfs3b/`
- `PKP_ROMFS` desexportado al aplicar sobre la copia (si apunta a la copia, `paths.guard_writable`
  la marca protegida).

## 1. Reproducción en frío del daño (código anterior al arreglo)

`pkp mod apply ejemplos/banco-lote-3.0.0 --yes --no-backup --container build/t_c64d2584/romfs3`
termina OK (exit 0) y deja:

- `#1097` 4 bytes (2 tramos): `nameIndex` de las filas 63 y 64 (`2281→2963`, `2282→2962`).
- `#4910` 193 248 → 193 294 B: slots 2962 y 2963 (descripciones) correctos.
- `#4919` 356 232 → 356 372 B (+140): **solo** cambian 12 slots de los ids 2282 (`text_ops`), 2965 y 2966.
- md5 de la copia: BIN `44db4229d094e65dd41d3acb667f16b5`, IDX `1962fd0757ba06a7b8e41b2d19068d90`.
- **Registros de `#4919` (4.000 × 32 B, seis `int32` cada uno): 0 de 3.996 (ids 4..3999) cambian.**
  Con el pool desplazado +140 B, 10.308 `int32` quedan apuntando a los offsets viejos
  (`evidencia/04-dano-4919-antes.txt`, `evidencia/05-int32-que-son.txt`).

El check del kit **no lo detectaba**: `verify_plan` comparaba el prefijo anterior al pool
(`comp_new[:pool_start] == comp_old[:pool_start]`) y, como los registros no se tocaban, imprimía
`prefijo de texto identico: True`. Es el mismo síntoma del banco H0 ronda 3 («el resto de nombres
se han roto en texto sin sentido», 22-nov) y la misma causa: los seis `int32` del registro de 32 B
son los offsets que el juego lee dentro de la zona de texto; si el pool se mueve y ellos no, todos
los ids posteriores leen desplazados. En 2.0.1a el artefacto H0 ronda 5 (`pokopia-tools aa2c161`,
`build/t_5bd1cab3/generar_h0.py::name_rebuild`, id 131) ya había validado la regla: el `int32 j` del
registro `r` suma el delta acumulado del pool hasta el fin del slot `6*(r-4)+j`; `r < 4` (sin bloque)
no se tocan. El port al kit (`pokopia/mod/apply.py`, rama `else` de la escritura de texto) sólo
rehacía el pool (`bytes(buffers[..])[:pool_start] + new_pool`), y `text_ops` pasa por la misma rama.
`copy`/`add` (`pokopia/mod/addcopy.py::new_text_payload`) tampoco desplazaba registros.

Línea exacta del fallo (antes del arreglo, `pokopia/mod/apply.py`):
`buffers[text.table] = bytearray(bytes(buffers[text.table])[:pool_start] + new_pool)` —
conservaba la cabecera y los registros viejos y pegaba el pool nuevo.

## 2. Arreglo

- `pokopia/tables/registry.py:417` — `shift_text_records(spec, blob, old_slots, new_slots, count=None)`:
  copia `blob` y suma a cada uno de los seis `int32` del registro `r` (`TEXT_FIRST_ID <= r < count`)
  el delta acumulado del pool hasta el fin de su slot; `r < 4` y los 8 B tras los seis `int32` quedan
  intactos. `text_records_ok` (`:467`) es el predicado para la verificación.
- `pokopia/tables/__init__.py:26` — exporta `shift_text_records`.
- `pokopia/mod/apply.py:189` (`_apply_high_texts`, id existente) y `:484` (escritura `[[text]]` /
  `text_ops`) — tras mutar los slots, desplazan los registros con `shift_text_records` antes de
  recomponer el payload (el pool nuevo se pega al prefijo con registros recalculados).
- `pokopia/mod/apply.py:691` (`verify_plan`, rama `kind == "text"`) — ya no acepta el prefijo viejo:
  exige cabecera idéntica **y** que los registros sean `comp_old` + delta del pool; guarda
  `info["records_offsets_ok"]`.
- `pokopia/mod/addcopy.py:413` (`new_text_payload`) — `copy`/`add` también desplazan los registros.
- `pokopia/cli.py:768` — para tablas `kind="text"` imprime `registros de texto: ok/FALLO` en vez de
  «prefijo de texto identico» (que mentía al ser el prefijo cambiado a propósito).
- `docs/MOD-FORMAT.md` — transcripciones de `#4650` actualizadas a `registros de texto: ok` + nota de
  la regla.
- `tests/test_mod_apply.py:118` y `tests/test_paridad_h_textops.py:208` — las aserciones de
  «registros intactos» codificaban el bug; ahora fijan la regla del delta.
- `docs/GUION-BANCO-EDITDATA-3.0.0.md` — paso 0: `editdata-nombre-es` está retirado; paso 1: el banco
  se instala con `mod try`; mecanismo de registros y evidencia del arreglo.

`ejemplos/banco-lote-3.0.0/mod.toml` **no cambia**: no hay generador en el repo y sus `expect_sha256`
son del dump prístino (siguen valiendo). sha256 `25035ff6…d35fcb`; `mod validate --container
build/t_c64d2584/orig` → `OK (0 errores, 0 avisos)` (`evidencia/14-validate-despues.txt`) y el apply
de punta a punta en `evidencia/15-dryrun-final.txt` (`#4919 356232 -> 356372 B`, `registros de texto: ok`).

## 3. Medición después del arreglo

Mismo apply sobre copia prístina (`build/t_c64d2584/romfs3b`, `evidencia/07-apply-despues.txt`):

- md5 BIN `9f46b948c6648dde7c1e976b2c95d1b1`, IDX `1962fd0757ba06a7b8e41b2d19068d90` (IDX coincide con
  la copia rota porque el tamaño del payload no cambia; BIN sí).
- `#4919`: solo cambian los 12 slots de 2282/2965/2966; **0 slots fuera de esos ids**.
- Registros: 0 malos; 1.718 registros (`r` 2282..3999) cambian; deltas medidos por registro:
  r2282 `[4,4,8,12,12,16]`, r2965 `[32,32,49,65,65,82]`, r2966 `[96,96,111,125,125,140]`,
  r2967.. `[140]*6`; r4..r2281 intactos (`evidencia/08-dano-4919-despues.txt`).
- Segunda pasada sobre la copia ya parcheada: rechazada por la guarda `container_md5` (exit 1, no
  escribe; md5 antes = después, `evidencia/09-segunda-pasada.txt`). Aplicar sobre otra copia prístina
  da el mismo `#4919` byte a byte (test).

## 4. Test de invariante (rojo → verde)

Nuevo `tests/test_banco_lote_3_0_0_no_dano.py` (se salta en 2.0.1a y sin dump 3.0.0):

- `test_el_pool_sigue_siendo_parseable_y_con_los_mismos_slots`
- `test_solo_los_ids_declarados_cambian_de_texto` (exige exactamente `{2282, 2965, 2966}`, delta 140 B)
- `test_los_seis_int32_de_cada_registro_siguen_el_delta_del_pool` (recorre 4.000 registros; 1.718
  tocados; 0 malos; los 8 B tras los `int32` intactos)
- `test_segunda_pasada_no_cambia_ni_un_byte`

Rojo, con el código sin el arreglo (copia `build/t_c64d2584/rojo/`, `evidencia/11-test-invariante-rojo.txt`):

```
..F.                                                                     [100%]
E       AssertionError: 10308 entradas de registro no siguen el delta del pool (primeras: [(2282, 0, 220231, 220231, 220235), ...])
1 failed, 3 passed in 21.49s
```

Verde, con el arreglo (`evidencia/10-test-invariante-verde.txt`):

```
....                                                                     [100%]
4 passed in 18.78s
```

Reproducción al cierre (mismo código ya en el árbol): verde `evidencia/19-test-invariante-verde-repro.txt`
(`4 passed in 19.75s`), rojo `evidencia/20-test-invariante-rojo-repro.txt` (`1 failed, 3 passed in
38.00s`; 10 308 entradas de registro descuadradas con la copia `build/t_c64d2584/rojo/`).

## 5. Suite (literal)

Intérprete 3.11.15, zlib 1.3.2 (= declarada), `python run-tests.py -q` (vía
`build/t_c64d2584/suite.py`, `python3.11`, `PKP_ROMFS` por base, `-p no:cacheprovider`).
Con `Recompia.exe` ya cerrado (por Edu; el worker no cerró nada) la suite sale **0 failed** en
ambas bases:

- 3.0.0 (`evidencia/17-suite-3.0.0-sin-recompia.txt`, 191,87 s): **`1010 passed, 54 skipped`**.
  Línea base de la tarjeta 1006/54/0 + los 4 tests nuevos = 1010/54/0 exacto.
- 2.0.1a (`evidencia/18-suite-2.0.1a-sin-recompia.txt`, 191,18 s): **`1000 passed, 64 skipped`**.
  Línea base 999/59/0 + los 4 saltos del test nuevo (`pytestmark skipif` 2.0.1a) = 999/63/0; el
  `+1 passed / +1 skipped` restante lo explica la recolección: `--collect-only` da 1064 nodos en
  ambos árboles y el diff working-tree vs `git archive HEAD` (1057 nodos; `evidencia/21-collect-diff.txt`)
  muestra +4 del test nuevo, +1 de `ejemplos/banco-lote-3.0.0` (`test_ejemplos_del_repo_validan`,
  saltado en 2.0.1a) y +2 de `tests/test_modelos_g1m.py::test_las_herramientas_de_modelos_no_llevan_rutas_de_esta_maquina`
  parametrizados sobre ficheros `tools/modelos/*.py` sin seguimiento de otra tarjeta
  (`personajes.py`, `shinificar.py`). 0 failed en ambas.

Nota: las corridas previas `evidencia/12-suite-3.0.0.txt` y `13-suite-2.0.1a.txt` se hicieron con
`Recompia.exe` PID 17480 vivo y arrastraban 3 fallos ambientales de `tests/test_mod_try.py`
(`ERROR: Recompia o el juego estan en marcha (recompia.exe)`); con el proceso cerrado
`tests/test_mod_try.py` da `4 passed` y las suites completas quedan verdes (17/18).

## 6. Evidencia en `informes/t_c64d2584/evidencia/`

`01` validate antes · `02` dry-run antes · `03` apply antes (roto) · `04` daño en `#4919` antes ·
`05` qué no son los `int32` · `06` dry-run después · `07` apply después (arreglado) · `08` daño
después · `09` segunda pasada · `10` test verde · `11` test rojo · `12` suite 3.0.0 · `13` suite
2.0.1a · `14` validate del ejemplo · `15` dry-run final · `16` test_cli/apply/paridad tras CLI ·
`17` suite 3.0.0 sin Recompia (`1010 passed, 54 skipped`) · `18` suite 2.0.1a sin Recompia
(`1000 passed, 64 skipped`) · `19` test verde reproducido · `20` test rojo reproducido ·
`21` diff de recolección (`--collect-only` working tree vs `git archive HEAD`).

Scripts: `informes/t_c64d2584/probe_dano.py`, `probe_int32.py`; en `build/t_c64d2584/`:
`aplicar_fix.py`, `aplicar_fix2.py`, `aplicar_fix3.py`, `aplicar_guion.py`, `crear_rojo.py`,
`suite.py`, `run_sel.py`, `probe_zeros.py`, `probe_patron.py`, `probe_langs.py`.
