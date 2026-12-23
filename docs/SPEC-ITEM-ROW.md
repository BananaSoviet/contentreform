# SPEC-ITEM-ROW — la fila de la tabla de items (`#983` en 2.0.1a, `#1097` en 3.0.0)

Fecha de medición: 18-dic-2026. Campos de la fila 3.0.0 (`#1097`) revisados el
23-dic-2026. Dumps leídos en solo lectura. Todo lo que no está demostrado se
marca como **desconocido** y el kit no le da nombre.

Evidencia literal de los campos de 3.0.0: `informes/t_59942542/evidencia/resumen_verificacion.txt`
(sondas en `informes/t_59942542/sondas/`); el informe de la tarjeta es
`informes/t_59942542/INFORME.md`.

## Geometría

| base | tabla | bytes | cabecera | fila | count (+0) | version (+4) |
|---|---|---|---|---|---|---|
| 2.0.1a | `#983` | 312.864 | 64 | 68 B | 4.600 | 3 |
| 3.0.0 | `#1097` | 336.064 | 64 | 56 B | 6.000 | 3 |

Cabecera de `#1097`: bytes 0..7 = `count` 6.000 y `version` 3; bytes 8..63 a
cero en las 6.000 filas (medido).

La fila de 3.0.0 es la de 2.0.1a **sin los 12 B de `+44..+55`**:
`[0:44] + [56:68]` → `[0:56]`.

Evidencia: comparando por número de fila (0..4.599), 2.269 de 4.600 filas son
idénticas byte a byte bajo ese recorte; las hipótesis alternativas de recorte
(`+56..+67`, `+52..+63`, prefijo de 56) dan 2 de 4.600
(`build/probe_campos4.py`). Las filas que no coinciden son datos actualizados
o renumerados entre builds (4.302 de 4.600 filas conservan el mismo
`nameIndex` en `+34`, `build/probe_campos5.py`), no un cambio de formato.

## Campos con nombre verificado en `#1097` (3.0.0, fila de 56 B)

| offset | tipo | nombre | estado | evidencia (sonda / cifra) |
|---|---|---|---|---|
| +12 | u16 | `variationIndex` | **verificado** | índice de fila de `#45` (variaciones, 4.096 × 16 B): 3.334 filas no nulas, 1.962 valores distintos, máx 3.351; 2.974/3.334 = 89,2 % caen en fila poblada de `#45` (base 52,8 %); barrido de desplazamiento con máximo en +0 (0,892; −1: 0,847; +1: 0,851). 23 grupos de filas idénticas salvo este campo: 331/354 (93,5 %) en fila poblada. 829/830 familias con valor distinto por fila. `#45` = `#41` de 2.0.1a (3.872/4.096 filas idénticas). |
| +26 | u16 | `familyHead` | **verificado** | `= 11.238 + fila de la fila cabeza de su familia`: barrido de base 11.238 → 3.902 filas cuyo destino se apunta a sí mismo (bases vecinas 11.234..11.237 y 11.239..11.242 ≤ 501); 4.021 filas con puntero, todas en 11.238..17.237; 1.768 cabezas (`+26 == 11.238 + fila`); 3.902/4.021 = 97,0 % apuntan a una cabeza; 1.792 familias (928 de 2 filas, 720 de 1, 70 de 3, 27 de 4…). Excepciones: 119 filas en 24 destinos que no son cabeza. |
| +34 | u16 | `nameIndex` | **verificado** | id de texto = `nameIndex` + 3 en las 9 tablas de nombres (`#4914`..`#4922`; 4.000 ids en 3.0.0); la descripción es la fila `nameIndex` del textpool (`#4905`..`#4913`) — ver «Textos». 4.011 filas no nulas, 2.555 valores distintos, máx 3.341; 167 filas vivas con 0. |
| +39 | u8 | `discOrdinal` | **verificado** | ordinal de fila en `#537` (discos): las 58 filas con `+39 != 0` tienen 58 valores distintos y todos caen en las 60 filas no nulas de `#537` (ordinales 1..74; no usados: 50 y 51); las otras 5.942 filas a 0. Las 58 filas llevan además `+20 = 48`, `+8 = 500` y `+38` (byte bajo) = 6. |

`+39` es el byte alto del u16 de `+38`: en las filas de disco el u16 vale
`256 * ordinal + 6`; fuera de los discos el byte alto es siempre 0 y el bajo
toma 0..19 (ver tabla de desconocidos).

### Relación verificada: descripción = fila `nameIndex`

La descripción NO tiene campo propio: `desc_ES[nameIndex]` es la descripción
del objeto. Medido en 3.0.0 (ES): 4.000 filas de textpool, 1.746 con texto;
de las 4.011 filas con `nameIndex != 0`, 3.079 (76,8 %) caen en fila con texto
(azar con el margen 1.746/4.000 = 43,6 %); el barrido `desc[nameIndex + d]`
tiene su máximo en d = 0 (3.079; −1: 2.816; +1: 2.741; −3: 2.659; +3: 2.602).
De las 1.746 filas de desc con texto, 1.733 (99,3 %) son el `nameIndex` de
alguna fila (azar 1.114,8); 13 filas de desc con texto no tienen `nameIndex`
que las use. Los nombres: 2.515 ids con texto en cada idioma (los 9 idiomas
coinciden en el recuento: 2.515 / 1.746), 2.554 valores distintos de
`nameIndex` usados (2.495 con texto en ES, 59 sin texto).

