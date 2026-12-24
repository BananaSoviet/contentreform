# H0 cierre — censo de atributos de un disco vanilla (3.0.0), cumplimiento del disco H0 y bordes

Tarjeta: `t_edf6ef56` (board `pokopia-mods`). Fecha: 20-dic-2026. Todo es **solo lectura** sobre el dump
3.0.0; el disco H0 se lee del **paquete vigente** `build/pkmod/banco-unico-3-0-0-0.1.0.pkmod`
(sha256 `60a4994b…cd08`, 2.864.251.727 B) extrayendo su `payload/LD_C0_R.BIN` a `$TMPDIR`.
No se ha instalado ni lanzado el juego. No se ha escrito nada en el dump ni en otros docs.

Marcas: **[P]** medido con sonda y salida (en `evidencia/`), **[I]** inferencia, **[NP]** no probado.

---

## 0. Resumen

- Los 58 discos vanilla de 3.0.0 viven en **cuatro tablas** del contenedor: `#1097` (fila de ítem, 56 B),
  `#537` (fila de ordinal, 24 B), `#23` (filas de cue, 12 B) y los textos `#4914..#4922` (nombre, 9
  idiomas) y `#4905..#4913` (descripción, 9 idiomas). El **icono** sale de `+26` → fila cabeza →
  sprite `item_<cabeza>` en una tabla texinfo de un `.fdata`. El **modelo** (g1m) no se ha localizado
  [NP]. Ninguna otra tabla del contenedor referencia los discos [P, barrido de 12.897 entradas].
- El disco H0 **cumple lo esencial** (fila propia, nombre y descripción propios en 9 idiomas, ordinal,
  dos pistas con suena en juego — D1/D2 firmados) y **no cumple 6 atributos** de forma exacta:
  `+16` y `+32` duplicados del donante, forma del `tail` de `#537` para 2 versiones, flags de las
  listas A y C de `#23`, prefijo `CD ` de los slots 3/5 del nombre, y modo de bitrate de sus pistas
  (−5 frente a +5 de las 145 del mismo banco). El icono es válido pero **heredado** (familia 3678),
  no propio.
- **Bordes**: el tope duro de duración es `num_samples` s32 de KA1A = **12,4 h a 48 kHz** (`dur_s` u16 =
  18,2 h; `data_size` u32 = 4 GiB/pista); capacidad de discos nuevos: 141 ordinales `#537`, 127 pistas
  (382 filas `#23`), 1.475 nameIndex y 1.822 filas `#1097`; el hueco real hoy es el **banco
  `0x3a160928`**: 56 B comprimidos libres → en la ruta del H0 caben **2 pistas más**. Dos packs a la
  vez: al ser overlay (`romfs[]`) sólo manda el último (el otro queda inerte) [P, doc del kit].

---

## 1. Base y método

| | |
|---|---|
| Dump base | 3.0.0 `romfs` (ruta local omitida, `<romfs>`) |
| md5 `LD_C0_R.BIN` | `13b92e73cb22de116762d9a838a7e4a3` |
| md5 `LI_C0_R.IDX` | `4b20a3165d10e7eb672d527754a5e328` |
| `#1097` | 336.064 B, count 6.000, ver 3, stride 56 (cabecera 64) |
| `#537` | 4.888 B, count 201, ver 0, stride 24 (cabecera 64) |
| `#23` | 12.080 B, count 1.001, ver 2, stride 12 (cabecera 64) |
| Textos | `#4914..#4922` nombres ×9 idiomas (slots de 32 B, 6 por id, pool de cadenas) y `#4905..#4913` descripciones ×9 (1 por fila) |

Sondas en `sondas/` (se re-ejecutan con `export ROMFS=<romfs de la base 3.0.0>`):

