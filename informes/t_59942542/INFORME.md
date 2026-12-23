# t_59942542 · Semántica de la fila de objetos `#1097` (3.0.0, 6.000 × 56 B)

Dumps leídos en **solo lectura**, sin copia ni escritura (`#1097` 3.0.0 y `#983`
2.0.1a). Evidencia literal: `informes/t_59942542/evidencia/resumen_verificacion.txt`
(sondas `informes/t_59942542/sondas/sonda1..9`). Doc: `docs/SPEC-ITEM-ROW.md`;
spec: `pokopia/tables/registry.py` (bloque de items por base).

## Campos con nombre **verificado**

| offset | tipo | qué es | estado | evidencia literal |
|---|---|---|---|---|
| +12 | u16 | `variationIndex` — fila de `#45` (variaciones, 4.096×16) | verified | 3.334 no nulos, 2.974 (89,2 %) en fila poblada de `#45` (base 52,8 %); barrido de desplazamiento máx en +0 (0,892; −1: 0,847; +1: 0,851); 331/354 en 23 grupos idénticos salvo +12 |
| +26 | u16 | `familyHead` — `11.238 + fila` de la cabeza de su familia | verified | barrido de base 11.238 → 3.902 filas que se apuntan a sí mismas (vecinas ≤ 501); 4.021 punteros en 11.238..17.237; 3.902 (97,0 %) a una de las 1.768 cabezas; 1.792 familias; 119 filas en 24 destinos no-cabeza |
| +34 | u16 | `nameIndex` — id de texto = +3; la descripción es `textpool[nameIndex]` | verified | 4.000 nombres, 2.515 con texto, 1.746 descripciones; 3.079/4.011 filas caen en desc con texto, barrido máx en d=0; 1.733/1.746 desc usadas |
| +39 | u8 | `discOrdinal` — ordinal de fila en `#537` | verified | 58 filas no nulas, 58 valores distintos, todos en las 60 filas no nulas de `#537` (1..74; faltan 50 y 51); esas 58 llevan `+20=48`, `+8=500`, `+38` bajo = 6 |

## Estructura verificada

- Geometría: 64 + 6.000×56 = 336.064 B; cabecera count 6.000 @+0, version 3 @+4; `[8:64]` todo cero (6.000/6.000).
- Fila vacía = plantilla (16 B a 0, 9.999 en +16, 14 B a 0, 9.999 en +32, 22 B a 0): **1.822**; `+42==0` ⇔ plantilla (0 excepciones).
- Bytes siempre 0 en las 6.000 filas: `0..7, 10, 11, 14, 15, 25, 29, 49, 50, 55`.
- `+42`/`+43` clase medida: pares (1,0) 3.017, (0,0) 1.822, (10,0) 591, (11,0) 346, (9,0) 119, (1,1) 70, (1,8) 20, (10,8) 9, (10,1) 5, (11,8) 1.
- Mapeo 2.0.1a→3.0.0: `[0:44]+[56:68]` (2.269/4.600 filas idénticas; 4.302/4.600 mismo `nameIndex`).

## Qué queda **sin nombre** (medido, sin semántica; `inference` máximo en el doc)

- `+8`: 14 valores de escala comercial (0,1,10,20,25,30,50,100,200,300,400,500,1000,2000); candidato a valor/precio, sin prueba.
- `+30`: 33 valores que particionan por tipo de objeto (correlación con nombres); `+20`, `+24`, `+28`, `+38` derivan de él (p. ej. `+28=41` con `+30=1`: 1.551/1.552). Inferencia.
- `+16`, `+32`: contadores de serie que se solapan (no únicos ni índice de tabla; `+32` nunca 0; 9.999 en 2.032 / 2.132). Desconocido.
- `+18` (30 grupos homónimos, 145 filas), `+22`, `+36`, `+40`, `+44`, `+46`, `+48`, `+51`, `+52` (máscara de bits), `+54`: desconocido.
- No hay segundo índice de texto: las 18 tablas son nombres/descripción por idioma.

## Verificación

- Suite: `4 failed, 1228 passed, 136 skipped` en 104,77 s (idéntico al baseline citado: los 4 fallos ajenos son 3 `test_mixtapes*` sucios de otra tarjeta y 1 `test_bc6h` sin `imagecodecs`).
- Tests actualizados: `tests/test_bases.py` fija los 4 campos y sus offsets en 3.0.0 (en 2.0.1a sigue solo `nameIndex`).
- Límite: textos medidos en ES; la correlación con los nombres del juego es diagnosis interna y no se publica. No se ha localizado tabla de catálogo que defina `+30`/`+8`.
