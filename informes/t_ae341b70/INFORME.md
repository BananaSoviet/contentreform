# t_ae341b70 · Censo 3.0.0 · cierre del residuo sin lector (1.041 → 34 entradas)

Sello: 23-dic-2026. Dump 3.0.0 solo lectura (`LD_C0_R.BIN` md5 `13b92e73…`, `LI_C0_R.IDX` md5 `4b20a316…`).
Reproducir (2 s, solo lectura): `py "-V:Astral\CPython3.11.15" informes/t_ae341b70/probe_final.py`.

## Resultado

- Punto de partida (`t_540631d4`): 1.041 entradas / 3.856.484 B = 0,65 % de las 596.596.454 B no identificadas, en 46 familias.
- **Lectores nuevos: 1.007 entradas / 981.052 B = 0,16 %.** Censo final: **con lector 7.991 / 587.707.142 B (98,51 %)**; **sin lector 34 / 2.875.432 B (0,48 %)**; records64 2.454 / 6.013.880 B (1,01 %) fuera de ambas; cuadra: 587.707.142 + 2.875.432 + 6.013.880 = 596.596.454 [P: `out/censo-final.json`].
- Round-trip `parse` + `reconstruir` idéntico al payload original: **1.007 / 1.007** [P: `out/lecturas-ae.csv`].

| lector nuevo | qué es (geometría medida) | entradas | bytes | test |
|---|---|---|---|---|
| `pokopia/tables/tabla_offsets.py` | `u32 n` + `n` offsets (`offsets[0]=4+4n`, no decrecientes, múltiplos de 4) + `n` registros contiguos de 4 B × k (60..1.392 B; 90 longitudes; 2.698 registros); `n=0` es el literal de 4 B `00 00 00 00` (564 entradas) | 1.002 | 338.900 | `tests/test_tabla_offsets.py` |
| `pokopia/tables/registro296.py` | 64 B de cabecera (`count@+0`, `version@+4` ∈ 0..3, ceros +8..+64) + `count` filas de 296 B = 74 `u32`; `n = 64 + count·296`; `#1147` count 1001, version 3; 60,9 % ceros, 2.824 valores distintos (167 celdas no finitas leídas como f32 → no se afirma que sean flotantes) | 1 | 296.360 | `tests/test_registro296.py` |
| `pokopia/tables/pool9ptr.py` | 64 B de cabecera (`#1622`: count 1201, version 0) + 1201 filas de 40 B: 9 punteros relativos al propio campo + 1 `u32` flag; pool UTF-8 NUL contiguo; cola 4 B a cero; 10.809 cadenas (1.566 vacías, 6.503 distintas, máx. 18 B; 4.312 multibyte), pool 96.132 B, flags {0: 174, 1: 1.027} | 1 | 144.240 | `tests/test_pool9ptr.py` |
| `pokopia/tables/pool8ptr.py` | 64 B de cabecera (`#1323`: count 1001, version 0) + 1001 filas de 44 B: `u32` + 8 punteros relativos (desde +4) + 2 `u32`; pool UTF-8 NUL contiguo; cola 6 B a cero; 8.008 cadenas (7.288 vacías, 650 distintas, máx. 57 B), pool 21.614 B | 1 | 65.728 | `tests/test_pool8ptr.py` |
| `pokopia/tables/matriz264.py` | 64 B de cabecera (count 257, version 0, ceros) + 257 filas de 264 B = 66 `f32` finitos; `n = 64 + 257·264`; `#1360` y `#1703`: 16.962 f32 cada uno (2.233 y 2.162 ceros; −0,01..400.000; 93 y 155 distintos; 0 NaN/inf) | 2 | 135.824 | `tests/test_matriz264.py` |

Semántica de todos los campos y cadenas: **[NP]** (sin consumidor en el binario ni traza de ejecución). No se copia texto ni asset del juego: solo cifras, offsets, magics y hashes.

## Selectividad (barrido de las 10.479 sin spec no vacías)

`registro296` 1, `pool9ptr` 1, `pool8ptr` 1, `matriz264` 2: todas dentro del residuo, 0 fuera. `tabla_offsets` 1.004 = las 1.002 del residuo + **2 `indice6` de 436 B** (`#7847`, `#8012`), ya contadas en la columna con lector, sin doble cuenta; 0 falsos positivos fuera del bucket [P: `out/probe-final-out.txt`]. Descartado el criterio candidato «filas de 4 f32 finitos con ≥ 50 % repetidas»: 265 entradas (45 en el residuo, 220 ya clasificadas), no selectivo.

## Lo que sigue sin lector: 34 entradas / 2.875.432 B en 18 familias

| familia | n | bytes | qué se ha medido | lector |
|---|---|---|---|---|
| `3SPK1000` (`#6211`) | 1 | 2.050.432 | magic + `u32` = tamaño + cabecera (20, 10, 0, 1, 116, 24, 0, …); 61,8 % ceros; 3.577 cadenas ASCII ≥ 8 con nombres de constantes de cbuffer → paquete tipo efecto/shader del bloque 6179–6293; sin cierre de geometría | no |
| `hex:0000803e` (`#6214`) + `hex:ae47e13d` (`#6215`) | 2 | 715.776 | arrays de `f32` sin cabecera: 131.840 y 47.104 f32; 32.960 y 11.776 filas de 4 (1.659 y 871 distintas) | no |
| `ascii4:ALGB` (`#12666`, `#12668`) | 2 | 34.888 | `ALGB` + `u32 44` + 51 × 10 `u32`; forma no cerrada | no |
| `hex:00000000` (resto) | 13 | 19.504 | 10 de 1.848 B (= 33 filas × 56 B, 96 % ceros) + 3 sueltas (16, 16 y 1.888 B) | no |
| resto (14 familias) | 16 | 54.832 | `hex:0d000000` 2, `hex:17000000` 1, `hex:00000100` 2, `hex:50000000`, `hex:05000000`, `hex:70170000`, `hex:10270000`, `hex:11000100`, `hex:01000000` 2, `hex:04000000`, `hex:46000000`, `hex:2d000000`, `hex:0a000000` | no |

## Tests

`py "-V:Astral\CPython3.11.15" run-tests.py tests/test_tabla_offsets.py tests/test_registro296.py tests/test_pool9ptr.py tests/test_pool8ptr.py tests/test_matriz264.py -q` → **11 passed**.
Suite completa: 1.222 passed, 136 skipped, 4 failed; los 4 fallos son ajenos al cambio (rutas absolutas en `tests/test_mixtapes_*` sin commitear, 2 de `test_check_repo`, 1 de `test_paridad_k_editarea` por falta de `imagecodecs`).

## Límites

- Semántica de campos y cadenas: **[NP]** en los cinco lectores; no se ha ejecutado el juego ni probado consumidor en el binario.
- Los lectores son de geometría (forma + round-trip); no interpretan ni editan contenido.
- Quedan 34 entradas / 2.875.432 B (0,48 %): `3SPK1000` es 71,3 % del resto (sin cierre de geometría) y los dos arrays de f32 sin cabecera otro 24,9 %.