| sonda | qué mide | salida |
|---|---|---|
| `sonda1_censo.py` | los 58 discos: fila `#1097` campo a campo, `#537`, `#23`, textos; deja `discos.json` (local, **no** en el repo: lleva texto del juego) | `evidencia/sonda1_out.txt` |
| `sonda2_apariencia.py` | `+26` → cabezas, sprites `item_NNNN` en texinfo, g1t, UV, tablas `#40..#48` | `sonda2_out.txt` |
| `sonda3_relaciones.py` | coherencia `#537`/`#23`, baseline de flags, diffs del H0, capacidad libre | `sonda3_out.txt` |
| `sonda4_detalle.py` | tail `k`, flags de B por ordinal, `#45/#44` en cabezas y `+16`, distribución de `+16/+32` | `sonda4_out.txt` |
| `sonda5_barrido.py` | barrido de las 12.897 entradas buscando otra tabla enlazada; `#983` en 3.0.0; bloques de `#23` | `sonda5_out.txt` |
| `sonda5b_candidatos.py` | ¿alguna tabla contiene la racha de los 58 `+32`? | `sonda5b_out.txt` |
| `sonda6_textos.py` | los 6 slots de nombre por idioma en los 58 discos; bloques libres | `sonda6_out.txt` |
| `sonda7_audio.py` | srst `0x272c6efb` y banco `0x3a160928` (dump y H0) | `sonda7_out.txt` |
| `sonda8_h0_aplicado.py` | extrae el contenedor del `.pkmod` vigente a `$TMPDIR` y lee la fila 54, `#537[75]`, `#23[619..620]` y los textos del H0 | `h0_aplicado.txt` |

El disco H0 se verificó **extrayendo** `payload/LD_C0_R.BIN` del paquete vigente (`evidencia/h0_aplicado.txt`):
md5 `07e0a26d548d8e3bfe83913f5e84ec9d`, IDX `fc1266d28029d9d00e4fd947432514db` (los md5 que cita
`docs/GUION-BANCO-UNICO-3.0.0.md:269`).

Nota: el paquete `build/pkmod/guion-h0-disco-0.1.0.pkmod` (19-dic 21:00) es **anterior** y no vale
como referencia: trae `#537[75]=(619,0,0)×3` y `#23[619]=(0xC0FFEE01, 8 s, 0, 0x0A00)` — una prueba de
humo de 1 pista. Lo vigente es `banco-unico-3-0-0-0.1.0.pkmod`.

---

## 2. Censo de atributos de un disco vanilla (58 discos, 3.0.0)

### 2.1 `#1097` — fila de ítem (56 B), offsets relativos a la fila

Constantes (58/58 con el mismo valor) y variables [P, `sonda1_out.txt`]:

| off | tipo | valor en los 58 discos | ¿qué es? |
|---|---|---|---|
| +0..+7 | 8 u8 | `00`×58 | — |
| +8 | u16 | **500** | constante de disco |
| +10 | u16 | 0 | — |
| +12 | u16 `ref_a` | **0** | la cadena `ref_a→#41→#40` de 2.0.1a **no se usa** en discos; 2.666 filas de `#1097` lo tienen a 0 |
| +14 | u16 | 0 | — |
| +16 | u16 | 58 distintos: **1303..1345** (n.º 1..43), **2280..2289** (n.º 100..109), **2595..2599** (n.º 110..114) | [NP]; único por disco; coincide con la fila en 5 de los 5 discos del grupo 11 (`+16==fila`) y con `fila+1` en los 10 del grupo 10 |
| +18 | u16 | 0 | — |
| +20 | u32 | **48** | marca de disco: `+20==48` identifica exactamente las 58 filas |
| +24 | u16 | 0 | — |
| +26 | u16 | **11 valores**: 14912..14921 y 14986 = **11238 + fila_cabeza** | apariencia (icono/sprite): ver 2.4 |
| +28, +30 | u16 | 0 | — |
| +32 | u16 | 58 distintos, **7647..7704 seguidos** = 7646 + posición en el catálogo (0..57 en orden de n.º) | [NP]; único por disco |
| +34 | u16 `nameIndex` | 58 distintos **2610..2978**; id de texto = `ni+3` | nombre: id en las 9 tablas de nombre |
| +36 | u16 | 0 | — |
| +38 | u16 | 262..18950, pero **`+38 = 256*ord + 6` en 58/58** | guarda la ord en el byte alto (+39); el byte bajo (6) igual en los 58 |
| +40, +41 | u8 | 0 | — |
| +42 | u8 | **1** (43), **10** (10), **11** (5) | grupo/tanda de catálogo: correlaciona 100 % con el banco de sus pistas externas (ver 2.3) |
| +43 | u8 | 0 | — |
| +44 | u8 | **35** | lo comparten 67 filas: los 58 discos + 9 sin disco `[436, 2780, 2781, 2782, 2783, 2784, 3927, 3929, 3947]` [NP] |
| +45 | u8 | **1** (43), **3** (10), **4** (5) | va siempre en pareja con +42 (1→1, 10→3, 11→4) |
| +46 | u8 | **8** | constante de disco |
| +47 | u8 | 0 | — |
| +48 | u8 | **0** (43), **1** (10), **2** (5) | pareja con +42: 1→0, 10→1, 11→2 |
| +49..+53 | u8 | 0 | — |
| +54 | u8 | **4** | constante de disco |
| +55 | u8 | 0 | — |

