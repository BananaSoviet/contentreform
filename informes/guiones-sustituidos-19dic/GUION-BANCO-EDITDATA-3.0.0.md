# Guion de banco en lote 3.0.0 — un arranque, tres filas

> **Sustituido (19-dic-2026, `t_a8976b70`):** el guion vigente es
> `docs/GUION-BANCO-UNICO-3.0.0.md` (un solo `.pkmod` con texto + H0 + Shinydex Gyarados). Este
> documento queda como referencia histórica de su capacidad.

Mod: **`banco-lote-3-0-0@0.1.0`** (carpeta `ejemplos/banco-lote-3.0.0`, base 3.0.0, Recompia 0.25.7 en
`C:/games/switch2/Recompia-0.25.5`). El id lleva guiones y no puntos porque Modtopia solo admite
`[a-z0-9_-]` (`mt_id_valid`, error literal del validador); la carpeta mantiene el nombre de la tarjeta.

Un solo mod, un solo arranque del juego y una firma por fila (tres filas, tres sí/no).

## Antes de empezar

0. **`editdata-nombre-es` está retirado**; si aún queda instalado, quítalo:
   `python pkp.py mod uninstall editdata-nombre-es --recompia C:/games/switch2/Recompia-0.25.5`
   Motivo: `mods/modtopia.toml` da prioridad al primero de `order` y el paquete de `editdata-nombre-es`
   solo trae su propia edición de `#1097`; si se queda delante puede tapar la fila R2. Este banco ya
   incluye el cambio de nombre del hueco 0 (mismo `nameIndex` 2963 y mismo texto), así que no se pierde nada.
1. **Instala el banco con `mod try`** (desde `C:/Proyectos/dev/contentreform-kit`):
   `python pkp.py mod try ejemplos/banco-lote-3.0.0 --recompia C:/games/switch2/Recompia-0.25.5`
   Para solo mirar lo que haría, sin escribir: añade `--seco`.
2. **Abre el juego**: `C:/games/switch2/Recompia-0.25.5/Recompia.exe`; si pide **Set up**, pulsa y
   espera; **Play** y entra en tu partida de un jugador
   (`save/account/020000000000000070636552484e4341/G00`: hueco 0 = id 63, hueco 1 = id 64 (10 u.),
   hueco 2 = id 61 (4 u.)).
   El juego lo enciende y lo apaga **Edu**, no el worker.
3. **Ve a la Bolsa**.
4. **Revertir**: `python pkp.py mod uninstall banco-lote-3-0-0 --recompia C:/games/switch2/Recompia-0.25.5`
   (el `.pkmod` pasa a `mods/_retirados/` y sale de `mods/modtopia.toml`); reinicia y todo vuelve.

## Qué mira Edu

En la **Bolsa**: la lista de huecos (el **nombre** de cada objeto) y, al seleccionar un hueco, su
panel de **Detalle** (donde se ve la **descripción**).

| Fila | Hueco (id) | Predicción LITERAL | Dónde se mira | Qué significa si falla |
|---|---|---|---|---|
| **R1** | hueco 0 (id 63) | El nombre dice **«Baya de prueba»** (en plural, **«Bayas de prueba»**). En el Detalle, la descripción dice exactamente **«Descripción de prueba»**. | Bolsa: nombre del hueco 0 y panel Detalle del hueco 0. | Nombre bien y descripción vieja o en blanco: el juego no lee la descripción de la fila `nameIndex` del textpool `#4910`. No cambia nada: el mod no cargó (mira `mods/modtopia.toml`, y que `editdata-nombre-es` no esté delante). |
| **R2** | hueco 1 (id 64, 10 u.) | El hueco 1 deja su nombre actual y muestra **«Baya de prueba 2»** (en plural, **«Bayas de prueba 2»**); en el Detalle, la descripción dice **«Descripción de prueba 2»**. El hueco 0 no se entera. | Bolsa: nombre del hueco 1 y panel Detalle del hueco 1. | R1 sale y R2 no: prioridad de mods (retira `editdata-nombre-es`) o mapeo del hueco 1. Nombre sí y descripción vieja: revisar la fila 2962 del textpool `#4910`. |
| **R3** | hueco 2 (id 61, 4 u.) | El nombre del hueco 2 —el mismo que ya se veía antes del mod— se ve ahora **con « ✓» pegado al final** (un espacio y un check). Su descripción no cambia. Ni el hueco 0 ni el 1 se enteran. | Bolsa: nombre del hueco 2. | Sale sin sufijo: el `[[text_ops]]` no llegó a esa celda. Sale «✓» sin espacio: revisar el delimitador. Sale dos veces « ✓ ✓»: idempotencia rota (no debería: `validate` la comprueba). |

Notas de mecanismo (para quien audite):

