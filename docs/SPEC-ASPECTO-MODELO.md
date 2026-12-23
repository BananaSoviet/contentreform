# SPEC-ASPECTO-MODELO — la fila de aspecto/modelo (`#48` / `#44`) y la tabla de dimensiones (`#46` / `#42`)

Fecha de medición: 23-dic-2026. Dumps leídos en solo lectura. Todo lo que no
está demostrado se marca como **desconocido** y el kit no le da nombre.

Evidencia literal: `informes/t_083ec3cc/evidencia/sonda01.txt` … `sonda10.txt`
(sondas en `informes/t_083ec3cc/sondas/`, carga común `informes/t_aa7e83c9/sondas/comun_aa.py`);
el informe de la tarjeta es `informes/t_083ec3cc/INFORME.md`.
Referencia externa: `berichan/PokoHex` (GPL-3.0),
`PokoHex.Parsing/GameMapDumper.cs` (`GetPartList`), `PokoHex.Core/Strings/MapPartInfo.cs`
y `PokoHex.Tests/DumpTests.cs` (casos 1498 y 3197).

## Geometría

| base | tabla | papel | bytes | cabecera | fila | count | version |
|---|---|---|---|---|---|---|---|
| 3.0.0 | `#48` | aspecto/modelo | 409.664 | 64 | 100 B | 4.096 | 0 |
| 2.0.1a | `#44` | aspecto/modelo | 409.664 | 64 | 100 B | 4.096 | 0 |
| 3.0.0 | `#46` | dimensiones | 1.088 | 64 | 4 B | declarado 255 | 0 |
| 2.0.1a | `#42` | dimensiones | 1.088 | 64 | 4 B | declarado 255 | 0 |

`#46`/`#42` ocupan `64 + 256*4 = 1.088` B: el u32 de `+0` declara 255 filas
(`0..254`) y la fila física 255 es toda ceros. No confundir `#44` (pieza en
3.0.0) con `#44` (aspecto en 2.0.1a) [P: `sonda01.txt`, `sonda05.txt`].

## Qué es una fila de `#48`

**Una fila es el modelo/aspecto de un objeto colocado.** La cadena es la de
PokoHex `GameMapDumper.GetPartList`: `#45[i].+0 modelId` indexa `#48` (3.0.0) /
`#44` (2.0.1a); `#45[i].+4 partId` indexa la pieza `#44`/`#40`; el byte `+0x5B`
(`+91`) de la fila de modelo es `shape`, y `sizes[64 + shape*4]` de `#46`/`#42`
da las dimensiones. El índice de fila **es** el `modelId` de `#45.+0` y **es**
también el `variation` de 12 bits que el save guarda por cada parte colocada
(PokoHex `MapPart.cs`: `Variation = Location & 0xFFF`; en el save 3.0.0 las
16.563/16.563 partes con `variation != 0` caen en fila poblada de `#45`). El
save **no guarda ningún campo de `#48`**: guarda el índice de variación y el
juego resuelve variación → modelo → `shape` → dimensiones
[P: `../t_aa7e83c9/evidencia/sonda03.txt`, `sonda08.txt`].

En 3.0.0, `#45` usa 2.163 pares `(modelId, partId)` poblados: 1.713 modelos
distintos (1..3.308) y 1.726 piezas distintas; 63 modelos aparecen con más de
una pieza (máx. 201) y 72 piezas con más de un modelo (máx. 75); 8 pares
repetidos (máx. 12) [P: `sonda03.txt` §035]. El resto de filas de `#48`
(2.383) no las usa ninguna variación.

2.0.1a `#44` es el mismo formato: 3.702/4.096 filas idénticas byte a byte a
`#48` (1.534/1.713 de los modelos usados en 3.0.0); las diferencias por byte
son pequeñas y se concentran en `+8..+11` (40–43 filas) y `+98`/`+99` (278 y
285) [P: `sonda05.txt` §051].

## Mapa de la fila de 100 B (`#48` 3.0.0; `#44` 2.0.1a igual)

Censo sobre los 1.713 modelos usados (U); el censo de las 4.096 filas está en
`sonda15.txt` de `t_aa7e83c9`.

