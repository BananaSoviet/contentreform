# H3 · Cómo reparte el juego los CD de los tesoros y si un disco nuevo entra solo — medido en 3.0.0 (rev. 2)

**Tarjeta:** `t_c4abc095` · **Fecha:** 20-dic-2026 · **Base:** dump 3.0.0 `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs` + `base/exefs/main` (NSO0, 30.244.222 B) del mismo dump
**Alcance:** solo lectura del dump y del save; sin construir ni aplicar nada, sin lanzar el juego. Sondas en `sondas/`, salidas en `datos/`; nada escribe en el dump ni en el repo del kit. El NSO se descomprime a la caché temporal (`/tmp/t_c4abc095_nso`, `C:/Users/eduar/AppData/Local/Temp`), fuera del workspace.

Etiquetas: **[P]** = medido (comando y salida en este workspace) · **[H]** = hipótesis/lectura apoyada en datos o en desensamblado, no demostrada · **[F]** = fuente externa no verificada en dump ni en partida · **NO LOCALIZADO** = se ha buscado con la orden que se indica y no ha aparecido (no es «no existe»).

---

## 0 · Respuesta corta (rev. 2)

1. **El motor reparte los tesoros por «reward sets» (`Tabla #1227`) y el desensamblado lo confirma campo a campo.** `Drops::Roll` (`main+0x823b38`) lee, por el gestor de tablas (`TableMgr = main+0x36e3e38`), una fila de 28 B indexada por un `u16` (1..0x157a = 5.498) y hace tiradas de `rand(1..10000)` contra **`weight[4]` en +8/+0xa/+0xc/+0xe**, entregando **`item[4]` en +0x10..+0x16** con **`count[4]` en +0..+6**; el byte **+0x18 bit 0** cambia de un roll sustractivo a **rolls independientes por slot**. `#1227` (154.064 B = 64 + 28·5500) tiene exactamente esa geometría y 1.038 filas no nulas: 769 de un roll (suma de pesos ≤ 10000) y 269 de rolls independientes (cada peso ≤ 10000). **[P]** el desensamblado y la geometría; **[H]** (fuerte) que el dataset que lee `Drops::Roll` sea esta entrada `#1227` del contenedor: no se ha ejecutado el juego.
2. **El reparto de discos en esa tabla: 70 filas dan un disco con peso 10000 (certeza), y los 58 discos de `#1097` están todos.** Son 70 sets de un solo disco: 10 sets dedicados a los 10 discos estáticos (2171, 2172, 2173, 2291, 2292, 2374, 2375, 2376, 2457, 2458, más 4003 que repite el 3774), los 43 discos base en 5354..5368 y 5465..5492, los 10 del Pase (ord 55–64) en 4004..4013 más 2513, y los 5 nuevos (ord 70–74) en 4014..4018. **El pool de CDs del reparto = exactamente los 58 discos con nombre de `#1097`** (58 de 58 presentes, 0 ajenos). **[P]**
3. **`#69` NO es la tabla de probabilidades del reparto; sigue siendo candidata [H] a tabla auxiliar.** Es una tabla que el motor carga como cualquier otra (clase de tabla con *file index* 69: vtable `0x33ffbc0`, `Tables::TableListLoader` `main+0xb145c0`), de 512×12 B, que lista **items (filas de `#1097`) por grupo** con `a=1, b=0xFFFF, c=0xFFFF, count=10` y un campo de grupo (`0x0100..0x1100`, `0x0009`); no tiene probabilidades. **[P]** forma, contenido y carga; **NO LOCALIZADO** el código que la consume (ver §3 y §8).
4. **Un disco nuevo NO entra solo** *(condicionado a que el reparto sea `#1227`, §3.2, [H] fuerte; si el reparto fuera solo `#69`, la conclusión es la misma, porque 54 tampoco está en `#69`)*. La fila 54 de `#1097` (la plantilla de H0) **no está en `#1227`** (ninguno de sus 1.401 slots con item vale 54) **ni en `#69`**. Hace falta **una fila de reward set** en el reparto (campo item = 54, weight 10000) — y, si `#69` pinta algo, una fila por grupo; hay 223 casillas vacías en el grupo `0x0A00` más la fila 0. **[P]** que 54 no está en ninguna de las dos; **[H]** que eso baste para decir «no entra solo».
5. **Los 10 estáticos se pueden leer del dump:** son los 10 discos que tienen un **reward set dedicado de un solo disco al 100 %** en `#1227`; medidos dan exactamente las 10 filas externas {3751, 3755, 3756, 3757, 3760, 3762, 3763, 3764, 3765, 3774}. El campo que los marca no está en `#1097`; el trato distinto de 3764 en `#69` (`a=12, b=3764` en sus 6 filas) sigue sin explicación. **[P]** los sets; **[H]** el resto.
6. **«Quitar discos si son >10»:** en `#1227` la palanca es directa: poner `weight = 0` (o `item = 0`) en el set de ese disco. En `#69` la palanca correspondiente sería anular la fila (`item = 0`). Ambas se pueden escribir **hoy** en el kit por **offset absoluto** (ni `#1227` ni `#69` tienen `TableSpec`); validado en seco: `prueba-edit1227` y `prueba-edit69` → `OK (0 errores, 2 avisos)`. **NO LOCALIZADA** tabla de exclusión/desactivación (§5.2 y §8).
7. **Lo que exige partida:** confirmar que el motor usa esta `#1227` y no otra copia, quién lee `#69`, cómo se elige el reward set por zona/día (la regeneración de tesoros a las 5:00), el 10 % explosivo y el historial de clases de Bulbapedia **[F]**. Plan mínimo en §6.

