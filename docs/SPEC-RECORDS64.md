# SPEC-RECORDS64 — las 2.450 tablas `records64` sin campos del censo 3.0.0

Fecha de medición: 24-dic-2026. Dump 3.0.0 leído en solo lectura. Todo lo que no
está demostrado se marca como **desconocido** y el kit no le da nombre.

Evidencia literal: `informes/t_07b3758b/evidencia/sonda01.txt` …
`sonda15.txt` (sondas en `informes/t_07b3758b/sondas/`). Informe de la
tarjeta: `informes/t_07b3758b/INFORME.md`. Censo: `docs/CENSO-3.0.0.md` §6.3 y
`pokopia/tables/censo300.py` (`RECORDS64`). No se ha ejecutado el juego ni se
han tocado dump ni save.

## 1 · Qué es el cajón `records64`

La clase es **geométrica**: cabecera de 64 B (bytes 8..63 a cero, `count@+0`,
`version@+4`), cuerpo y cola opcional de 4 B (`64 + count·stride + tail`).
Aplica a 2.450 tablas sin campos en 3.0.0: **5.836.640 B** (2.454 / 6.013.880 B
sumando las 4 ya declaradas `#23/#537/#69/#1227`). Medido 2.450/2.450.

La geometría **no es una sola forma de datos**. Por la forma del cuerpo
(`sonda13.txt`):

| forma | tablas | bytes | qué es |
|---|---|---|---|
| `filas` | 1.636 | 4.079.976 | cuerpo interpretable como `count` filas de `stride` B |
| `constante` | 643 | 461.912 | `count=1` o todas las filas iguales |
| `con texto` | 169 | 1.291.584 | hay cadenas NUL-terminadas dentro del cuerpo |
| `pool4` | 2 | 3.168 | array de `u32` + pool de cadenas |

En las 171 con texto (`sonda11.txt`) el texto ocupa el final del cuerpo y va
precedido de un array de `count` entradas de 8 B (o 4 B) con valores dentro del
cuerpo: p. ej. `#1261` (300 filas de 23 B) tiene el primer texto en el byte 2401
del cuerpo y un array de 300 entradas de 8 B ocupa 0..2399. Los valores del
array **no son** offsets a los inicios de cadena (en `#1261`, 21/300 caen en un
NUL): su semántica es **desconocida**. Para esas tablas `stride` no es el ancho
de una fila real.

## 2 · Duplicados, bloques y tramos

- 459 grupos `(count, stride, version, tail)`; 423 pares `(count, stride)`;
  194 `count` y 38 `stride` distintos.
- 68 tramos de ids consecutivos (`sonda02.txt`).
- 57 grupos de payload idéntico (sha256): 1.325 tablas, 283.088 B.
- 22 bloques de ≥9 ids consecutivos con el mismo payload, p. ej. `#2250..2258`
  (9), `#5256..5264` (9), `#3042..3050` (9) y `#3636..3725` (90). El juego tiene
  9 idiomas; los bloques de 9 se interpretan como copias por idioma (el
  contenido es igual en las 9; en `#5256..5264` son plantillas).

## 3 · Contraste con 2.0.1a y con el binario

- **2.0.1a:** 2.125 de las 2.450 (2.056.352 B, 86,7 % de tablas) tienen el
  mismo payload (sha256) que una entrada 2.0.1a; 865 entradas 2.0.1a distintas.
  2.0.1a tiene 2.640 `records64` con el mismo criterio. Con 7.499 anclas de
  payload idéntico se alinea id↔id por tramos (`sonda07.txt`; deltas `+4`,
  `+58`, `+120`, `+145`, `+147`, `+206`, `+269`, `+392`, `+592`…).
- **Clase de tabla en `main` 3.0.0** (build `24b7f279…`, segmentos ya
  descomprimidos en `build/t_308c246b/nso300/`): 1.156 de las 2.450 (3.797.320 B,
  65,1 %) tienen un stub `mov w0,#id; ret` referenciado desde una vtable con la
  forma de la clase de `#1227` (vtable[0] = `0xb145c0`, +0x48 = stub)
  (`sonda04.txt`, `sonda09.txt`). El binario tiene 2.025 ids con stub y 1.272
  con esa forma de vtable.

## 4 · Tablas identificadas (53 de 2.450; 335.576 B)

### 4.1 Por los mapeos de Modtopia (`mappings/3.0.0.toml`, comentarios con ids 2.0.1a)

Los comentarios nombran 21 `records64` de 2.0.1a (`sonda06.txt`; 983 = items ya
conocido); 20 son tablas de esta lista. `2.0.1a → 3.0.0` por payload idéntico
o por el tramo de alineamiento (`sonda07.txt`). Grado: **inference** (el mapeo
comunitario nombra la tabla y la geometría casa; no se ejecuta el juego).