Reparto por grupo [P]: grupo 1 → 43 discos, ords 1..43, filas 3751..3800, n.º 1..43, `(b42,b45,b48)=(1,1,0)`;
grupo 10 → 10 discos, ords 55..64, filas 2279..2288, n.º 100..109, `(10,3,1)`; grupo 11 → 5 discos,
ords 70..74, filas 2595..2599, n.º 110..114, `(11,4,2)`.

Baseline en las 6.000 filas de `#1097`: los tripletes de disco no son exclusivos — `(1,1,0)` en 1.195 filas,
`(10,3,1)` en 209, `(11,4,2)` en 153; los más frequentes son `(1,0,0)` 1.887 y `(0,0,0)` 1.822 (filas
vacías). Es decir: **la marca fiable de "esto es un disco" es `+20==48`**, no el triplete.

### 2.2 `#537` — fila de ordinal (24 B = 12 u16: `A[3] B[3] C[3] tail[3]`)

- 60 filas no nulas: ords `1..43, 50, 51, 55..64, 70..74`; usadas 58 sin repetición. **[50, 51] no
  tienen fila de disco en `#1097`** [P] — o son discos retirados o pertenecen a otro concepto [NP].
- `A`, `B`, `C`: tres listas de hasta 3 filas de `#23` (una por versión). Rangos medidos:
  `A` 398..610, `B` 300..602, `C` 496..618 (106 filas cada una). Las tres listas **nunca comparten
  fila** (0 de 58).
- Versiones por disco: 26 discos × 1 versión, 16 × 2, 16 × 3 → **106 versiones / 318 filas de `#23`**.
  → **tope estructural: 3 versiones por disco** (los 3 huecos de cada lista).
- `dur` y `loop` son iguales en A, B y C en **104 de 106** versiones; la excepción es la fila **3767
  (ord 17)**, cuyas listas traen las dos versiones en orden cambiado (A/C `[57,64]`, B `[64,57]`) [P].
  Loop: igual en 106/106.
- `tail` (6 B = 3 u16): bytes **`k` repetido tantas veces como versiones**, y ceros:
  `(1,0,0,0,0)` 9 filas, `(1,1,0,0,0)` 8, `(1,1,1,0,0)` 3, `(2,0,0,0,0)` 7, `(2,2,0,0,0)` 3,
  `(2,2,2,0,0)` 10, `(3,0,0,0,0)` 6, `(3,3,0,0,0)` 2, `(3,3,3,0,0)` 3, `(4,0,0,0,0)` 4,
  `(4,4,0,0,0)` 3. `k` ∈ 1..4, constante por disco. **Semántica [NP]**; no correlaciona con la duración
  (probado `ceil(max/60)` → 6/58, `ceil(max/90)` → 9/58, etc.), ni con nvers, ni con el grupo.

### 2.3 `#23` — fila de cue (12 B: `cue_id u32 | dur_s u16 | loop_s u16 | flags u32`)

- 318 filas usadas por discos (106 por lista). `loop_s` 0..61 s (0 en 13 versiones); `dur_s` 19..274 s.
- `flags` **por lista** [P]:
  - **A: `0xB00` en 106/106**
  - **C: `0xB00` en 106/106**
  - **B: varía por grupo**: grupo 1 → `0x100` (83 filas), grupo 10 → `0xA00` (15), grupo 11 → `0xB00` (8).
    O sea: el grupo `+42` decide **dónde viven las pistas de B** (externo `0x100` / banco `0xA00` / banco `0xB00`).
- Bloques de `#23`: `0..299` → 124 filas de otros cues + 176 `(0,0,0,0x100)`; `300..618` → 318 de discos + 1
  hueco (`594`, flags `0xA00`, sin usar); `619..1000` → 382 `(0,0,0,0x100)` libres.
- 20 `cue_id` repetidos **fuera** del cue 0: filas impares 1..103 con flags `0x20101..0x20130` (4 filas por
  id, p. ej. `0xE2CD46EC` en `[1,3,5,7]`) — no son de discos.
- Los 318 `cue_id` de disco son **únicos**.

### 2.4 Apariencia / icono