---

## 1 · Método

- Kit: `C:/Proyectos/dev/contentreform-kit` (`from pokopia.container import ktgl`, `from pokopia import tables`, `tables.activate("3.0.0")`), python 3.11.15. Solo lectura (`ktgl.read_index`, `ktgl.unpack_entry`).
- **Binario (nuevo en rev. 2):** `sondas/s23_nso.py` descomprime los 3 segmentos de `base/exefs/main` con el decodificador LZ4-bloque de `C:/Proyectos/dev/pokopia-tools/tools/nso_dump.py` (importado, no copiado) y verifica el sha256 de cada segmento contra la cabecera NSO0: text `5cd0784f7902ff14…` 42.530.304 B, rodata `348ed92dba80d47f…` 11.550.660 B, data `cb3164182c736cae…` 2.852.128 B (`datos/s23_nso.txt`). Desensamblador: `capstone 5.0.7` instalado en python3.11 (`pip install --break-system-packages capstone`). Los mapeos de funciones de comunidad usados como pista son los de Recompia `modtopia/mappings/3.0.0.toml` (build id `24b7f279…` = el de este `main`).
- Censo de discos por **el carácter U+266A en el nombre ES** (`#4919`), validado con el ordinal `+39` y la aritmética `+38 = 256·ord + 6`. No se guarda ningún nombre del juego en disco; los nombres se imprimen solo a terminal (norma de contenido §1).
- Barridos del contenedor descomprimido: u16/u32 de filas de item; cabeceras `count`/`stride`; ids de reward set (`s28`, `s30`); referencias a las vtable y slots GOT del binario (`s29`, `s31`).
- Cruce externo: «Buried item» de Bulbapedia leída el **2026-12-20** (`oldid=4687603`, caché `%LOCALAPPDATA%/hermes/profiles/worker/cache/web/bulbapedia.bulbagarden.net-5720e2cbb7.md`); lista de estáticos en `C:/Proyectos/dev/pokopia-mods/docs/INVESTIGACION-CD-ESTATICOS-2026-11-22.md`. Ambas **[F]**.

### Sondas (rev. 2 añade s23–s32)

| fichero | qué mide | salida |
|---|---|---|
| `s1_discos.py` … `s22_campo_estatico.py` | censo, `#69`, `#537`, familias, zonas, estáticos (rev. 1) | `datos/s1..s22*` |
| `s17_lista.py` | lista de los 58 discos (fila, ordinal) y búsqueda de los 10 estáticos en tablas; **nombres solo a terminal, sin salida en `datos/`** | solo terminal |
| `s21_resumen.py` | cifras de `#1097`, `#69`, `#537` (rev. 1, se mantiene) | `datos/s21_resumen.txt` |
| `s23_nso.py` | descomprime `main` y valida sha256 de los 3 segmentos | `datos/s23_nso.txt` |
| `s24_disasm.py` | desensambla AArch64 (`func`) o busca `BL` al destino (`callers`) | `datos/s24_*.txt` |
| `s25_string_xref.py` | cadenas `LD_C0_R.BIN`/`LI_C0_R.IDX` y sus referencias ADRP+ADD | `datos/s25_*.txt` |
| `s26_mapa_tablas.py` | cabeceras/geometría de rangos de entradas y candidatos `count≈5498` (da `#1227`) | `datos/s26_mapa.txt` |
| `s27_reward_sets.py` | `#1227`: pesos, flags, filas con disco, estáticos | `datos/s27_reward_sets.txt` |
| `s28_refs_reward_sets.py`, `s30_reps.py` | ids de reward set con disco; barrido de referencias en el contenedor | `datos/s28*.txt`, `datos/s30_reps.txt` |
| `s29_xref_va.py`, `s31_got_ldr.py` | referencias ADRP+ADD a una VA de data y cargas de slots GOT | salida a terminal (§3) |
| `s32_cruce.py` | cruce `#1227` × `#69` × `#1097`, y comprobación de la semántica de `Drops::Roll` sobre `#1227` | `datos/s32_cruce.txt` |

