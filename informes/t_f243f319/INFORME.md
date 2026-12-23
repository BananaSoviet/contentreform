# t_f243f319 — Censo 3.0.0 · bucket «otro»: familias sin lector (5.254 entradas / 73.887.870 B)

Fecha: 23-dic-2026. Worker. Dump 3.0.0 (`LD_C0_R.BIN`/`LI_C0_R.IDX`) en solo lectura: no se ha escrito en él ni lanzado el juego. Sin assets: solo cifras, hashes, offsets y magics. Árbol `master` con cambios sin commitear de otras tarjetas (no tocados); esta tarjeta añade `pokopia/tables/poolrel.py`, `pokopia/paquete.py`, `pokopia/tables/rejilla25.py`, `pokopia/tables/registro8.py`, `tests/test_poolrel.py`, `tests/test_paquete.py`, `tests/test_rejilla25.py`, `tests/test_registro8.py` e `informes/t_f243f319/`.

## 1. Resultado

- Bucket `otro` de §6.6: **5.254 / 73.887.870 B / 916 familias**, reproducido exacto con `probe_otro_familias.py` sobre la foto de 12.869 ids del censo.
- **Cuatro lectores nuevos cubren 1.730 / 38.193.564 B = 51,69 % del bucket**; `leer` y `reconstruir` idéntico byte a byte en **1.730/1.730** [P: probe_lectores.py, 2026-12-23].
  - `pokopia/tables/poolrel.py` — **293 / 1.193.048 B / 36 familias**: tablas de texto con pool y punteros relativos al propio campo (`destino = posicion_del_campo + u32`), en variantes que `textpool.es_tabla` no acepta: stride 4–32, 1–6 punteros por fila, versión 0/2/3 y pools vacíos (las 9 copias de idioma sin texto).
  - `pokopia/paquete.py` — **586 / 30.380.444 B / 11 familias**: marco `u32 N` + N pares `(offset, size)` contiguos + secciones (el de `g1s.parse_package`, generalizado a cualquier payload): 436 paquetes de 6 secciones `#6297`–`#6732` (23.339.612 B), 138 de 1.000 secciones `#12670`–`#12854` (2.961.224 B, dispersas: en `#12670` 973 de 1.000 ranuras con tamaño 0) y 12 con N 1–97.
  - `pokopia/tables/rejilla25.py` — **12 / 4.915.224 B / 1 familia**: cabecera de 2 B `80 80` + 16.384 celdas de 25 B (16.384 = 128×128); las 12 entradas de `hex:80800100` miden 409.602 B exactos.
  - `pokopia/tables/registro8.py` — **839 / 1.704.848 B / 1 familia**: 254 filas de 8 B `(u32, u16, u16)` con firma `210000000c000102` = `(33, 12, 513)` en la primera; las 839 de 2.032 B de `hex:21000000` (ids `#10583`–`#11951`, 47 tramos).
- 9 de las 1.730 (6 g1s + 3 g1m = 3.840.696 B) ya estaban contadas en §6.3: **lo nuevo es 1.721 / 34.352.868 B = 5,76 %** de las 596.596.454 B no identificadas. Censo acumulado: **con lector 4.501 / 554.888.268 B (93,01 %)**; **sin lector 3.524 / 35.694.306 B (5,98 %)**, todo del bucket `otro`; records64 (2.454 / 6.013.880 B, 1,01 %) queda fuera de ambas columnas [cifras: `out/resumen.json` y `out/particion.json`].

## 2. Familia → qué es → lector → bytes (bucket `otro`)

