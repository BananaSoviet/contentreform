# SPEC-PIEZA-VARIACION — las filas de variación (`#45` / `#41`) y de pieza (`#44` / `#40`)

Fecha de medición: 23-dic-2026. Dumps leídos en solo lectura. Todo lo que no
está demostrado se marca como **desconocido** y el kit no le da nombre.

Evidencia literal: `informes/t_aa7e83c9/evidencia/sonda01.txt` … `sonda18.txt`
(sondas en `informes/t_aa7e83c9/sondas/`, carga común `comun_aa.py`); el informe
de la tarjeta es `informes/t_aa7e83c9/INFORME.md`.
Referencia externa: `berichan/PokoHex` (GPL-3.0), `PokoHex.Parsing/GameMapDumper.cs`
(lectura de `variations[64+var*16]` y `parts[64+part*80]`) y
`PokoHex.Core/Save/StageSave.cs` / `MapPart.cs` (campo `Variation` de 12 bits
en `Location`).

## Geometría

| base | tabla | papel | bytes | cabecera | fila | count | version |
|---|---|---|---|---|---|---|---|
| 2.0.1a | `#41` | variaciones | 65.600 | 64 | 16 B | 4.096 | 3 |
| 3.0.0 | `#45` | variaciones | 65.600 | 64 | 16 B | 4.096 | 3 |
| 2.0.1a | `#40` | piezas | 327.744 | 64 | 80 B | 4.096 | ? |
| 3.0.0 | `#44` | piezas | 344.128 | 64 | 84 B | 4.096 | ? |

La fila de pieza de 3.0.0 es la de 2.0.1a con 5 B nuevos en `+38..+42`:
`[0:38] + [38:43] + [38:79]` (ver `informes/t_d263c153/INFORME.md` y
`sonda07.txt`).

## Qué es una fila de cada tabla

**`#45` / `#41` — variación de pieza colocable.** Su índice de fila es el campo
`variation` que el save guarda por cada parte colocada: los 12 bits bajos de la
palabra `Location` de cada entrada del *part pool* (`+0x587723`, 16 B por
parte; `MapPart.Variation = Location & 0xFFF` en PokoHex `MapPart.cs`). En las
tres zonas no vacías del save 3.0.0 (`G00/STGDAT02`, `G00/STGDAT03`,
`B00/STGDAT01`) las **16.563** partes con `variation != 0` caen en fila
poblada de `#45` (**16.563/16.563 = 100 %**) [P: `sonda08.txt`]. La fila 0 es
el vacío (`variation == 0`, una sola parte en cada una de las tres zonas;
PokoHex hace `continue`).

Por el otro lado, `#1097.+12 variationIndex` apunta a la misma tabla: 3.334
valores no nulos, 1.961 distintos (1..3.351), 2.974 (89,2 %) en fila poblada
de `#45` frente al 52,8 % de base de la tabla; 1.747 de las 2.163 filas
pobladas de `#45` tiene al menos un objeto que las usa [P: `sonda03.txt`].

**`#44` / `#40` — pieza colocable.** Es la definición de una pieza: el objeto
(`+6 item` → `#1097`) más datos de colocación. Su índice de fila es el `partId`
que lee `#45.+4` (2.163/2.163 en rango; 1.726 `partId` distintos). En 3.0.0
las 4.096 filas son no nulas, 2.130 con `+6 != 0` y 1.966 con `+6 == 0`
(piezas sin objeto, las de terreno/bloques del catálogo de la rejilla).

**¿Son la misma cosa las filas `i` de `#45` y `#44`? No.** El vínculo es por
valor (`#45.+4 → #44`), no por posición: `partId == fila` sólo en 1/2.163
filas de `#45`; `#44[i].+0 == #45[i].+0` en 1.201/4.096 y `== #45[i].+4` en
1.177/4.096; `#45[i]` poblada y `#44[i].+6 != 0` en 1.279 filas (esperado por
azar 1.124,9 = 2.163×2.130/4.096) [P: `sonda03.txt`, `sonda07.txt`]. Las dos
tablas reservan 4.096 filas y comparten índice sólo como capacidad.

Los identificadores de bloque de la rejilla (11 bits bajos de cada celda) **no
son variaciones**: caen en fila poblada de `#45` sólo en el 76,0 %, 95,4 % y
75,0 % de las celdas de las tres zonas [P: `sonda08.txt`]; son el catálogo de
bloques que ya describe `docs/MOD-FORMAT.md` §19, y coinciden con variaciones
sólo en parte.

## Campos de `#45` / `#41` (fila 16 B, idéntica en ambas bases)