### Fila vacía

Plantilla de fila vacía (56 B): 16 B a cero, u16 `0x270F` (9.999) en `+16`,
14 B a cero, u16 `0x270F` en `+32`, 22 B a cero.
`fila == plantilla` ⇔ `+42 == 0`, en las 6.000 filas: **1.822** vacías.
El centinela `+16 = 9.999` aparece en 2.032 filas (1.822 vacías + 210 vivas);
el de `+32` en 2.132 filas (1.822 vacías + 310 vivas).

## Campos medidos sin semántica demostrada (el kit no les da nombre)

`u16` en offset par salvo que se diga; recuentos sobre las 6.000 filas.

| offset | tipo | observado | estado |
|---|---|---|---|
| +0..+7 | — | 0 en 6.000/6.000 | **reservado** (cero verificado) |
| +8 | u16 | 14 valores: `0, 1, 10, 20, 25, 30, 50, 100, 200, 300, 400, 500, 1000, 2000`; 0 en 1.977 (1.822 vacías), 1 en 1.396, 100 en 746, 10 en 724, 1000 en 196; 500 en las 58 filas de disco | **inferencia**: escala comercial (valor/precio candidato; sin prueba de juego) |
| +10 | u16 | 0 en 6.000/6.000 | **reservado** |
| +14 | u16 | 0 en 6.000/6.000 | **reservado** |
| +16 | u16 | 2.162 valores distintos, 0..9.999; 9.999 en 2.032, 8.400 en 497, 9.800 en 295, 7.999 en 219, 9.900 en 162; 529 filas con `+16 == fila` | desconocido («contador de serie») |
| +18 | u16 | 31 valores, 0..2.561; no nulo en 145 filas = 30 grupos con el mismo nombre (28 de 5 filas con `+16`/`+32` correlativos, p. ej. 50 → +16 1.606..1.610; y 2 grupos de 3 y 2 filas) | desconocido |
| +20 | u16 | 283 valores, 0..368; 0 en 3.274, 18 en 1.411, 99 en 376, 1 en 242, 58 en 119; 48 en las 58 filas de disco; correlacionado con `+30` | desconocido |
| +22 | u16 | 435 valores, 0..4.869; 5.538 ceros (462 con valor, casi uno por fila) | desconocido |
| +24 | u16 | 5 valores: 0 (5.149), 34 (397), 40 (333), 185 (119), 43 (2); función de `+30`: 40 con `+30`∈{9 (101), 10 (232)}; 185 con `+30`=14 (119); 34 con `+30`∈{80 (376), 846..863, 922, 984}; 43 con `+30`=950 (2); 0 en el resto | **inferencia**: enumeración derivada del tipo `+30` |
| +28 | u16 | 6 valores: 0 (4.240), 41 (1.570), 34 (120), 39 (60), 42 (5), 108 (5); función de `+30`: 41 con `+30`=1 (1.551/1.552) y =10 (19/233); 39 con `+30`∈{932 (25), 939 (35)}; 34 con `+30`∈{14 (119), 150 (1)}; 42 con `+30`=49 (5); 108 con `+30`=3 (5); 0 en el resto | **inferencia**: enumeración derivada del tipo `+30` |
| +30 | u16 | 33 valores, 0..984; 0 en 3.520, 1 en 1.552, 80 en 376, 10 en 233, 14 en 119, 9 en 101, 49/3/36 en 5; particiona por clase de objeto (p. ej. 932 = materias primas de cosecha, 939 = platos cocinados, 9 = semillas, 10 = plantas maduras, 80 = regalos, 14 = papeles de pared, 49 = bebidas, 36 = pirotecnia) | **inferencia**: código de tipo (por correlación con los nombres; sin tabla de catálogo localizada) |
| +32 | u16 | 2.407 valores, 1..9.999 (nunca 0); 9.999 en 2.132, 9.600 en 836, 9.900 en 202, 9.700 en 115, 9.800 en 113; agrupa varias filas de `+16` (p. ej. 9.600 ← 8.400, 8.000, 8.800…; 9.700 ↔ 9.700 en 115/115) | desconocido («contador de serie») |
| +36 | u16 | 45 valores, 0..3.095; 0 en 5.448, 335 en 362, 757 en 37, 3.091 en 34 | desconocido |
| +38 | u8 | 0..19; fuertemente ligado a `+30` (p. ej. 10 en `+30`=9/10, 11 en `+30`=1, 18 en `+30`=0, 15 en `+30`=932/939/49, 6 en discos) | desconocido |
| +40 | u16 | 58 valores, 0..1.280; 0 en 5.911, 512 en 8, 256/768/1.024 en 7 | desconocido |
| +42 | u8 | clase mayor: 1 (3.107), 0 (1.822), 10 (605), 11 (347), 9 (119); `+42 == 0` ⇔ fila vacía | **medido** (código de clase; semántica desconocida) |
| +43 | u8 | clase menor: 0 (5.895), 1 (75), 8 (30); pares `(+42,+43)`: (1,0) 3.017, (0,0) 1.822, (10,0) 591, (11,0) 346, (9,0) 119, (1,1) 70, (1,8) 20, (10,8) 9, (10,1) 5, (11,8) 1 | **medido** (código de clase; semántica desconocida) |
| +44 | u16 | 47 valores, 0..1.577; 0 en 4.313, 256 en 1.036, 768 en 198, 1.024 en 147, 512 en 93 | desconocido |
| +46 | u16 | 28 valores, 0..2.050; 0 en 1.824, 15 en 955, 7 en 565, 1.538 en 357, 1.026 en 277 | desconocido |
| +48 | u8 | 0 (5.567), 1 (242), 2 (191) | desconocido |
| +49, +50 | u8 | 0 en 6.000/6.000 | **reservado** |
| +51 | u8 | 7 valores: 0 (5.936), 3 (17), 4 (11), 6 (11), 1 (9), 2 (8), 5 (8) | desconocido |
| +52 | u16 | 22 valores, todos combinaciones de bits altos (0 en 4.395, 8.192 en 1.056, 4.096/20.480/12.288 en 100, 8.704 en 54…; máx 45.312) | desconocido (máscara de bits) |
| +54 | u8 | 0 (3.811), 8 (1.256), 4 (624), 12 (153), 1 (86), 10 (70) | desconocido |
| +55 | u8 | 0 en 6.000/6.000 | **reservado** |

