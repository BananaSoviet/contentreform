# INFORME t_64e3a236 — DLC 1 exhaustivo en el dump 3.0.0: canciones, muebles, césped nuevo y el resto de familias

Fecha: 21-dic-2026. Solo lectura sobre el dump y los saves. No se lanzó ni instaló
el juego; no se escribió en el dump (md5 comprobados en `verificar.py`). No se
hizo copia del dump porque no se escribe en él: todo el trabajo vive en
`informes/t_64e3a236/` y en el workspace de la tarjeta
(`…/boards/pokopia-tools/workspaces/t_64e3a236`).
Este informe **no repite** lo ya APTO en `t_43d3305e` (mapa, isla ensueño,
especies, hábitats, peticiones): lo cita por sección.

| dato | valor |
|---|---|
| contenedor base 3.0.0 | `C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs` — `LD_C0_R.BIN` 281.570.304 B md5 `13b92e73cb22de116762d9a838a7e4a3`, `LI_C0_R.IDX` 412.704 B md5 `4b20a3165d10e7eb672d527754a5e328`, 12.897 entradas (10.507 con payload) |
| dump 2.0.1a (comparación) | `C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs` — 12.298 entradas (9.792 con payload) |
| saves 3.0.0 (no tocados) | `C:/Games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341/` y `…/7e1dc468cceac8f4cddfc8811ec5020e/` |
| verificador | `python informes/t_64e3a236/verificar.py` → **88 OK, 0 FALLO** (`evidencia/verificar.txt`) |
| sondas | `informes/t_64e3a236/sondas/q1…q9`, `q1b`, `q10`, `q11`, `q12`, `q12b` (+ las `p1…p8` del intento anterior de esta tarjeta) |

Convención: `[P]` medido (comando/fichero en `evidencia/`), `[H]` hipótesis,
`[NP]` no medido. Los nombres de objeto se citan sueltos; los volcados con
nombres quedan en `informes/` y no se copian a `docs/`.

## 0. Resumen en una tabla

«DLC 1» = **grupo 10** (tema acuático/Cuenca Coralina). La base 3.0.0 trae además
un **bloque nuevo, grupo 11**, que no existe en 2.0.1a (tema moda/foto/fiesta);
ambos se miden aquí y se separan en todas las tablas.

| familia | DLC 1 (g10) | bloque nuevo 3.0.0 (g11) | evidencia |
|---|---|---|---|
| discos de música (filas `#1097`) | **10** (ord. 55–64) | **5** (ord. 70–74) | q4, `q4-canciones.txt` |
| filas de item | **605** (575 con nombre, 387 distintos) | **347** (334 con nombre, 249 distintos) | q2/q9 |
| descendientes de variación `#45` | **361** | **200** | q6 |
| especies `#1654` / formas `#1147` | 61 / 61 | 23 / 25 | `t_43d3305e` §1.3 + q6 |
| cues de disco `#23` | **45** (15×`0x0A00` + 30×`0x0B00`) | **24** (24×`0x0B00`) | q4 |
| celdas de reparto de disco `#69` | **20 celdas / 10 discos** | **10 celdas / 5 discos** | q4 |
| peticiones `#70` (+47) | **69** | **34** | q6 |
| categorías `+38`: muebles (4) | 19 | 12 | q9 |
| paredes/tejados/cortinas (5) | 44 | 7 | q9 |
| papeles/pósters (6) | 160 | 83 | q9 |
| **ropa y accesorios (7)** | 0 | **66** | q9 |
| bloques/terreno (8) | 31 | 8 | q9 |
| plantas/naturaleza (10) | 42 (25 nombres) | 10 (2 nombres) | q9 |
| decoración/farolas (11,13,19) | 40 + 14 + 18 | 42 + 5 + 12 | q9 |
| kits de edificio (14) | **10** | **2** | q9 |
| comida/batidos (15) | 14 | 3 | q9 |
| regalos («regalo de …») | 61 filas / 59 nombres | 22 / 22 | q9 |
| nombres nuevos de 3.0.0 | 1 de 387 | **246 de 249** | q5 |
| cobertura de idiomas | 9/9 idiomas cubren 387/390 y 249/251 | — | q7 |

Además (fuera de `#1097`): los assets con nombre (texinfo, §5.6) añaden **971
nombres de sprite** en 3.0.0, todos en `0x00184b41.fdata`, entre ellos **4
peinados** nuevos (`icon_characre_hair_0021..0024`) y 136 iconos `icon_pc_hair_*`
(q12b); y las **401 entradas nuevas** del contenedor se reparten en 4 familias
(§5.5): 17 tablas de pares (161,2 MB), 138 tablas `e8030000` (3,0 MB), 12 blobs
`80800100` (4,9 MB) y 234 de cabecera propia (5,6 MB) — ninguna con columna de
grupo (q11).

## 1. Cómo se delimita lo que es «de contenido»: el byte `grupo`

`[P]` En `#1097` (ítems) el byte **`+42`** toma `{0 vacía, 1 base, 9 evento
(Jirachi), 10 DLC 1, 11 bloque nuevo}`: 6000 filas → `{0:1822, 1:3107, 9:119,
10:605, 11:347}` (q2). En la base 2.0.1a (`#983`, 4600×68) el mismo byte da
`{0:769, 1:3107, 9:119, 10:605}`: **los grupos 1, 9 y 10 son idénticos** y el
**11 no existe**. Conclusión medida: **el DLC 1 (grupo 10) ya estaba entero en
2.0.1a** (605 filas, 53 discos, 61 especies); **3.0.0 materializa el grupo 11**
(347 filas, 5 discos, 23 especies, 246 nombres nuevos) [P].

`[P]` El mismo enum aparece como columna u8 en muchas más tablas. Barrido de
todo el contenedor (mismo criterio que `p4`: cualquier columna u8 con valores
⊆ `{0,1,9,10,11}`, ≥10 filas en `{9,10,11}`, ≥32 filas, ≥10 filas en `{0,1}`):

| base | columnas u8 con firma | «fuertes» | tablas fuertes | columnas con valor 11 |
|---|---|---|---|---|
| 3.0.0 | 152 | 68 | 64 | 73 (60 fuertes) |
| 2.0.1a | 128 | 48 | 44 | 16 (13 tablas) |