| familia | n | B | qué es (medido) | lector |
|---|---|---|---|---|
| `hex:06000000` | 479 | 23.436.588 | 436 paquetes de 6 secciones + 9 tablas de texto con 6 punteros y pool vacío (1.080 B) + 34 sueltas (95.896 B) | sí (paquete/poolrel) |
| `hex:e8030000` | 138 | 2.961.224 | 138 paquetes de 1.000 secciones dispersas (`#12670`–`#12854`) | sí (paquete) |
| 6 g1s + 3 g1m + `#6208` `#6210` `#7490` | 12 | 4.079.608 | paquetes de 1–97 secciones (6 g1s + 3 g1m ya contados en §6.3) | sí (paquete) |
| `hex:80800100` | 12 | 4.915.224 | 409.602 B = cabecera `80 80` + 16.384 × 25 B; 1.020 celdas distintas, 12,8 % no nulos, bytes 11..24 de la celda siempre 0, 12 md5 distintos | sí (rejilla25) |
| `hex:21000000` | 841 | 1.800.940 | 839 de 2.032 B = 254 × 8 B `(u32, u16, u16)` con firma `210000000c000102` (campo a 113 valores, b 120, c 11: 0, 29, 263, 513–519, 2047); + 2 sueltas (`#11321` 29.912 B, `#11643` 66.180 B) | sí 839 / no 2 |
| `hex:00000000` | 1.132 | 3.044.326 | 564 de 4 B a cero; 437 de 4.200 B = 300 × 14 B (410 md5 distintos; `#6734` 183 B no nulos, u16 0x0192/0xfff1/…); 131 de 16–125.450 B | no |
| `3SPK1000` | 1 | 2.050.432 | `#6211`: magic + `u32` = tamaño (coincide) + (20, 10, 0, 1, 116, 24, …); 61,8 % ceros | no |
| `hex:33000000` | 457 | 1.404.986 | 19 tablas de texto (10.520 B); 438 de 3.176 B: `count=51`, ceros 4..64, serie u32 2040→2070 (+3) y 2068→2038 (−2) | sí 19 / no 438 |
| `hex:0000803e`, `hex:ae47e13d` | 2 | 715.776 | `#6214` 527.360 y `#6215` 188.416: arrays de float32 | no |
| clase `0x0001xxxx` (`00050100`, `ea020100`, …) | 313 | 16.694.918 | `u32` de cabecera en 0x00010000–0x0001FFFF y series de campos 2–4 B (`#11563`: 8,9,10,11,12,15,15,15,15,25,…); ni el tamaño de registro ni el corte cierran | no |
| resto (705 familias, ≤ 272.390 B) | 1.636 | 11.698.296 | familias pequeñas sin estructura cerrada | no |

Suma sin lector: 3.524 / 35.694.306 B. Las 11 familias del paquete incluyen las 6 g1s ya leídas por `g1s.parse_package` (los 579 restantes son las que ganan lector).

## 3. Descartes medidos

- La hipótesis de «registros de 10 B tras un u32» en la clase `0x0001xxxx` **no se sostiene**: el índice inicial encadena ≥20 posiciones en 1 de 287 ficheros de ≥1 KB; en `#11563` corta en la 5.ª (8,9,10,11,12,15,…). No se declara lector de esos.
- `hex:00000000`: los 564 payloads de 4 B son todos `00 00 00 00`, no una tabla.
- `hex:21000000`: las 2 sueltas empiezan por `21000000` (`#11321` `210000000f080d03…`, 29.912 B = 3.739 × 8 B; `#11643` `210000001c0e0001…`, 66.180 B, no múltiplo de 8) pero su primera fila no es la firma `(33, 12, 513)` y no cuadran con 254 filas; quedan sin lector.
- `hex:80800100`: los campos de la celda (posiciones 0..10, 90 y 83 valores distintos) no se nombran; los bytes 11..24 son 0 en las 196.608 celdas.
- `BananaSoviet/pokopia-data-formats` (2.0.1a) no documenta estas estructuras: sus specs son contenedor, fdata, g1t, g1m, g1a, texto y audio (consultado 23-dic-2026).
- Semántica de los campos que siguen a los punteros, del contenido de las secciones y de las celdas/filas: **[NP]** (sin consumidor en el binario ni traza de ejecución).

## 4. Entregables y comprobación

- Módulos nuevos (solo stdlib, sin código de terceros): `pokopia/tables/poolrel.py`, `pokopia/paquete.py`, `pokopia/tables/rejilla25.py`, `pokopia/tables/registro8.py`.
- Tests: `tests/test_poolrel.py` (13), `tests/test_paquete.py` (5), `tests/test_rejilla25.py` (4), `tests/test_registro8.py` (3): **25 passed** con `py "-V:Astral\CPython3.11.15" run-tests.py tests/test_poolrel.py tests/test_paquete.py tests/test_rejilla25.py tests/test_registro8.py -q` (intérprete 3.11.15, zlib 1.3.2). El `python` del PATH es 3.14 y `run-tests.py` lo rechaza (`requires-python >=3.11,<3.12`); `.venv/Scripts/python.exe` no trae pytest.
- `informes/t_f243f319/probe_otro_familias.py`, `probe_texto.py`, `probe_secciones.py`, `probe_lectores.py` → `out/` (`otro-entradas.csv`, `texto-escaneo.csv`, `secciones-escaneo.csv`, `lectores.json`, `resumen.json`, `particion.json` y sus `-out.txt`).
- Reproducir: `py "-V:Astral\CPython3.11.15" informes/t_f243f319/probe_lectores.py` (2,5 s sobre el dump 3.0.0, solo lectura; escribe `lectores.json`, `resumen.json` y `particion.json`).

## 5. Lo que queda

3.524 entradas / 35.694.306 B sin lector (5,98 % de las no identificadas): clase `0x0001xxxx` 313 / 16,69 MB (46,8 % del resto), `hex:00000000` 3,04 MB, `3SPK1000` 2,05 MB, `hex:33000000` 1,39 MB, arrays float32 0,72 MB, `hex:21000000` 2 / 96.092 B y 705 familias ≤ 272 KB (11,70 MB). No se ha probado ningún consumidor en el binario ni el uso en juego.
