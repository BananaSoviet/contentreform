# Protocolo de repintado shiny por receta (Pokopia 3.0.0)

Cómo pasar una especie de "hay que hacerle el shiny" a un **overlay `.pkmod`
validado** sin repetir la investigación del caso Gyarados. La herramienta es
`tools/modelos/shinificar.py` y cada especie es **un JSON de datos** en
`tools/modelos/recetas/<id>.json`; no se copia código por especie. Gyarados
(`recetas/gyarados.json`) es la primera receta y la prueba de regresión.

Lo que este protocolo **no** hace: buscar el arte shiny por ti, juzgar si el
color queda bien a ojo, ni lanzar el juego. Eso son los dos puntos de ojo humano
del final (§6).

## 0. Materiales

- Dump 3.0.0 en solo lectura (`C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
  en el PC de Edu). La herramienta nunca escribe en el dump; todo sale a `build/`.
- Python 3.11 con zlib 1.3.2 y backends de texturas ya usados por el kit:
  `numpy`, `imagecodecs`, `etcpak` (no se añade ninguna dependencia nueva).
  En el PC de Edu: `uv venv --python 3.11 .venv` + `uv pip install numpy imagecodecs etcpak pytest`.
- Referencia pública del shiny: artwork oficial de PokeAPI/sprites
  (`sprites/pokemon/other/official-artwork/shiny/<n>.png`) y, si existe, la
  captura del normal en juego que dio Edu (se cita archivo, URL y fecha en la
  receta; el repo no guarda imágenes del juego).
- Documentos de apoyo ya medidos: `docs/CENSO-3.0.0.md`,
  `docs/G1T-FORMAT.md`, `docs/MOD-FORMAT.md`, `informes/t_4f07ea2a/INFORME.md`
  (cadena forma→modelo→ktid), `informes/t_865c0001/INFORME.md` (iconos),
  `informes/t_7c2d6e45/INFORME.md` (caso Gyarados).

## 1. Descubrir la cadena y medir la textura

```bash
cd contentreform-kit
PY=.venv/Scripts/python.exe   # 3.11 + backends
ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs

# 1) Que forma es y que cadena tiene: pkg -> modelo -> g1m -> ktid -> filas g1t
$PY tools/modelos/personajes.py ruta --romfs $ROMFS --form <N>

# 2) Inventario de los g1t del modelo y clases de color REALES de cada uno
$PY tools/modelos/shinificar.py medir --romfs $ROMFS --form <N> --informe build/medir-<N>.json
```

`medir` imprime: (a) los g1t distintos del ktid con slots, formato y tamaño;
(b) para cada g1t DXT1/BC7 de 1024² o mayor, sus **clases de color** dominantes
(cubo de tono 10° × S × V, ≥0,5 % del área) con RGB medio, H, S y V. Con eso se
decide qué g1t son albedo (los DXT1 1024×1024) y cuáles no se tocan (BC5 =
normal/rugosidad, BC4 = máscara, 1×1 = parámetros).

Regla de qué se pinta y qué no (la selección se declara en la receta):

- `seleccion.formato/ancho/alto` elige por geometría los g1t del ktid (Gyarados:
  `dxt1` 1024×1024 → 5 g1t). Los demás g1t del ktid no se reescriben.
- Cada g1t elegido debe tener región y regla en la receta; si falta o sobra,
  `analizar`/`construir` se paran y dicen cuál.
- Si el albedo mide 512×512 (29 formas del censo), `seleccion` usa 512; el motor
  es el mismo. Si el modelo no tiene DXT1 (2 formas) o no tiene g1t (32), no hay
  nada que repintar por esta vía → `[NP]`.

## 2. Obtener el objetivo (el color del shiny)

El objetivo **no se inventa**: se mide de una fuente pública citada. Procedimiento:

1. Descargar el artwork oficial del shiny de PokeAPI (o el arte oficial que
   corresponda si la especie no está en PokeAPI) y anotar URL + fecha.
2. Medir el color dominante de la zona que se va a repintar (media RGB de los
   píxeles saturados de esa familia, o de la banda de tono del dibujo) y pasar a
   H, S, V. Para Gyarados: PokeAPI `shiny/130.png` → 20.276 px rojos de 60.163
   opacos, RGB medio [164,70,69], H=0,8, S=0,59; la referencia de Edu
   (`Shiny_Gyarados_*.webp`) → H=356,8, S=0,59, V=0,80. Los tres caen en la
   misma familia roja (350..360).
3. Si hay captura en juego del normal (dato de Edu), medir también su color
   dominante como control del ancla de partida (Gyarados: azul [99,129,202]
   H=227,8 en la captura; en la textura el ancla medida es [52,181,233] H=197,2).
4. Elegir el **tono destino** numérico (`objetivo.tono`) dentro de esa familia.
   Si el shiny oficial cambia cada región de forma distinta (dos colores
   distintos en el arte), cada regla lleva su propio `destino.tono`.
5. Escribir en `objetivo.fuente_shiny` / `fuente_normal` la cita y las medidas.
   Una receta sin `fuente_shiny` no pasa la validación.

Cobertura de la fuente pública (medida el 2026-12-20 en `t_b56f3936`, HEAD a
`official-artwork/shiny/<n>.png` para los 383 códigos `icon_poke_NNNN`): **358
devuelven HTTP 200 y 25 dan 404** (`0000` y códigos ≥ 1032: formas nuevas/DLC).
Los 25 quedan como excepción de referencia automática (§7).

## 3. Escribir la receta JSON

Una receta es `tools/modelos/recetas/<id>.json`, esquema `1`. Campos:

| campo | qué es |
|---|---|
| `id`, `especie`, `forma` | identificador, nombre visible y número de forma de la tabla de definiciones |
| `cadena.paquete`, `modelo_oid`, `g1m`, `ktid` | cadena medida en §1; `construir` la vuelve a resolver y **se para** si el dump no casa |
| `objetivo.tono`, `fuente_shiny`, `fuente_normal` | tono destino 0..360 y la cita de dónde sale |
| `fdata_mundo` | bundle del modelo (por defecto `motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata`) |
| `seleccion` | `{formato, ancho, alto}` de los g1t que se repintan (Gyarados: `dxt1`, 1024, 1024) |
| `regiones[]` | `nombre`, `g1t[]` (hashes, cada uno en una sola región) y `reglas[]` |
| `iconos` | `numeros[]` (`["0130"]`) o `nombres[]` exactos, `buscar_en[]` (4 bundles), `formato` (`bc7`), `reglas[]` |
| `validacion` | umbrales de los gates de §5 (opcional; hay valores por defecto) |
| `mod` | `id`, `version`, `nombre`, `descripcion`, `cabecera`/`comentario` (texto del `mod.toml`), `why_mundo`, `why_iconos` |
| `regresion` | solo si la receta es caso de regresión: `fdata_original_sha256`, `fdata_sha256`, `g1t{sha256_antes, sha256_despues, repintados}` |

Tipos de regla (`reglas[].tipo`):

- `color_a_tono` — **la regla normal de un albedo**. Clasifica por color real:
  - `ancla`: RGB medio medido de la clase dominante que se sustituye (Gyarados
    azul `[52,181,233]`).
  - `vecinos`: RGB de los colores con los que se mezcla por antialias (blanco de
    aleta en cabeza, crema de vientre en cuerpo). Cualquier píxel sobre la recta
    `vecino↔ancla` en RGB con residuo ≤ `tol_mezcla` y fracción `t > 0,04` se
    recolorea por esa misma recta (`p' = p + t·(rojo−ancla)`), así los bordes
    conservan su degradado y **no** aparecen píxeles sueltos.
  - `banda_h`, `sat_min`: ventana de la **familia residual** (píxeles de la clase
    que no son mezcla ni vecino); se pinta con `destino.tono` conservando S y V.
  - `destino.tono`: 0..360; opcionalmente `sat`/`val` para fijar S/V (p.ej. si el
    shiny es más apagado que el normal).
- `giro_tono` — giro continuo de todo píxel opaco (mapas de sombreado/degradado
  como `0xb25fcecf` de Gyarados, que es 100 % opaco y hay que girar
  `ancla_h=221.5 → destino.tono=357.24`, `giro=+135.74°`). Conserva S y V.
  **Sede de la lección de ronda 3:** girar el mapa de sombreado (type 2 de MAT0)
  a rojo no arregla la cabeza si el shader lo multiplica; deja la cabeza=cuerpo
  y la cresta oscura por sí solo. Para Gyarados se sustituye por `solido` blanco.
- `proyeccion` — **cobertura total de un albedo** (sustituye a `color_a_tono`
  cuando quedan texeles sin clasificar). `extremos`: dos RGB `[a,b]` de origen;
  `destino`: dos RGB `[a',b']`; para **todo** píxel opaco no reservado se calcula
  `t = (rgb−a)·(b−a)/|b−a|²` (0..1) y se pinta `a' + t·(b'−a')`. Así azul y
  blanco/crema y todas sus mezclas y sombreados van a rojo/blanco-crema sin
  residuos. Opcionales:
  - `reservar`: lista de RGB y `radio_reserva` (default 30): píxeles dentro del
    radio quedan intactos (p. ej. boca `(129,50,55)` y lengua `(225,123,118)`).
  - `palidos`: `{sat_max, tono, sat}`; los píxeles con `S ≤ sat_max` se pintan
    con ese tono/sat conservando su V (brillos y grises azulados dejan de leerse
    como sin colorear; cuerpo: S≤0,14 → rosa H=357,24 S=0,36).
  - `zonas`: cajas en píxeles de textura `{caja:[x0,x1,y0,y1], base:[r,g,b],
    v_ref}` para sub-regiones de UV dentro de la misma textura (cresta de Gyarados
    `[673,801]×[125,247]` sobre la isla blanca que comparte con la aleta: la
    aleta no muestra esa caja en la vista del modelo, la cresta sí).
- `solido` — deja todo píxel opaco de un color fijo `destino` (mapa de sombreado
  a blanco = identidad; conserva alfa).
- `giro_banda` — regla de iconos: gira `[hue_min, hue_max)` con
  `sat ≥ min_sat` y `alfa > 0` en `shift` grados (Gyarados: 170..230, sat ≥ 0,20,
  +160°). Se aplica a los g1t `icon_poke_NNNN_*` / `icon_poke_uni_NNNN_*`
  localizados por su tabla `texinfo` (largo 104 B por registro, `g1t`
  inmediatamente anterior; §1 de `t_865c0001`).

Las reglas de una misma textura deben ser **disjuntas**: si dos reclaman un
píxel, `aplicar_reglas` se para con `regiones solapadas`. Para un patrón más
complejo que una recta ancla↔vecino, hoy se traduce a más reglas disjuntas o
queda `[NP]` (no hay segmentación espacial automática; ver §7).

Ejemplo real completo: `tools/modelos/recetas/gyarados.json` (134 líneas).

## 4. Comprobar sin escribir nada

```bash
$PY tools/modelos/shinificar.py analizar --romfs $ROMFS \
    --receta tools/modelos/recetas/gyarados.json --informe build/analizar.json
```

Tabla de lo que mide y comprueba `analizar` (y `construir` antes de empaquetar)
sobre cada g1t, mip a mip:

| chequeo | umbral por defecto | qué detecta |
|---|---|---|
| píxeles repintados (mip 0) | ≥ `pixeles_repintados_min` | la regla no pinta nada (ancla mal medida) |
| solapes entre regiones | 0 | dos reglas comparten píxel |
| transparentes pintados | 0 | la máscara pisa alfa 0 |
| diff RGB fuera de la máscara, **mip 0**, visibles | máx ≤ 96 y media ≤ 1,0 | fuga de color fuera de la región (solo los vecinos del bloque 4×4 recompreso) |
| diff RGB/alfa fuera de los **bloques tocados**, todos los mips | 0 exacto | píxeles copiados byte a byte no pueden moverse |
| píxeles que siguen en la familia de origen (relectura del mip) | 0 | quedan azules sin convertir (`color_a_tono`) |
| `azules_restantes` (regiones albedo con `exige_color`) | 0 | quedan píxeles con H 150..255, S≥0,12, V≥0,10 |
| `palidos_frios_restantes` (regiones albedo con `exige_color`) | 0 | quedan claros azulados/grises (S<0,12, B>R+3): texeles «sin colorear» |
| alfa cambiada (se mide e informa) | sin umbral | en BC3/BC7 la recompresión del bloque mueve algo el alfa; Gyarados: 352 px máx 90 y 225 px máx 104 |

Los umbrales se declaran en `validacion` de la receta. El «máx 96» es un
**guarda** calibrado con lo medido en Gyarados (91 en `0xfd33cf35`, media 0,31):
toda diferencia fuera de la máscara cae en bloques 4×4 que contienen píxeles
pintados, porque BC1 reoptimiza los extremos del bloque; el chequeo fuerte es el
de bloques no tocados = 0 exacto más la media ≤ 1,0.

Si `analizar` falla: revisar ancla/banda (el píxel azul oscuro H=205 de
`0x68f55f96` cae dentro de 180..235 y lo pinta la familia), `tol_mezcla`
demasiado grande (pinta vecinos), o una región que se solapa con otra.

Nota conocida del kit (fuera de alcance, tarjeta aparte en `t_865c0001` §258):
`pokopia.textures.decode_rgba` y `g1t.tile_map` no reproducen el orden de tiles
del juego (PokoHex sí). El repintado por color es invariante a la permutación —
clasifica píxeles reales y reescribe los mismos bloques con el mismo `retile`—
así que el resultado en juego no depende de ello, pero una inspección visual
del PNG decodificado con el kit saldría como mosaico; para verlo bien, usar el
`Untile` de PokoHex.

## 5. Construir, validar y el ojo humano

```bash
$PY tools/modelos/shinificar.py construir --romfs $ROMFS \
    --receta tools/modelos/recetas/gyarados.json \
    --salida build/shinydex-gyarados --paquete-dir build/pkmod \
    --informe build/shinydex-gyarados.json [--comprobar-regresion]

# Validacion en frio de un mod ya escrito (tambien la hace `construir` al final)
$PY tools/modelos/shinificar.py validar --romfs $ROMFS \
    --moddir build/shinydex-gyarados --receta tools/modelos/recetas/gyarados.json

$PY pkp.py mod validate build/shinydex-gyarados        # validador del kit
$PY pkp.py mod apply --dry-run ...                     # sin escribir
```

`construir` hace, en este orden: resuelve cadena y comprueba la receta →
decodifica/clasifica/repinta cada mip → compila solo los bloques 4×4 tocados →
**gate de píxeles** (tabla §4) → mete cada g1t en su misma ranura con
`fdata.slot_entry` y reempaqueta con `fdata.repack` (offsets y `entry_size`
intactos: base de `root.rdb`, 7.711/7.711 y 7.872/7.872 entradas) → escribe
`mod.toml` e informe → **validación en frío**: relee del disco el `.fdata`
generado, exige cabeceras idénticas al dump en todas las entradas, sha256 de
cada g1t repintado, y 0 bytes distintos fuera de las ranuras declaradas. Si algo
falla, no se escribe nada (el gate de píxeles va antes de empaquetar).

**Ojo humano (no automatizable aquí):**

1. Abrir la textura repintada (PNG con el `Untile` correcto o, mejor, la captura
   del mod) y mirar que el color y los bordes son los del shiny oficial; los
   números no distinguen un rojo «bonito» de uno apagado. Edu decide el tono
   final; si cambia, se edita `objetivo.tono`/`destino.tono` en el JSON y se
   reconstruye.
2. Probar en el juego que el modelo y el icono salen con el color nuevo (el
   límite de esta tarjeta: no se lanza el juego; Gyarados está pendiente de esa
   confirmación en la tarjeta de `t_7c2d6e45`, no de este método).

## 6. Regresión Gyarados (contrato del método)

`recetas/gyarados.json` lleva los sha256 medidos del piloto v2 (`t_7c2d6e45`) en
`regresion`. `--comprobar-regresion` exige que el dump sea esa base y que el
payload construido sea idéntico byte a byte:

- `0x738d2a35.fdata`: `d7103a51…` (dump) → `5f0a8d08…` (719.767.549 B)
- `0x00011c54.fdata`: `7f2dc339…` (dump) → `352787a4…` (142.246.378 B)
- 7 g1t repintados con `sha256_antes` / `sha256_despues` / `repintados`:
  cabeza 529.146 y 529.031 px, sombra 1.048.576 (100 %), cuerpo 645.416 y
  645.734, iconos 3.026 y 520.
- `mod.toml` y `.pkmod` resultantes: `mod.toml` es idéntico al del piloto y el
  `.pkmod` (`850.472.223` B) tiene sha256 `6442e5af…`.

Test en la suite (se salta con motivo si no hay `PKP_ROMFS`, backends o zlib
1.3.2; con dump tarda ~2 min):

```bash
PKP_ROMFS=$ROMFS .venv/Scripts/python.exe run-tests.py tests/test_shinificar_regresion.py -q
# 11 passed (incluye 5 tests sinteticos sin dump y la regresion byte a byte)
```

Si se cambia el motor por una mejora de color, la regresión de Gyarados es el
primer test que hay que poner al día **a conciencia**: si el sha cambia, el
piloto aceptado por Edu cambia también.

## 7. Límites del automatismo y especies raras

Automático (sin preguntar): cadena forma→modelo→g1t→bundle; descubrimiento de
iconos por `texinfo`; clasificación por ancla/mezcla/banda; gate de píxeles;
ranura/repack; `mod.toml`; validación en frío; regresión; informe.

Requiere criterio humano: elegir el tono destino del arte de referencia (§2) y
la validación visual/confirmación en juego (§5). Edu solo entra ahí.

Casos raros, cómo se resuelven sin abrir tarjeta nueva cada vez:

| caso | qué hacer |
|---|---|
| shiny oficial ausente (25/383 códigos no tienen artwork PokeAPI) | usar otra fuente pública citada (arte oficial de la generación, captura de Edu, sprite de la comunidad); si no hay ninguna fiable, `objetivo.fuente_shiny` lo dice y se para a pedir foto a Edu |
| no se cambia el tono sino el patrón (dos colores nuevos, manchas) | una regla `proyeccion` por textura con `zonas`/`palidos`; si las sub-regiones no son cajas de textura, hace falta segmentación por UV/malla y hoy queda `[NP]` (se propone tarjeta) |
| albedo BC7 o 512×512 | el motor ya compila BC7 (`etcpak`) y `seleccion` admite el tamaño; los iconos ya son BC7 |
| species con BC6H (8 formas del censo) | no lo toca: no hay codificador BC6H en el kit y suele ser HDR/iluminación, no albedo; si el albedo fuera BC6H → `[NP]` |
| modelo sin DXT1 (2 formas) o sin g1t (32) | no hay nada que repintar por esta vía → `[NP]` |
| iconos `uni`, `_nh`, at_home, tipos | la receta elige `numeros` (toma normal y `uni`) o `nombres` exactos; `_nh`/tipos/blank no son de especie: no se tocan |
| textura con alfa | la máscara exige `alfa > 0`; transparentes pintados = 0; el alfa del icono en BC7 se informa y solo cambia por recompresión de su bloque |

## 8. Cuánto escala (censo 3.0.0, medido en `t_b56f3936`)

De la tabla de definiciones (1.001 filas, formas 1..1000 escaneadas):

- 593 no resuelven (588 `pkg_fuera_de_rango` + 5 sin objeto modelo).
- **407 con objeto modelo**; 375 con ≥1 g1t; **344 con albedo DXT1
  1024×1024**: bloque directo por lotes con `shinificar` + receta (Gyarados
  repinta 5 g1t en 3 regiones: cabeza ×2 gemelas, cuerpo ×2 gemelas y sombra;
  la estructura de regiones se mide por especie).
- 29 con DXT1 de otro tamaño (512²/256²/…): mismo motor con `seleccion` ajustada.
- 2 con g1t sin DXT1; 32 con modelo sin g1t: `[NP]` por esta vía.
- 8 formas tienen BC6H en algún slot: no se toca (normal/iluminación).

Iconos: 848 sprites `icon_poke*` en 4 bundles, todos con g1t previo
(`848/848`), 383 códigos numéricos distintos (390 sprites normales + 390 `uni`;
68 son tipos/categorías/hatena/blank/`_nh`), todos localizables por `texinfo`.
De esos 383 códigos, **358 tienen artwork shiny oficial en PokeAPI** (HTTP 200) y
**25 no** (404; `0000` y códigos ≥ 1032): esos 25 quedan `[NP]` de objetivo
automático y necesitan fuente alternativa citada.

Cota práctica: el coste dominante es el disco (dos `.fdata` de 720 + 142 MB por
mod) y el tiempo de decodificar/compilar BC (en este PC, la regresión completa
de Gyarados —construir + validación en frío de los dos bundles— tardó 133 s
medidos en la suite, y cada `construir` imprime y fecha su informe). Escribir la
receta nueva es medir las clases con `medir`, medir el arte shiny y rellenar el
JSON; no se toca código mientras la especie entre en una de las reglas de §3.

## 9. Checklist para la próxima especie

1. `personajes.py ruta --form <N>` y `shinificar.py medir --form <N> --informe …`.
2. Descargar el artwork shiny oficial y medir el tono de cada zona; anotar URL y fecha.
3. Copiar `recetas/gyarados.json` a `recetas/<id>.json`; cambiar `id`, `especie`,
   `forma`, `cadena`, `objetivo`, `seleccion` y los `g1t`/anclas/vecinos/reglas
   de las regiones medidas; `mod` y `why_*`; quitar `regresion`.
4. `shinificar.py analizar …` hasta 0 fallos de gate.
5. `shinificar.py construir --salida build/<id> --paquete-dir build/pkmod …`.
6. Revisar el informe y el PNG/captura a ojo; confirmar en juego si se puede.
7. `pkp mod validate` y `apply --dry-run`; anotar los sha256 del informe.
8. `informes/<tarjeta>/INFORME.md` con la receta citada, medidas y límites;
   si la especie se vuelve referencia, copiar sus sha256 a `regresion`.
9. No commit/push sin firma de Edu; el dump nunca se toca.
