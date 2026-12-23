# t_3dbf0a2f — Censo 3.0.0: las últimas 34 entradas sin lector (0,48 %)

Partida (`informes/t_ae341b70/INFORME.md`): con lector 7.991 / 587.707.142 B (98,51 %);
sin lector 34 / 2.875.432 B (0,48 %) en 18 familias; records64 2.454 / 6.013.880 B aparte.
Dump 3.0.0 solo lectura (`C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`).

## Resultado: cierran 22 de 34 entradas / 771.996 B (26,85 % del residuo)

| Lector (`pokopia/tables/`) | Geometría | Entradas | Bytes | Test |
|---|---|---|---|---|
| `matrizf32.py` | 527.360 B = 320×412 f32 (`#6214`) y 188.416 B = 512×92 f32 (`#6215`), todas finitas | 2 | 715.776 | `tests/test_matrizf32.py` |
| `ficha56.py` | 1.848 B = 33 registros de 56 B = `u32 (id \| clase<<16)` + 13 f32 (`#7235`-`#7244`) | 10 | 18.480 | `tests/test_ficha56.py` |
| `tabla_ids.py` | `u16` recuento + `u16` bandera + recuento×8 B `(4 u8, u32)` + `u32 0` + L ids crecientes + cola `max(id)` `u32` | 10 | 37.740 | `tests/test_tabla_ids.py` |

Round-trip byte a byte 22/22. Tests `tests/test_{ficha56,matrizf32,tabla_ids}.py` → 6 passed.
Selectividad (10.479 no vacías sin spec): `matrizf32` 2 y `ficha56` 10, todas dentro;
`tabla_ids` 854 = 10 del residuo + 844 que ya tenían lector (839 `registro8` de 2.032 B y
5 `indice6`), sin doble cuenta; 0 coincidencias sin dueño. Semántica: **[NP]**.

## Censo final (`docs/CENSO-3.0.0.md` §6.10)

| | Entradas | Bytes | % de 596.596.454 B |
|---|---|---|---|
| con lector | 8.013 | 588.479.138 | 98,64 % |
| sin lector | 12 | 2.103.436 | 0,35 % |
| records64 | 2.454 | 6.013.880 | 1,01 % |

Suma 596.596.454 B (cuadra). Quedan 12 entradas / 2.103.436 B en 11 familias (`out/residuo12.csv`):

- `3SPK1000` `#6211` 2.050.432 B: cabecera + 46 registros de 36 B + 21 registros de 64 B
  encadenados por `(offset, longitudes)` desde +0xa1b0 + otro diseño en +0xa6f0; 61,8 % ceros;
  3.577 cadenas ASCII ≥ 8 en 673 regiones sin tabla de descriptores. Sin campo de longitud de
  sección: **geometría no cerrada**, no se fuerza lector. 98 % de lo que queda es esta entrada.
- `ascii4:ALGB` `#12666`/`#12668` 34.888 B: bloques separados por ceros de longitud variable
  (pasos 0x110, 0xe0, 0x118, 0x38…), 98 % ceros; no cerrada.
- 8 arrays de `i32` 15.140 B: `n = len/4` enteros con signo sin cabecera; el criterio «i32 con
  |v| ≤ 100.000 y n ≥ 15» da 2.061 entradas de las 10.479 → **descartado**.
- `hex:05000000` `#6296` 2.976 B: u32 sueltos con la cadena 1.024→1.184→1.504→1.952→2.976
  (= tamaño) sin troceo que consuma el payload; 95,1 % ceros.

Reproducción: `py "C:/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe" informes/t_3dbf0a2f/cierre.py`
(lee los 34 blobs de `build/t_3dbf0a2f/blobs/`, extraídos por `extrae.py`, con md5 comprobado).

## Salida literal (`out/cierre-out.txt`)

```
cierran: 22 entradas / 771996 B (round-trip identico en todas)
  #6214 matrizf32    527360 B  hex:0000803e  roundtrip=True
  #6215 matrizf32    188416 B  hex:ae47e13d  roundtrip=True
  #7235..#7244  ficha56  1848 B c/u  hex:00000000  roundtrip=True
  #11355 tabla_ids      448 B  hex:01000000  roundtrip=True
  #11356 tabla_ids       16 B  hex:00000000  roundtrip=True
  #11358 tabla_ids     2128 B  hex:01000000  roundtrip=True
  #12311 tabla_ids     2804 B  hex:00000100  roundtrip=True
  #12312 tabla_ids     1128 B  hex:00000100  roundtrip=True
  #12313 tabla_ids     9220 B  hex:17000000  roundtrip=True
  #12314 tabla_ids    18912 B  hex:0d000000  roundtrip=True
  #12383 tabla_ids       16 B  hex:00000000  roundtrip=True
  #12528 tabla_ids     2716 B  hex:11000100  roundtrip=True
  #12529 tabla_ids      352 B  hex:0d000000  roundtrip=True
quedan sin lector: 12 entradas / 2103436 B en 11 familias
barrido 10479 no vacias sin spec: dentro / solape con lector previo / sin lector previo
  ficha56    dentro=10  solape=0  bytes=18480
  matrizf32  dentro=2  solape=0  bytes=715776
  tabla_ids  dentro=10  solape=844  bytes=37740
  solapes por lector previo: Counter({('tabla_ids', 'registro8'): 839, ('tabla_ids', 'indice6'): 5})
  sin lector previo (falsos positivos): [] 0
censo final: con lector 8013 / 588479138 B (98.64 %); sin lector 12 / 2103436 B (0.353 %); records64 2454 / 6013880 B; cuadra=True
```