---

## 2 · Geometría y cifras (3.0.0)

### 2.1 `#1097` — tabla de items (conocida)

`len 336.064 B = 64 + 56·6000`, `count 6000`, `ver 3`. **[P]**

- **58 filas de disco**: nombre ES con U+266A. Rachas: **2279–2288** (10), **2595–2599** (5), **3751–3790** (40), **3798–3800** (3). **[P]**
- Ordinal `+39` (`u8`): **1..43**, **55..64**, **70..74**. **[P]** · `nameIndex` (`u16` en `+34`): 2850–2889, 2902–2904, 2969–2978, 2610–2614. **[P]** · `+38` = **256·ord + 6** en las 58.**[P]**
- La **fila 54** (plantilla vacía de H0) no es disco y su `nameIndex` es 0x270F. **[P]**
- Recorridos los 56 offsets de la fila: **ningún campo marca a los 10 estáticos** (`s22`). **[P]**

### 2.2 `#1227` — tabla de reward sets (NUEVO; la que lee `Drops::Roll`)

`len 154.064 B = 64 + 28·5500`, `cabecera (5500, 0)`, fila de 28 B = 14 `u16`. **[P]** (`s27`, `s32`)

| offset | tipo | significado (del desensamblado, §3.1) |
|---|---|---|
| +0, +2, +4, +6 | `u16[4]` | **count** de cada slot (`strb` al stack +0xc; ≤ 255) |
| +8, +0xa, +0xc, +0xe | `u16[4]` | **weight** de cada slot, sobre **10000** (`rand(1..0x2710)`) |
| +0x10, +0x12, +0x14, +0x16 | `u16[4]` | **ItemId** (13 bits: `and #0x1fff`) del slot |
| +0x18 | `u8` | **flags**: bit 0 = 0 → un roll sustractivo; bit 0 = 1 → un roll **independiente** por slot |
| +0x19 | `u8` | 0 en todas |

Cifras medidas (`s32_cruce.txt`):

- **1.038 filas no nulas** (de las cuales 1.037 con item), ids usados **2..5495**; filas 0 y 5499 vacías. La función rechaza ids fuera de `1..0x157a` (5.498): `ldrh w21,[x1]; mov w9,#0x157a; sub w8,w21,#1; cmp w8,w9; b.hi` (`0x838804..0x838814`). **[P]**
- **769 filas** single-roll con peso (suma de pesos ≤ 10000, comprobado en todas) y **269 filas** multi-roll (`flags=1`, cada peso ≤ 10000, comprobado). Los flags no toman otro valor. **[P]**
- **Slots usados por fila:** 1 slot 749 filas, 2 slots 229, 3 slots 42, 4 slots 17. **[P]**
- **70 filas contienen un disco** y todas con peso **10000** y 1 solo item (certeza). 58 discos distintos = **los 58 de `#1097`** (`discos ausentes de #1227: []`). **[P]**

Los 70 sets de disco, por bloques:

| bloque de sets | n | discos |
|---|---|---|
| 2171, 2172, 2173, 2291, 2292, 2374, 2375, 2376, 2457, 2458, **4003** | 11 sets | **10 discos estáticos** (3774 sale dos veces: 2374 y 4003) |
| 5354..5368 (15) y 5465..5492 (28) | 43 | los 43 discos base (ord 1–43), incluidos los estáticos |
| 4004..4013 (10) y **2513** | 11 | los 10 discos del Pase (ord 55–64; 2279 sale en 2513 y 4004) |
| 4014..4018 | 5 | los 5 discos nuevos de 3.0.0 (ord 70–74: items 2595–2599) |

### 2.3 `#69` — lista de discos por grupo (candidata **[H]**, no es el peso del reparto)

`len 6.208 B = 64 + 12·512`, `cabecera u32 = 512`. **[P]**