- `+26` = `11238 + fila_cabeza`; 11 cabezas: **3674..3683 y 3748** (filas de `#1097` con `+8=1`, `+16=9900`,
  `+20=0`, `+26=14912+i` —3748: 14986—, `+32=9900` —3748: 9999—, `+34=0`, `+46=18`, `+54=0`, `b42=1` —3748: 10—).
- Reparto: `{3674:17, 3675:4, 3676:5, 3677:6, 3678:5, 3679:4, 3680:4, 3681:5, 3682:5, 3683:1, 3748:2}`.
- Icono = sprite **`item_<cabeza>`** en una tabla texinfo:
  - 3674..3683 → tabla `0xb4b1fe49` en `0x00011c54.fdata` (idx 374, page 1, g1t `0xa0ce9914`, 8.388.684 B),
    UVs consecutivas en page 1 (v. gr. 3674 `[0.9648,0.668,1.0,0.668,0.9648,0.7031,1.0,0.7031]`).
  - 3748 → tabla `0x51087a18` en `MountPoint_2\0x0017d6e2.fdata` (idx 18, page 0, g1t `0x26a15463`).
- Hay 4 tablas texinfo con `item_NNNN` (`0xb4b1fe49` 1.331, `0xc8d83a39` 14, `0x51087a18` 272,
  `0xd938b9f7` 194): 1.804 ítems distintos.
- **No** hay icono por disco: sólo la fila 3751 tiene `item_3751` propio; `item_<+16>` acierta en 30/58.
  La relación que sostiene 58/58 es `+26 → cabeza`.
- El filtro `cd_visual` (23 filas: 3674..3695, 3700) **no** contiene todas las cabezas (False) → no es el
  criterio de apariencia.

### 2.5 Modelo 3D (g1m)

**No localizado [NP].** Negativas medidas:
- `ref_a` (`+12`)=0 en 58/58 → la cadena de 2.0.1a (`ref_a → #41[ref_a].partId → #40[partId]`,
  `tools/resolver_item_asset.py`) no aplica; ese resolver exige la tabla `#983` de 2.0.1a, y **`#983` en
  3.0.0 es otra tabla** (1.552 B, count 31, ver 1 → no ítems; los ítems son `#1097`).
- `#45` (variaciones, 4096×16, ver 3): `#45[cabeza]` = ceros en 11/11; `#45[+16]` no nulo en 33/58 pero su
  `partId` es 0 en las cabezas → sin cadena. `#44` (4096×84) 4.096 filas no nulas (dato bruto).
- `#47` (4096×8) y `#48` (4096×100): `#47` tiene 4.095/4.096 filas no nulas (densa, así que «no nula» no
  discrimina); la fila de un disco es `0000000064011e1e` y la de las cabezas `00000b0864011e1e` /
  `0000550864011e1e` (u16@2 = 2059 y 2133 frente a 0 en los discos) → no es la cadena de modelo del disco.
- Barrido del contenedor: los 318 `cue_id` sólo aparecen en `#23` (más 2 aciertos sueltos en una textura
  GT1G, compatibles con azar); los 58 `+32` **no forman racha ordenada en ninguna tabla** (racha máx. 4
  en una textura; `#1097` tiene 59 aciertos = sus propios 58); los ids de nombre son ruido (u16).
  → **ninguna otra tabla del contenedor referencia los discos** [P, `sonda5*_out.txt`].
- Hipótesis viva: el modelo se resuelve por nombre de entidad (`R_…`) como en el resolvedor de 2.0.1a;
  falta el catálogo de nombres de 3.0.0. Fuera de esta tarjeta.

### 2.6 Textos

- **Nombre** (`#4914..#4922`, 9 idiomas; id = `nameIndex+3`; bloque de 6 slots). Patrones medidos en los 58
  [P, `sonda6_out.txt`]:
  - ES, EN, FR, IT, KR, zh-TW, zh-CN: slots **0 y 2** = `♪<nombre>♪`, slots **3 y 5** = `CD ♪<nombre>♪`,
    slots 1 y 4 vacíos.
  - DE: **los 6** slots llenos (0..2 `♪…`, 3..5 `CD ♪…`).
  - JP: **sólo** slot 0.
  - Longitudes: ES 7..30 (forma CD 10..33); EN 6..39 (CD 29..62); JP 5..24.
