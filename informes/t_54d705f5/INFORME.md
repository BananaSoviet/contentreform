# t_54d705f5 — Isla Ensueño custom (stage 0xb): entrada de código y mínimo demostrable

Tarjeta: `t_54d705f5` (hija de `t_308c246b`, opción (b) de la fila 11).
Base medida: **3.0.0** — `nup_dump/base/exefs/main` 30.244.222 B, md5 `daa7f2edaf33ff5a064f20d9cf151dd4`,
build_id `24b7f2793553d9d274609fdd0db4b90f`; contenedor `LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`,
`LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`, **12.897 entradas**.
Instalación observada: `C:/Games/switch2/Recompia-0.25.5` (solo lectura; nada instalado, nada lanzado, sin commit).

Convención: **[P]** medido en esta sesión (comando/evidencia reproducible), **[H]** hipótesis/inferencia,
**[NP]** no medido. Todo lo marcado [P] tiene su comprobación en
`evidencia/entrada-isla.txt` (**81 comprobaciones, 0 fallos**) o su script en `herramientas/`.

---

## 0. Veredicto en una frase y en cifras

**La isla ensueño (stage 0xb) no sale de ningún dato: la dibuja el propio código, cada vez que se pide el
viaje, con dos funciones y una semilla de reloj. Hay un único punto de entrada limpio — `main+0x163de0` —
donde el juego lee la semilla (`R+0xa1ec`) y el tema (`R+0xa1f0`) antes de generar la rejilla. Un mod de
código de Modtopia con un solo hook `take_over` en esa dirección basta para generar la isla con semilla y
tema propios; no hace falta parchear `main` en disco. El precio no es código, es el *Set up* de Recompia:
un rebuild del binario que en esta máquina midió 12,2 min (medido el 19-dic, `build/done.json`).**

| Dato | Cifra | Fuente |
|---|---|---|
| Punto de hook | `main+0x163de0`, palabra `0xd503237f` (`pacibsp`) | [P] §1, §2 |
| Semilla | u32 en `R+0xa1ec` (hash del reloj) | [P] §2 |
| Tema | u16 en `R+0xa1f0` = id de peluche (9 ids fijos en rodata) | [P] §3 |
| Indicador de fase 2 | byte en `R+0xa1f2` | [P] §3 |
| Cómo se obtiene `R` | `[[main+0x36e3c50] + 0xb8]` | [P] §5 |
| Hooks construidos en el binario instalado | **0** (`build/mod-hooks-built.tsv` solo cabeceras) | [P] §6 |
| Plan de hooks | `mods/.modtopia/hooks.tsv` (no existe ahora) | [P] §6 |
| Coste de Set up (último build, sin hooks) | 729,9 s (lift 509,6 + compile 70,3 + link 149,7) | [P] §6 |
| Mínimo de código | `isla_entrada.c` → `mod.dll` 134.656 B, compila en **1,3–2,4 s** (MSVC, SDK 0.12.3) | [P] §7 |
| STGDAT11 en saves 3.0.0 | **ninguno** (zonas 01–05 y 12) | [P] §6 |

---

## 1. La cadena de mando (todo [P], `evidencia/entrada-isla.txt` §1–1.2)

Nombres de función: los del mapping `modtopia/mappings/3.0.0.toml` cuando existe (entre comillas); si no,
"nodo" con su dirección. "llamadores" = BL/B con `herramientas/llamadores.py` (xref BL sobre `text.bin`).