| offset | tipo | valores medidos |
|---|---|---|
| 0 | `u16` | fila de `#1097` (288 filas con item, **58 distintos, todos disco**); 0 en las 224 restantes |
| 2 | `u16` | 1 en 282 filas · 12 en 6 filas (las de 3764) · 0 en 224 |
| 4 | `u16` | 0xFFFF en 506 · 3764 en 6 |
| 6 | `u16` | 0xFFFF en las 512 |
| 8 | `u16` | 10 en las 288 con disco · 0 en las 224 |
| 10 | `u16` | grupo: 256, 512, 768, 1024, 1280, 2304, 2560, 3072, 4352 |

| grupo (`u16` en 10) | filas | discos | ordinales |
|---|---|---|---|
| 0x0100 | 43 | 43 | 1–43 |
| 0x0200 | 43 | 43 | 1–43 |
| 0x0300 | 43 | 43 | 1–43 |
| 0x0400 | 43 | 43 | 1–43 |
| 0x0C00 | 43 | 43 | 1–43 |
| 0x1100 | 58 | 58 | 1–74 |
| 0x0500 | 10 | 10 | 55–64 |
| 0x0009 | 5 | 5 | 70–74 (items 2595–2599) |
| 0x0A00 | 223 | 0 | casillas vacías (item 0) |
| 0x0000 | 1 (fila 0) | 0 | — |

- Ocurrencias por disco: 43 discos ×6, 15 discos ×2; 0 huérfanos; la fila 54 no está referenciada. **[P]**
- Las **6 filas de 3764** (ord 14, estático) son las únicas con `a=12, b=3764` (filas 14, 57, 100, 143, 186, 229). **[P]** el hecho, **[H]** el significado.
- **Cruce con `#1227`** (`s32`): los discos presentes en los 5 grupos de 43 son los 54 sets de item de base/estáticos; los del grupo 0x0500 son los 11 sets de 2513/4013; los del grupo 0x0009 son los 5 sets 4014..4018. Encaja con los bloques de `#1227` por familia de disco. **[P]** el cruce, **[H]** que el grupo sea una zona.
- **NO LOCALIZADO** el código que lee esta tabla (§3.3, §8).

### 2.4 `#537` y `#23` — de disco a cue (ya conocido, reconfirmado)

- `#537`: `64 + 24·201`, `count 201`, `ver 0`; 60 filas no nulas {1–43, 50, 51, 55–64, 70–74}, 58 son ordinales de disco; **el índice de fila de `#537` es el ordinal**. **[P]**
- Cadena: **item de `#1097` (el que pone el reward set) → ordinal `+39` → fila `#537` → 3 listas de 3 u16 → filas de `#23` (cue `u32`, duración `u16`, bucle `u16`, flags `u32`) → `.srst`**. **[P]** para las 58; audio→sonido probado en H0 (`t_fb09fd5c`).

### 2.5 Otras tablas que mencionan discos

- `#1212` (16.448 B = 64 + 16·1024, `count 1024`, `ver 3`): grupo `4865` con los 43 discos base, cantidad 100; sin interpretar. **[P]** forma; **[H]** uso.
- `#1204` (576 B, `count 32`, `ver 3`): 32 filas de 16 B con los 9 peluches; sin interpretar.
- `#1696` (2.112 B = 64 + 8·256): 256 filas de 8 B cuya col3 recorre items (3751…): contiene los 10 estáticos y los 43 base; sin interpretar (no discrimina estáticos).

---

## 3 · El binario `main` (nuevo en rev. 2)

### 3.1 `Drops::Roll` — `main+0x823b38` (desensamblado propio; pista: mapeo de Recompia)

Hechos leídos (`datos/s24_drops_roll.txt`):

- `x1` = buffer de hasta 4 resultados de 16 B (x2 = capacidad); `x3` = puntero a la petición: **`ldrh w22,[x3]`** (`0x823bd0`) = **id de reward set**; `[x3+0x40..0x42]` = bytes de variante que se empaquetan en el item (`bfi` 0x823cb8/bc).
- Base de tablas: `adrp x8,0x36e3000; add x8,#0xe38; ldr x8,[x8]` = **`main+0x36e3e38`** = `TableMgr` (coincide con el mapeo `TableMgr = main+0x36e3e38`); `ldr w9,[x8,#0x2e50]` versión; si `> 0x161` suma `0xb08`; `ldr x0,[x8,#0x10]`; `vtable[0x38](w1=0)` → dataset; **`vtable[0x30](w1=w22)` → fila** (`0x823bd8..0x823bf0`). `[fila+8]` = datos de la fila, o el registro por defecto `*(main+0x35fb700)` si es nulo.
- Roll: `mov w0,#1; mov w1,#0x2710; mov w2,wzr; bl 0x1286730` = `rand(1..10000)`.
  - **`flags = ldrb [datos+0x18]`, bit 0 = 0** (camino `0x823c2c..`): `ldrh w9,[datos+8]`; `subs w9,w0,w9`; si `w0 < w9` → slot 0 con `ldrh w23,[datos+0x10]`; si no, resta y prueba `[datos+0xa]` (slot 1, item `[datos+0x12]`), `[datos+0xc]` (slot 2, `+0x14`), `[datos+0xe]` (slot 3, `+0x16`). **Un roll sustractivo.**
  - **`flags & 1 = 1`** (camino `0x823c54..`): nuevo `rand(1..10000)` por slot y comparación directa `cmp w0, w9; b.hs` contra `[datos+8+2j]` para cada item `[datos+0x10+2j]`. **Rolls independientes** (por eso la suma puede pasar de 10000).
  - Cantidad: `ldrh w8,[datos]` → `strb w8, [entrada+0xc]` (`0x823cf8..0x823d1c`), es decir **count = u16 en +0+2j**.
  - Filtro de item: `item & 0x1fff`; `sub w10,#1; cmp w10,#0x176e` (items 1..0x176f = 1..5999). **[P]** como lectura; **[H]** su intención (validar el item).