`[P]` De las 68 columnas fuertes de 3.0.0, **27** tienen homóloga en 2.0.1a
(≥50 % de filas idénticas fuera de la columna) que **no** tenía 11 y la gana
(p. ej. `#1097`, `#45`, `#1654`, `#1147`, `#23`, `#70`, `#69`); **6** ya tenían
11 en 2.0.1a (p. ej. `#55` en 3 columnas, `#1104`, `#1715`). En 2.0.1a el valor
11 existe en 13 tablas (16 columnas), casi todas medianas o pequeñas: **la
etiqueta «11 = DLC 2» es `[H]`**; lo que sí es exclusivo de 3.0.0 es el
contenido *materializado* con grupo 11 (ítems, discos, nombres, especies).

`[P]` Tablas fuertes identificadas (3.0.0 | homóloga 2.0.1a | reparto `{…10…,11…}`):

| tabla 3.0.0 | c×stride | col | reparto (g10 / g11) | homóloga 2.0.1a | qué es |
|---|---|---|---|---|---|
| `#1097` | 6000×56 | +42 | 605 / 347 | `#983` (forma 68 B) | ítems |
| `#45` | 4096×16 | +10 | 361 / 200 | `#41` | variaciones (`t_43d3305e` §1.3) |
| `#1654` | 1024×20 | +8 | 61 / 23 | `#1506` | especies (`t_43d3305e` §1.3) |
| `#1147` | 1001×296 | +270 | 61 / 25 | — | formas (`t_43d3305e` §1.3) |
| `#23` | 1001×12 | +9 | 36 / 230 | `#19` | cues: flags `0x0100/0x0A00/0x0B00` (ver §2, no es prueba independiente) |
| `#69` | 512×12 | +8 | 288 celdas / 0 | `#64` | celdas de reparto de disco (`t_c4abc095`) |
| `#70` | 1201×56 | +47 | 69 / 34 | `#65` | definiciones de petición (`t_43d3305e` §1.5) |
| `#22` | 501×16 | +9 | 45 / 29 | `#18` | familia de 501 (hábitats `[H]`) |
| `#522` | 501×8 | +4 | 46 / 35 | `#472` | familia de 501 |
| `#1050` | 501×12 | +10 | 61 / 23 | `#940` | familia de 501 (reparto = especies) |
| `#1074` / `#1076` | 501×16 / 501×8 | +9 / +4 | 43 / 20 | `#961` / `#963` | familia de 501 |
| `#1678` | 501×28 | +19 | 6 / 15 | `#1530` | familia de 501 |
| `#519` | 1024×48 | +29 | 69 / 31 | `#469` | familia de 1024 |
| `#540` | 1024×68 | +64 | 61 / 23 | — | familia de 1024 |
| `#1181` | 1024×20 | +0 | 61 / 24 | `#1061` | familia de 1024 |
| `#1186` | 1024×104 | +61 | 69 / 31 | `#1066` | familia de 1024 |
| `#1212` | 1024×16 | +12 | 65 / 246 | — | familia de 1024 (g11 dominante) |
| `#1641` | 1024×64 | +61 | 61 / 23 | `#1493` | familia de 1024 |
| `#1716` | 1024×4 | +2 | 61 / 22 | `#1568` | familia de 1024 |
| `#38` | 2048×16 | +11 | 42 / 8 | `#34` | familia de 2048 |
| `#75` | 2048×36 | +31 | 200 / 73 | `#70` | familia de 2048 |
| `#576` | 2048×28 | +9 | 66 / 32 | `#518` | familia de 2048 |
| `#1078` | 2048×16 | +8 | 211 / 119 | `#965` | familia de 2048 |
| `#1634` | 1801×52 | +32 | 66 / 114 | `#1486` | 1801 filas |
| `#1335` | 750×20 | +15 | 40 / 120 | — | 750 filas |
| `#1636` | 512×56 | +32 | 57 / 69 | `#1488` | 512 filas |
| `#52` | 182×16 | +7 | 18 / 16 | — | sin homóloga |
| `#55` | 128×92 | +27/+29/+31 | 5–10 / 14–19 | `#51` | 11 ya en 2.0.1a |
| `#1104` / `#1715` | 1024×20 / 1024×44 | +7 / +27 | 0 / 34–36 | `#990` / `#1567` | 11 ya en 2.0.1a, 100 % idénticas |
| `#1` / `#3` | 100×68 / 100×8 | +63 / +0 | 0 / **66** | no en el barrido 2.0.1a | tablas candidatas a nuevas `[H]` |
| `#1389` | 225×16 | +4 | 0 / 225 | `#1241` | columna constante 11 (no usar) |

El resto de columnas fuertes (hasta 68) está en `evidencia/q6-grupo-tablas.txt`.

`[H]` Por tema y contenido, **10 = DLC 1** (agua: corales, submarino, «Centro
Pokémon de la cuenca»), **11 = bloque nuevo de 3.0.0** (ropa, vinilos, estudio
de fotos, fiesta); ningún campo del dump los nombra «DLC 1/DLC 2».

## 2. Canciones: 10 discos del DLC 1 + 5 nuevos de 3.0.0