- **Descripción** (`#4905..#4913`, fila = `nameIndex`, 1 texto por idioma): ES 74..104, EN 74..102,
  JP 54..77. Lleva el número visible «CD de música n.º N» (1..43, 100..109, 110..114) [I: alineado con ord].
- El pool de nombres ES mide 228.162 B para 23.996 slots → cadenas de longitud variable sin límite por
  slot en la tabla (offsets s32 al pool) [P].

### 2.7 Audio

- Cada versión tiene **3 filas de cue** (A, B, C) con `cue_id` propio → 106×3 = 318 cues para 58 discos.
- No se ha identificado el banco/srst donde viven los 318 cues vanilla: el srst `0x272c6efb` (145 pistas,
  todas **2 canales / 48.000 Hz / KA1A modo +5**, 946.606.880 B de payload) **no contiene ninguno** de los
  318 [P, `sonda7_out.txt`]. [NP]
- Banco `0x3a160928` (el que usa el H0, en `0x05d525ae.fdata`): dump raw **121.520 B**, comprimido
  **19.180 B** en una ranura de **19.236 B** (56 B libres); con el H0 raw **122.288 B** y comprimido
  **19.180 B** (mismo hueco). El srst que usa el H0 (en el paquete) lleva 147 pistas y pesa 954.356.408 B.

---

## 3. ¿Cumple el disco H0 todos esos atributos? (medido sobre el paquete vigente)

Fila 54 de `#1097` (bytes literales, `evidencia/h0_aplicado.txt`):

```
fila 54 : 0000000000000000f401000000000000ec080000300000000000443a000000000e1e9e000000064b00000a00230308000100000000000400
fila2283: 0000000000000000f401000000000000ec080000300000000000443a000000000e1e9d0b0000063b00000a00230308000100000000000400
diff vs donante 2283: [34, 35, 39]   (nameIndex 2973→158 ; +39 0x3B→0x4B = ord 59→75)
```

| Atributo | vanilla (58 discos) | paquete H0 vigente | veredicto |
|---|---|---|---|
| Fila de ítem propia en `#1097` | filas libres con la plantilla exacta (`+16=9999`, `+32=9999`, resto 0) | fila **54**, que era libre | **CUMPLE** |
| `+8`, `+20`, `+44`, `+46`, `+54` y demás constantes | 500 / 48 / 35 / 8 / 4 | 500 / 48 / 35 / 8 / 4 | **CUMPLE** |
| `+42,+45,+48` (grupo) | (1,1,0) 43 ; (10,3,1) 10 ; (11,4,2) 5 | **(10,3,1)**, heredado del clon 2283 | **CUMPLE en forma** (es un grupo válido; el disco «pertenece» al grupo del donante) |
| `nameIndex` nuevo | 58 únicos, todos en bloques libres | **158**, libre en 9 idiomas y en desc | **CUMPLE** |
| `+38` = 256·ord+6 | 58/58 | `19206 = 256·75+6` | **CUMPLE** |
| `+34`/`+39` y `#537` | ord ↔ fila `#1097` | `#537[75] = (619,620,0)×3`, `tail=(2,0,0)` | llamada en `#537[75]` **CUMPLE**; forma del `tail` y de las 3 listas **NO** (abajo) |
| **`+16`** | 58 valores únicos | **2284**, el mismo del donante 2283 | **NO CUMPLE (colisión)**: si `+16` es clave única, el disco choca con el «n.º 104». Efecto [NP]; D1 no lo delató |
| **`+32`** | 58 únicos 7647..7704 | **7694**, el del donante | **NO CUMPLE (colisión)** igual que `+16` |
| Icono (`+26` → cabeza → sprite) | 11 cabezas → `item_3674..3683`/`item_3748` | `+26=14916` → **cabeza 3678** (familia de 5 discos) | **PARCIAL**: hay icono válido, pero **heredado** (no propio). Criterio 7 pide «icono …»; propio exige cabeza/sprite nuevo [NP] |
| Modelo (g1m) | [NP] | [NP] | **NO MEDIDO** |
| Nombre, forma corta (slots 0,2) | `♪<nombre>♪` | `♪H0-NUEVO♪` en 0 y 2 | **CUMPLE** |
| **Nombre, forma `CD ` (slots 3,5)** | `CD ♪<nombre>♪` | `♪H0-NUEVO♪` (sin el prefijo `CD `) | **NO CUMPLE**: la pantalla que lea los slots 3/5 mostrará la forma corta [NP cuál es] |
| Nombre DE (6 slots) | 6 llenos, 3..5 con `CD ` | 6 con `♪H0-NUEVO♪` | **NO CUMPLE** la forma CD (igual) |
| Nombre JP | sólo slot 0 | slot 0 | **CUMPLE** |
| Descripción | 1 texto por idioma (74..104 ch ES) | propia, `H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS` (45 ch) | **CUMPLE** (más corta; sin nº en el texto) |
| `#537` A/B/C | las 3 listas con filas distintas; 3 huecos por lista | las 3 apuntan al **mismo par** (619,620) | **PARCIAL**: válido si el juego sólo usa una lista; no se ha medido cuál (D2 suena → la que use apunta a audio bueno) |
| **`tail` de `#537`** | nvers=2 → `(k,k,0,0,0)`, k∈{1,2,4}; nvers=1 → `(k,0,0,0,0)` | bytes **`(2,0,0,0,0)`** = forma de **1 versión** con 2 versiones | **NO CUMPLE (forma)**; el atributo de la 2.ª versión queda a 0. Semántica [NP] |
| `#23` `cue_id` | 318 únicos, ninguno de disco repetido | `0xC0FFEE01`, `0xC0FFEE02`, nuevos | **CUMPLE** |
| `dur_s` | 19..274 = round/ceil de la duración real en 2.0.1a | 213 y 218 (real 212,892 y 217,600) | **CUMPLE** |
| `loop_s` / bucle | 0..61 s; 0 en 13 versiones | 0 y 0, con `loop_start=0` en KA1A | **CUMPLE** (coherente) |
| **flags de `#23`** | A `0xB00`×106, C `0xB00`×106, B según grupo | **`0x100` en A, B y C** | **NO CUMPLE** en A y C (vanilla nunca `0x100` ahí); en B sí es un valor vanilla |
| **modo de bitrate KA1A** | las 145 pistas del srst usado son **+5** | las 2 nuevas, **−5** | **NO CUMPLE** frente al banco donde se meten (suena: D2 firmado); calidad/frame distinto [I] |
| Audio: 2 versiones suenan | — | D2 **SÍ** (firmado Edu); D1 sale en la bolsa **SÍ** | **CUMPLE en juego** lo firmado |
| Peso del `tail`/flags/etc. en pantalla | — | no verificado (salvo bolsa y reproducción) | **NO VERIFICADO en juego** |