| offset | tipo | nombre | confidence | medida (U) |
|---|---|---|---|---|
| +0..+63 | 16×f32 | — | **desconocido** | 387/4.096 filas con algún byte != 0; se lee como 16 float32 con valores decimales (`-0.15`, `0.5`, `-0.1` en m=35; `0.16`, `-0.35`, `-25.0` en m=19; `200.0` solo en +36 de m=38; `2.5` solo en +28 de m=85); sin consumidor localizado [P: `sonda03.txt` §030, `sonda02.txt`] |
| +64..+67 | u32 de dos u16 | — | **desconocido** | el u16 de +64 es igual al de +66 en 4.095/4.096 y los bytes +65==+67 en 4.096/4.096; 183 valores distintos en U (1: 565, 0: 521, 4: 58, 459: 31, 16: 22) [P: `sonda04.txt`, `sonda05.txt`] |
| +68 | u16 | — | **desconocido** | 27 filas U != 0 (266, 197, 99, 499, …); 17 valores distintos [P: `sonda05.txt`] |
| +70 | u16 | — | **desconocido** | 107 filas U != 0, 72 valores distintos (top 58: 21, 63: 9, 59: 5, 112: 4). Agrupa por familia de nombre: `+70=58` en arbustos, `63` en «… en flor»/brotes, `112` en «… madura»; no es índice de `#1097` ni coincide con ninguna columna de la pieza [P: `sonda04.txt`, `sonda06.txt`] |
| +72 | u16 | — | **desconocido** | 13 filas U != 0 (25, 30, 107, 138, 1024, 1045, 136..143) [P: `sonda06.txt`, `sonda09.txt`] |
| +74 | u16 | — | **desconocido** | 1.686 filas U != 0; 1.553 valores distintos (0..3.793); 655 lo tienen igual a su propio índice y 1.031 apuntan a otro; **no es un puntero de fila**: 565 destinos no se usan en `#45` y muchos destinos son filas vacías (m=5→202, m=6→203, con `shape=0`); no coincide con `nameIndex`/`designId`/`designGroupId` del item (0/1.829) [P: `sonda09.txt` §071–073] |
| +76..+85 | 5×u16 | — | **desconocido** | casi siempre 0 (12–29 valores distintos en U; casos aislados) [P: `sonda05.txt`] |
| +86..+89 | 4×u8 | — | **desconocido** | 14/3/6/8 valores distintos; 0 en ≥ 1.612 filas [P: `sonda05.txt`] |
| +90 | u8 | — | **desconocido** | 0 en las 1.713 filas U y en las 4.096 [P: `sonda05.txt`] |
| +91 | u8 | `shape` | **verified** | índice de `#46`/`#42`: 101 valores distintos en U (1..179), ninguno 0 ni ≥255; 1.713/1.713 producen dims > 0 [P: `sonda05.txt` §053] |
| +92..+94 | 3×u8 | — | **desconocido** | 8/48/3 valores distintos; +94 ∈ {0,1,2} (0: 1.647, 2: 33, 1: 33) [P: `sonda05.txt`] |
| +95 | u8 | `modelClass` | **inference** | PokoHex lee `model[0x5F]==2` junto a `part[0x26]==1` (3.0.0: `#44.+43`) para su `CanEdit` («soft furniture and toys»); en 3.0.0 esa conjunción da 58 variaciones: saco de dormir, cama, sofá, cojín, peluche, cortina. Valores en U: 2 (951), 1 (635), 4 (563), 0 (14); el significado de 1 y 4 no está demostrado [P: `sonda05.txt` §054] |
| +96..+99 | u32 | — | **desconocido** | 125 valores distintos en U (top `0x20040400` 456, `0x20440400` 215, `0x22440400` 102, `0x24440400` 97, `0x00040c00` 79, `0x20058c00` 73, `0` 50); aspecto de banderas sin consumidor [P: `sonda05.txt`] |

**Con nombre en `#48`: 2 B de 100 (2 %)**: `shape` 1 B `verified` y
`modelClass` 1 B `inference`. 98 B siguen **desconocidos**. En `#44` 2.0.1a
la proporción es la misma (las posiciones coinciden).

## `#46` / `#42` — dimensiones

4 B por fila: `width`, `height`, `depth` (u8) y un byte reservado.

| offset | tipo | nombre | confidence | medida |
|---|---|---|---|---|
| +0 | u8 | `width` | **verified** | PokoHex `MapPartInfo.cs` publica `Width` y `DumpTests.cs` fija `Width=2` para la variación 1498 (shape 9) y `Width=1` para la 3197 (shape 1); reproducido en 2.0.1a (`#44`/`#42`): 1498 → item 1357, modelId 2005, shape 9, dims (2,1,1); 3197 → item 1628, modelId 690, shape 1, dims (1,1,1) [P: `sonda05.txt` §050] |
| +1 | u8 | `height` | **inference** | `MapPartInfo.cs` lo publica como `Height`; sin test que lo fije; coherente con el nombre del objeto: árboles shape 3/4 → 3/4, ventana/telescopio/lámpara flotante shape 2 → 2 [P: `sonda10.txt`] |
| +2 | u8 | `depth` | **inference** | `MapPartInfo.cs` lo publica como `Depth`; cama/saco/futón shape 45 → 2, sofá/mesa oriental shape 13 → 2, tabique grande shape 12 → 1 [P: `sonda10.txt`] |
| +3 | u8 | `reserved` | **verified** | 0 en las 255 filas declaradas y en la 256 física [P: `sonda01.txt`] |