- `Drops::ExpandRewardSet` (`main+0x8387e0`) repite el mismo patrón con el mismo `TableMgr`: `ldrh w21,[x1]` (id), `cmp` contra `0x157a`, `vtable[0x38](0)`, `vtable[0x30](id)` (`datos/s24_expand_reward.txt`, `0x838804..0x838868`). **[P]**

### 3.2 Por qué `#1227` es ese dataset

- **La geometría de `#1227` encaja exactamente** con los offsets que lee `Drops::Roll` (tabla de §2.2): count@+0..+6, weight@+8..+0xe (base 10000), item@+0x10..+0x16, flags@+0x18. Y además **el reparto de flags cuadra con el código**: todas las filas con flags=0 tienen suma de pesos ≤ 10000 (769) y todas las de flags=1 tienen cada peso ≤ 10000 (269), sin más valores de flag. **[P]** geometría y encaje; **[H]** la identidad (no ejecutado).
- `#1227` no es una tabla muerta: el binario tiene su clase de tabla. `Tables::TableListLoader` (`main+0xb145c0`) recorre los ficheros de una clase de tabla; el índice de fichero lo da la vtable de la clase: `vtable+0x48(&i)` → `w0`, comparado con `0x3260` (`0xb14644..0xb1465c`); las vtable de estas clases son las 1.481 que tienen `+0x00 = 0xb145c0` y **`+0x48` = `mov w0,#N`**, con N = **índice de la entrada KTGL**. Medido: N=**69** → vtable `0x33ffbc0`; N=**537** → `0x34018c0`; N=**1097** → `0x3408750`; N=**1227** → `0x340fd20` (script inline de §7). `Tables::FillTableRegistry` (`main+0xb148c0`) mete el objeto de cada clase en el registro: `str x0,[TableMgr+0x10+8·s]`, `s < 0x5c8` (`0xb14910..0xb14974`). **[P]**

### 3.3 Lo que NO se ha localizado en el binario (NO LOCALIZADO)

- **El consumidor de `#69`.** Cadena recorrida: vtable de la clase 69 (`0x33ffbc0`, file index 69) → slots GOT: `0x3600da8` contiene `0x33ffbb0` (=vtable−0x10) y `0x3600da0` contiene el constructor de la clase `0xbb8d10`; `s31_got_ldr 0x3600da8` → **1 sitio** (`0xbb8d5c`, dentro de `0xbb8d10`, que crea el objeto de la clase con `[x0+0xe8] = 0x33ffbc0`); **`BL` a `0xbb8d10` → 0** (se llama por puntero), **`factory[0x56c]` (main+0x35afd98) contiene `0xbb8d10` → 0**. La tabla de pares (constructor, vtable) en `main+0x3600510` tiene 2.958 entradas; la de la clase 69 es la **137**. **Falta** el mapa `TableMgr+0x10+8·s ↔ entrada KTGL` para saber qué ranura del registro ocupa `#69` y buscar el código que la lee por offset. → **NO LOCALIZADO** (§8, comando).
- **La asignación zona/día → reward set.** No se ha hallado tabla que reparta los 70 ids de set de disco por zona/día. Los barridos de referencias a esos ids (`s30_reps.py`) dan 678 entradas con ≥5 coincidencias, pero todas son tablas de ids pequeños (muchos falsos positivos; p. ej. `#6247`, `#6583`, `#12379`); ninguna se ha podido identificar como reparto por zona **sin leer el código que la consume**. **[NO LOCALIZADO]**
- **La tabla de ids de zona con nombre.** `#5365` (472 B) es una tabla de textos (cadenas «…») y `s16_areas.py` solo devuelve tablas índice secuenciales `0..n`; no hay una tabla `id → zona` localizada. **[NO LOCALIZADO]**
- **La renovación diaria en el save.** El save de Edu (`…/0400A3A01EE4C000`, 9 ficheros, 21.410.163 B: `S00/SYDAT.BIN` 2.009 B, `B00/` y `G00/` con `CMNDAT.BIN`, `SCSHDAT.BIN`, `STGDAT01..03.BIN`) es binario; `grep -c -a -i "treasure\|relic\|dropFixRelic" S00/SYDAT.BIN` → `0`. No se ha parseado el save (fuera de alcance de la tarjeta): **NO LOCALIZADO**.
- **La colocación en mapa de los 10 estáticos.** No se ha localizado en el contenedor una tabla de objetos colocados con esos ids (el barrido de los 10 ids da 211 entradas con ≥3 coincidencias, todas listas de items o tablas de misión/mensaje sin geometría de coordenadas reconocible): **NO LOCALIZADO**.