Bytes que son cero en las 6.000 filas: `0..7, 10, 11, 14, 15, 25, 29, 49, 50, 55`
(17 bytes; `+25` y `+29` son el byte alto de los u16 `+24` y `+28`).

### Qué no se ha demostrado

- Qué es `+16` / `+32` (dos contadores de serie que se solapan en grupos:
  `+16` más fino, `+32` agrupa varios `+16`). No son únicos por fila ni
  índices de ninguna tabla conocida; `+32` nunca vale 0.
- El significado de `+30` (tipo) y de sus derivados `+24`, `+28`, `+20`, `+38`:
  la partición se ve en los nombres, pero no se ha localizado tabla de
  catálogo que la defina; quedan como inferencia máxima.
- `+8` como valor/precio: escala comercial clara, sin prueba de juego.
- `+42`/`+43` (clases), `+36`, `+40`, `+44`, `+46`, `+48`, `+51`, `+52`, `+54`.
- Las 119 filas cuyo `+26` no apunta a una cabeza (24 destinos; algunos son
  ciclos o filas con `+26 = 0`, p. ej. filas 3500, 3501, 3502, 3503, 806).
- No hay un segundo índice de texto: las 18 tablas de texto son los 9 idiomas
  de nombres y 9 de descripciones, y la descripción se direcciona con
  `nameIndex` (arriba).

## Leer

```python
from pokopia import bases, tables, nombres
from pokopia.container import read_container, unpack_entry
b = bases.current()                       # 3.0.0 si el dump es el nuevo
spec = tables.get(b.item_table)           # #1097 o #983, según base
e, d = read_container(".../LI_C0_R.IDX", ".../LD_C0_R.BIN")
raw = unpack_entry(d, e[b.item_table], index=b.item_table)
fila = raw[spec.header + fila_i * spec.stride : ...]   # 56 o 68 B
name_index = int.from_bytes(fila[34:36], "little")
tabla_nombres = nombres.TEXT_TABLES["es"]              # #4919 / #4650
```

Campos declarados en 3.0.0 (`pkp row 1097 <fila>`): `variationIndex` (+12),
`familyHead` (+26), `nameIndex` (+34), `discOrdinal` (+39). El resto lo
imprime `pkp` como no declarado: `campos no declarados: N B (sin esquema; ver
docs/SPEC-ITEM-ROW.md)`.

## Escribir

`pkp mod` escribe por **id y offset**, con `expect` obligatorio:

```json
{"table": 1097, "row": 1324, "offset": 34, "type": "u16",
 "expect": "2278", "value": "2279", "why": "nameIndex ...", "confidence": "verified"}
```

- el `expect` se compara con el dump antes de tocar nada; si no cuadra, el
  mod no se aplica (`tests/test_mod_validate.py`).
- el payload del contenedor se reconstruye y **cambia solo** lo declarado; el
  layout de la fila (56 B, stride) lo fija `tables.get(base.item_table)`.
- los 12 B que 2.0.1a tenía en `+44..+55` **no existen** en 3.0.0: un mod que
  apunte a `offset` 56..67 con base 3.0.0 queda fuera de fila y se rechaza.
- un `offset` 44..55 en 3.0.0 direcciona el antiguo `+56..+67` (ver mapeo de
  arriba); sus campos siguen sin semántica demostrada también en 3.0.0.