**Firma de Edu (arrastrada de `docs/GUION-BANCO-UNICO-3.0.0.md`)**: D1 bolsa **SÍ**, D2 suenan **SÍ**,
N1 sin daños **SÍ**, R **SÍ**. No hay firma de la forma `CD `, del icono propio, ni del modelo.

### 3.1 Lo que falta para decir «disco completo como los del juego»

1. **`+16` y `+32` propios** (hoy heredados del donante y duplicados): decidir si son claves; si lo son,
   asignar un `+16` del hueco y un `+32` al final del rango (7705). Requiere medir su semántica (o al menos
   el efecto de la colisión).
2. **`tail` de `#537`** con `k` repetido nvers veces (`(k,k,0,0,0)`), y decidir `k` (1..4) — su semántica [NP].
3. **flags de `#23` en A y C a `0xB00`** (y en B al valor del banco donde esté la pista: `0x100` si va al
   srst externo, como en H0, pero entonces hay que saber si A/C admiten `0x100` — vanilla nunca lo hace).
4. **Prefijo `CD ` en los slots 3 y 5** (y en DE 3..5): `CD ♪H0-NUEVO♪`.
5. **Modo de bitrate +5** (como las 145 pistas que conviven en el srst) o justificar −5.
6. **Icono propio**: crear cabeza + sprite `item_<cabeza>` nuevo (o reutilizar uno de los 11 y declararlo
   como «icono igual al de otro disco», que puede ser válido).
7. **Modelo (g1m)**: identificar la cadena que falta (no en la fila, no en `#45`/`#47`).
8. **Listas A/B/C** con filas distintas si el juego las usa por separado (medir en juego cuál usa cada
   contexto); y quitar la duplicación `(619,620)` en las tres.
9. Semántica de **`+16`, `+32`, `tail.k`, `+42/+45/+48`** (grupo) y de los ordinales `[50, 51]` sin disco.

---

## 4. Bordes

Estado: **[F]** medido en frío, **[J]** requiere juego, **[A]** fuera de alcance (otra tarjeta).

### 4.1 Pista muy larga / muy corta — criterio 5 «sin límite y sin partir»