---

## 4 · ¿Entra solo un disco nuevo? (encargo 2)

**No, por datos.** **[P]** sobre `#1227` y `#69`:

1. `#1227` tiene **1.401 slots con item** (857 items distintos); **ninguno vale 54**. El reparto se hace por id de reward set: mientras ningún set lleve `item = 54`, el disco nuevo no puede salir de un `Drops::Roll` (y los sets de disco son de 1 slot con peso 10000).
2. `#69` tampoco contiene 54 (ni su ordinal 75 ni su `nameIndex` 158).
3. `#69` no es un enumerado automático: separa los discos en conjuntos de tamaños distintos (5×43, 1×58, 1×10, 1×5 por grupo), lo que no puede generar un enumerado de «filas de `#1097` con ordinal».

**Qué haría falta añadir** (propuesta **[H]**, sin probar):

- **Imprescindible si se cumple la identidad de §3.2:** una fila de reward set en `#1227` con `count=1`, `weight=10000`, `item=54` (1 fila vacía reutilizable, o un set nuevo; ids libres 5496+ dentro de `1..0x157a`), y que el generador de tesoros la asigne a una zona/día.
- **Además, si `#69` resulta ser la lista de CDs por zona:** una fila `(16, 1, 0xFFFF, 0xFFFF, 10, grupo)` por grupo donde el disco deba poder salir; hay **223 casillas vacías** en el grupo 0x0A00 más la fila 0 para reutilizar sin agrandar el payload (que el motor ignore `item=0` es **[H]**).
- Que el disco nuevo necesitara fila propia en `#1227` es **[P]** condicionado a que `#1227` sea la tabla del reparto ([H] fuerte). La evidencia que empuja a «no es automático» es que 3.0.0 añadió 5 discos y, con ellos, 5 sets nuevos contiguos (4014..4018) además de su grupo 0x0009 en `#69`: si el juego enumerara `#1097`, no habría hecho falta ni lo uno ni lo otro. **[H]**

---

## 5 · Criterios 1 y 2 de la spec P2 (encargo 3)

### 5.1 Lista de discos estáticos (criterio 1)

- **Se puede leer del dump:** en `#1227` los 10 discos con **set dedicado de un solo disco al 100 %** (bloque 2171..2458 + 4003) son exactamente las 10 filas de `#1097` {3751, 3755, 3756, 3757, 3760, 3762, 3763, 3764, 3765, 3774} → ordinales {1, 5, 6, 7, 10, 12, 13, 14, 15, 24}. **[P]** medido; coincide con la lista externa **[F]** (`docs/INVESTIGACION-CD-ESTATICOS-2026-11-22.md`). Queda abierto el 11.º (la ficha externa menciona el CD de la mina de Rotom): el 11.º **no** tiene set dedicado en `#1227` ni fila con `a=12` en `#69`, así que por datos ahora mismo no es estático.
- **En `#1097` no hay marca** (`s22`), **[P]**; la única marca de `#69` sigue siendo `a=12, b=3764` de las 6 filas de 3764, **[H]**.
- **Para la «lista de retirada» del P3:** los 10 a excluir son esos 10 (por fila de `#1097`), y salen de datos sin depender de la wiki.

### 5.2 «Quitar discos si son >10» sin romper el drop (criterio 2)