| #3.0.0 | #2.0.1a | c×s | qué es (comentario) | campos |
|---|---|---|---|---|
| `#55` | 51 | 128×92 | tabla de edificios (`ObjectIdToBuildingRow`) | desconocidos |
| `#75` | 70 | 2048×36 v3 | filas de condición de tienda (`EvalShopCondition`) | desconocidos |
| `#572` | 514 | 101×4 +4 | filas de materiales de gimmick (filas 0..100) | desconocidos |
| `#574` | 516 | 13×40 | umbrales de nivel de entorno por stage | `umbral_subida` u16[10] +0x00..0x12 **verified**; `umbral_bajada` u16[9] +0x14..0x24 inference |
| `#599` | 537 | 251×4 +4 | BGM por stage (`contents_bgm`) | `bgm_id` u16 +0 inference (169/251 ≠0, máx 176) |
| `#1073` | 960 | 201×72 v3 | selector de charla | desconocidos |
| `#1174` | 1054 | 101×24 | filas de grupo de hábitat (`group = +0x11`) | desconocidos |
| `#1213` | 1093 | 8×12 v2 | etapa del selector de charla (lee +6,+7,+8) | desconocidos |
| `#1225` | 1105 | 6×4 | bonus de instalación | `bonus` u32 +0 inference |
| `#1228` | 1108 | 32×16 | registros de materiales de gimmick | desconocidos |
| `#1326` | 1183 | 32×8 v2 | tabla de stages | `tipo_stage` u8 +2 inference (27/32 en 1..4; 5 en 0) |
| `#1345` | 1200 | 21×12 +4 | nivel de historia por fila | desconocidos |
| `#1348` | 1203 | 201×184 v3 | tabla de zona/quest | desconocidos |
| `#1351` | 1204 | 161×184 | tabla de zona/quest | desconocidos |
| `#1352` | 1205 | 161×184 | tabla de zona/quest | desconocidos |
| `#1353` | 1206 | 161×184 | tabla de zona/quest | desconocidos |
| `#1354` | 1207 | 161×184 | tabla de zona/quest | desconocidos |
| `#1355` | 1208 | 101×8 | quests en espera | desconocidos |
| `#1356` | 1209 | 201×28 +4 | fila de UI de misión | desconocidos |
| `#1357` | 1210 | 161×184 | tabla de zona/quest | desconocidos |

Pruebas de `#574`: los 10 `u16` de +0x00..+0x12 y los 9 de +0x14..+0x24 son no
decrecientes en las 13/13 filas (`sonda12.txt`), como predice el comentario
(«level = count of u16 thresholds ≤ points»).

Solapamiento fila a fila con 2.0.1a (`sonda16.txt`): 18 de las 20 tienen ≥92 %
de filas idénticas (12 al 100 %: `#572`, `#574`, `#1213`, `#1225`, `#1228`,
`#1345`, `#1348`, `#1351`, `#1352`, `#1353`, `#1354`, `#1357`); `#1073`
173/201 (86,1 %); `#75` 123/2048 (6,0 %, reformulada; es la única 2048×36 v3 de
3.0.0); `#1174` 93/101 frente a 24/101 del otro candidato de igual geometría
(`#1111`), lo que decide el mapeo. Los 20 mapeos por ancla/comentario quedan
como **inference**.

### 4.2 Por el contenido (texto o marcador identificador)

33 tablas: `#26` (3×40, nombres `TrackGain_*`), `#1229` (64×29, nombres
`Scene_*`), `#1261` (300×23, nombres `SE_EVT_*`), `#1281` (101×12, nombres
`SE_GMK_*`), `#1373` (1024×16, marcador `-2146826265` en 1.018 de 1.024
cadenas), `#1372` y `#1621` (texto JP), `#1599` (KR), `#1603` (FR), `#1607`
(DE), `#2522` (FR), `#2524` (DE), `#3511` (EN), `#3513` (IT), `#3517` (KR),
`#5256..#5264` (9 copias de plantillas con `<…>`), `#3042..#3050` (9 copias de
una cadena JP de 1 fila). Detalle en `sonda10.txt` (solo terminal),
`sonda14.txt`; sin texto de juego en el repo.
Grado: **inference** para qué son (el texto lo dice); campos **desconocidos**
el array de entradas; el pool es una lista de cadenas NUL-terminadas.

## 5 · Cobertura y descartes

- Con qué es: **53/2.450 tablas (2,16 %), 335.576/5.836.640 B (5,75 %)**.
- Con algún campo con nombre: 4 tablas (`#574`, `#599`, `#1225`, `#1326`);
  solo `#574` tiene un campo **verified**.
- Descartes medidos: los `u32` de las filas no son ktid de
  `kidstypeinfodb.yml` (0/1.461.225 coincidencias, `sonda08.txt`); el `main`
  3.0.0 no lleva lista de nombres de tabla (las cadenas «Table» de rodata son
  parámetros del motor, `sonda05.txt`); las 2.450 no tienen spec `records` con
  fields en `registry` (sonda01).
- Siguiente pista: el despachador de `main` que recorre clases de tabla
  (bucle sobre `vtable[+0x30]`, índice por `vtable[+0x48]` hasta `0x3260`, salto
  por `[clase+8]` ≤ `0x5c7` en una tabla de 16 B por entrada, `sonda05.txt`)
  puede dar el manejador de cada tabla grande sin identificar (`#1307`, `#1688`,
  `#538`, `#1186`, `#1068`, `#1635`, `#31`).
