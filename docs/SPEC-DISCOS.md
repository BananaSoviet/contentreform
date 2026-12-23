# SPEC-DISCOS — tablas de disco y reparto: `#537`, `#23`, `#69`, `#1227`

Fecha de medición: 23-dic-2026. Dumps leídos en solo lectura. Todo lo que no
está demostrado se marca como **desconocido** y el kit no le da nombre.

Evidencia literal: `informes/t_25630c7e/evidencia/sonda01.txt` …
`sonda06_binario.txt` (sondas en `informes/t_25630c7e/sondas/`, carga común
`comun.py`). Informe de la tarjeta: `informes/t_25630c7e/INFORME.md`.
Antecedentes: H0 (`informes/t_edf6ef56/INFORME.md`) midió la cadena
`#1097 → #537 → #23` y dogfoodeó un disco H0 en juego; el informe externo H3
(copia en `informes/t_25630c7e/fuentes/t_c4abc095_INFORME_3.md`, §2 y §3)
aportó la geometría de `#69`/`#1227` y el desensamblado de `Drops::Roll`.
La sonda `sonda06_binario.py` relee por cuenta propia `Drops::Roll` y la vtable
de la clase de tabla 1227 desde `build/t_308c246b/nso300/` (`main` 3.0.0,
build_id `24b7f279…`).
No se ha ejecutado el juego ni se ha tocado el dump ni el save.

## Geometría

| base | tabla | papel | bytes | cabecera | fila | count | version |
|---|---|---|---|---|---|---|---|
| 3.0.0 | `#537` | fila de disco → cues | 4.888 | 64 | 24 B | 201 | 0 |
| 3.0.0 | `#23` | fila de cue (sonido) | 12.080 | 64 | 12 B | 1.001 | 2 |
| 3.0.0 | `#69` | celdas de disco por grupo | 6.208 | 64 | 12 B | 512 | 0 |
| 3.0.0 | `#1227` | reward sets (`Drops::Roll`) | 154.064 | 64 | 28 B | 5.500 | 0 |
| 2.0.1a | `#486` | análogo de `#537` (solo lista B) | 2.480 | 64 | 12 B | 201 | 0 |
| 2.0.1a | `#19` | análogo de `#23` | 12.080 | 64 | 12 B | 1.001 | 2 |
| 2.0.1a | `#64` | análogo de `#69` | 6.208 | 64 | 12 B | 512 | 0 |
| 2.0.1a | `#1107` | análogo de `#1227` | 154.064 | 64 | 28 B | 5.500 | 0 |

`#537` ocupa exactamente `64 + 24·201 = 4.888` B. `#486` ocupa
`64 + 12·201 = 2.476` B dentro de un payload de 2.480 B (4 B de cola) [P:
`sonda01.txt`].

## Qué es una fila

### `#537` — la fila de un disco

Su índice es el ordinal de disco `#1097.+39`: los 58 discos de `#1097` caen en
fila de `#537` (58/58) y no hay otra referencia a discos en el contenedor [P:
`sonda04.txt`, H0]. 60 filas no nulas: las 58 de disco más 50 y 51 (no son
discos; 50 trae la fila `#23` 126 en las tres listas y 51 la 594) [P:
`sonda05.txt`].

La fila son **tres listas paralelas de 3 `u16` cada una** (`A`, `B`, `C`; 3
huecos = hasta 3 versiones por disco) y **6 B de cola**. Cada `u16` no nulo es
la **fila de `#23`** que describe esa versión:

- 58 discos → 318 referencias a `#23` (106 versiones × 3 listas): 318/318 en
  rango 300..618, 318 filas distintas, todas con `cue_id != 0`, 318 `cue_id`
  distintos [P: `sonda05.txt`].
- Las tres listas de un mismo disco no comparten fila (0 de 318); dentro de una
  misma versión, `A`, `B` y `C` dan 3 `cue_id` distintos en 106/106 [P:
  `sonda05.txt`].
- `dur_s`/`bucle_s` coinciden entre las tres listas en 104/106 versiones; la
  excepción es el disco ord 17 (fila 3767) en sus dos versiones, donde `B` trae
  los dos valores permutados (A/C `[57,64]`, B `[64,57]`) [P: `sonda05.txt`].
- `flags` de `#23`: A `0xB00` ×106 y C `0xB00` ×106; B varía por grupo del
  disco: `0x100` ×83 (grupo 1), `0xA00` ×15 (grupo 10), `0xB00` ×8 (grupo 11)
  [P: `sonda05.txt`, H0]. Qué lista usa el juego en cada contexto (bolsa,
  detalle, reproducción) es **[NP]**; en el disco H0 firmado, las pistas se
  insertaron en `#23` y sonaron al reproducirse [H0].