- **`#1227` es la palanca directa:** quitar un disco = **`weight = 0`** en su set (o `item = 0`), con lo que `Drops::Roll` no lo puede sacar (o da item 0). **[P]** el campo y su lectura; **[H]** que el motor ignore pesos 0 sin más.
- **`#69` es la palanca auxiliar:** anular la fila a casilla vacía (`item=0, a=0, b=0xFFFF, c=0xFFFF, d=0, grupo 0x0A00`) — no hay regla de orden dentro del grupo. **[P]** forma de la casilla; **[H]** efecto.
- **Tabla de exclusión/desactivación:** **NO LOCALIZADA**. Búsqueda hecha: (a) `s22_campo_estatico.py` recorre los 56 offsets de la fila de `#1097` y no hay campo con patrón 0/1 que distinga a los 10 estáticos; (b) `s30_reps.py` barre las entradas del contenedor (12.298, menos `#1227`, `#69`, `#1097`) buscando los 70 ids de reward set de disco: ninguna tabla de exclusión (solo listas de items/misiones/tablas de ids); (c) barrido de los 10 ids de item estáticos en todas las entradas: 211 entradas con ≥3 coincidencias, todas listas de items o tablas de misión/mensaje, ninguna con bandera «enabled». No se afirma que no exista: **NO LOCALIZADO**.
- **Estado del kit (escritura hoy, en seco):** ni `#1227` ni `#69` tienen `TableSpec` en `pokopia/tables/registry.py` (comprobado: `tables.get(1227)` y `tables.get(69)` → `None`). Sin spec el kit ignora `row` y usa **offset absoluto**. Validado:

```
python3.11 C:/Proyectos/dev/contentreform-kit/pkp.py mod validate prueba-edit1227
  mod.toml:15: aviso: la tabla #1227 no tiene geometria declarada; ...
  resultado: OK (0 errores, 2 avisos)
python3.11 C:/Proyectos/dev/contentreform-kit/pkp.py mod validate prueba-edit69
  resultado: OK (0 errores, 2 avisos)
```

`prueba-edit1227/mod.toml` = `table=1227, offset=149984 (64+28·5354+8), expect=10000, value=0` (peso del set 5354 → 0; contraprueba: con `row=1` da error porque lee la cabecera, igual que en `#69`). Para direccionar por fila habría que añadir el `TableSpec` de `#1227` (28 B, header 64, count 5500) al registry: no se ha tocado el kit.

---

## 6 · Medible sin modo debug vs. lo que exige partida

**Medible solo con el dump (hecho aquí):** censo de discos y ordinales; cadena `#1097→#537→#23`; **geometría y contenido de `#1227`** (1.038 filas, 70 sets de disco, pesos, flags, bloques por familia); desensamblado de `Drops::Roll`/`ExpandRewardSet` y su encaje con `#1227`; clases de tabla (existen para 69, 537, 1097, 1227); `#69` (grupos, casillas, fila 54 ausente, anomalía 3764); ausencia de 54 en `#1227` y `#69`; los 10 estáticos como sets dedicados; validación en seco de la edición de `#1227` y `#69`.

**Exige partida:** que `Drops::Roll` lea la `#1227` del contenedor y no otra copia; el consumidor de `#69`; qué reward set asigna la generación diaria a cada tesoro y por zona; si `flags`/`weight`/`count` se aplican como dice el desensamblado; que el reuso de una casilla vacía funcione; el 10 % explosivo, historial de 3 clases y piezas de pizarra de Bulbapedia **[F]**.

**Plan mínimo para Edu (una variable por vez):**

- **Paso A — `#1227` manda (sonda).** Mod de sonda: en `#1227` sustituir en un set de disco base (p. ej. **5354**) el `item` por **54** (offset `64+28·5354+0x10 = 149992`, `expect 3759`, `value 54`), dejando el peso 10000. Entrar en la zona de ese set y romper tesoros hasta sacar un CD. **Si sale el disco nuevo → `#1227` es el reparto y ese set es el de esa zona.**
- **Paso B — sin tocar `#1227`.** Con el dump prístino y el disco H0 completo, abrir N=40–50 tesoros en la misma zona: comparar con A (en B no debería salir nunca el 54). Es la única forma de demostrar el «no entra solo» en partida.
- **Paso C — estáticos/retirada (solo si se construye):** poner `weight=0` al set 2171 (estático 3751) y comprobar que deja de salir y que el objeto estático del mapa sigue.
- **Paso D — `#69`:** si en A sale el disco con solo el set cambiado, `#69` no gobierna el drop (o no es obligatorio); si no sale, repetir A añadiendo además la fila `(54,1,0xFFFF,0xFFFF,10,0x0100)` en una casilla vacía.

---

## 7 · Comandos para reproducir