Medidas de la tabla: 255 filas declaradas, todas con `w,h,d >= 1` (`w` 1..28,
`h` 1..15, `d` 1..16), 184 tuplas distintas, ninguna con ceros. La tupla
`(1,1,1)` aparece 72 veces: en las filas 0, 1, 84, 127, 164 y en el bloque
seguido 188..254 (67 filas de reserva). De las 255 filas declaradas, 101 son
referidas por los shapes usados en 3.0.0 (rango 1..179; `w` 1..28, `h` 1..10,
`d` 1..16) y 154 no las referencia ninguna variación; no se ha comprobado si
otro consumidor usa las no referenciadas [P: `sonda05.txt` §053, `sonda01.txt`].

**Con nombre en `#46`: 4 B de 4 (100 %)**: `width` y `reserved` `verified`,
`height` y `depth` `inference`.

## Cruce con `#45`, `#44` y `#1097`

- `shape` no es la categoría del objeto: de los 101 shapes usados, 78 tienen
  una sola `categoryId` (`#44.+24`), 71 un solo `surfaceId` (`+28`) y 98 un
  solo `placeClass` (`+20`); `shape=1` cubre 12 categorías distintas. `shape`
  es geometría (la fila de `#46`), no clasificación.
- `modelClass` (`+95`) no es `placeClass`: los tres valores `placeClass` (1, 5,
  10) aparecen en los tres valores 1/2/4 de `modelClass`; solo la conjunción
  `#44.+43 == 1 && +95 == 2` identifica el mobiliario blando (58 variaciones).
- Los u16 `+68/+70/+72/+74` no coinciden con `item`, `partId`, `shape` ni con
  columnas de `#1097` (`nameIndex`, `designId`, `designGroupId`: 0/1.829); un
  barrido previo de `+70/+72/+74` contra `#1097.+16/+20/+34/+40` dio 0
  coincidencias [P: `sonda04.txt` §043–044, `sonda09.txt` §073, `sonda10.txt`].

## Contraste con el binario 3.0.0 (negativo)

Barrido de las instrucciones `ldrb w?, [x?, #imm]` del segmento `text` de
`build/t_308c246b/nso300`: 135 lecturas con `+0x5B` y 92 con `+0x5F`. Solo 3
pares caen a ≤ `0x400` B; ninguno lee antes la fila con paso 100 (los 12 sitios
con `#0x64` cerca son sumas de bytes o structs de otro tamaño). La búsqueda de
vtable ya era negativa para `#44` (ver `docs/SPEC-PIEZA-VARIACION.md`). **No se
ha localizado el consumidor de `#48`/`#46` en este binario** [P: `sonda07.txt`,
`sonda08.txt`].

## Lo que no se ha demostrado

- Qué son `#48.+0..+63` (64 B, 387 filas no nulas), `+64..+67`, `+68`, `+70`,
  `+72`, `+74`, `+76..+85`, `+86..+90`, `+92..+94` y `+96..+99`.
- Qué significan los valores 0, 1 y 4 de `modelClass`; solo `== 2` tiene uso
  documentado en PokoHex y se corresponde con mobiliario blando.
- Que `height` y `depth` sean alto y fondo en ese orden: lo publica
  `MapPartInfo.cs` y encaja con los objetos, pero los tests de PokoHex solo
  fijan `width`.
- Si las 154 filas de `#46` no referidas por `#45` se usan en otro sitio.

## Leer

```python
from pokopia import bases, tables
b = bases.current()                       # 3.0.0: aspect_table=48, dimensions_table=46
m_spec = tables.get(b.aspect_table)       # 4096x100
d_spec = tables.get(b.dimensions_table)   # 256x4: 255 declaradas + 1 fisica a cero
# fila de modelo m_i y su shape -> dims
mod = payload[m_spec.header + m_i * m_spec.stride: m_spec.header + (m_i + 1) * m_spec.stride]
shape = mod[91]                           # +0x5B
dims = payload[d_spec.header + shape * d_spec.stride: d_spec.header + shape * d_spec.stride + 3]
width, height, depth = dims
```