- 2.0.1a `#486` es una sola lista de 3 `u16` + 6 B de cola: coincide con la
  lista `B` + cola de `#537` en **196/201** filas y con `A` o `C` en 143/201;
  las 5 diferencias son los discos nuevos 70–74 (poblados en 3.0.0, cero en
  2.0.1a) [P: `sonda05.txt`].

| off | tipo | nombre | confianza | medida |
|---|---|---|---|---|
| +0, +2, +4 | 3×`u16` | `cueA0`…`cueA2` | **verified** | fila de `#23` (lista A, versiones 0..2); 106 valores no nulos, 398..610; 0 = sin versión |
| +6, +8, +10 | 3×`u16` | `cueB0`…`cueB2` | **verified** | fila de `#23` (lista B, versiones 0..2); 106 valores no nulos, 300..602; coincide con `#486` 2.0.1a |
| +12, +14, +16 | 3×`u16` | `cueC0`…`cueC2` | **verified** | fila de `#23` (lista C, versiones 0..2); 106 valores no nulos, 496..618 |
| +18..+23 | 6×`u8` | — | **desconocido** | primeros `nvers` bytes = `k` constante por disco (1..4: 20/20/11/7 discos), resto ceros; los no-discos 50 y 51 traen `k=2` y `k=0`. Semántica de `k`: **desconocida** (no correlaciona con duración, `nvers` ni grupo) |

**Con nombre en `#537`: 9 campos `u16` = 18 B de 24 (75,0 %), todos
`verified`; 6 B de cola desconocidos.**

La fila `#537` y su cola de 2.0.1a son la prueba geométrica de que los `u16`
son filas de `#23`: todos los valores caen en el bloque de cues de disco
(300..618) y H0 reprodujo una pista puesta en `#23` apuntada desde ahí.

### `#23` — fila de cue (apoyo)

Fila de 12 B: `cue_id u32@0` (stream del banco o del `.srst`),
`duracion_s u16@4`, `bucle_s u16@6`, `flags u32@8` [H0, `t_edf6ef56` §2.3].
En 3.0.0 los discos usan las filas 300..618 (318 usadas por discos + la 594 que
usa el no-disco 51); 428 filas tienen `cue_id != 0` [P: `sonda05.txt`].
Confianza de los cuatro campos: **inference** (procedencia de los valores y
reproducción H0; la semántica exacta de los bits de `flags` sigue inferida).
**12 de 12 B (100 %) con nombre.**

### `#69` — celdas de disco por grupo (auxiliar; consumidor NO LOCALIZADO)

512 filas de 12 B = 6.208 B. 288 filas con `item != 0`, 58 `item` distintos =
**los 58 discos de `#1097`** (`+20 == 48`), 0 huérfanos, 0 discos ausentes;
224 filas con `item = 0`: 223 casillas vacías idénticas
(`00000000 ffffffff 0000000a`) más la fila 0
(`00000000 ffffffff 00000000`) [P: `sonda05.txt`]. 2.0.1a `#64` repite la
forma: 278 celdas con item, 53 discos distintos = los 53 discos de `#983`,
233 casillas vacías + fila 0 [P: `sonda05.txt`].

No hay código localizado que lea `#69` (H3 §3.3 y §8: su vtable de clase y su
constructor existen, pero no se encontró el sitio que la indexa). Queda
**desconocido** qué hace el juego con esta tabla y qué significan `a..e`; lo
único demostrado es la forma y que `item` es una fila de `#1097` con marca de
disco.

| off | tipo | nombre | confianza | medida |
|---|---|---|---|---|
| +0 | `u16` | `item` | **verified** | fila de `#1097` con marca de disco (`+20==48`): 288 celdas, 58/58 discos, 0 huérfanos; 2.0.1a: 278 celdas, 53/53 discos; 0 = casilla vacía |
| +2 | `u16` | `a` | **unknown** | 1 en 282 celdas; 12 en 6 (las de `item=3764`); 0 en las 224 sin item |
| +4 | `u16` | `b` | **unknown** | `0xFFFF` en 282; 3764 en las 6 de `a=12` (las de `item=3764`) |
| +6 | `u16` | `c` | **unknown** | `0xFFFF` en las 512 filas |
| +8 | `u8` | `d` | **unknown** | 10 en las 288 con disco; 0 en las 224 sin item |
| +9 | `u8` | `e` | **unknown** (medido cero) | 0 en las 512 filas |
| +10 | `u16` | `grupo` | **inference** | clave de agrupación; ver tabla de grupos |

Grupos medidos por `u16@10` (3.0.0; padre `#64` 2.0.1a entre paréntesis) [P:
`sonda05.txt`]:

| grupo 3.0.0 | grupo 2.0.1a | filas | discos (ordinales) |
|---|---|---|---|
| `0x0100` | `0x0001` | 43 | los 43 base (1–43) |
| `0x0200` | `0x0002` | 43 | los 43 base (1–43) |
| `0x0300` | `0x0003` | 43 | los 43 base (1–43) |
| `0x0400` | `0x0004` | 43 | los 43 base (1–43) |
| `0x0C00` | `0x000C` | 43 | los 43 base (1–43) |
| `0x0500` | `0x0005` | 10 | Pase (55–64) |
| `0x1100` | `0x0011` | 58 | los 58 (1–74) |
| `0x0009` | — | 5 | nuevos 3.0.0 (70–74) |
| `0x0A00` | `0x000A` | 223 / 233 | casillas vacías (`item=0`) |
| `0x0000` | `0x0000` | 1 | fila 0 |

En 3.0.0 los 7 códigos antiguos están en el byte alto (`grupo<<8`); los 5
discos nuevos llevan `09 00` (`0x0009`, byte bajo). En 2.0.1a los 7 códigos
antiguos son `1..17` en el byte alto del u16 (`0x0001`…) y las vacías
`0x000A`. Si son dos campos `u8` o un `u16` es **desconocido**; se declara
`u16 grupo` porque es la lectura que encaja con la columna de 12 B.
La correspondencia grupo ↔ zona/familia de reparto es **[H]**, no probada:
coincide con los bloques de sets de `#1227` (los grupos de 43 con los sets
base/estáticos, `0x0500` con los del Pase, `0x0009` con los 5 nuevos) y con el
disco 3764 (ord 14), único con `a=12`/`b=3764` en sus 6 celdas de los grupos
`0x0100`,`0x0200`,`0x0300`,`0x0400`,`0x0C00`,`0x1100` [P: H3 §2.3 y
`sonda05.txt`].

**Con nombre en `#69`: 4 de 12 B (33,3 %)** = `item` 2 B `verified` + `grupo`
2 B `inference`; **1 B medido cero** (`e`); **7 B desconocidos** (`a` 2 B,
`b` 2 B, `c` 2 B, `d` 1 B).

### `#1227` — reward sets que lee `Drops::Roll`

5.500 filas de 28 B. 1.038 filas con contenido (1.037 con algún item; la 5048
solo tiene `count0=1, weight0=10000, item0=0`), filas 0 y 5499 vacías; 769
filas `flags=0` y 269 `flags=1` [P: `sonda05.txt`].

El consumidor está en `main` 3.0.0 (`Drops::Roll @ 0x823b38`), releído en
`sonda06_binario.txt`: lee el id de set `ldrh w22,[x3]`, saca la fila con la
vtable de la clase de tabla 1227 (su `+0x48` devuelve `mov w0,#0x4cb` = 1227),
comprueba un `rand(1..10000)`, lee `flags` en el byte `+0x18` y separa dos
caminos por el bit 0; el camino `0` resta pesos `[+8,+0xa,+0xc,+0xe]` y el
camino `1` hace un `rand(1..10000)` por slot contra cada peso; el item sale de
`[+0x10,+0x12,+0x14,+0x16]` enmascarado `& 0x1fff` y rechaza ids fuera de
`1..0x176f`; el `count` se lee de `[+0,+2,+4,+6]` (`ldrh` y `strb` a la
entrada) [P: `sonda06_binario.txt`].

La regla del desensamblado predice el contenido y se cumple en las 5.500
filas: `flags` solo toma 0/1; las 5.231 filas `flags=0` tienen suma de pesos
≤ 10.000 (máximo 10.000); las 269 `flags=1` tienen cada peso ≤ 10.000 [P:
`sonda05.txt`]. Esa es la segunda prueba de los campos.

| off | tipo | nombre | confianza | medida |
|---|---|---|---|---|
| +0, +2, +4, +6 | 4×`u16` | `count0`…`count3` | **verified** | cantidad del slot (`strb` al stack +0xc); 0..50; 1 fila con `count=0` e item>0 (103) y 3 con `count>0` e item=0 (3503, 4534, 5048) |
| +8, +10, +12, +14 | 4×`u16` | `weight0`…`weight3` | **verified** | peso del slot sobre 10.000; 0..10.000; `flags=0` → suma ≤ 10.000 (5.231/5.231); `flags=1` → cada uno ≤ 10.000 (269/269); 3 filas con peso>0 e item=0 (las mismas 3503, 4534, 5048) |
| +16, +18, +20, +22 | 4×`u16` | `item0`…`item3` | **verified** | `ItemId` = valor `& 0x1fff`; usados 2..4797 (857 distintos), todos fila de `#1097`; los 70 sets de disco usan 58/58 discos |
| +24 | `u8` (dentro de `u16` en registry) | `flags` | **verified** | solo 0/1; bit 0 = 0 roll sustractivo (5.231 filas), 1 roll independiente por slot (269) |
| +25..+27 | 3 B | — | **verified** (cero) | 0 en las 5.500 filas; el `u16 reservado@26` del registry cubre +26..+27 y +25 queda en el byte alto de `flags` |