```
cd C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_c4abc095
python3.11 sondas/s21_resumen.py > datos/s21_resumen.txt     # cifras de #1097, #69, #537
python3.11 sondas/s23_nso.py /tmp/t_c4abc095_nso             # descomprime main 3.0.0 + sha256
python3.11 sondas/s24_disasm.py /tmp/t_c4abc095_nso 0x823b38 func 140   # Drops::Roll
python3.11 sondas/s24_disasm.py /tmp/t_c4abc095_nso 0x8387e0 func 200   # ExpandRewardSet
python3.11 sondas/s24_disasm.py /tmp/t_c4abc095_nso 0xb145c0 func 110   # TableListLoader
python3.11 sondas/s26_mapa_tablas.py                         # da #1227 (count 5500, stride 28)
python3.11 sondas/s27_reward_sets.py                         # #1227: pesos, flags, sets de disco
python3.11 sondas/s32_cruce.py > datos/s32_cruce.txt         # #1227 x #69 x #1097
```
Búsquedas de binario registradas (en línea; el código está en `sondas/s29_xref_va.py` y `sondas/s31_got_ldr.py`):
```
python3.11 sondas/s29_xref_va.py /tmp/t_c4abc095_nso 0x33ffbc0 12   # ADRP+ADD a la vtable 69 -> 0
python3.11 sondas/s31_got_ldr.py /tmp/t_c4abc095_nso 0x3600da8 16   # 1 sitio: 0xbb8d5c (ctor clase 69)
```
Validación en seco (no aplica nada):
```
python3.11 C:/Proyectos/dev/contentreform-kit/pkp.py mod validate \
  "C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_c4abc095/prueba-edit1227"
python3.11 C:/Proyectos/dev/contentreform-kit/pkp.py mod validate \
  "C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_c4abc095/prueba-edit69"
```
(`pkp mod validate` puede pedir `PKP_ROMFS="C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"` para comprobar `container_md5`/`expect`; sin él avisa «sin contenedor» además del aviso de tabla sin geometría.)

---

## 8 · Límites y negativos (NO LOCALIZADO con orden y salida)

1. **[H] fuerte** `#1227` = el dataset que lee `Drops::Roll`: el encaje es campo a campo y la tabla tiene clase de tabla en el motor, pero no se ha ejecutado el juego ni se ha leído la ranura del registro (`TableMgr+0x10+8·s`) de esa entrada.
2. **[H]** `#69` es tabla auxiliar de CDs por zona; **NO LOCALIZADO** su consumidor: `s29_xref_va 0x33ffbc0` → `ADRP+ADD a 0x33ffbc0: 0`; `s31_got_ldr 0x3600da8` → `ADRP+LDR a 0x3600da8: 1` (sitio `0xbb8d5c`, constructor `0xbb8d10`); `BL` a `0xbb8d10` → 0; `factory` con `0xbb8d10` → 0. Falta el mapa ranura↔entrada KTGL.
3. **NO LOCALIZADO** la tabla de ids de zona: `python3.11 sondas/s16_areas.py` solo saca tablas índice `0..n`; `#5365` es tabla de textos.
4. **NO LOCALIZADO** el reparto zona/día → reward set: `python3.11 sondas/s30_reps.py` → 678 entradas con ≥5 de los 70 ids, ninguna identificable como reparto por zona.
5. **NO LOCALIZADO** la renovación diaria en save: `find <save> -type f` → 9 ficheros, 21.410.163 B; `grep -c -a -i "treasure\|relic\|dropFixRelic" .../S00/SYDAT.BIN` → `0`; save no parseado.
6. **NO LOCALIZADO** la colocación en mapa de los 10 estáticos (barrido de sus 10 ids: 211 entradas con ≥3 coincidencias, todas listas de items o similar).
7. **[H]** `a=12, b=3764` en las 6 filas de 3764 de `#69` = origen estático; no demostrado.
8. **[F]** todo lo de Bulbapedia (25/día, +3 domingo, NPC que da de comer, 10 %, historial de 3 clases, piezas de pizarra, porcentajes) y la lista externa de los 10 estáticos (posible 11.º).
9. `#1212` (grupo 4865, 43 discos base, cantidad 100), `#1204` (9 peluches), `#1696` (256×8 B con items) sin interpretar.
10. La correspondencia `grupo de #69` ↔ `zona` y el campo `d=10` (todos los discos con 10: si es peso uniforme no explica % distintos; **no** es la columna de peso del drop, que sí es `weight` de `#1227`).
11. No se ha tocado `root.rdb`/`.fdata` ni el save (solo lectura) y no se ha lanzado el juego.
