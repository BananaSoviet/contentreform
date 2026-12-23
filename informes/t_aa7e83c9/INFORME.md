# t_aa7e83c9 — Semántica de `#45` (variaciones 4.096×16) y `#44` (piezas 4.096×84)

Base 3.0.0 (solo lectura) con contraste en 2.0.1a. Sondas `sondas/comun_aa.py` + `sonda01`..`sonda18`, salidas en `evidencia/sonda01.txt`..`sonda18.txt`. Spec: `docs/SPEC-PIEZA-VARIACION.md`. Referencias: PokoHex (`GameMapDumper.cs`, `MapPart.cs`) y `docs/MOD-FORMAT.md` §19.

## Qué es una fila

- **`#45` = variación colocable.** El save 3.0.0 guarda su índice (12 bits bajos de `Location`) por cada parte del *part pool* (`+0x587723`): **16.563/16.563** variaciones != 0 de las 3 zonas no vacías caen en fila poblada (100 %). Y `#1097.+12` la usa: 2.974/3.334 (89,2 %) en fila poblada (base 52,8 %).
- **`#44` = pieza colocable** (objeto + datos de colocación); su índice es el `partId` de `#45.+4` (2.163/2.163 en rango).
- **No son la misma fila**: el vínculo es por valor, no por posición (`partId == fila` 1/2.163; solape de filas pobladas 1.279 frente a 1.124,9 esperado). Los ids de bloque de la rejilla **no** son variaciones (76,0/95,4/75,0 % de celdas).

## `#45`/`#41`, 16 B (idéntica en ambas bases) — 3 campos con nombre, 5 B de 16 (31,3 %)

| off | tipo | nombre | conf. | medida |
|---|---|---|---|---|
| +0 | u16 | `modelId` | verified | → `#48`/`#44` (aspecto): 1.713 distintos (1..3.308), 1.713/1.713 con dims válidas en `#46`; 2.0.1a 1.528/1.528 |
| +2 | u16 | `reservado` | verified | 0 en 4.096×2 |
| +4 | u16 | `partId` | verified | → `#44`/`#40`: 2.163/2.163 en rango, 1.726 distintos |
| +6 | u16 | — | desconocido | 980 nz, 227 distintos (137 ×210, 24 ×93, 115 ×63); no encaja en ninguna tabla |
| +8 | u16 | — | desconocido | byte bajo {0, 0x1e, 0x22, 0x23, 0x25, 0x26}; alto 0..7 |
| +10 | u8 | `group` | inference | dominio de `#1097.+42` (1/9/10/11), igual a `+42` en 2.408/2.974 (81,0 %) |
| +11 | u8 | — | desconocido | 124 nz, 104 distintos |
| +12 / +14 | u16 | — | desconocido | banderas: `+12` bits 0, 8..12 (18 nz); `+14` con `0x2000` en 2.163/2.163 y bits 2..10, 12 variables |

9 B quedan desconocidos; `+2` son ceros medidos.

## `#44`/`#40`, 84 B (2.0.1a 80 B) — 5 campos con nombre, 10 B de 84 (11,9 %)

| off | tipo | nombre | conf. | medida |
|---|---|---|---|---|
| +0 | u16 | `basePieceId` | inference | `==fila` 1.257; 0 en 2.533; otra fila en 307 (274 difieren en ≤3 u16, mediana 3 vs 19 al azar; 307/307 destinos con `+0==fila`); `#44[partId].+0==partId` 1.410/1.738 |
| +6 | u16 | `item` | verified | → `#1097`: 2.130 nz, 1.942 distintos, máx 4.791, 1.859 (87,3 %) en fila viva; `== #40.+6` en 3.776/4.096 |
| +20 | u16 | `placeClass` | inference | 1 ×3.858; 10 ×207 (paredes, tejados, cristales, aleros); 5 ×30 (escaleras, postes, cuerdas, focos, ventanas); 0 ×1 |
| +24 | u16 | `categoryId` | inference | cubetas que agrupan familias: 0 ×1.847, 40 flores, 80 arbustos, 400 cortinas/colgantes, 1.000 kits/corales, 300 paredes/menas, 200, 100 piedra/arena |
| +28 | u16 | `surfaceId` | inference | 18 valores: 0 ninguna (2.494), 18 paredes, 9 mineral/hielo, 7 arena, 4 arbustos, 1 tierra labrada, 2 (393), 5, 6, 11… |
| +38..+42 | 5×u8 | `new_38`..`new_42` | desconocido | nuevos de 3.0.0, valores 0/1/2, 1.446 filas con alguno != 0 (solo `useKind == 2`) |
| +43 | u8 | — | desconocido | = `+38` de 2.0.1a; su valor 1 es la prueba «soft» de PokoHex (58 variaciones con `model+0x5F==2`) |

74 B desconocidos (`+2, +4, +8, +32, +34, +36, +44..+83`…); duplicados: `+10 == +18` y `+11 == +19` en 4.095/4.096; u8 9/21/29/33/83 y 74==77 idénticas en 4.096.

## Salida literal (recorte de `evidencia/sonda08.txt`)

```
STGDAT02.BIN  ver 0x300018b  payload 138411448 B  md5(raw) 63979831
  partes en el pool: 7004 ; variacion != 0: 7003 ; en fila poblada de #45: 7003 (100.0 %) ; distintas 267
STGDAT01.BIN  ver 0x300018b  payload 138411448 B  md5(raw) 4cfe51ab
  partes en el pool: 5027 ; variacion != 0: 5026 ; en fila poblada de #45: 5026 (100.0 %) ; distintas 246
TOTAL: variaciones != 0 16563 ; en fila poblada de #45 16563 (100.0 %)
```

## Ficheros y verificación

`docs/SPEC-PIEZA-VARIACION.md` (nueva), `docs/SPEC-ITEM-ROW.md` (enlace), `pokopia/tables/registry.py` (`#44`/`#40` y `#45`/`#41`), `pokopia/estructuras.py` (cita a la spec que faltaba). `run-tests.py` con el Python 3.11.15 de uv (zlib 1.3.2): **1.228 passed, 136 skipped, 4 failed** (los 4 fallos previos ajenos: `test_check_contenido_juego`, 2 × `test_check_repo`, `test_paridad_k_editarea` por falta de `imagecodecs`).