| VA | palabra | llamadores | papel |
|---|---|---|---|
| **`0x4f2d68`** | `0xd503237f` | — (es callback de evento, cb 103) | `Event::CbIslandTrip`: el billete. Lee el tema (w21) y la semilla (w22) del contexto (`ctx+0x1564`, `ctx+0x1578`) |
| `0xa68254` | `0xd503237f` | `0x4f2df4` (en CbIslandTrip) | **resuelve tema**: `id peluche → índice 1..31 → id de tema`; escribe `R+0xa1f0` y `R+0xa1f2`; llama `0x16bbc4(R, 100, &semilla)` |
| `0xa6fc4c` | `0xd503237f` | `0x4f2f14` (CbIslandTrip), `0x5b3f48`, `0x5b3fac` | `Travel::RequestIslandTrip`: entrada de la petición (tema 0 → `Travel::RequestPlainDreamIsland` `0xa67e80`; tema ≠ 0 → `Travel::IslandRequestMachine` `0xa67740`) |
| `0x162924` | `0xd503237f` | `0xa66510` (FSM `0xa65958`), `0xa64bc8` (nodo `0xa64b00`) | **semilla**: hash del reloj → `R+0xa1ec` |
| `0x2464a0` | `0xd503237f` | `0x2462cc` (en `0x2461a0`) | **paso de la tarea** de generación: decide qué fase(s) del generador llamar |
| **`0x163de0`** | `0xd503237f` | `0x246580`, `0x2465d4` (los dos en `0x2464a0`) | **GENERADOR** (punto de hook) |
| `0x164120` | `0xd503237f` | `0x163fd0` (en `0x163de0`) | **fase 1 (tema)**: PRNG de la semilla, tabla de 256 B, plan de 4 capas |
| `0x168440` | `0xd503237f` | `0x16553c` (fase 1) | plan intermedio → celdas |
| `0x16ff20` | `0xb4003687` (**sin prólogo**) | `0x168530` | escritor de celdas (`strh`×2 + ocupación) |
| `0x1655c0` | `0xd503237f` | `0x1640ac` (en `0x163de0`) | **fase 2**: rejilla 64×64, gated por el flag `R+0xa1f2` |
| `0x162da0` | — | `0x1640d8`, `0x2465f8`, `0x1637e8` | cierre de la generación (por R) |

Relaciones BL verificadas una a una (12/12 en `evidencia/entrada-isla.txt` §1.1), no deducidas de xrefs
genéricas: p. ej. `0x4f2df4 → 0xa68254` (word `0x9415d518`), `0x163e50 → 0xa68480`, `0x163fd0 → 0x164120`,
`0x1640ac → 0x1655c0`, `0x16553c → 0x168440`, `0x168530 → 0x16ff20`, `0x246580/0x2465d4 → 0x163de0`.

Cómo decide `0x2464a0` [P] (§1–1.2): con el byte de modo de la tarea (`[x19+0x1e]`) ≠ 0 y `w21&1` llama
`0x163de0(R, w2=1, w3=1, w4=0)` → **solo fase 1 (tema)**; con el modo 0 y `[obj+0x30] == 0x11` calcula
`w23 = ([obj+0x50] - 0x20) & 0xff`: si `w23 >= 0xe1` (byte `[obj+0x50]` en 1..31) salta a
`0x16e120(R, w1=w21)`; si `w23 < 0xe1` (0 o 32..255) llama `0x163de0(R, w2=1, w3=0, w4=1)` → **solo
fase 2** (64×64). Antes llama `0x163180(R, 0, 0, w3=(w23 < 0xe1))` (toca el bloque `R+0xa1f8`: pone a
cero su campo `+0xc` con `str wzr, [x28, #0xc]`). El resto de caminos: `0x163180(R,0,0,0)` y `0x162da0`
(cierre).

> Nota: el nodo `0xa65958` que la tarjeta anterior llama "FSM de viaje" es el que llama a `0x162924`
> (semilla) en `0xa66510`; el otro llamador es `0xa64b00` (`0xa64bc8`). [P]

---

## 2. La semilla (cómo se crea la isla "nueva" cada vez)

### 2.1 `0x162924`: hash del reloj → `R+0xa1ec` [P]

