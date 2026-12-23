# t_c2b8865b — Semántica de `a` y `b` en las 17 tablas de pares (#12878–#12894): RE con datos

## Veredicto
- **`a` y `b` siguen siendo [NP]**. La tarjeta admite ese cierre: no se inventa semántica; se
  entrega la lista de descartes y la pista siguiente. Sin `TableSpec` ni campos nuevos.
- Sondas y salida literal: `informes/t_c2b8865b/sonda_{s,v,w,x,u}.py/.txt` (y `sonda_a..r` de la
  pasada 1); todo se reproduce con `python informes/t_c2b8865b/sonda_*.py` (dump en `rb`).

## Descartes nuevos de esta pasada (23-dic-2026)
1. **`b` no es constante en el binario nativo.** `sonda_s.txt`: `pkp.exe hits=53`, ninguno es
   constante — `0x85451fef` (×49) cae siempre en `41 c1 ef 1f` = `shr r15d,0x1f`
   (`…c1ef1f45…`); `0x9e9c850f` en `0f 85 ae 9e 01 00` = `jne rel32`; `0x0003f4f9` es el valor
   pequeño 0x3f4f9. `exefs/main` (NSO0): `hits=168 distintos=2` = `0x3f4f9`×167 y `0x885401c0`×1.
   Los «aciertos» de la pasada 1 eran bytes de instrucciones.
2. **`b` no es la columna `b` de las textpool.** `sonda_v.txt`: 2.693 textpool en 3.0.0; su `b`
   (flags) tiene **87 valores en 0..2.964** (`0`:396.760, `1`:220.276, `10`:25.228…);
   `interseccion con los 1408 b: 0`. Dominios distintos.
3. **`b` no es función aritmética de `a`.** `sonda_v.txt`, en #12881 (798), #12880 (1.874) y
   #12878 (1.810.563): `crc32(le4)`, `crc32(str a)`, `fmix32(a)`, `fnv1a(le4)`, `fnv1a(str a)`
   → **0/N**; `b = K·a+C (mod 2^32)` → 2 aciertos (los puntos que fijan K y C).
4. **`kt_hash` sí es el hash del `.yml`** (las pasadas previas lo daban por hecho): con los
   8.308 pares `LocalName/FullName → Hash` de `kidstypeinfodb.yml`, `kt_hash(Local)` = 1.758/2.000
   y `kt_hash(Full)` = 241/242; crc32/fnv1a/djb2/sdbm = 0. El descarte «`b` ≠ `kt_hash` de las
   cadenas del dump» queda **firme**, no heredado.
5. **Los ids 12878..12894 no tienen directorio**: 173 entradas los contienen como u32, pero el
   caso llamativo (`#568`: 9 ids en 32 B) es una lista descendente de todos los enteros
   (`…12896, 12894, 12892…`); el resto, únicos y dispersos.
6. **Estructura de `a`** (medida, sin semántica): en #12878 la autocorrelación de `a` como máscara
   pica en p=8 (0,946), 16 (0,942); en bloques de 160 posiciones de `a`, **8.222 con exactamente
   80 ocupadas y 7.455 con 100** (3.140 vacíos, 470 completos). En #12880 `a` es 52-periódico
   (0,985) y el patrón de `b`, 234-periódico (motivo de 10 pares, `sonda_u.txt`). #12881: bloque
   sólido de 256 `a` (61..316) con igual `b`, tablero de paridad alterna (317..828), celdas
   sueltas en bordes → encaja con un **índice de celdas en rejilla fija**, hipótesis sin demostrar.

## Siguiente pista (qué le falta al dump)
- Un **consumidor**: no hay símbolos (`pkp.log`: «host symbols: 0 from the linker map») y `b` no
  deja literales. Con Recompia se puede trazar la carga con `[diag] trace_sites` / `[hle] trace`
  (claves en `pkp.ini` y en el log) filtrando por #12878 o por los `N`, y ver qué función lee la
  tabla y qué hace con `a` y `b`.
- Sin ejecutar: un `.rdb`/`.rdx` o un `KIDSOBJDB` que **nombren** estas 17 tablas (no está en el
  contenedor: el barrido de ids no encuentra directorio).
- No repetir: hashes de cadenas del dump (agotado: 2,28 M candidatas × 9 funciones en la pasada 1
  más los descartes de `t_20810de1` y los de arriba).

## Ficheros y tests
- Nuevos: `informes/t_c2b8865b/` (sonda_a..x con `.txt`, este informe).
- Editados: `pokopia/tables/pares.py` (solo docstring: descartes nuevos) y `docs/CENSO-3.0.0.md`
  (§6.5: bullet con lo medido). Ojo: el bullet de `docs/` se lo llevó el commit concurrente
  `255206e` (tarjeta `t_540631d4`, que lo añadió en el mismo momento); mi commit es `aba9374`.
- Tests: `informes/t_c2b8865b/suite.txt` (1290 passed, 3 fallos previos de `test_mixtapes_*` y
  `check_repo`; `tests/test_pares.py` 8/8). Dump solo lectura; sin push; commit en `master`.
