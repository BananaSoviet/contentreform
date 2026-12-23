# Techo de escritura v2 — forma vs campo con todos los lectores del censo (23-dic-2026)

**Tarjeta:** `t_92a62ef6` (worker) · **Fecha:** 2026-12-23T17:29Z [P: `date -u`] · **Dump (solo lectura):** `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs` 3.0.0 (`bin_md5` 13b92e73…, `idx_md5` 4b20a316…).
**Árbol:** `C:/Proyectos/dev/contentreform-kit`, `master`. Nada de las tarjetas del censo de hoy ni de los 114 ficheros sucios previos se revirtió; se commitean solo `informes/t_92a62ef6/` y `docs/CENSO-3.0.0.md`.
## 1. Resultado (12.897 entradas, 10.507 no vacías, **602.619.398 B** raw)

| Cajón | Entradas | Bytes | % |
|---|---:|---:|---:|
| a) lector + round-trip byte a byte, sin campo `verified` | 8.031 | 593.309.634 | 98,46 % |
| b) campo con nombre y `verified` (`#1097`, `nameIndex`) | 1 | 336.064 | 0,06 % |
| c) solo lectura (sin reconstrucción): 8 `records` sin serializador + `#46` | 9 | 856.384 | 0,14 % |
| d) sin lector | 12 | 2.103.436 | 0,35 % |
| e) records64 (spec geometría, sin campos) | 2.454 | 6.013.880 | 1,00 % |
| **SUMA** | **10.507** | **602.619.398** | **100,00 %** |
- **Escritura de forma (a+b): 8.032 entradas / 593.645.698 B = 98,51 %** (la foto anterior daba 61,63 %).
- **Edición de campo con conocimiento (b): 1 entrada / 336.064 B = 0,06 %** (`#1097`, u16 `nameIndex` en +34, `verified`).
- **Fuera de forma (a+b):** 8.973.700 B (1,49 %) = d 2.103.436 + e 6.013.880 + c 856.384.
- **Fuera de campo con conocimiento (b):** 602.283.334 B (99,94 %); los 31 campos con nombre restantes (`#23,#44,#45,#69,#1227`) son `inference` y caen en e.
- Qué queda en cada bloque: d = `3SPK1000` `#6211` 2.050.432 + 11 familias (ids = `residuo12.csv` del censo); e = `censo300.RECORDS64` 2.450 + 4 previas (`#23,#537,#69,#1227`); c = `#40–#45,#47,#48` (855.296 B) + `#46` (1.088 B, spec que no cuadra: count 255 ≠ 256).

## 2. Cómo se ha medido (`informes/t_92a62ef6/techo.py`, 13,4 s)
- Re-clasificación **desde el dump** (no desde CSVs previos), un solo cajón por entrada, prioridad: spec de `registry` → g1t → g1s → g1m → pares → poolrel → paquete → rejilla25 → registro8 → indice6 → tabla33 → registro14 → ficha9 → dvs1000 → tabla_offsets → registro296 → pool9ptr → pool8ptr → matriz264 → matrizf32 → ficha56 → tabla_ids.
- a = round-trip `lector == blob` entrada a entrada: **21 lectores con 100 % idéntico** (g1t 70/70, pares 17/17, indice6 800/800, paquete 577/577, rejilla25 12/12, g1s 6/6, registro14 437/437, registro8 839/839, tabla33 437/437, poolrel 293/293, matrizf32 2/2, tabla_offsets 1.002/1.002, registro296 1/1, dvs1000 1/1, pool9ptr 1/1, matriz264 2/2, pool8ptr 1/1, tabla_ids 10/10, ficha9 808/808, ficha56 10/10, g1m 3/3) + **textpool 2.693/2.693** (`parse_textpool`+`rebuild_textpool`) + **text 9/9** (`parse_pool`+`shift_text_records`), 0 fallos.
- Contraste con §6.10: lectores externos al registry 5.329 / 547.683.946 B + textpool del censo 2.684 / 40.795.192 B = **8.013 / 588.479.138 B**; d = 12 / 2.103.436; e = 2.454 / 6.013.880: `coincide=True` en las tres.

## 3. Límites y [NP]
- c) las 8 tablas `records` con spec y `read_row` (855.296 B) no tienen serializador por forma en el kit (se editan con parche de bytes, EditData); por eso no entran en a. `#46` falla `check_header`.
- b) es 1 campo `verified` de 32 campos con nombre; los otros 31 son `inference` (ninguno se promociona).
- a) es escritura de **forma**: reemplazo de payload por modelo y reconstrucción idéntica; semántica de campos y carga en juego: **[NP]** (sin consumidor ni traza); sin RE nueva, dump solo lectura (md5 sin cambios), sin push.
- Suite (`run-tests.py -q`): **4 failed, 1228 passed, 136 skipped**; los 4 fallos son previos y ajenos (3 por `tests/test_mixtapes_*.py` sucios de otra tarjeta con rutas absolutas de unidad, 1 `test_bc6h` por falta de `imagecodecs`).
## 4. Salida literal (`informes/t_92a62ef6/out/techo-out.txt`, `suite-out.txt`)
```text
$ python informes/t_92a62ef6/techo.py
== cajones (denominador: 10507 entradas no vacias, 602619398 B raw) ==
  a) lector + round-trip verificado (forma)       8031    593309634 B   98.46%
  b) campo con nombre verified                       1       336064 B    0.06%
  c) solo lectura (sin reconstruccion)               9       856384 B    0.14%
  d) sin lector                                     12      2103436 B    0.35%
  e) records64 (spec geometria, sin campos)       2454      6013880 B    1.00%
  SUMA                                           10507    602619398 B  100.00%
  cuadra: bytes=True (602619398 == 602619398)  entradas=True (10507 == 10507)
== escritura de forma (a+b): 8032 entradas / 593645698 B = 98.5109% ==
== edicion de campo con conocimiento (b): 1 entradas / 336064 B = 0.0558% ==
  fallos de round-trip: []
  = con lector 8013 / 588479138 B   [censo §6.10: 8013 / 588479138]  coincide=True
  sin lector 12 / 2103436 B   [censo: 12 / 2103436]  coincide=True
  records64 2454 / 6013880 B   [censo: 2454 / 6013880]  coincide=True
$ python run-tests.py -q
4 failed, 1228 passed, 136 skipped in 94.29s
```