- Lee el reloj con `0x126f0e4` (mapping: `Clock::SetNow`, "la fecha-hora real como seis s32: año, mes,
  día, hora, minuto, segundo") y copia un bloque de estado con `0x2e325c`
  (`[main+0x35fa568] → +0x140f30`, dos qwords).
- Mezcla con el mezclador 32 bits que el juego repite en todo el generador (constantes presentes en el
  cuerpo: `0x9e3779b9`, `0xc6ef3720`, `0x8dde6e40`, `0x00bc602f`; operaciones `mul`, `bfxil #26,#6`,
  `eor`, `lsr #12`, `add`).
- Guarda el resultado en `R+0xa1ec` (`mov w9, #0xa1ec` + `str w8, [x19, x9]`).

**[NP]** el grano exacto del reloj que entra al hash. El camino `0x126ef5c`→`0x126ef90` empaqueta los seis
campos y los pasa por el conversor de fecha de la libc (`0x288ca60/0x288ca70/0x288ca80`), y lo que se ve
entrar al hash es `x8 = ([tm]+8) * 0x0f4240` cortado a 32 bits más el bloque de `0x2e325c`; el campo de
`+8` de un `tm` es hora+día, así que **el grano puede ser la hora y no el día**. El "una isla por día" es la
regla del texto de ayuda (r211 de `#5459`, ya medido en `t_43d3305e`), no algo que imponga la semilla. Medir
el grano exige reloj manipulado en partida: no hecho.

### 2.2 Quién toca la semilla [P]

Cadena del estado: `[main+0x36e3c50]` (puntero en `data`) → `+0xb8` → **`R`** (el objeto de la isla).
Accesores con la misma cadena (todos verificados con el ADRP/`+0xb8`):

| VA | papel | evidencia |
|---|---|---|
| `0x2473b4` | leer `R+0xa1ec` (semilla) | `ldr w0, [x8, #0xa1ec]` |
| `0x2473dc` | escribir `R+0xa1ec` (`str w1, [x8, x9]`) | setter |
| `0x2473fc` | leer `R+0xa1f0` (tema) | `ldrh` |
| `0x247424` | escribir `R+0xa1f0` (acota 1..`0x176e`) | `strh` |
| `0x247458` | leer `R+0xa1f2` (byte de fase 2) | `ldrb` |

`0x16bbc4(R, n, &semilla)` [P]: si `n < 2` devuelve 0; si no `s' = semilla + R+0xa1ec`, lo guarda en el
puntero y devuelve el mezclador de `s'` módulo `n`. En `0xa68254` se llama con `n=100` → **un "dado" de
0..99 derivado de la semilla**, que alimenta el flag `R+0xa1f2`.

### 2.3 El peluche que da tema "aleatorio" [P] (§3)

`0xa68480` con id `0x5e2` (1506, **Ditto**) o `0x5e4` (1508, **sustituto**) no devuelve un tema fijo:
elige uno de los temas elegibles con `semilla % cuenta` (`udiv` + `msub`). Los otros 7 peluches tienen
tema fijo (el registro de tema cuyo u16 `+0` es el id del peluche).

---

## 3. Peluche → tema (bioma): `0xa68480` y la lista de 9 [P] (§3)

- Lista de **9 u16** en **`main+0x295aa84`** (`adrp 0x295a000` + `0xa84`; eof de 0x12 = 9×2 B):
  `[1565, 1564, 1270, 1689, 1682, 1508, 1506, 540, 2497]`.
  **Corrige** al informe anterior, que la fechaba en `main+0x294a84` (era un `adrp 0x294a000 + 0xa84` mal
  leído; en el binario 3.0.0 es `0x295a000`).
- Nombres de esos ids, del propio `#1097`+`#4919` con `pokopia.nombres.NameIndex` (`herramientas/nombres_9.py`):

| id | nombre ES | nombre EN | tema |
|---|---|---|---|
| 1565 | peluche de Eevee | Eevee doll | fijo (**y default del generador**, `0x61d`) |
| 1564 | peluche de Pikachu | Pikachu doll | fijo |
| 1270 | peluche de Clefairy | Clefairy doll | fijo |
| 1689 | peluche de Arcanine | Arcanine doll | fijo |
| 1682 | peluche de Dragonite | Dragonite doll | fijo |
| 1508 | peluche de sustituto (`0x5e4`) | substitute doll | **aleatorio por semilla** |
| 1506 | peluche de Ditto (`0x5e2`) | Ditto doll | **aleatorio por semilla** |
| 540 | peluche de Starmie | Starmie doll | fijo |
| 2497 | peluche de Butterfree | Butterfree doll | fijo |

- Cómo funciona `0xa68480(id, &u16)` [P]: parte 1 — si el id está en la lista, busca el registro del
  objeto (`0xb39c20` sobre `[main+0x35fa4e0]`), lee `[obj+8]`, pasa por la tabla (`[main+0x35fa4c0]→+0x10`,
  vtable `+0x38` tipo 0, `+0x30` índice) y exige que el byte `+0xa` del registro esté en 1..15 y que
  `0x3b8d08` diga sí; si no → devuelve 0. Parte 2 — recorre `w23 = 1..0x1f` (31 temas): para cada uno
  pide su registro y comprueba `u16 [rec]` (`w26`), bytes `+0xc`, `+0xd` ≠ 0, `+0xa` en 1..15 y `0x39f44` /
  `0x4b379c`; arma la lista de elegibles; el tema del peluche es el índice cuyo `u16 [rec] == id` (los
  `0x5e2/0x5e4` salen de `semilla % elegibles`). Devuelve `w21` (1..31) o 0.
- `0xa68254` (llamada desde CbIslandTrip) [P]: `0xa68480` → índice; registro; `u16 [rec]` acotado a
  `1..0x176f` con `csel` y **`strh` directo sobre `R+0xa1f0`** (no pasa por el setter `0x247424`, al
  contrario de lo que suponía `t_308c246b`); lee la semilla con `0x2473b4`; `0x16bbc4(R, 100, &s)`;
  segundo pase por el registro → byte `+0xf` (1..30, es el "variante" que luego recibe la fase 1 como `w1`);
  compara con otra tabla (offset `0xa80`, `[rec2+0xe]`) y con `[[0x35fa568]+0x568]` → **`strb` en `R+0xa1f2`**.

**[NP]**: el contenido de las dos tablas de temas (las sirve un objeto con vtable en runtime; no está en el
contenedor) → no sabemos **cuántos biomas** distintos hay, ni sus nombres, ni las dimensiones
(`[rec+0xc]`, `[rec+0xd]`) de cada uno. El barrido del contenedor no encuentra ninguna tabla con la forma
"fila 11 tipo 2" (0 candidatas de 12.897 entradas, `evidencia/entrada-isla.txt` §6), así que la nota del
mapping "romfs table 1183" no describe este dump.

---

## 4. El generador: `0x163de0(x0=R, w1, w2, w3, w4)` [P] (§2)

```
R+0xa1ec ─ semilla u32
R+0xa1f0 ─ id de tema u16 (peluche)
R+0xa1f2 ─ flag byte (de 0xa68254; decide si hay fase 2)
R+0xa1f8 ─ puntero a lo que se suelta con free (0x12807dc) al cerrar
R+0xa200 ─ hecho (la fase 1 no corre si ≠ 0)
R+0xa204 ─ fallo de la fase 1
R+0xa008 / R+0xa010 / R+0xa110 ─ PRNG y tabla de 256 B de la fase 1
```

- `x27 = R + 0xa1ec`; guarda `w4` en `w20` (activa fase 2); `w3&1` activa la fase 1.
- **Fase 1 (tema)** — si `w3&1` y `R+0xa200 == 0`:
  - id de tema = `R+0xa1f0`; si no está en `1..0x176f` (0x1770 ya cae) cae al default `0x61d` (1565, Eevee) y el default
    u16 de la variable `main+0x35f98a0` (puntero a BSS, valor runtime).
  - `0xa68480(id)` → índice `1..31`; si 0 → salta la fase 1. Si vale: `0x62d730()`, `0x62daa0(índice)`
    (aplicar el tema), registro por vtable (`[main+0x36e3e38]`, offset `0xa50` si versión > 0x14a).
  - `w23 = [rec+0xc]`, `w24 = [rec+0xd]` (ancho, alto en celdas); `0x839060` (no leído por dentro; **[H]** que
    devuelva los límites de la zona en unidades de mundo) llena 4 enteros por puntero; el cálculo
    `(centro/2) - (lado/2)` con `asr #4` sugiere **1 celda = 16 unidades** [H]; origen `w25,w26`.
  - Reintentos hasta ~100 (`cmp w28,#0x62` … `cmp w22,#0x63` en la fase 2) llamando
    `0x164120(R, w1=[rec+0xf], w2=w25, w3=w26, w4=w23, w5=w24, w6=R+0xa1ec(semilla), w7=1, [sp]=w21&1)`.
- **Fase 2 (64×64)** — si `w4&1` y `R+0xa200 == 0`: byte `+0x51` del jugador (`[main+0x35fa560]`) acotado
  a 1..0x20 → tabla con offset `0xa48` → `w21 = u16 [rec+0xa]` → hasta ~100 llamadas
  `0x1655c0(R, w1=nivel, w2=0x40, w3=0x40, w4=w21)`.
- **Cierre**: suelta `R+0xa1f8` (si no es 0) con `0x12807dc`, `0x162da0(R)`, `R+0xa200 = 1`, devuelve 1.

### 4.1 Fase 1 por dentro (`0x164120` → `0x168440` → `0x16ff20`) [P] (§5)

- Guarda de entrada: `(w1-0x20)&0xff >= 0xe1`, es decir **w1 en 1..31** (el "variante" `[rec+0xf]`); si no,
  devuelve 0. Exige el mundo `[main+0x3671fd8]`.
- **Siembra su propio PRNG** con la semilla: `0x1246ac0(…, w1 = semilla + 0x1e19c847)` y construye una
  **tabla de 256 bytes en `R+0xa010`** con el mismo mezclador (`strb w27, [x9, x8]`, `cmp x8,#0x100`).
- Trabaja con partes de **0x68 bytes** (`0x161680` constructor) sobre una malla con paso **0x80** (128) y
  tope `0x5a` (90); el plano final lo escribe **`0x168440`** en un bucle de **4 capas** (`cmp w24,#4`) que
  llama a **`0x16ff20`** con la semilla (`mov w8,#0xa1ec`).
- **`0x16ff20`** escribe la rejilla celda a celda: `strh w15,[x8]`, `strh w12,[x8,#2]` (dos u16 por celda,
  4 B) y `strb w8,[x5,x12]` (marca de ocupación, mapa de paso 0x80). No tiene prólogo `pacibsp`: no es
  candidato a `replace`, sólo a un hook con offset si alguna vez hace falta.
- `0x1655c0` (fase 2) hace lo suyo con `R+0xa1e4`, `R+0xa008`, `0x168ba0` y `0x161680`; no lo he
  seguido a fondo.

**[NP]** el algoritmo de colocación de `0x164120` (qué partes elige y con qué reglas) — medido sólo la
carcasa (PRNG, tabla, 4 capas, escritor). Para el mínimo no hace falta: sustituir semilla y tema reutiliza
todo ese código tal cual.

---

## 5. Qué es "una isla ensueño" y por qué no tiene mapa en disco [P] (§6, §6.1)

- La isla **no se guarda**: en los saves 3.0.0 (18 carpetas con `STGDATnn.BIN` = 3+3+3+6+3 bajo
  `Recompia-0.25.5/save`) las zonas presentes son `01..05` y `12`; **no hay `STGDAT11.BIN` en ninguna**.
- El contenedor 3.0.0 no trae una tabla de stages con la fila 11 tipo 2 (barrido completo: 0 candidatas).
- La rejilla vive en la memoria del estado `R` (`[main+0x36e3c50] → +0xb8`) mientras dura el viaje: el
  generador la escribe en `R+0xa010…` y las estructuras que cuelgan (`R+0xa1f8` se libera al cerrar).
- Es un **stage 0xb** ("Isla Ensueño", fila 11 de `#5369` en `t_43d3305e`) distinto del stage 0x11
  ("Cloud Island"/isla compartida, `Stage::IsCloudIslandStage` 0x80a390 — el mapping lo da). El byte `+0x30
  == 0x11` que mira la tarea es la puerta por la que entra la fase 2; **[H]** que corresponda a esa isla
  compartida y no a la ensueño.

---

## 6. Vía técnica: Modtopia en Recompia 0.25.5 [P]

### 6.1 Lo que hay instalado

- `modtopia/runtime.json`: `{"tag":"v0.12.4","core_version":"0.12.4","host_abi":1,"library":"versions/v0.12.4/modtopia.dll"}`.
  El SDK que usan los mods de ejemplo del kit es el tag **v0.12.3** (sha256 `61302aaa…`); el host
  admite un mod "construido contra la misma mayor y una menor hasta la suya" (`modtopia.h`, cabecera), así
  que un mod con SDK 0.12.3 corre en host 0.12.4.
- `build/mod-hooks-built.tsv` y `build/lib/mod-hooks-built.tsv`: **4 líneas, sólo cabeceras** (0 puntos).
  `build/done.json` de ese build: `mod_hooks: ""` → **se hizo sin hooks**.
- `mods/.modtopia/hooks.tsv` **no existe**.
- Consecuencia (`blocitto/runtime/src/mods/modtopia_host.cpp` l.133-143, l.341; `core/src/mt_loader.c`):
  un mod que declare un hook ve su punto como "no construido" y **el core lo apaga al arrancar**
  (`hook_built_in`). El log del host dice `hooks built: 0`.
- `mods/`: `banco-unico-3-0-0-0.1.0.pkmod` (2,86 GB, datos), `community_achievements-0.4.3.pkmod`
  (mod de código, `bin/windows-x64/`), `mods/.modtopia/known-code.toml` con la huella del permitido.

### 6.2 Cómo se declara un hook (SDK 0.12.4 y `core/src/mt_manifest.c` l.108-140)

```toml
[[hooks."3.0.0"]]
name   = "isla_generar"
target = "main+0x163de0"   # o un nombre del mapping; con '+' exige word
kind   = "take_over"       # observe | take_over (take-over, redirect) | replace
word   = 0xd503237f        # palabra esperada en el punto (la comprueba el loader)
```

- `target = "main+0x…"` se acepta sin que el punto esté en el mapping (`mt_resolve_name`,
  `core/src/mt_loader.c` l.628-650: "main+0x1234", o nombre del mapping); con `+` **`word` es
  obligatorio** (l.134-135). `replace` exige entrada de función (`offset = 0`).
- El loader escribe el plan en `<game>/mods/.modtopia/hooks.tsv` (`mt_plan_write`, líneas
  `module\toffset\tkind\tword`, cabecera `# modtopia hooks 1`). Para nuestro punto:
  `main 0x163de0 take_over 0xd503237f` (3 columnas de cabecera: `# module\toffset\tkind\tword\tsite`).
- `tools/build/recomp/nxrecomp/modplan.py` (`SERVES`: observe→inline, take_over→midhook/entryhook,
  replace→entryhook) lo convierte en sitios; `pkp_build.py` los mete en el lift y deja
  `build/mod-hooks-built.tsv` con la columna `site`.
- `0x163de0` termina en `retab` y empieza por `pacibsp` → es **entrada de función**; `take_over` (o
  `replace`) con `word = 0xd503237f` es legal.
- Confirmado con el propio descubridor del lifter (`herramientas/lifter_starts.py`, salida en
  `evidencia/lifter-starts.txt`): `main+0x163de0` está en `compute_starts()` de `nxrecomp.env.Env` para
  `pkp` (151.585 entradas, 7,9 s), con extensión exacta `0x163de0..0x164104` (0x324 B) y fuera de
  `extra_entries` (131 extras, `0x163de0` no está) → `take_over` cae en `entryhook`.

### 6.3 Lo que cuesta: Set up (no es opcional con hooks)

- `PokopiaLauncher.exe` → Set up: `mods::refresh_plan` (escribe `hooks.tsv`) y `gamebuild::run`
  (`launcher/src-tauri/src/setup_run.rs` l.77-120). El binario que corre es **`pkp.exe`** (247.734.784 B,
  19-dic).
- Coste medido del último Set up completo (`build/done.json`, 19-dic 05:14, sin hooks):
  verify 0,3 s · **lift 509,6 s** · compile 70,3 s · **link 149,7 s** = **729,9 s ≈ 12,2 min**.
- Añadir un punto de hook cambia el sello del módulo (`pkp_build.py` l.537-543: `mod_sites` =
  sha256 de los sitios de mods) → el módulo `main` se vuelve a liftar. **[NP]** si con `build/objcache` el
  re-lift es más barato: no lo he medido (no se ha lanzado ningún build).
- No hace falta tocar `main` en el dump: el lift trabaja sobre `nup_dump` y escribe el exe recompilado.
  El dump no se escribe (nada instalado en esta sesión).

### 6.4 Alternativa sin rebuild (eventos + memoria) — [H], sin validar en partida

El SDK 0.12.4 da, sin ningún hook construido:

- `host->resolve(mod, "main+0x36e3c50")` (o cualquier nombre del mapping) → dirección invitada;
- `mem_read` / `mem_write` (por dirección invitada, no punteros nativos);
- `call_guest(addr, MtCall*)` (sólo en hilo del juego: dentro de un hook o de un evento del juego);
- eventos `FrameStart`, `AreaEntered`, `SaveLoaded`, `SaveWritten`, `PointerClick`, `LinkPlayStarted`,
  `LinkPlayEnded`.

Plan [H]: el mod escucha `FrameStart`; cuando `R` (`[[main+0x36e3c50]+0xb8]`) tiene tema (`+0xa1f0 ≠ 0`) y
`R+0xa200 == 0` (generación pendiente), escribe con `mem_write` la semilla en `R+0xa1ec` y el tema en
`R+0xa1f0`. La ventana existe (la petición fija semilla y tema en un frame y la tarea 0x2464a0 llama al
generador después, con temporizadores de 0,04 s en su estado), pero **no está medida**: hay que ver en
partida si el `FrameStart` siguiente cae antes de la llamada a `0x163de0` y si `0x162924` no reescribe. Es
el candidato barato (sin Set up) a probar **después** del demo con hook; no lo doy por bueno.

---

## 7. Mínimo demostrable (diseño)

**Qué se demuestra**: se pide una isla ensueño con un peluche y se genera **otra** isla, con la semilla y
el tema que pone el mod, usando el generador del juego; y su contenido sale por datos con CR.

### 7.1 Pieza de código (escrita y compilada en esta tarjeta)

- `demo/isla_entrada.c` — mod C de 74 líneas: `mod_init` lee `semilla` y `tema` de config; registra
  `host->hook(mod, "isla_generar", on_generar, &e)`. En `on_generar` (`take_over`): `R = reg_get(X0)`;
  `mem_write(R+0xa1ec, &semilla, 4)` sólo si `semilla ≠ 0`; `mem_write(R+0xa1f0, &tema, 2)` sólo si
  `tema ≠ 0`; una línea de log (`(ok)` / `(no-tocar)`); `MT_CONTINUE` (el generador del juego sigue con
  los valores nuevos). Con `semilla=0` no se escribe `R+0xa1ec` (queda la semilla que puso `0x162924`);
  el manifiesto acota `tema` a 1..9999, así que por configuración ese campo se escribe siempre; los
  defaults del manifiesto son semilla 1 y tema 1565.
- `demo/mod.toml` — manifiesto con las dos `[[settings]]` (`semilla` 0..4294967295, `tema` 1..9999) y el
  bloque `[[hooks."3.0.0"]]` de §6.2.
- **Compilado de verdad** (`demo/compilar.py`, MSVC BuildTools, SDK 0.12.3 cacheada en
  `build/runtime/sdk`): `build/t_54d705f5/isla_entrada.dll`, **134.656 B**, **1,3–2,4 s** en tres builds,
  sha256 del artefacto actual `40e90248efa56b8b24d755fab967059956af02c291040eb37085346318544aab`;
  exporta `mod_init` y `modtopia_api_version` (comprobado leyendo la tabla de exportaciones PE). No
  instalado. El sha256 **no es reproducible entre enlazados**: dos compilaciones seguidas del mismo
  `isla_entrada.c` difieren en 2 bytes de 134.656 —las dos copias del sello de tiempo del enlazador
  (`0x100`, `TimeDateStamp` de la cabecera PE, y `0x1c124`, el del directorio de depuración)— y el resto
  sale idéntico byte a byte. La referencia estable es tamaño + exportaciones; el sha256 vale para el
  `.dll` que hay en `build/t_54d705f5/`.

### 7.2 Paquete y contenido por datos (CR)

```
isla-ensueno-semilla-0.1.0.pkmod         (zip; o carpeta en <game>/mods/)
  mod.toml                               demo/mod.toml
  bin/windows-x64/mod.dll                build/t_54d705f5/isla_entrada.dll
  payload/                               (campo data = "payload", como banco-unico-3-0-0)
    <ediciones CR compiladas con pkp>
```

El contenido va por el camino normal del kit (`pkp mod compile`), no por código: por ejemplo un ítem con
fila propia + su nombre y descripción (`[[edits]]` sobre `#1097` y `[[text]]` sobre `#4919`/`#4910`) o
una especie/hábitat del censo del DLC 1 (`t_64e3a236`: 605/347 filas de ítem, 971 nombres de sprite,
4 familias nuevas). El catálogo es `informes/t_64e3a236`. [NP] la elección concreta de qué pieza del censo
va al demo: la decide la tarjeta de implementación.

### 7.3 Cómo se firma (qué hay que jugar)

1. Copiar el `.pkmod` a `<game>/mods/`; en el lanzador, permitir el código (Modtopia pide permiso por
   huella del mod de código; `mods/.modtopia/known-code.toml`).
2. Set up una vez (re-escribe el plan y recompila `pkp.exe`): ~12 min según §6.3.
3. Arrancar y pedir el viaje a la isla ensueño **con el peluche de Ditto** (tema aleatorio por semilla) o
   con Eevee/Pikachu/… (tema fijo) — el billete es el mismo de siempre.
4. Verificación: línea del mod en el log `isla_generar: R=… semilla=1 (ok) tema=1565 (ok)` (Recompia escribe
   los logs de mods); en la isla, el terreno y las cajas de la rejilla son los del generador con nuestra
   semilla (misma cosa que se ve al volver en el mismo día con otro valor), y el ítem/nombre del payload
   aparece con su texto nuevo.

### 7.4 Lo que el mínimo NO necesita y lo que sí queda fuera

- **No** necesita parchear `main` en disco ni tocar el dump: es un mod de código + Set up.
- **No** necesita sustituir el generador: `take_over` sólo cambia dos campos del estado antes de generar.
- Fuera del mínimo: un bioma nuevo de verdad (tema fuera de los 31 que conoce `0xa68480`), la rejilla
  entera propia, y la alternativa sin rebuild (§6.4).

---

## 8. Correcciones a la medición anterior (`t_308c246b`)

| Informe anterior | Medido ahora [P] |
|---|---|
| lista de 9 u16 en `main+0x294a84` | **`main+0x295aa84`** (`0x295a000 + 0xa84`) |
| `0x164120`: "rango de entrada 0x20..0x100" | el filtro es `(w1-0x20)&0xff >= 0xe1` → **w1 en 1..31** (índice de tema/variante) |
| `0xa68254` escribe `R+0xa1f0` por el setter `0x247424` | `strh` directo sobre `R+0xa1f0`, con `u16` del registro acotado a 1..`0x176f` |
| `0x163de0` "llama además a `0x1671000+0xfd8` global" | es el mundo `[main+0x3671fd8]`, comprobado en `0x164120` |
| `0xa68480` "semántica no confirmada" | resuelve **id de peluche → tema 1..31**; 9 ids fijos, dos de ellos por semilla (§3) |
| `0x1655c0` "segunda pasada de pintado 64×64 por pieza 0x40" | rejilla 64×64, sólo con `R+0xa1f2` (§4); 0x40 son las celdas, no piezas |

---

## 9. Reproducir

```bash
cd C:/Proyectos/dev/contentreform-kit
PY312=/c/Users/eduar/AppData/Local/Programs/Python/Python312/python.exe   # capstone 5.0.7

# la medición entera (81 comprobaciones, escribe evidencia/entrada-isla.txt)
export PKP_ROMFS="C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
$PY312 informes/t_54d705f5/medir_entrada_isla.py          # --sin-contenedor para saltar el barrido

# nombres de los 9 peluches en ES y EN (necesita PKP_ROMFS)
$PY312 informes/t_54d705f5/herramientas/nombres_9.py

# sonda al descubridor del lifter: main+0x163de0 en compute_starts() (5–8 s)
PKP_GAME="C:/Games/switch2/Recompia-0.25.5" $PY312 informes/t_54d705f5/herramientas/lifter_starts.py

# cadena de llamadas / desensamblado (reusan las de t_308c246b)
$PY312 informes/t_54d705f5/herramientas/llamadores.py 0x163de0 0x164120 0xa68480
$PY312 informes/t_308c246b/herramientas/d.py 0x163de0 0x100
$PY312 informes/t_54d705f5/herramientas/resumen.py 0x164120 0x200

# el mínimo de código compilado (MSVC BuildTools + SDK 0.12.3 en build/runtime/sdk)
$PY312 informes/t_54d705f5/demo/compilar.py     # build/t_54d705f5/isla_entrada.dll
```

Ficheros de esta tarjeta:
`informes/t_54d705f5/medir_entrada_isla.py`,
`herramientas/{llamadores.py,resumen.py,busca_ptr.py,nombres_9.py,lifter_starts.py}`,
`demo/{isla_entrada.c,mod.toml,compilar.py}`, `evidencia/{entrada-isla.txt,lifter-starts.txt}`, este `INFORME.md`.
Los artefactos compilados van a `build/t_54d705f5/` (no viajan al repo).

## 10. Límites de lo medido

- Sin partida: nada de esto se ha visto con el juego en marcha. Lo dinámico (grano de la semilla,
  qué fase(s) se usan en un viaje normal, la alternativa §6.4, el coste del re-lift con `objcache`) es
  [NP]/[H] y se anota como tal.
- No he leído el interior de `0x164120`/`0x168440`/`0x16ff20` (colocación de partes) ni `0x1655c0`; sólo
  su carcasa (PRNG, tabla 256 B, 4 capas, escritura de celdas).
- Las tablas de temas (contenido, nombres y tamaños de cada bioma) son objeto de runtime: no están en el
  contenedor y no las he volcado.
- No se ha tocado dump, saves, `mods/`, ni el plan de hooks de la instalación; ni commit.
