# t_540631d4 · Censo 3.0.0 · resto sin lector: lectores nuevos (3.524 / 35.694.306 B)

Sello: 23-dic-2026. Dump 3.0.0 solo lectura (`LD_C0_R.BIN` md5 `13b92e73…`, `LI_C0_R.IDX` md5 `4b20a316…`).
Reproducir (31 s, solo lectura): `py "-V:Astral\CPython3.11.15" informes/t_540631d4/probe_final.py`.

## Resultado

- Punto de partida (`t_f243f319`): 3.524 entradas / 35.694.306 B sin lector = 5,98 % de las 596.596.454 B no identificadas.
- **Lectores nuevos: 2.483 entradas / 31.837.822 B = 5,34 %.** Censo: **con lector 6.984 / 586.726.090 B (98,35 %)**; **sin lector 1.041 / 3.856.484 B (0,65 %)**; records64 2.454 / 6.013.880 B (1,01 %) fuera de ambas; cuadra: 586.726.090 + 3.856.484 + 6.013.880 = 596.596.454 [P: `out/censo-final.json`].
- Round-trip `parse` + `reconstruir` idéntico al payload original: **2.483 / 2.483** [P: `out/lecturas-nuevas.csv`].

| lector nuevo | qué es (geometría medida) | entradas | bytes | test |
|---|---|---|---|---|
| `pokopia/tables/indice6.py` | `u32` cabecera `(ver<<16)\|c1`; `c1` filas de 10 B `(u8,u8,u16,u32,u16)`; índice de `k` `u32` crecientes que acaba en `M`; `M` filas de 6 B `(u16,u16,u16)`; `n = 4+10·c1+4·k+6·M`; c1 0..2.611, k 2..10.001, M 1..75.212; 367 familias (292 de la clase `0x0001xxxx`) | 800 | 28.410.202 | `tests/test_indice6.py` |
| `pokopia/tables/tabla33.py` | 64 B (`u32 51` + 60 ceros) + 510 `u32` (1.072..2.080; `arr[0]=2.040` en 437/437, `arr[-1]`=pool en 329/437) + pool UTF-8 tras NUL hasta el byte final exacto (510..517 cadenas; 223.865, 38 distintas) | 437 | 1.392.024 | `tests/test_tabla33.py` |
| `pokopia/tables/registro14.py` | 4.200 B = 300 filas de 7 `i16`; 96,3 % ceros; col0 0..569, cols 1-6 −259..460; `max\|i16\| ≤ 600` | 437 | 1.835.400 | `tests/test_registro14.py` |
| `pokopia/tables/ficha9.py` | cabecera 9 B (`c = u16@+7`, bytes +4/+6/+8 a cero) + `c` filas de 8 B `(4 u8, u32)` con la `u32` creciente 0..99; `n = 9+8·c`; c 0..45 | 808 | 18.560 | `tests/test_ficha9.py` |
| `pokopia/tables/dvs1000.py` | `_DVS1000` + `u32 n` + `u32 0` + `n` registros de 20 B `(4 f32, u32)`; `#6213`, n 9.081; f0..f2 ∈ [−1,1], f3 ∈ [3,1; 10,8] | 1 | 181.636 | `tests/test_dvs1000.py` |

Semántica de todos los campos: **[NP]** (sin consumidor en el binario ni traza de ejecución). No se copia texto ni asset del juego: solo cifras, offsets, magics y hashes.

## Selectividad (barrido de las 10.479 sin spec no vacías)

`tabla33` 437, `registro14` 437, `ficha9` 808, `dvs1000` 1: todas dentro del resto. `indice6` 855 = las 800 del resto + **55 `records64` de 88 B** (c1=6, k=3, M=2), ya contadas en records64, sin doble cuenta [P: `out/probe_final-out.txt`]. El criterio candidato para los arrays de float32 («filas de 4 f32 con ≥ 50 % repetidas») da 623 entradas, 619 de ellas records64: **descartado**, sin lector.

## Lo que sigue sin lector: 1.041 / 3.856.484 B en 46 familias

| familia | n | bytes | qué se ha medido | lector |
|---|---|---|---|---|
| `3SPK1000` (`#6211`) | 1 | 2.050.432 | magic + `u32` = tamaño + `u32` (20, 10, 0, 1, 116, 24, 0, …); 61,8 % ceros; 3.716 cadenas ASCII ≥6 (nombres de constantes de cbuffer, `g_RwLightShaftWork1`, `g_cbLightShaftBlurWeights`, …) → paquete tipo efecto/shader en el bloque de assets 6179–6293 | no |
| `hex:0000803e` (`#6214`) | 1 | 527.360 | 131.840 f32, 983 distintos; 32.960 filas de 4 (1.659 distintas); filas de 4 sin cabecera ni contador | no |
| `hex:e9030000` | 2 | 362.088 | 296.360 + 65.728 B | no |
| `hex:ae47e13d` (`#6215`) | 1 | 188.416 | 47.104 f32, 345 distintos; filas de 4 (`(1,1,1,0.5)` 2.269) | no |
| `hex:b1040000` | 1 | 144.240 | — | no |
| `hex:01010000` | 2 | 135.824 | — | no |
| `hex:34010000` | 1 | 46.336 | — | no |
| `ascii4:ALGB` (`#12666`) | 2 | 34.888 | `ALGB` + `u32 44` + 51×10 `u32` (2.040, 2.043, …) | no |
| `hex:bb000000` | 1 | 23.176 | — | no |
| `hex:05000000` | 37 | 22.440 | — | no |
| `hex:0d000000` | 4 | 22.420 | — | no |
| `hex:00000000` (resto) | 577 | 21.760 | 564 son el literal `00 00 00 00` (4 B, 2.256 B) + 13 de 16 a 19.504 B | no |
| 35 familias más ≤ 20.380 B | 415 | 299.524 | tablas pequeñas sin forma única | no |

## Tests

`py "-V:Astral\CPython3.11.15" run-tests.py tests/test_indice6.py tests/test_tabla33.py tests/test_ficha9.py tests/test_registro14.py tests/test_dvs1000.py -q` → **17 passed**.
Suite completa: 1.206 passed, 134 skipped, 4 failed; los 4 fallos vienen de ficheros ajenos sin commitear (`tests/test_mixtapes_*.py`, `tests/test_paridad_k_editarea.py`), no de este cambio.

## Límites

- Semántica de campos y uso en juego: **[NP]** en los cinco lectores; no se ha ejecutado el juego ni probado consumidor en el binario.
- Los lectores son de geometría (forma + round-trip); no interpretan ni editan contenido.
- Sin lector quedan 1.041 entradas / 0,65 % del corpus; la mayor es `3SPK1000` (53,2 % del residuo).