| off | tipo | nombre | confianza | medida |
|---|---|---|---|---|
| +0 | u16 | `modelId` | **verified** | → tabla de aspecto/modelo (`#48` 3.0.0 / `#44` 2.0.1a, 4.096×100): forma en `+0x5B` → `#46` (4 B, `w,h,d`). PokoHex `GameMapDumper.cs` `variation[0]`. 3.0.0: 1.713 distintos (1..3.308), 0 fuera de rango, 1.713/1.713 con dimensiones > 0; 2.0.1a: 1.528 distintos, 1.528/1.528 [P: `sonda06.txt`, `sonda18.txt`]. Detalle de `#48`/`#44` y `#46`/`#42`: `docs/SPEC-ASPECTO-MODELO.md` |
| +2 | u16 | `reservado` | **verified** (cero) | 0 en las 4.096 filas de las dos bases [P: `sonda01.txt`] |
| +4 | u16 | `partId` | **verified** | → tabla de piezas (`#44` 3.0.0 / `#40` 2.0.1a). PokoHex `GameMapDumper.cs` `variation[4]`. 2.163/2.163 en rango (1.726 distintos, máx 4.090); 1.553 distintos en 2.0.1a [P: `sonda03.txt`, `sonda18.txt`] |
| +6 | u16 | — | **desconocido** | 980 filas != 0, 227 distintos (máx 60.650; top 137 en 210 filas, 24 en 93, 115 en 63); no es índice de `#44`/`#47`/`#48`/`#1097` (sólo 176/227 en rango y sin encaje de contenido) [P: `sonda06.txt`, `sonda09.txt`] |
| +8 | u16 | — | **desconocido** | byte bajo ∈ {0x00, 0x1e, 0x22, 0x23, 0x25, 0x26}; byte alto 0..7 (top 5: 1.310 en 658 filas) [P: `sonda06.txt`] |
| +10 | u8 | `group` | **inference** | mismo dominio que `#1097.+42` (1: 1.488, 10: 361, 11: 200, 9: 114) e igual a `+42` en 2.408/2.974 (81,0 %) de los objetos con variación poblada; 566 discrepan (variaciones de grupo base usadas por objetos de otro grupo) [P: `sonda09.txt`] |
| +11 | u8 | — | **desconocido** | 124 filas != 0, 104 distintos (top 65 ×5, 18 ×4, 24 ×4) [P: `sonda06.txt`, `sonda12.txt`] |
| +12 | u16 | — | **desconocido** (banderas) | 18 filas != 0: bits 0, 8, 9, 10, 11, 12 (valores 1, 256, 512, 768, 1024, 1280, 1536, 2048, 2304) [P: `sonda06.txt`] |
| +14 | u16 | — | **desconocido** (banderas) | bit 13 (`0x2000`) en las 2.163 filas pobladas; bits 2..10 y 12 variables (top 0x2380 ×630, 0x2208 ×284, 0x2000 ×242) [P: `sonda06.txt`] |

**Con nombre en `#45`: 3 de 8 campos = 5 B de 16 (31,3 %)**; 2 B son ceros
medidos; **9 B siguen desconocidos** (+6, +8, +11, +12, +14).

Invariantes por pieza: agrupando las variaciones que apuntan a un mismo
`partId`, los u16 que varían dentro del grupo son `+0` (modelo), `+8`, `+10` y
`+14`; `+4` y `+6` son constantes (por construcción de `+4`; `+6` constante en
todas las piezas con más de una variación probadas: las 3 mayores) [P:
`sonda09.txt`].

## Campos de `#44` / `#40` (fila 84 B en 3.0.0, 80 B en 2.0.1a)