`[P]` Discos (catálogo `tools/mixtapes/inventario.py`, `#537` ordinales, `#23`
cues, `#69` celdas, `#1227` sets): 3.0.0 tiene **58 discos** `{g1:43, g10:10,
g11:5}`; 2.0.1a tiene **53** `{g1:43, g10:10}` y **1 lista de cues** frente a
**3 listas (A/B/C)** en 3.0.0 (`#537` stride 24 B = 3 listas × 3 u16 + cola 6 B; en 2.0.1a #486 stride 12 B = 1 lista) — el cambio de 3 listas no
es del DLC: afecta también a los 43 discos base (q4).

| grupo | filas `#1097` | ordinales `#537` | cues `#23` | flags | srst | banco de audio |
|---|---|---|---|---|---|---|
| g10 (DLC 1) | 2279–2288 | 55–64 | 45 = 15+30 | `0x0A00`×15, `0x0B00`×30 | `0x9d464c3c.file`×15, `0x25768c1b.file`×30 | `0xb02fe669`×15, `0x38602648`×30 |
| g11 (nuevo) | 2595–2599 | 70–74 | 24 = 24 | `0x0B00`×24 | `0x25768c1b.file`×24 | `0x38602648`×24 |
| g1 (base) | 43 filas: 3751–3790 y 3798–3800 | 1–43 | 249 | `0x0100`×83, `0x0B00`×166 | `0x0b5db05b.file`×83, `0x25768c1b.file`×166 | `0x1e474a88`×83, `0x38602648`×166 |

`[P]` Los 15 discos del DLC, con nombre y cadena completa (q4):

| fila | ord | ES | EN | cues | srst | `#69` celdas | set `#1227` |
|---|---|---|---|---|---|---|---|
| 2279 | 55 | ♪El mar♪ | ♪ The Sea | 9 | `0x9d464c3c`/`0x25768c1b` | [1280, 4352] | 2513, 4004 |
| 2280 | 56 | ♪Ciudad Malva♪ | ♪ Violet City | 6 | idem | [1280, 4352] | 4005 |
| 2281 | 57 | ♪Buceo♪ | ♪ Dive | 6 | idem | [1280, 4352] | 4006 |
| 2282 | 58 | ♪Ciudad Canal - Noche♪ | ♪ Canalave City (Night) | 6 | idem | [1280, 4352] | 4007 |
| 2283 | 59 | ♪Pueblo Arenisca - Verano♪ | ♪ Undella Town (Summer) | 3 | idem | [1280, 4352] | 4008 |
| 2284 | 60 | ♪Ciudad Luminalia♪ | ♪ Lumiose City | 3 | idem | [1280, 4352] | 4009 |
| 2285 | 61 | ♪Pueblo Po♪ | ♪ Po Town | 3 | idem | [1280, 4352] | 4010 |
| 2286 | 62 | ♪Pueblo Ladera♪ | ♪ Stow-on-Side | 3 | idem | [1280, 4352] | 4011 |
| 2287 | 63 | ♪Ciudad Cántara♪ | ♪ Cascarrafa | 3 | idem | [1280, 4352] | 4012 |
| 2288 | 64 | ♪Hotel Z♪ | ♪ Hotel Z | 3 | idem | [1280, 4352] | 4013 |
| 2595 | 70 | ♪Ciudad Portual♪ | ♪ Slateport City | 6 | `0x25768c1b` | [9, 4352] | 4014 |
| 2596 | 71 | ♪Ciudad Corazón - Día♪ | ♪ Hearthome City (Day) | 6 | `0x25768c1b` | [9, 4352] | 4015 |
| 2597 | 72 | ♪Auditorio♪ | ♪ Contest Hall | 6 | `0x25768c1b` | [9, 4352] | 4016 |
| 2598 | 73 | ♪Rodaje en Pokéwood♪ | ♪ Filming Underway at Pokéstar Studios! | 3 | `0x25768c1b` | [9, 4352] | 4017 |
| 2599 | 74 | ♪Salón Camerino♪ | ♪ Coiffure Clips | 3 | `0x25768c1b` | [9, 4352] | 4018 |

`[P]` **¿Son obtenibles/reproducibles como los demás?** Sí, con el mismo
esquema y sin trato especial: los 58 discos tienen fila `#537`, cues en `#23`,
pista en un `.srst`, set en `#1227` (peso 10000) y celda en `#69`; los 15 del
DLC tienen además apariencia `item_%04d` y **ningún** disco del DLC es
estático (los 10 estáticos de `#1227` son todos del grupo 1) (q4). Los 5 bancos
de audio de `0x05d525ae.fdata` tienen 16/83/145/220/22 streams, todos
`external=True`; los 318 cues de disco resuelven a un banco (318/318).
`[P]` Numeración de los discos (p5): n.º 100–109 el grupo 10 (fila 2279 = n.º 100)
y n.º 110–114 el grupo 11; los ordinales 70–74 están libres en 2.0.1a (allí
los discos llegan al 64).

## 3. Muebles y objetos: 605 filas (DLC 1) / 347 filas (3.0.0 nuevo)

`[P]` `#1097` 3.0.0: g10 = **605 filas, 575 con nombre, 387 nombres distintos,
354 con descripción**; g11 = **347, 334, 249, 166** (q2). Nombre, plural, forma
«bloque» y descripción se leen con la misma regla que la base (`+34 nameIndex`,
tablas `#4919` ES / `#4910` desc ES). `+38` agrupa por categoría de colocación
(`[H]` etiquetas por los nombres):

| `+38` | g10 filas | g11 filas | contenido `[H]` |
|---|---|---|---|
| 4 | 19 | 12 | muebles (sofás, mesas, camas, armarios, cofres, sillas) |
| 5 | 44 | 7 | paredes/tejados/aleros/puertas/ventanas/cortinas/vallas |
| 6 | 160 | 83 | papeles, pósters, carteles, diarios, alfombras, paneles |
| 7 | 0 | **66** | **ropa y accesorios** (gafas, coronas, gorras, bolsos, lazos, alas) |
| 8 | 31 | 8 | bloques de terreno, paredes, suelos, tejados, baldosas |
| 10 | 42 | 10 | plantas/naturaleza (hierba, algas, coral, sandía, flores) |
| 11 | 40 | 42 | mobiliario y decoración pequeño (g10: cajita de música, reloj de pared, arpa, peluche, platos, estantería de tienda, Balls decorativas; g11: fiesta/estudio, §5) |
| 12 | 5 | 1 | g10: edificios colocados (Centro Pokémon de la cuenca, casa señorial, casoplón, submarino Sharpedo, torre Dewgong); g11: marmita de tarta de fiesta |
| 13 | 14 | 5 | luces (farolas, lámparas, postes, focos) |
| 14 | 10 | 2 | kits de construcción |
| 15 | 14 | 3 | comida/batidos |
| 16 | 4 | 3 | materiales y regalos (perlas, escama, sandía) |
| 17 | 0 | 2 | utilidades (dron, mejora para localizar objetos) |
| 18 | 174 | 78 | **variantes** de objetos colocables (mismo nombre repetido; 162 `nameIndex` repetidos en g10) `[H]` |
| 19 | 18 | 12 | g10: decoración de exterior, carteles, estatuas, fuentes; g11: escenario/fiesta (escenario para fotos A/B, máquina de pirotecnia, trineo…) |

`[P]` Familias por nombre (filas / nombres distintos; q9, `q5`):

| familia | g10 | g11 |
|---|---|---|
| `regalo de …` | 61 / 59 | 22 / 22 |
| `papel «…»` (empapelado) | 40 / 28 | 16 / 8 |
| `kit «…»` | 10 / 10 | 2 / 2 |
| `set «…»` | 8 / 8 | 4 / 4 |
| `póster …` | 24 / 12 | 0 |
| `vinilo de …` | 0 | **28 / 14** |
| `batido …` | 9 / 8 | 0 |
| `semillas …` | 6 / 2 | 5 / 1 |
| canción `♪…` | 10 / 10 | 5 / 5 |
| periódicos/diarios/boletines (`documento`) | 30 / 30 | 25 / 25 |
| `… Ball decorativa` | 14 / 7 | 0 |
| `mapa del tesoro 1..6` | 6 / 6 | 0 |
| `peluche de …` | 1 / 1 (Starmie) | 1 / 1 (Butterfree) |
| `escenario para fotos A/B`, `marcas de posición`, `megarrecorte` | 0 | 8 / 5 |

`[P]` Los 10 kits del DLC 1 (`+38=14`): «Centro Pokémon de la cuenca», «casa
celeste», «casa señorial», «casoplón señorial», «centro de investigación»,
«reparación Centro Pokémon», «submarino Sharpedo», «supermercado», «templo
marino», «torre del reloj Dewgong». Los 2 del grupo 11: «boutique de ropa»,
«casa dulce». Sets g10 (8): tejados de escamas, tejados acanalados, cristales,
columnas en espiral, bordillos luminosos, papeles elegantes, paredes con
degradado, templo. Sets g11 (4): cortinas grandes, foco de estudio, marcas de
posición, separadores (`+38=18`).
`[P]` `+8` (u16, reparto con valores 0,1,10,20,30,50,100,200,300,400,500,1000;
probable precio `[H]`): g10 `{1:204, 100:116, 10:54, 20:46, 0:49, 300:40,
500:33, 1000:24, …}`, g11 `{1:94, 100:62, 300:46, 400:33, 500:32, 0:29, …}`.
`[P]` **Cuidado con `+12`**: no es un id único de bloque. 1454 valores distintos
en 6000 filas; **361 valores aparecen en filas de grupos distintos** (p. ej.
`+12=3` en «césped de prado» g1 y «lazo» g11) y en g10 hay 453 ids distintos
(184 exclusivos del grupo), en g11 270 (135). Es un id polimórfico por familia
(bloque en terreno, set en sets, pista en «pista de hábitat 1», accesorio en
ropa) `[H]`. La cifra «227 bloques del DLC 1» de la sonda `p7` sale de asignar
cada `+12` a su última fila: **no vale como censo**.

## 4. El «césped nuevo»

`[P]` Medido y sin ambigüedad de nombre: en 3.0.0 la palabra «césped» solo
aparece en **10 filas de texto** que resuelven a **12 filas de `#1097`, todas
del grupo 1** (césped de prado/costa/montaña/celestial y sus secos, «suelo de
césped» y su papel); son **idénticas en 2.0.1a** (q1, `q1-cesped.txt`). Es
decir: **no hay ningún objeto llamado «césped» en los grupos 10 ni 11**.

`[P]` Lo que sí trae el DLC en los grupos 10/11 es **terreno y vegetación
marina** (q5):

| fila `#1097` | grupo | ES | EN | `+38` | `+12` | `+8` |
|---|---|---|---|---|---|---|
| 499 | 10 | hierba alta marina | seabed tall grass | 10 | 500 | 10 |
| 545 | 10 | hierbajos marinos | seabed shoots | 10 | 527 | 10 |
| 547 | 10 | musgo marino | sea moss | 10 | 529 | 10 |
| 506 | 10 | hiedra acuática | twisty waterweed | 10 | 504 | 10 |
| 505 | 10 | algas frondosas | lush seaweed | 10 | 503 | 10 |
| 500 | 10 | estrato de algas | seafloor algae | 8 | 500 | 10 |
| 698 | 10 | tierra musgosa marina | mossy ocean soil | 8 | 514 | 10 |
| 440–442 | 10 | coral pequeño / corales coloridos / coral vertical | coral | 10 | 200–202 | 10 |
| 834–835 | 10 | bloque arrecife de coral / bloque corales coloridos | print | 8 | 430–431 | 20 |

`[H]` Si «el césped nuevo» que cita la tarjeta es un objeto de césped, en los
datos solo encajan **hierba alta marina / hierbajos marinos** (planta, `+38=10`)
y **tierra musgosa marina** (bloque de suelo, `+38=8`), las formas que ocupan en
el bioma acuático el papel que «césped de prado» ocupa en prado/costa/montaña/
celestial; ningún campo lo llama «césped». El grupo 11 no tiene césped; su
único «musgo» es **accesorio** (`musgo con flor`, `+38=7`, EN `mossflower`).

`[P]` **Dónde se usa** (q12, `q12-cesped-suelo.txt`). Celdas de terreno por id de
bloque (`+12`, 11 bits bajos) en los STGDAT legibles (versión `0x0300018b`) de
los dos saves 3.0.0 — 20 ficheros, **3 de ellos `STGDAT05`** (G00 de ambos saves
y B00 del save 7e1d; el save 02… no tiene `B00/STGDAT05`):

| id `+12` | qué es | `STGDAT05` G00 save 02… | `STGDAT05` G00 save 7e1d… | suma 20 STGDAT |
|---|---|---|---|---|
| 500 | hierba alta marina / estrato de algas | **37.265** | **36.820** | **110.905** |
| 514 | tierra musgosa marina | 1.179 | 1.092 | 3.395 |
| 503 | algas frondosas | 321 | 306 | 933 |
| 504 | hiedra acuática | 359 | 369 | 1.221 |
| 202 | coral vertical | 32 | 32 | 286 |
| 430 / 431 | bloque arrecife / corales coloridos | 20 / 16 | 20 / 16 | 60 / 48 |
| 527 / 529 | hierbajos marinos / musgo marino | 0 | 0 | **0 / 0** |
| 200 / 201 | coral pequeño / corales coloridos | 0 | 0 | 0 / 0 |
| control 3 / 161 | césped de prado / césped de costa | 0 / 627 | 0 / 1.317 | 138.753 / 236.294 |

`[P]` El uso es de los mapas con bioma acuático: los **3 `STGDAT05` legibles**
(Cuenca Coralina, `t_43d3305e` §1.1) concentran `500` (37.265 + 36.820 + 36.820),
`503` (321+306+306), `504` (359+369+369), `514` (1.179+1.092+1.122) y los únicos
`430`/`431` (20/16 en cada uno). Fuera de `STGDAT05` el terreno marino es residual:
`504=62` en `G00/STGDAT12` y `B00/STGDAT12` del save 7e1d (y `514=2` en el B00), y
`202` (coral vertical) en 6 `STGDAT02`/`05`/`01` con 28–35 celdas (total 286). Los
3 STGDAT con versión `0x0300025d` (`G00/STGDAT01`, `04`, `12` del save 02…) no se
leen con la geometría medida y quedan fuera (`[NP]`). Las descripciones ES
acompañan al uso: `499` «hierba alta marina» = «Hierba que crece sin problemas
bajo el agua» (`+12=500`, plantada); `500` «estrato de algas» (mismo `+12=500`) =
«Algas de tonalidad azulada esparcidas sobre la arena. Si usas Follaje, crecerá
una mata de hierba alta»; `506` hiedra acuática = enredadera subacuática; `547`
musgo marino = musgo rosa del fondo del mar; `698` tierra musgosa marina = tierra
con musgo marino (suelo, `+38=8`); `545` hierbajos marinos (`+12=527`) no tiene
descripción.

`[P]` **Textura/modelo**: en los 10.033 nombres de sprite texinfo del dump
(`q12b`) **no hay ninguno** con `grass`, `seabed`, `seagrass`, `seaweed`, `lawn`,
`turf`, `cesped`, `césped`, `moss`, `coral`, `algae`, `kelp` ni `weed` (0/10.033;
controles que sí dan positivo: `sea` 438, `water` 3, `icon_poke` 853). Tampoco en
los 610 nombres de paquete de `#521`. Los bundles del DLC (0x0017d6e2, 0x00184b41,
0xc884bce7) con 1.329/1.010/0 nombres de sprite respectivamente no traen ningún
nombre de terreno. `[NP]` el asset concreto de textura/modelo de `+12=500/514/503/504`:
se referencian por `name_hash` u32 (sin cadena legible), y el mapeo bloque→modelo
no está medido.

## 5. Todo lo demás que añade cada bloque

Ya medido en `t_43d3305e` (no se repite): zona `#5369` fila 5 «Cuenca
Coralina» + `STGDAT05.BIN`, Isla Ensueño fila 11 sin `STGDAT11`, 86 formas de
especies (61 g10 / 25 g11) con 85 modelos, hábitats `#4806..#4814`, peticiones
`#2412..#2429`. Medido aquí:

- `[P]` **Peticiones**: `#70` columna `+47` = mismo enum: **69 filas g10 y 34
  filas g11** (q6). Es el dato que faltaba a `t_43d3305e` §1.5 para «cuáles
  son de contenido»; ojo: `#70` tiene otra columna `+26` con `{0:796, 10:405}`
  en ambas bases (sin semántica `[NP]`).
- `[P]` **Variantes de objeto**: `#45` 4096 filas, `+10`: 361 g10 / 200 g11.
- `[P]` **Ropa y accesorios** (solo g11): 66 filas/66 nombres `+38=7`:
  gafas (7), sombreros (6), coronas de flores (5), bolsas (5), lazos (4),
  pajaritas (2), diademas (4), gorras (4), cofias (3), antifaces (3), tiaras (2),
  corbatas (2), chorreras (2), baberos (2), alas, halo, medalla, chapa y tarjeta
  de identificación, monedero de Gimmighoul, `gafas de buceo con tubo`, `casco
  con linterna`, `toalla para la cabeza`, `extremoño de extensiones` (pelo),
  `musgo con flor`. Muebles de vestuario: `probador de ropa`,
  `expositor de accesorios`. Tabla de peinados: no hay tabla de peinados en el
  texto; su rastro medido es un accesorio (fila 494, g11) y los assets de pelo
  (§5.4, §5.6).
- `[P]` **Estudio de fotos** (g11): `escenario para fotos A` y `B`
  (`+38=19`), `foco de estudio`, `trípode de foco de estudio` y `barra de foco
  de estudio` (`+38=13`), `megarrecorte de cartón para fotos` (`+38=19`),
  `marca de posición` y `marca de posición grande` (`+38=6`, 5 filas),
  `separador`, `separador con estante`, `riel para cortinas grandes/sencillas`,
  `cortina grande derecha/izquierda` (`+38=5`), `monitor de pared enorme`,
  `monitor de pared vertical`, `fotos pegadas con celo` (`+38=11`).
- `[P]` **Vinilos/pósters**: g11 28 filas/14 nombres (`vinilo de Gengar`,
  `Pikachu`, `Psyduck`, `Slowpoke`, `Meowth`, `Porygon`, corazones, estrellas,
  destellos, interrogación, exclamación, flores, `Drifloon`, `Hiperrayo`); g10
  24 filas/12 nombres de póster.
- `[P]` **Fiesta/dulces** (g11): `máquina de café`, `fuente de chocolate`,
  `tortitas`, `copa de postre Buneary`, `moñopán extradulce`, `corazón dulce
  glaseado`, `trozo de tarta de fiesta`, `plato festivo`, `marmita de tarta de
  fiesta`, `mermelada marca Smeargle`, `máquina de pirotecnia`, `cañón de
  burbujas/confeti/fuego/humo`, `trineo`, `guirnalda con lazo` / `de aros de
  papel`, `montaña de regalos`, `gramola`, `reproductor de DJ`, `mezclador de
  DJ`, `televisión retro`, `trenes de juguete`, `figura de globos`,
  `globo de Ditto`, `globo rechulón` (`+38=11/15/16/19`).
- `[P]` **Comida y cultivo** (g10, `+38=15`, 14 filas): 6 batidos (`al rojo
  vivo`, `de postre de café`, `de sandía`, `de uvas de mar`, `refrescante`,
  `zanama`; aparte `batidora` y `batidora de manzana` caen por el prefijo),
  `ensalada de uvas de mar`, `sopa de uvas de mar`, `hamburguesa picantona`,
  `manzana melosa`, `pan de sandía`, `rodaja de sandía`, `piruleta de calabaza`,
  `uvas de mar`. Cultivo: `semillas de sandía`, `semillas de flor marina`,
  `brote/manzanito/manzano/tocón/semilla de manzano meloso` (5), `brote de
  sandía`, `mata de sandía en flor/madura`.
- `[P]` **Materiales** (g10): `+38=16` = perla brillante, perla sucia, escama
  bella, sandía; en `+38=10`: perla enterrada, flores marinas, coral pequeño /
  vertical / coloridos, fumarolas submarinas, tronco varado blanco, pedrusco
  musgoso marino, tocón de manzano meloso.
- `[P]` **Regalos por especie**: 61 filas g10 (59 especies) y 22 filas g11
  (Fennekin, Swirlix, Caterpie, Doduo, Snubbull, Skitty, Turtwig, Cresselia,
  Petilil, Delibird, …); plushies: Starmie (g10) y Butterfree (g11) sobre los
  7 base (`t_43d3305e` §1.2).
- `[P]` **Documentos y objetos de lectura**: 30 filas g10 / 25 g11 (boletines,
  diarios, revistas, avisos, `mapa del tesoro 1..6` g10).
- `[P]` **Poké Balls decorativas** (g10): 14 filas / 7 nombres (Poké, Super,
  Sana, Veloz, Buceo, Malla, Cebo).
- `[P]` **Idiomas**: los 9 (jp, en, fr, it, de, es, zh-TW, kr, zh-CN) tienen
  nombre para 387/390 `nameIndex` del g10 y 249/251 del g11 (q7).
- `[P]` **Crecimiento de 3.0.0**: 401 entradas nuevas con payload (id ≥ 12.298;
  174.712.100 B), clasificadas por familia en §5.5 (17 tablas de pares, 138
  `e8030000`, 12 blobs `80800100`, 234 de cabecera propia); ninguna con columna
  de grupo (q11). Textos ES: 10.060 nombres no vacíos en `#4919` (3.0.0) frente
  a 9.076 en `#4650` (2.0.1a) = **+984** (q7).

### 5.4 Términos en el texto: peinados, recetas, tutoriales, mecánicas (q10)

`[P]` Barrido de términos (ES y EN, sin distinguir mayúsculas) sobre **las 2.693
tablas textpool detectadas** (`textpool.es_tabla`: 2.684 de `docs/CENSO-3.0.0.md`
§6.3 + las 9 de descripciones `#4905–#4913`) **más las 9 de nombres
`#4914–#4922`** (stride 32, fuera de `es_tabla`): 2.702 tablas, 42.567.072 B de
textpool. Cada coincidencia se lleva a fila de `#1097` por el `nameIndex`:
nombres → `slot = 6·(ni−1)+k` en los **9 idiomas**; descripciones →
`slot = ni` en los **9 idiomas**; y `#5216` → `#1654 +8`. Evidencia completa en
`evidencia/q10-terminos-textpool.txt` (tablas dueñas, muestras y joins).

| grupo | filas `#1097` g10/g11 que tocan el grupo | filas g10 | filas g11 | veredicto |
|---|---|---|---|---|
| **peinados** | **1** | 0 | 1 | fila 494 `extremoño de extensiones` (EN `Dolloped-Up hairpiece`, `+38=7`); **no hay tabla de peinados en el texto** |
| **recetas** | **26** (17 g10 / 9 g11) | 17 | 9 | **no hay tabla de recetas**: son filas que *citan* cocina (menaje y comidas) o los `set «…»`, que en EN se llaman «recipe set» |
| **tutoriales** | **0** | 0 | 0 | **NO LOCALIZADO** en el texto: 0 filas g10/g11; solo tablas de guía de la base |
| **mecánicas** | **61** (19 g10 / 42 g11) | 19 | 42 | menciones en nombres/desc, no una tabla de mecánicas |

`[P]` Por término (slots / tablas, y filas g10/g11 tras el join):
`peinado` 9/5 (`#4991:3 #2246:2 #4883:2 #2534:1 #4793:1`; el `#4793` es la ayuda
«Peinado»), `peluquería` 0, `corte de pelo` 0, `barbería` 0, `estilismo` 1,
EN `hair` 80/36 → **1 fila: 494 (g11)**. `receta` 23/12 (0 filas g10/g11),
`cocina` 144/43 → 10 filas (525 utensilios, 526 bol de Dipplin, 527 báscula,
528 batidora, 2025, y 687/864/2311 «baldosas lisas coloridas» y 572/647 por la
palabra «cocina» en la descripción), `ingrediente` 58/29 → 4 (527, 528, 533
batido, 2025), EN `recipe` 280/39 → 12 (los `set`, p. ej. 1486/1487/1496/2157/
3955–3958), EN `cooking` 150/58 → 8, EN `ingredient` 34/19 → 2. `tutorial` 1/1,
`manual` 3/2, `guía` 0, EN `tutorial` 1/1, EN `guide` 19/16 → **0 filas g10/g11**.
`mecánica` 0, `buceo` 31/10 → 4 (1012 gafas de buceo con tubo g11, 2281 ♪Buceo♪
g10, 2335 y 2584 Buceo Ball decorativa g10), `foto` 1.018/226 → 25 (2110 dron,
2390 megarrecorte, 2648/2111 escenario para fotos A/B, …), `fiesta` → 8 (556 mesa
enorme, 572, 999 gafas de fiesta, 2181 ¡Fiesta del Pokécubo!, …); EN `dive` 26,
`photo` 25, `party` 11. Aviso de ruido: al aplicar los patrones a las 9 lenguas,
`\bdive\w*\b` casa también el francés «divers» (p. ej. fila 435 «perla
brillante») y `foto` es también italiano (tablas `#4917`, `#4918`, `#4908`); los
recuentos por término son cota superior. Los limpios (nombre ES): `cocina` 2
(525, 527), `buceo` 4 (1012, 2281, 2335, 2584), `foto` 7 (todas g11: 2111, 2390,
2645, 2648, 2796, 3971, 4703) y `fiesta` 5 (572, 683, 685, 999, 2181). Totales
por grupo: peinados 90 slots, recetas 689, tutoriales 24, mecánicas 3.378.

`[P]` **Conclusión de §5.4**: de las cuatro categorías, en el texto del dump solo
hay verbo para «recetas» (los `set`/`recipe set`) y para menciones sueltas de
buceo/foto/fiesta/cocina/pelo; **no existe tabla con columna de grupo** de
peinados, recetas, tutoriales ni mecánicas. Donde sí hay dato nuevo es en los
assets (§5.6: 4 peinados nuevos) y en las tablas de 3.0.0 (§5.5).

### 5.5 Las 401 entradas nuevas de 3.0.0: familias (q11)

`[P]` Las 401 entradas con payload de id ≥ 12.298 (174.712.100 B) se clasifican
por cabecera/geometría (`evidencia/q11-entradas-401.txt`):

| familia | nº | bytes | ids | cabecera / geometría |
|---|---|---|---|---|
| `pares_01000000` | 17 | 161.186.392 | 12878–12894 | `u32 1 \| u32 N` + N pares `(u32 a, u32 b)`; N = 798–1.891.811 |
| `e8030000_pares` | 138 | 2.961.224 | 12670–12854 | `u32 1000 \| u32 8004` + pares u32; N = 999–13.567; 70 con cola de 4 B (no-textpool de `CENSO-3.0.0` §6.6) |
| `hex:80800100` | 12 | 4.915.224 | 12603–12641 | cabecera `80800100`, 409.602 B cada uno |
| `otro` (cabecera propia) | 234 | 5.649.260 | 12304–12877 | 130 cabeceras distintas; top: `00000000` 74, `08000000` 7, `00000100` 5, `0d000000` 3, `20000000` 3 |
| suma | **401** | **174.712.100** | | **textpool / g1t / records64: 0** |

`[P]` **Las 11 grandes > 4 MB**: `#12878, 12879, 12882–12886, 12888, 12889,
12891, 12892` (14,27–15,13 MB; `pares_01000000`, N = 1.780.563–1.891.811), las
únicas > 4 MB del tramo nuevo (q6 las excluía en silencio por `MAXB`). Pasado el
criterio de grupo a sus 8 offsets de 8 B: **0 columnas** con valores ⊆
`{0,1,9,10,11}`; `a` recorre 0…4,1–5,8 M (no es índice de fila de `#1097`);
`b` (hash u32) contra los 387 `kth` (31-base) de los nombres ES del g10 → **0**;
contra los 85.189 `name_hash` de los 31 `.fdata` → **0**. No son tablas de
contenido del DLC 1: son contenido nuevo de 3.0.0, semántica `[NP]`.

### 5.6 Assets con nombre: 971 nombres de sprite nuevos, 4 peinados (q12b)

`[P]` Censo de nombres de sprite en las tablas texinfo (`type 0xF20DE437`) de los
31 `.fdata` (`evidencia/q12b-cesped-assets.txt`): **4.751 tablas y 10.033 nombres
en 3.0.0** (4.341 y 9.062 en 2.0.1a); **971 nombres nuevos en 3.0.0, todos en
`0x00184b41.fdata`** (2.0.1a tiene 0 nombres que falten en 3.0.0). Reparto de
los 971 [H] = crecimiento de 3.0.0, atribuible al bloque 11 por el tema:

| prefijo (dígitos → `#`) | nuevos | total 3.0.0 | 2.0.1a |
|---|---|---|---|
| `item_#` + `item_#_m` | 189 + 189 | — | iconos de objeto |
| `icon_pc_hair_#_#` | **136** | 842 `icon_*hair*` | 681 (`0021…0024` nuevos) |
| `icon_characre_hat_#` | 32 | 81 `hat` | 35 (`0028…0059`) |
| `icon_characre_hair_#` | **4** | 24 | 20 (`0021…0024`) |
| `seal_#` | 32 | — | sellos |
| `icon_emote_#` | 24 | — | 47 → 71 |
| `icon_poke_#` / `_uni_` / `icon_mask_#` | 22 c/u | — | especies (g11) |
| `still_tutorial_#` | 21 | — | 269 → 292 |
| `still_habitat_#` + `_fragment_#` | 20 + 20 | — | 260…279 |
| `still_photosticker_#`, `icon_photo_frame_#` | 20, 8 | — | foto (g11) |
| `icon_characre_neck_#`, `_face_#`, `_forhead_#` | 13, 12, 5 | — | 338 `characre` en total |
| `icon_characre_bag_#`, `_shoes_#`, `_upperbody_#`, `_lowerbody_#`, `_preset_#` | 5 c/u | — | 0026–0032 |
| `FurniturePattern_Pokemonshirts#` (+`_s_#`) | 8 + 8 | — | patrones de camisetas |
| `furniture_pattern_#` (+`_s_#`) | 8 + 8 | — | patrones |
| `icon_itemcategory_#` (+`_on`) | 8 + 8 | — | categorías 89–97 |
| `icon_item_accessory_#` | 7 | — | accesorios |
| `shop_#` | 12 | — | tiendas |

`[P]` Lectura: el único dato nuevo de **peinados** en todo el dump está aquí —
3.0.0 añade **4 modelos de pelo** (`icon_characre_hair_0021..0024`) con **34
iconos** cada uno (`icon_pc_hair_0021_01…0024_99`) — más 32 iconos de sombrero,
5 de bolso, 5 de zapatos, 5 de torso y 5 de piernas, 12 de cara y 13 de cuello:
el juego los llama `characre` (creación de personaje). Ningún campo los liga a
g10 vs g11; el tema (ropa/accesorios 66 filas en g11, 0 en g10) apunta a g11
`[H]`. Los nombres de asset no usan `grass`/`seabed`/`moss`/`coral` (0/10.033,
§4): el terreno marino no se identifica por nombre de sprite.

## 6. Qué es reutilizable para mods

- **Canciones**: los 15 discos del DLC son plantillas completas y funcionan con
  el mismo circuito que los base: fila `#1097` (56 B, `+42` grupo, `+34`
  nameIndex, `+26` cabeza de icono) → ordinal `#537` (stride 24 B = 3 listas
  de 3 u16 + cola 6 B en 3.0.0; 12 B en 2.0.1a) → filas `#23` (cue id u32 +
  dur + loop + flags) → `sound_id` resuelto
  en `.srst` y en un banco de `0x05d525ae.fdata` (stream externo) → celda
  `#69` (512 filas, forma `Celda`) y set `#1227` (`SetReward`, peso 10000).
  `pokopia/reparto.py` ya tiene las formas medidas (`celda_disco`,
  `SETS`/estáticos). Los 10 discos g10 y los 5 g11 son los moldes para añadir
  música; 3.0.0 añade la 2.ª y 3.ª lista (`0x0B00`) a todos.
- **Muebles/objetos**: fila `#1097` de 56 B con `+42`=1/10/11, nombre por
  `+34` (`#4919`), categoría `+38`, precio `+8` `[H]`, variantes `#45`. Un mod
  que añada objetos debe copiar una fila y su nombre/desc (3.0.0: `#4919`/
  `#4910`); no tocar `+12` sin leer §3.
- **Césped/terreno marino**: bloques `tierra musgosa marina` (`+38=8`),
  `estrato de algas`, y plantas `hierba alta marina`/`hierbajos marinos`; sets
  de baldosas/paredes marinas. Reutilizables como bloques de terreno.
- **Kits, sets, papeles y ropa**: cada kit/set trae su fila; la ropa del g11
  (`+38=7`, 66 piezas) es el molde para cosmeticar al jugador; los papeles
  (`+38=6`) para empapelar. Los `set «…»` son las «recetas» del juego (EN
  `… recipe set`): fila `#1097` + `nameIndex`, sin tabla de recetas aparte.
- **Peinados (solo 3.0.0)**: 4 modelos de pelo nuevos en assets
  (`icon_characre_hair_0021..0024`, 34 iconos `icon_pc_hair_NNNN_MM` cada uno;
  §5.6) dentro de `0x00184b41.fdata`. No tienen fila `#1097` ni tabla: son
  assets del sistema `characre` (creación de personaje). Reutilizables como
  cosmético si ese sistema los consume `[NP]`; el único objeto de pelo en
  `#1097` es la fila 494 (accesorio, g11).
- **No reutilizable sin más**: lo que no tiene tabla o es código (mecánicas
  `[NP]`), y los 10 estáticos de `#1227`.

## 7. Límites y cosas que quedan abiertas

1. La correspondencia **grupo ↔ nombre comercial (DLC 1/DLC 2)** es `[H]`: el
   dump no la escribe. Lo medido es: g10 completo en 2.0.1a, g11 materializado
   en 3.0.0.
2. `+8` (precio), `+38` (categoría), `+45/+46/+47` y `+12` son campos sin
   semántica demostrada; se usan como agrupadores y así se etiquetan.
3. 29 de las 68 columnas fuertes de 3.0.0 no tienen homóloga clara en 2.0.1a;
   y en 2.0.1a el valor 11 ya existía en 13 tablas → el enum no es «solo DLC».
4. De las 401 entradas nuevas de 3.0.0 (174,7 MB) quedan clasificadas por
   familia las 401 (§5.5: 17 tablas de pares, 138 `e8030000`, 12 `80800100`, 234
   de cabecera propia) y **descartadas como tablas de contenido del DLC 1** las
   11 grandes > 4 MB (sin columna de grupo; sus hashes no casan con nombres g10
   ni con `.fdata`); la **semántica** de esas familias (qué representa `(a,b)`,
   para qué sirven las de `e8030000` y las 130 cabeceras del resto) sigue `[NP]`.
5. Términos de §5.4: **NO LOCALIZADO** en el texto tabla alguna de peinados,
   recetas, tutoriales o mecánicas con columna de grupo, tras barrer 2.702
   tablas / 45.625.688 B con 25 términos (q10); lo que hay son filas que
   mencionan la palabra (26 de recetas, 61 de mecánicas, 1 de pelo) y los `set`
   = «recipe set» EN. Los **4 peinados nuevos de 3.0.0** están en assets
   (`icon_characre_hair_0021..0024`, §5.6), no en `#1097`.
6. `p7` sigue siendo válida para «cuántas celdas de los saves usan bloques que
   hoy son de grupo 10/11», pero su reparto por grupo por `+12` está sesgado
   (ver §3); no usar sus «227 bloques».
7. Para el **bibliotecario**: esta medición permite ampliar
   `cesped-de-prado.md` (familia marina), las fichas de peticiones y de
   especies (69 + 34 peticiones con celda de grupo en `#70`; 61 + 23 especies),
   `isla-ensueno.md` (plushies) y fichas nuevas de «canciones DLC» (15 discos),
   «ropa y accesorios», «vinilos», «estudio de fotos», «bloques del DLC»,
   «peinados 3.0.0» (4 modelos, assets) y «recetas = sets `recipe set`».

## 8. Cómo se reproduce

```bash
cd C:/Proyectos/dev/contentreform-kit
python informes/t_64e3a236/verificar.py            # 88 OK, 0 FALLO
python informes/t_64e3a236/sondas/q1_cesped.py --texto   # cesped literal
python informes/t_64e3a236/sondas/q2_items_dump.py --csv informes/t_64e3a236/evidencia/items-3.0.0-completo.csv  # ojo: este vuelca tambien desc_es; la copia del repo es la recortada (sin desc_es, con desc_sha8)
python informes/t_64e3a236/sondas/q4_canciones.py        # discos, cues, srst, bancos, #69/#1227
python informes/t_64e3a236/sondas/q5_patrones.py         # familias y cesped marino
python informes/t_64e3a236/sondas/q6_grupo_tablas.py     # barrido de columnas 'grupo' en ambas bases (excluye >4 MB: ver q11)
python informes/t_64e3a236/sondas/q7_entradas_idiomas.py # idiomas y entradas nuevas
python informes/t_64e3a236/sondas/q8_nuevas_entradas.py  # las 401 entradas nuevas
python informes/t_64e3a236/sondas/q9_familias.py         # familias y +38
python informes/t_64e3a236/sondas/q10_terminos_textpool.py  # terminos ES/EN en 2702 tablas textpool (7 s)
python informes/t_64e3a236/sondas/q11_entradas_401.py      # familias de las 401 + las 11 grandes >4 MB (21 s)
python informes/t_64e3a236/sondas/q12_cesped_suelo_descs.py # fichas ES del terreno marino y su uso en STGDAT
python informes/t_64e3a236/sondas/q12b_cesped_assets.py     # nombres de sprite (texinfo) 3.0.0 vs 2.0.1a
```

Evidencia en `informes/t_64e3a236/evidencia/`: `q1…q12b-*.txt`, `verificar.txt`,
`items-3.0.0-completo.csv` (6000 filas, sin descripciones: solo `len_desc` y
`desc_sha8`), más `p2…p8` del intento anterior.