**Con nombre en `#1227`: 25 de 28 B (89,3 %)** = 24 B de los tres arrays
`u16[4]` + 1 B de `flags`; **3 B medidos ceros** (+25..+27); **0 B
desconocidos**.

Sets de disco: 70 filas con algún item de disco, todas con la misma forma
`counts=(1,0,0,0)`, `weights=(10000,0,0,0)`, un solo item, `flags=0`;
cubren los 58 discos sin ausentes. Rango de ids 2..5495; el item 54 no aparece
en ningún set. 2.0.1a `#1107` repite la forma: 5.437/5.500 filas idénticas a
`#1227`, 63 distintas (61 solo en 3.0.0, 2 con item distinto: 5041 y 5048),
977 filas con item, 65 sets de disco = 53/53 discos [P: `sonda05.txt`].
Que el juego lea **esta** copia de la tabla en tiempo de ejecución y aplique
`weight`, `count` y `flags` como dice el desensamblado no se ha probado en
partida: **[NP]** (plan A/B/C de H3 §6).

Anomalías medidas (se conservan como datos, sin interpretar): fila 103 con
`count0=0` e `item0=1593`; filas 3503 (slot 1: `count=1`, `weight=10000`,
`item=0`) y 4534 (igual, `item0=3835` y slot 1 vacío en item pero con
count/weight); fila 5048 (`count0=1`, `weight0=10000`, `item0=0`).

## Cruce con el save 3.0.0 (solo lectura)

Save de Edu `…/save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN`
(3.0.0, inventario de 130 huecos en `inventory@0x479AA2`): 114 huecos
ocupados, 110 ids distintos (1..3998). Hay **4 discos en el inventario**:
3751, 3760, 3764, 3768 (cantidad 1 cada uno); los 4 están en `#69` y en
`#1227`, y los 4 son filas de `#1097` con `+20==48`. Ningún id del inventario
sale de `#1097` (`< 6000`) [P: `sonda05.txt`]. No se ha escrito en el save.

## Límites y lo que NO se ha demostrado

1. `#537`: qué significa la cola `k` (1..4) y qué lista (`A`/`B`/`C`) usa el
   juego en cada contexto. **[NP]**.
2. `#69`: quién lee la tabla y qué son `a`, `b`, `c`, `d`, `e`; el
   significado de la clave `grupo` (zona, familia o tanda) y por qué los 5
   discos nuevos guardan `0x0009` con el byte bajo. **[NO LOCALIZADO]**
   (H3 §3.3).
3. `#1227`: la lectura del binario y los invariantes están medidos; la
   ejecución en partida (`Drops::Roll` leyendo esta tabla del dump y el
   reparto por zona/día de los 70 sets) es **[NP]**.
4. `#1227` guarda 3 filas con peso sin item y 1 con count 0 e item; se
   documentan pero no se interpretan.
5. La equivalencia `#69 ↔ #64` y `#1227 ↔ #1107` se apoya en que repiten
   geometría, grupos, sets de disco y filas idénticas (5.437/5.500 en el
   reward set); para `#537 ↔ #486` la coincidencia byte a byte es 196/201
   (solo faltan los 5 discos nuevos). No hay prueba funcional de 2.0.1a.

## Leer

```python
import struct
from pokopia import bases, tables

b = bases.current()                      # 3.0.0
# payload = entrada desempacada del contenedor (container.unpack_entry)
s537 = tables.get(537, "3.0.0")          # 24 B/fila, 201 filas
s69 = tables.get(69, "3.0.0")            # 12 B/fila, 512 filas
s1227 = tables.get(1227, "3.0.0")        # 28 B/fila, 5500 filas

def fila(payload, spec, i):
    o = spec.row_offset(i)
    return payload[o:o + spec.stride]

f537 = fila(payload, s537, ordinal)         # ordinal = #1097[item].+39
cues = struct.unpack_from("<9H", f537)      # A0..A2, B0..B2, C0..C2
f69 = fila(payload, s69, i)
item69, a, b_, c, d, e, grupo = struct.unpack_from("<6H", f69)  # ojo: d/e son u8
f1227 = fila(payload, s1227, set_id)
counts = struct.unpack_from("<4H", f1227, 0)
weights = struct.unpack_from("<4H", f1227, 8)
items = struct.unpack_from("<4H", f1227, 16)
flags = f1227[24]
```