| off | tipo | nombre | confianza | medida |
|---|---|---|---|---|
| +0 | u16 | `basePieceId` | **inference** | pieza canónica de la que copia la fila: `== fila` en 1.257/4.096; `0` en 2.533; otra fila en 307. De esos 307, 274 difieren de su destino en ≤ 3 u16 (mediana 3) frente a mediana 19 en 300 pares al azar, y los 307/307 destinos tienen `+0 == fila` (47 destinos distintos); los campos que suelen diferir son `+6` (267, otro objeto), `+22` (229) y `+4` (201). En las variaciones: `#44[partId].+0 == partId` en 1.410/1.738 no nulos (81,1 %). Igual en 2.0.1a (`#40`: 1.257 / 294 / 2.546, mediana 3) [P: `sonda10.txt`, `sonda13.txt`, `sonda14.txt`, `sonda18.txt`] |
| +2 | u16 | — | **desconocido** | 887 filas != 0, 249 distintos (máx 331; top 13 ×206, 197 ×74, 169 ×60) [P: `sonda02.txt`] |
| +4 | u16 | — | **desconocido** | 2 valores dominantes (58, 59, 52) y 12 distintos [P: `sonda02.txt`] |
| +6 | u16 | `item` | **verified** | fila de `#1097` / `#983`: PokoHex `GameMapDumper.cs` `part[6]`. 3.0.0: 2.130 no nulos, 1.942 distintos (1..4.791), todos < 6.000, 1.859 (87,3 %) en fila viva de `#1097`; igual a `#40.+6` de 2.0.1a en 3.776/4.096 filas [P: `sonda03.txt`, `sonda07.txt`] |
| +8 | u16 | — | **desconocido** | 2 en 564 filas, 42 en 12, 16 en 6 [P: `sonda02.txt`] |
| +10 y +18 | u16 | — | **desconocido** | mismo valor en 4.095/4.096 filas; `+11` == `+19` en 4.095/4.096 (par duplicado, con 1 fila de diferencia) [P: `sonda02.txt`, `sonda07.txt`] |
| +14 | u16 | `sameNameItemRow` | **inference** | fila de `#1097` del mismo nombre que `+6`: 59 filas != 0 en 3.0.0, 54 con destino vivo y las 54 con el mismo nombre que su `+6` (54/54); de esos 54 pares la fila destino difiere de la del `+6` sólo en los bytes 16, 32 y 53 de `#1097` (53 pares; 1 par además en 33 y 45). En 2.0.1a: 54 != 0 y 54/54 mismo nombre; `+14` igual entre bases en 4.091/4.096 filas [P: `sonda15.txt`] |
| +20 | u16 | `placeClass` | **inference** | clase de colocación: 1 en 3.858 filas; **10 en 207** (paredes, tejados, cristales, aleros); **5 en 30** (escaleras, postes inalámbricos, cuerdas, focos, ventanas de guillotina, valla en arco); 0 en 1 [P: `sonda16.txt`, `sonda17.txt`] |
| +24 | u16 | `categoryId` | **inference** | cubeta en decenas/millares que agrupa familias de objetos: 0 en 1.847; 40 flores (174), 80 arbustos (75), 400 cortinas y colgantes (530), 1.000 kits y corales (250), 300 paredes/aleros/menas (696), 200 juguetes y café (317), 500 (64), 600 (43), 100 piedra y arena (25) [P: `sonda17.txt`] |
| +28 | u16 | `surfaceId` | **inference** | familia de superficie/material (18 valores): 0 ninguna (2.494), 18 paredes/alero (68), 9 mineral/hielo (8), 7 arena (13), 4 arbustos (81), 1 tierra labrada (84), 5, 6, 11, 2 (393) [P: `sonda17.txt`] |
| +30 | i16 | `temperature` | **inference** | valor térmico con signo: 0 en 4.064 filas; +12 en 13 (lava, antorcha, fogata, cañón de fuego, estufa, chimenea); -12 en 8 (neveras, expositor de pasteles, roca helada, ventilador); -2 en 6 (hielo, copa de postre, carámbanos); +2 en 3 (roca con magma, velas); +6 en 2 (pedrusco ardiente, agua termal). Predicción por léxico de nombre+descripción: `+30>0` → léxico de calor 17/18, `+30<0` → léxico de frío 11/13; control `+30==0`: 59/1.828 y 11/1.828; 3 fallos (antorcha de pared, expositor de pasteles, copa de postre Buneary). Mismo dominio en 2.0.1a (4.096/4.096 filas iguales) [P: `sonda12.txt`, `sonda14.txt`, `sonda15.txt`] |
| +32 | u8 | — | **desconocido** | 1 (3.652), 2 (380), 3 (56), 4 (7), 5 (1) [P: `sonda02.txt`] |
| +38..+42 | 5×u8 | `new_38` … `new_42` | **desconocido** | bytes nuevos de 3.0.0; valores 0/1/2; 1.446 filas con alguno != 0 (top `00000` 2.650, `01011` 210, `01101` 140, `22222` 110; 57 patrones distintos con item vivo); de las 1.446, 1.409 son de objetos con `useKind == 2`, 14 con `useKind == 6`, 3 con `7`, 1 con `18`, 12 sin item vivo y 7 con `+6 == 0` [P: `sonda02.txt`, `sonda07.txt`, `sonda11.txt`, `sonda14.txt`] |
| +43 | u8 | — | **desconocido** | es el `+38` de 2.0.1a (corrimiento de 5 B); 89 valores distintos (0 en 1.978, 9 en 781, 10 en 450, 3 en 259, 1 en 224, 11 en 95, 19 en 81, 61/62 en 51). El valor 1 es la condición que PokoHex prueba como `part[0x26] == 1` junto a `model[0x5F] == 2`: se cumple en 58 variaciones de 3.0.0. Pista sin nombre: los 51 valores != 0 de `#1097.colorVariantId` (+40) caen en un único valor de `+43` distinto (51/51; las 5 flores de cada familia «flores bonitas/cuquis/elegantes/…» ocupan valores contiguos 39..93) [P: `sonda10.txt`, `sonda07.txt`, `sonda14.txt`] |
| +44..+83 | — | — | **desconocido** | resto de la fila; dominios en `sonda02.txt`. Columnas idénticas en las 4.096 filas: u8 9/21/29/33/83, y u8 74 == 77 en 3.0.0 (en 2.0.1a 3.936/4.096) [P: `sonda07.txt`] |