- **R1**: `#1097` fila 63 `+34 u16` `nameIndex` `2281 → 2963`; nombre `#4919` id 2966 (bloque vacío)
  slots 0/2/3/5; descripción `#4910` **fila 2963** (textpool de 8 B/fila; la fila es el `nameIndex`,
  no `nameIndex + 3`; fila vacía, al escribir se le pone `b = 1`).
- **R2**: `#1097` fila 64 `+34 u16` `nameIndex` `2282 → 2962`; nombre `#4919` id 2965 (bloque vacío)
  slots 0/2/3/5; descripción `#4910` **fila 2962** (vacía, `b = 1`). 2962 es libre; **2964 no sirve**:
  lo usa la fila 2384 y su texto 2967 está poblado.
- **R3**: `[[text_ops]]` `Append` de `✓` con `delimiter = " "` sobre `#4919` id 2282
  (`nameIndex` 2279 + 3) en los slots 0/2/3/5, con `expect_sha256` del bloque prístino
  `7c697f55…f952`; idempotente (una segunda pasada ve el sufijo y no escribe).
- **Nombres `#4919` y registros**: cada registro de 32 B de `#4919` guarda seis `int32`; al cambiar
  el largo de un slot, el pool se desplaza y esos `int32` se recalculan con el delta acumulado hasta
  el fin de cada slot (`tables.shift_text_records`, canon 18 §2; misma regla del banco H0 ronda 5).
  Sin eso, el resto de ids se lee en offsets viejos y sale con texto sin sentido (banco H0 ronda 3).
  El test `tests/test_banco_lote_3_0_0_no_dano.py` congela el invariante: solo cambian los ids 2282,
  2965 y 2966 y los 3.996 registros restantes siguen el delta (0 malos).
- Celdas disjuntas: `#1097` filas 63 y 64 (+34); `#4919` ids 2966, 2965 y 2282; `#4910` filas 2963 y
  2962. Ningún texto del juego aparece en este documento ni en `mod.toml` (solo longitudes, hashes e
  ids; D-020).

## Evidencia de validación (19-dic-2026)

- `python pkp.py mod validate ejemplos/banco-lote-3.0.0` → `resultado: OK (0 errores, 0 avisos)`.
- `python pkp.py mod apply ejemplos/banco-lote-3.0.0 --dry-run --container <copia 3.0.0>` → `resultado: OK`:
  `#1097` 2 tramos / 4 bytes; `#4910` 193 248 → 193 294 B (slots 2962 y 2963); `#4919`
  356 232 → 356 372 B (12 slots: 4 de R3 + 4 de R2 + 4 de R1); reempaquetado ok.
- `python pkp.py mod try ejemplos/banco-lote-3.0.0 --seco --recompia C:/games/switch2/Recompia-0.25.5` →
  validado, compilaría `build/pkmod/banco-lote-3-0-0-0.1.0.pkmod`, no escribe nada.
- Copia aplicada y releída: `#4910` con `textpool.validar = 0` problemas, solo cambian las filas 2962
  y 2963 (texto y `b`), cola de relleno intacta; `#4919` y `#1097` con los `nameIndex` 2963 y 2962.
- Salidas literales en el workspace `t_c4ec96ba/evidencia/`: `04`–`06` (medidas del dump), `07`
  (dry-run), `08` (try --seco), `09` (apply real sobre copia), `10` (relectura de la copia), `11`
  (textpool validar tras escribir).
- **Arreglo de registros (19-dic-2026, `t_c64d2584`)**: apply sobre copia pristina da
  `LD_C0_R.BIN` md5 `9f46b948c6648dde7c1e976b2c95d1b1`, `LI_C0_R.IDX` md5
  `1962fd0757ba06a7b8e41b2d19068d90`; `#4919` 356 232 → 356 372 B, solo cambian 12 slots de los ids
  2282/2965/2966 y los seis `int32` de cada registro suman el delta del pool (antes, sin el arreglo,
  BIN `44db4229d094e65dd41d3acb667f16b5`: 0 de 3.996 registros desplazados y 10.308 int32
  descuadrados). Test rojo con el código viejo (1 failed / 3 passed; 10.308 entradas de registro
  malas) y verde con el arreglo (4 passed). Evidencia en `informes/t_c64d2584/evidencia/`:
  `04`/`08` (antes/después del daño), `06`/`07` (dry-run/apply), `09` (segunda pasada), `10` (test
  verde), `11` (test rojo), `12`/`13` (suite 3.0.0 y 2.0.1a). La segunda pasada la rechaza la
  guarda `container_md5` sin escribir (md5 iguales); otra copia pristina da el mismo `#4919` byte a byte.

## Firma por fila (Edu: sí / no)

| Fila | ¿Se ve lo predicho? | Nota de Edu |
|---|---|---|
| R1 · descripción del hueco 0 |  |  |
| R2 · segundo objeto (hueco 1) |  |  |
| R3 · `text_ops` en el hueco 2 |  |  |