Topes duros de formato (medidos sobre la geometría de `#23` y la cabecera KA1A, `pokopia/srst.py:274`):

| campo | ancho | tope | a 48 kHz |
|---|---|---|---|
| `#23.dur_s` | u16 | 65.535 s | 18,2 h |
| `#23.loop_s` | u16 | 65.535 s | 18,2 h |
| KA1A `muestras` (`num_samples`) | **s32** | 2.147.483.647 | **44.739 s ≈ 12,4 h** ← manda |
| KA1A `bucle`, `region` | s32 | igual | igual |
| chunk `data_size` | u32 | 4.294.967.295 B | ~65 h al bitrate medido (~18 kB/s) |
| srst `payload` | u64 | sin tope práctico | — |
| banco externo `data_offset` | u32 | 4 GiB por fichero srst | ~65 h |

**[F]** → el tope es **12,4 h** (s32 de `num_samples`). Una canción de 30 min no toca ningún tope: se sube
entera, un solo chip (H0: 212,892 s y 217,600 s, una pista cada una). Conclusión para criterio 5: **no hay
troceo y el tope está a horas de distancia**.

**[F]** Pista muy corta: 1 frame KA1A = 512 muestras (10,67 ms a 48 kHz); `dur_s` y `loop_s` van en
**segundos enteros** → cualquier pista < 1 s declara 1 (o 0) y un bucle de 0,4 s se redondea (vanilla
tiene loops 1..61 s). Sin probar en juego [J].

**[F]** Coste: el paquete lleva el **srst entero** (954.356.408 B; comprimido en el ZIP ~948 MB) → cada
pista nueva engorda el `.pkmod` con su audio, no con la diferencia.

### 4.2 >10 discos en un pack, y la lista de retirables — criterio 1

Capacidad libre medida en la base 3.0.0 (por disco nuevo hace falta: 1 fila `#1097`, 1 ordinal `#537`,
1 nameIndex, 3 filas `#23` por versión; 3 versiones máx. por disco):

| recurso | libres | discos que caben |
|---|---|---|
| filas `#1097` con la plantilla exacta | **1.822** | 1.822 |
| `nameIndex` libres en 9 idiomas + desc | **1.475** | 1.475 |
| ordinales `#537` (201 − 60) | **141** | 141 |
| filas `#23` `(0,0,0,0x100)` (619..1000) | **382** | 127 (1 versión) / 63 (2) / 42 (3) |
| hueco del banco `0x3a160928` (ruta H0) | **56 B comprimidos** | **2 pistas más** (medido: +2 no subieron el comprimido; +1 más ya no cabe sin cambiar la entrada) |

**[F]** → con la ruta del H0 (banco `0x3a160928`, `route="slot"`), el techo de hoy son **2 pistas más**:
1 disco de 2 versiones o 2 discos de 1. Los topes de tabla (141/127/1.475/1.822) no atan. Para >10 discos
hay que **añadir bancos** (o hacer crecer la entrada del banco, lo que mueve offsets del `.fdata`: es
posible porque el `.fdata` entero va en el overlay, pero no hay ruta en el kit todavía).
La **lista de retirables** (los 10 estáticos, fuera de `#1097`) es H3 / `t_c4abc095` [A]: aquí no se ha
medido; los 58 discos vanilla son filas de `#1097`, que no sirven de «lista de estáticos».

### 4.3 varios discos en un mismo pack

**[F]** Estructura: cada disco = 1 fila `#1097` + 1 `#537` + 3 filas `#23` por versión, con `cue_id`s
propios (únicos: los 318 vanilla no se repiten). Varios discos pueden compartir el **mismo srst y el mismo
banco**: el srst se reescribe entero como overlay y el banco crece (hasta el hueco medido). **[J]** no
probado con más de 1 disco en un pack; **[A]** el reparto de tesoros de los discos nuevos es H3.

### 4.4 nombres largos/raros

**[F]** La tabla de nombres guarda cadenas de longitud variable en un pool con offsets s32: 228.162 B para
23.996 slots (ES). Vanilla ES 7..30 ch; el H0 con 10 ch se vio bien en la bolsa (D1). **[J]** el límite de
la UI; **[NP]** nombres con símbolos/emoji, o muy largos (`"CD "` + 30 ch ya existe en vanilla → 33 ch
caben). No puede haber NUL dentro del texto (es el separador).

### 4.5 frecuencias / estéreo / mono