**Con nombre en `#44`: 7 campos de 16 bits (0, 6, 14, 20, 24, 28, 30) = 14 B de
84 (16,7 %)**; 2 B `verified` (`item`) y 12 B `inference`. En `#40` 2.0.1a son
los mismos 7 campos = 14 B de 80 (17,5 %). **70 B de `#44` siguen desconocidos**
(incluidos los 5 B nuevos `new_38..new_42`).

## Búsqueda del consumidor de `#44` en el binario 3.0.0 (negativa)

`t_25630c7e` localizó el consumidor de `#1227` (`Drops::Roll`) por su vtable
(`+0x48` → getter que devuelve el índice de tabla). Para `#44` se hizo el mismo
barrido: `sonda01`/`sonda02` dieron 13 vtables candidatas, 4 con `+0x48` →
getter que devuelve `44` (`0x33fe518` y `0x33fe4dc` → `0xbb5acc`; `0x33c3a9c` →
`0x5b8208`; `0x33c002c` → `0x6d6fc8`). Ninguna está referenciada: `sonda09` da
0 punteros (qword/dword) a `0x33fe518` en text/rodata/data y 0 `adrp+add` en
text; la extensión a las 13 candidatas y a la vtable conocida de `#1227`
(`0x340fd20`) también da 0 (este binario no enlaza sus vtables por dirección
explícita). `sonda05` (barrido lineal de 10.632.576 instrucciones de text) no
encuentra pares de offsets de la prueba de `sonda10` (`#0x2b`=43 y `#0x5f`=95).
`sonda13` (ventanas de accesos a offsets 0..83 sobre un mismo registro) sólo
devuelve copias/loops de 54 offsets, no un consumidor de la fila de pieza.
**No se ha localizado el consumidor de `#44`.**

## Lo que no se ha demostrado

- De `#45`: qué son `+6`, `+8`, `+11` y las banderas de `+12`/`+14`.
- De `#44`: 70 B siguen sin nombre. Los nombres `basePieceId`, `placeClass`,
  `categoryId`, `surfaceId`, `sameNameItemRow` y `temperature` son **inducidos**
  por reparto de nombres/descripciones y estadística, no por una prueba
  funcional; `item` es el único con referencia externa (PokoHex).
- El consumidor del binario 3.0.0 que lee `#44` no se ha localizado (ver arriba).
- Por qué `#44.+18 == #44.+10` y `+11 == +19` (duplicados); no se explica.
- Qué es `#44.+43` (89 valores; pista: 51/51 valores de `#1097.colorVariantId`
  caen en un `+43` distinto) ni qué son los bloques de banderas `+38..+42` y
  `+71..+79`.
- Por qué `#1097.+42` y `#45.+10` discrepan en 566 de 2.974 objetos.
- Por qué 18 de las 1.427 filas con item vivo y `+38..+42 != 0` no tienen
  `useKind == 2` (aunque 1.409 sí lo tienen).

## Leer

```python
from pokopia import bases, tables
b = bases.current()                        # 3.0.0
v = tables.get(b.variations_table)         # #45
p = tables.get(b.pieces_table)             # #44
# fila de variación v_i (16 B) y su pieza p_i (84 B) en el payload ya desempacado
var = payload[v.header + v_i * v.stride: v.header + (v_i + 1) * v.stride]
part_id = int.from_bytes(var[4:6], "little")
pieza = payload[p.header + part_id * p.stride: p.header + (part_id + 1) * p.stride]
item = int.from_bytes(pieza[6:8], "little")
```