**[F]** El escritor del kit acepta **1..8 canales** y cualquier frecuencia (>0) en la cabecera KA1A
(`srst.ka1a_header`, `pokopia/srst.py:419`: `1 <= channels <= 8`, `sample_rate > 0`). H0 usó **2 canales /
48.000 Hz / modo −5**. Las 145 pistas vanilla del srst usado son **2 / 48.000 / modo +5** (todas).
**[J]** que el juego reproduzca mono u otra tasa; **[NP]** no medido.

### 4.6 varios packs a la vez

**[F, doc]** Los packs de 3.0.0 son **overlay** (`romfs[]`: `LD_C0_R.BIN`, `.fdata`, `.file`, `root.rdb`):
`pkp mod merge` los **rechaza** (`docs/MOD-FORMAT.md` §11) y el orden de `DM_ROMFS_OVERLAY` decide qué
fichero gana; `pkp mod status` dice quién manda y quién queda inerte. Es decir: **dos packs de discos a la
vez → uno solo se ve** (el que gane sus `LD_C0_R.BIN`/`.fdata`/`.file`), no se fusionan. Para mods sin
overlay (`edits[]`/`text[]`) sí hay merge por `(tabla, fila, offset)`: solape exacto o parcial = conflicto,
filas distintas se componen (§4). **[J]** confirmar el caso concreto con dos packs de discos.

### 4.7 instalar / desinstalar / reinstalar / idempotencia

**[F, doc]** `pkp mod install/uninstall` trabajan sobre el overlay y verifican sha256; `original_sha256`
es lo que garantiza que al desinstalar vuelve el original; se niegan a operar con el runtime en marcha
(§11–§12). La idempotencia de `text_ops` (append) **la comprueba `validate` en frío** — si el sufijo ya
está, falla en vez de duplicarlo (guion T3: «con `♪♪`: idempotencia rota (no debería: `validate` la
comprueba en frío)»). Aplicar el mismo `mod.toml` dos veces sobre el mismo contenedor: la segunda pasada
choca con `expect` (el fichero ya no es prístino) → falla sin escribir. **[J]** reinstalar en el juego
(Modtopia `mod try` reemplaza el fichero y deja el mismo sufijo de hash).

---

## 5. Reproducir

```bash
export ROMFS=<romfs de la base 3.0.0>
PY=<python 3.11 con numpy>            # este PC: ~/AppData/Roaming/uv/python/cpython-3.11.15-…/python.exe
cd informes/t_edf6ef56/sondas
$PY sonda1_censo.py "$ROMFS" --out /tmp/discos.json > ../evidencia/sonda1_out.txt
ROMFS="$ROMFS" $PY sonda2_apariencia.py > ../evidencia/sonda2_out.txt
ROMFS="$ROMFS" $PY sonda3_relaciones.py > ../evidencia/sonda3_out.txt
ROMFS="$ROMFS" $PY sonda4_detalle.py    > ../evidencia/sonda4_out.txt
ROMFS="$ROMFS" $PY sonda5_barrido.py    > ../evidencia/sonda5_out.txt   # ~4 min, numpy
ROMFS="$ROMFS" $PY sonda5b_candidatos.py > ../evidencia/sonda5b_out.txt
ROMFS="$ROMFS" $PY sonda6_textos.py     > ../evidencia/sonda6_out.txt
ROMFS="$ROMFS" $PY sonda7_audio.py      > ../evidencia/sonda7_out.txt
$PY sonda8_h0_aplicado.py <ruta al banco-unico-3-0-0-0.1.0.pkmod> > ../evidencia/h0_aplicado.txt
```

`sonda1_censo.py` recibe el romfs como argumento (no usa `ROMFS`); las demás lo leen del entorno.
`discos.json` se queda fuera del repo (lleva texto del juego). Las salidas sólo llevan cifras, hashes y
offsets.

## 6. Límites de este informe

- No se ha lanzado el juego: todo lo de «se ve/se oye» es la firma de Edu arrastrada del guion r2b.
- Semántica de `+16`, `+32`, `tail.k`, `+42/+45/+48`, `+44=35`, y de los ordinales `[50,51]`: **no medida**.
- No se ha localizado el 3D (g1m) ni el banco/srst de las pistas vanilla de disco.
- No se ha medido qué lista de `#537` (A, B o C) lee cada contexto del juego.
- Las capacidades (4.2) son de la base 3.0.0 con las reglas de la ruta H0; añadir bancos cambia los topes.
