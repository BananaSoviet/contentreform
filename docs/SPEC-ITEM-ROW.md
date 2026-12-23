# SPEC-ITEM-ROW — la fila de la tabla de items (`#983` en 2.0.1a, `#1097` en 3.0.0)

Fecha de medición: 18-dic-2026. Campos de la fila 3.0.0 (`#1097`) revisados el
23-dic-2026. Dumps leídos en solo lectura. Todo lo que no está demostrado se
marca como **desconocido** y el kit no le da nombre.

Evidencia literal de los campos de 3.0.0: `informes/t_59942542/evidencia/resumen_verificacion.txt`
(sondas en `informes/t_59942542/sondas/`); el informe de la tarjeta es
`informes/t_59942542/INFORME.md`.
Campos con semantica inducida (+16, +20, +22, +30, +36, +41, +42, +43, +44,
+46, +47, +51) y la fila gemela de objeto colocado (+38 = 18):
`informes/t_66c1e946/INFORME.md`, sondas en `informes/t_66c1e946/sondas/`
(`comun66.py`, `sonda01`..`sonda21`) y salidas en
`informes/t_66c1e946/evidencia/` (`sonda01.txt`..`sonda21_resumen.txt`).
Los 10 B sin nombre, `+40 colorVariantId` y la receta de la fila gemela:
`informes/t_63fc40dc/INFORME.md`, sondas en `informes/t_63fc40dc/sondas/`
(`comun63.py`, `sonda01`..`sonda11`) y salidas en
`informes/t_63fc40dc/evidencia/` (`sonda01.txt`..`sonda11.txt`).

Campos `tradeValue` (+8), `nameGroupHead` (+18), `bagSortOrder` (+32) y `bagPocket`
(+38): `informes/t_02b42898/INFORME.md`, sondas en `informes/t_02b42898/sondas/`
(`medidas.py`, `serebii_parse.py`, `sb_fetch.py`, `sb_parse.py`, `scan_run2.py`) y
salidas en `informes/t_02b42898/evidencia/` (`medidas.txt`, `medidas.json`,
`sb_parsed.json`, `scan_hits.json`).

`+12 variationIndex` apunta a la tabla de variaciones (`#45` en 3.0.0, `#41` en
2.0.1a) y ésta a la de piezas (`#44` / `#40`): la semántica de las dos tablas
destino está en `docs/SPEC-PIEZA-VARIACION.md`.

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
| +8 | u16 | `tradeValue` | **verificado** | valor de intercambio: la escalera es `0, 1, 10, 20, 25, 30, 50, 100, 200, 300, 400, 500, 1000, 2000` (14 valores) y coincide con `Trade Value Standard` de las fichas de Serebii en **124 de 136** items muestreados (91,2 %; muestra estratificada en `informes/t_02b42898/evidencia/sb_parsed.json`; 0 en las 1.822 vacías + 155 vivas). 12 discrepancias sin resolver: 7 muros (`+8` 10..100 frente a 20 en Serebii), 2 ensaladas y 1 reliquia (Serebii publica otro número). |
| +12 | u16 | `variationIndex` | **verificado** | índice de fila de `#45` (variaciones, 4.096 × 16 B): 3.334 filas no nulas, 1.962 valores distintos, máx 3.351; 2.974/3.334 = 89,2 % caen en fila poblada de `#45` (base 52,8 %); barrido de desplazamiento con máximo en +0 (0,892; −1: 0,847; +1: 0,851). 23 grupos de filas idénticas salvo este campo: 331/354 (93,5 %) en fila poblada. 829/830 familias con valor distinto por fila. `#45` = `#41` de 2.0.1a (3.872/4.096 filas idénticas). |
| +18 | u16 | `nameGroupHead` | **verificado** | fila cabeza del grupo de filas con el **mismo `nameIndex`**: 145 filas no nulas = 30 grupos (28 de 5, 1 de 3, 1 de 2); 145/145 apuntan a una fila en rango (0..5.999), 30/30 grupos tienen un solo `nameIndex` idéntico en todas sus filas, 30/30 cabezas se apuntan a sí mismas y son la fila de `+16` mínimo del grupo, y ningún grupo comparte `familyHead` con la cabeza (0/30: son particiones distintas — `+26` empareja semilla y planta adulta, `+18` empareja las filas homónimas). Las 5.855 filas restantes llevan 0. |
| +26 | u16 | `familyHead` | **verificado** | `= 11.238 + fila de la fila cabeza de su familia`: barrido de base 11.238 → 3.902 filas cuyo destino se apunta a sí mismo (bases vecinas 11.234..11.237 y 11.239..11.242 ≤ 501); 4.021 filas con puntero, todas en 11.238..17.237; 1.768 cabezas (`+26 == 11.238 + fila`); 3.902/4.021 = 97,0 % apuntan a una cabeza; 1.792 familias (928 de 2 filas, 720 de 1, 70 de 3, 27 de 4…). Excepciones: 119 filas en 24 destinos que no son cabeza. |
| +32 | u16 | `bagSortOrder` | **verificado** | orden de la bolsa: la lista de objetos de Bulbapedia está declarada «as they are ordered when the player holds to sort their bag»; ordenando por `+32` los 1.590 objetos con `+32 != 9.999` salen **98,31 % de pares concordantes** (1.263.255 pares, 21.364 discordantes, 58 inversiones consecutivas; azar 50 %, el mismo test con `+16` da 57,60 %). 9.999 = sin orden (310 filas vivas + 1.822 vacías). Es el único campo que cambia de valor entre 2.0.1a y 3.0.0 en muchas filas (2.353/3.675 iguales con el mismo `nameIndex`), coherente con una renumeración al insertar objetos nuevos. |
| +34 | u16 | `nameIndex` | **verificado** | id de texto = `nameIndex` + 3 en las 9 tablas de nombres (`#4914`..`#4922`; 4.000 ids en 3.0.0); la descripción es la fila `nameIndex` del textpool (`#4905`..`#4913`) — ver «Textos». 4.011 filas no nulas, 2.555 valores distintos, máx 3.341; 167 filas vivas con 0. |
| +38 | u8 | `bagPocket` | **verificado** | bolsillo/categoría de bolsa: 4 = Furniture, 5 = Buildings, 7 = Accessories, 8 = Blocks, 10 = Nature, 11 = Misc./Other, 13 = Utilities, 14 = Kits, 15 = Food, 16 = Materials, 17 = Key Items, 19 = Outdoor — coincidencia con la sección de Serebii: Furniture 150/157, Blocks 186/186, Kits 59/59, Food 62/62, Materials 48/48, Accessories 58/58, Buildings 119/119, Utilities 84/92, Nature 352/364, Outdoor 94/102, Key Items 8/10 (91,3–100 %); 6 y 11 mezclan Other/Misc./Lost Relics (clasificaciones editoriales distintas), 12 = 1 fila, 18 = fila secundaria sin bolsillo (1.007 filas, casi siempre con `+32 = 9.999`), 0 = las 1.822 vacías + 101 vivas. El byte `+39` es el ordinal de disco (u16 `+38` = 256·ordinal + bolsillo). |
| +39 | u8 | `discOrdinal` | **verificado** | ordinal de fila en `#537` (discos): las 58 filas con `+39 != 0` tienen 58 valores distintos y todos caen en las 60 filas no nulas de `#537` (ordinales 1..74; no usados: 50 y 51); las otras 5.942 filas a 0. Las 58 filas llevan además `+20 = 48`, `+8 = 500` y `+38` (byte bajo) = 6. |

`+39` es el byte alto del u16 de `+38`: en las filas de disco el u16 vale
`256 * ordinal + 6`; fuera de los discos el byte alto es siempre 0 y el bajo
toma 0..19 (ver tabla de desconocidos).

### Fila gemela de objeto colocado (`+38 = 18`) — medido

Las 1.007 filas con `+38 = 18` (vivas) son la fila de objeto colocado de un
objeto que ya tiene su fila de bolsa: 914 `nameIndex` tienen exactamente dos
filas vivas (una de bolsillo y una con `+38 = 18`), 55 gemelas no tienen
primaria viva con el mismo `nameIndex` (0 con `nameIndex = 0`). 966 `nameIndex`
tienen 2 vivas: los 914 pares bolsillo/gemela + 52 pares de gemelas (`set
"…"`, `+46 = 21`). 989 `nameIndex` contienen al menos una gemela: 914 de
tamaño 2, 55 de tamaño 1 (gemelas sin primaria) y **20 de tamaño 3**; de esos
20, **18 tienen las DOS gemelas** (1 bolsillo + 2 colocaciones, p. ej. fila 42
`pared de cuero` → gemelas 2305 `+16 = 2306 +52 = 0x0000` y 2875 `+16 = 8000`)
y 2 tienen una sola (`sonda10.txt`).
Invariantes en las 1.007 (0 excepciones): `+8 = 1` (u16 `+8`), `+18 = 0`,
`+20 = 0`, `+24 = 0`, `+28 = 0`, `+30 = 0`, `+39 = 0`, `+40 = 0`, `+41 = 0`,
`+43 = 0`, `+44 = 0`, `+45 = 0`, `+47 = 0`, `+48 = 0`, `+51 = 0`, `+52 = 0`,
`+54 = 0`; `+46` es 15 (955) o 21 (52, los `set "…"`); `+32` es
9.600 (821) o 9.999 (186); `+42` ∈ {1 (751), 10 (175), 11 (78), 9 (3)}; `+16`
toma codigos de bloque 8.400 (497), 8.000 (120), 8.800 (108), 9.999 (80),
8.900 (39) y 163 valores sueltos (722, 845…).
Evidencia: `informes/t_66c1e946/evidencia/sonda21_resumen.txt`,
`sonda13.txt`; receta y orden en `informes/t_63fc40dc/evidencia/sonda04.txt`,
`sonda05.txt`, `sonda08.txt`, `sonda09.txt`.

#### Receta de la gemela (914 pares, iguales 2.0.1a ↔ 3.0.0)

Mismo `nameIndex` (`+34` identico 914/914) y misma familia (`+26` igual al del
bolsillo 827/914, igual a `11.238 + fila` bolsillo 820/914). Campos que se
copian del bolsillo: `+34 = nameIndex`, `+42 = classCode` (912/914),
`+26 = familyHead` (ver arriba). Constantes: `+8 = 1`, `+18 = 0`, `+20 = 0`,
`+22 = 0` (913/914), `+24 = 0`, `+28 = 0`, `+30 = 0`, `+36 = 0` (910/914),
`+38 = 18`, `+39 = 0`, `+40 = 0`, `+41 = 0`, `+43 = 0`, `+44 = 0`, `+45 = 0`,
`+46 = 15` (914/914), `+47 = 0`, `+48 = 0`, `+49..+53 = 0`, `+54 = 0`,
`+55 = 0`, `+0..+7`, `+10`, `+11`, `+14`, `+15` = 0. La gemela ocupa fila
posterior a su bolsillo en 892/914 pares.

Dos campos no se derivan de la fila de bolsillo (y un tercero con regla):

- `+12`: u16 1..1.064, 955 valores distintos en 1.007 gemelas, nunca igual al
  `+12` del bolsillo (0/914). No es el indice de `#45` del bolsillo: acierta
  fila poblada 791/1.007 = 78,6 % (base 52,8 %) con barrido plano
  (−2..+2: 0,780/0,784/0,786/0,789/0,790). Numero de autor.
- `+16`: codigo de bloque derivado del bloque de `+16` del bolsillo:
  `1xxx → 8.800`, `3xxx → 8.000`, `4xxx..7xxx → 8.400`, `2xxx → 9.999`,
  `0xxx → 8.400 si +46 = 2 / 8.000 si +46 = 1`, `9xxx → 9.999`
  (**763/777 = 98,2 %** de los evaluables; 778 pares fuera de `classCode` 10/9,
  14 fallos y 1 par sin regla: fila 3994, bolsillo `+16 = 205` y `+46 = 7`;
  `sonda10.txt`). No derivable por regla en `classCode` 10 (playa) ni 9:
  136 pares (133 de clase 10 + 3 de clase 9), de los que **124** llevan `+16`
  suelto (122 de clase 10 + 2 de clase 9, p. ej. 971, 983, 2.012) y **12** si
  tienen `+16` de bloque (`8.400` x8, `8.000` x1, `8.800` x1, `9.999` x2) y
  son derivables. Numero de autor en los 124 sueltos.
- `+32`: 9.999 si el bolsillo tiene `+42 = 10` o `+45 = 6`, si no 9.600
  (900/914 = 98,5 %; 14 fallos en filas nuevas de 3.0.0). En los 136 pares de
  clase 10/9 (donde `+16` es de autor) `+32 = 9.999` en **132/136** (131/133 en
  clase 10, 1/3 en clase 9; `sonda10.txt`).

### Campos con semantica inducida (`confidence="inference"`)

Ninguna de estas lecturas esta demostrada contra el motor ni contra una tabla
de catalogo localizada: son inducciones sobre los nombres ES del dump y censos
de las 6.000 filas. El kit las declara `inference` y ningun mod debe usarlas
como `verified`.

| offset | tipo | nombre (kit) | medido | lectura inducida |
|---|---|---|---|---|
| +16 | u16 | `designId` | 2.162 valores vivos, max 9.900; 9.999 en 210 vivas + 1.822 vacias; 167 rachas consecutivas (116 de >=3: 2200..2289, 1201..1282, 2482..2563, 422..485, 1601..1661, 1001..1049, 1301..1346, 2156..2197); 2.127/2.161 valores con vecino +-1; mismo valor 2.0.1a<->3.0.0 en 2.254/2.256 `nameIndex` (99,9 %); bloques genericos 8.400/8.000/8.800/8.900/9.800/9.900 en gemelas y regalos | numero de diseno del objeto (enumeracion de autor por familias, no fila: 0/462 de `+22` y ninguno de `+16` es fila); 9.999 = ninguno |
| +20 | u16 | `designGroupId` | 283 valores vivos; 0 en 1.452, 18 en 1.411, 99 en 376, 1 en 242, 58 en 119, 87 en 86, 48 en 58, 84 en 42, 52 en 22, 233 en 20; 70..73 = ensalada/pan/sopa/hamburguesa, 273 = batidos, 46..97 materiales 1:1, 121..156 flores 1:1, 300..368 accesorios 1:1; 48 en las 58 filas de disco | grupo de diseno: 18 generico, 1 terreno, 99 regalos, 58 papeles, 87 semillas, 48 discos, 84 brotes, 52 fosiles; numero propio en materiales, flores, cultivos y accesorios |
| +22 | u16 | `templateId` | 462 filas, 434 valores, max 4.869; 10 valores repetidos: 3814 fosil alado (6), 1074 tierra labrada (5), 3812 fosil tirano (5), 1838 lienzos (4); `nombre(+22) == nombre(fila)` en 0/462 | agrupador de plantilla (misma plantilla: piezas de un fosil, lienzos, tierra labrada); no es fila de `#1097` |
| +30 | u16 | `typeCode` | 33 valores (los mismos 33 en 2.0.1a y 3.0.0): 0 en 1.698, 1 en 1.552, 80 en 376, 10 en 233, 14 en 119, 9 en 101, 939 en 35, 932 en 25, 49/3/36 en 5, 950/922 en 2, 150 y 846..863 y 984 en 1 | codigo de tipo de objeto (familias por nombre); no es el Tag de las wikis |
| +36 | u16 | `variantGroupId` | 45 valores, 552 filas; 0 en 3.626 vivas, 335 en 362 (todos `regalo de …`), 757 en 37 (papel de pared), 3.091..3.095 en 34/9/11/7/4 (accesorios por sitio), 1.282 posters 12, 1.953 vinilos 13, 1.628 peluches 8, 945 Poké Ball decorativas 7, 1.017/1.019 regalo Frillish/Jellicent | grupo de variante grafica (objetos que comparten plantilla/variante) |
| +40 | u8 | `colorVariantId` | 54 filas, 52 valores distintos: 1..53 salvo el 48; 10 `nameIndex` de flores con 5 filas de ids consecutivos (`2..6, 7..11, 12..16, 17..21, 22..26, 27..31, 32..36, 37..41, 43..47, 49..53`), 1 `nameIndex` con 1 fila (id 1, `flores serenas`) y los 3 lingotes (cobre/hierro/oro) con el mismo id 42; 0 en las 4.124 filas vivas restantes | id de variante de color: las 5 filas homónimas de cada especie de flor llevan un id cada una; los lingotes comparten uno |
| +41 | u8 | `dishKind` | 6 valores, 35 filas, todas `+46 = 7` y `+43 = 8`: 1 ensalada (7), 2 pan (8), 3 sopa (7), 4 hamburguesa (7), 5 batido (6); 0 en las 4.143 restantes | tipo de plato cocinado |
| +42 | u8 | `classCode` | 1 (3.107), 10 (605), 11 (347), 9 (119); `+42 == 0` ⇔ fila vacia (0 excepciones) | clase: 1 general; 9 evento/especial (set estrella-Jirachi, caras de Ditto, 103 de bolsillo 11); 10 tesoros y set de playa (escamas, perlas, corales, flotadores); 11 complementos vestibles (gafas, lazos, gorras, cofias, bolsas) |
| +43 | u8 | `classSubCode` | 1 (75), 8 (30); pares: (10,8) 9 y (10,1) 5, (11,8) 1 | 1 materia prima/ingrediente (37 de bolsillo 16, 15 de 15, 23 de 6); 8 plato cocinado (los 30 con `+30 = 939` y bolsillo 15) |
| +44 | u8 | `materialClass` | 32 valores, 185 filas: 0 en 3.993; 35 (67: perlas y CDs), 31 (26: pinturas), 29 (11: trozo de estrella, fragmento mineral, polvo estelar), 26 (10: cobre, hierro, oro, lingotes), 3 (8: ladrillo, hormigon, Tinkranaje, vieira), 2, 34, 41, 53… | clase de material: agrupa materias primas y objetos por material (maderas 6, piedra 7, metales 26, vidrio 27, pinturas 31, papel/regalos 53, reliquias 34) |
| +46 | u8 | `useKind` | 17 valores: 2 (1.551), 15 (955), 7 (565), 1 (242), 6 (222), 13 (190), 14 (99), 8 (74), 5 (66), 18 (59), 21 (52), 12 (46), 19 (30), 20 (17); 2/15/7/1/6/13/14/8/5/18/21 son `+47 = 0`; Tag de Bulbapedia: Decoration/Toy/Relaxation 169/113/67 -> 2; Road 89 -> 1 (40) o 6 (33); Food 48 -> 7 (46) | clase de uso/colocacion: 15 mobiliario colocado, 7 comida, 2 desplegable/decoracion, 1 terreno y paramentos, 6 materiales, 13 diarios y notas, 14 pistas de habitat, 8 discos y reliquias, 5 accesorios, 18 guias, 21 sets |
| +47 | u8 | `useSubKind` | 8 valores: 0 (2.651), 6 (362: kits de vivienda), 2 (353: paramentos y piezas), 4 (295: lienzos y planchas), 5 (177: accesorios), 7 (127: picnic), 3 (125), 8 (88) | subclase dentro de `+46` |
| +51 | u8 | `foodFlavor` | 7 valores: 0 (4.114) y 1..6 en 64 filas, todas `+46 = 7`; reparto 1 (9), 2 (8), 3 (17), 4 (11), 5 (8), 6 (11); independiente de `+41` (todas las combinaciones 1..6 x 1..5 presentes) | sabor/atributo de comida (solo comida; 6 valores) |

Evidencia de estas filas: `informes/t_66c1e946/evidencia/sonda19.txt`, `sonda20.txt`,
`sonda21_resumen.txt`.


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

### Fuentes externas usadas (solo para contrastar; no son fuente de formato)

- Lista de objetos de Bulbapedia (`List of items in Pokémon Pokopia`): su orden está
  declarado como el de la bolsa al ordenar; columnas de bolsillo (Category),
  clasificación (Tag) y partes pintables. Se usó para `+32` (98,31 % de pares
  concordantes) y `+38`. Copia descargada `build/web/bulba_items.html` (no
  versionada) y parseo en `evidencia/bulba2.json`.
- Fichas de objeto de Serebii (`/pokemonpokopia/items/<slug>.shtml`, campo
  `Trade Value Standard`): 142 descargadas en `build/web/serebii/`, parseadas a
  `evidencia/sb_parsed.json`; 124/136 con valor igual a `+8`. Serebii describe
  `Favorite: 1,5×` como bonus al intercambiar; el juego no lo guarda en la fila.
- Ninguna herramienta oficial: los contrastes son de terceros, se citan con su URL
  y el formato de la fila se midió en el dump.

## Campos medidos sin semantica demostrada (el kit no les da nombre)

Recuentos sobre las filas vivas (4.178) de 3.0.0.

| offset | tipo | observado | estado |
|---|---|---|---|
| +0..+7 | — | 0 en 6.000/6.000 | **reservado** (cero verificado) |
| +10, +11 | u16 | 0 en 6.000/6.000 | **reservado** |
| +14, +15 | u16 | 0 en 6.000/6.000 | **reservado** |
| +24 | u16 | 5 valores: 0 (5.149), 34 (397), 40 (333), 185 (119), 43 (2); funcion de `+30`: 40 con `+30`∈{9, 10}; 185 con `+30`=14; 34 con `+30`∈{80, 846..863, 922, 984}; 43 con `+30`=950; 0 en el resto; byte alto `+25` siempre 0 | **desconocido**: codigo de familia escaso (34, 40, 43, 185) que no se deduce de la fila; mismo valor 2.0.1a↔3.0.0 en 1.353/1.353 filas con el mismo `nameIndex`; sin tabla enum localizada (`sonda11.txt`: barrido de 2.463 tablas `records`, 0 columnas con dominio identico, 220 que lo contienen con dominio >= 108 valores) |
| +28 | u16 | 6 valores: 0 (4.240), 41 (1.570), 34 (120), 39 (60), 42 (5), 108 (5); funcion de `+30`: 41 con `+30`=1 (1.551/1.552) y =10 (19/233); 39 con `+30`∈{932, 939}; 34 con `+30`=14; 42 con `+30`=49; 108 con `+30`=3; byte alto `+29` siempre 0 | **desconocido**: codigo de familia escaso (34, 39, 41, 42, 108) distinto de `+24` (solo comparten el 34); mismo valor 2.0.1a↔3.0.0 en 1.353/1.353; sin tabla enum localizada (`sonda11.txt`: 0 columnas con dominio identico, 243 que lo contienen con dominio >= 79) |
| +40 | u8 | (ver tabla de inducidos: `colorVariantId`) | **inferencia** |
| +45 | u8 | 6 valores: 0 (2.492; 1.485 primarias + 1.007 gemelas), 1 (1.195), 3 (211), 4 (153), 6 (29), 2 (98); los bolsillos de los 914 pares tienen 1 (705), 3 (111), 4 (71), 6 (26), 2 (1); `+45 = 4` → `+42 = 11` en 153/153; ninguna primaria con `+45 = 0` tiene gemela (0/1.485); no es la superficie de colocacion («pared/suelo/tejado/puerta» caen en 0, 1 y 3); lift de tokens de descripcion < 5 | desconocido |
| +48 | u8 | 0 (3.745), 1 (242), 2 (191); los 1 caen en `+42 = 10` (240/242) y los 2 en `+42 = 11` (191/191); el valor 2 y `+42 = 11` no existen en 2.0.1a (`+60` de 2.0.1a solo toma 0 y 1) | desconocido (subclase dentro de `+42`) |
| +49, +50 | u8 | 0 en 6.000/6.000 | **reservado** |
| +52 | u16 | 21 valores no nulos en 1.605 filas (22 contando el 0); mascara de bits: 0x2000 (1.056), 0x3000/0x5000/0x1000 (100 cada uno), 0x2200 (54), 0x1400 (48), 0x0800 (35), 0x5100 (29), 0x0001 (16), 0x0400 (13), 0x3100 (10), 0x9000/0x9100 (9), 0x4400/0xB000/0xB100 (5), 0x2001 (4), 0x0200 (3), 0x4000 (2), 0x3200/0x1100 (1). Bits usados: 0 y 8..15 (1..7 a cero en las 4.178 vivas). Lecturas por bit con lift sobre la descripcion ES: bit 10 (66 filas, 65/66 `+46 = 7`, «cóme/sabor/picante» 86 % vs 1 % base) = comida; bit 9 (58 filas, 43 % «conecta/seguidos/encaja» vs 4 %, lift 10,2) = pieza que encaja; bit 12 (417 filas: 208 de `+30`=10 y 86 de 101 semillas, 41 % «crece/germina/riega» vs 5 %) = planta/crece; bit 14 (136 filas, 37 % vs 3 %, lift 10,8) = semilla/germina; bit 8 (54 filas, todas `+46 = 2`, «todavía no/tardará/fruto») y bit 15 (28 filas, 71 % vs 1 %, lift 67,8) = estado de árbol frutal; bit 11 (35 filas, 34 sin nombre ni descripcion) = marca de filas internas; bit 0 (20 filas: diplomas, medallas, «haber superado un desafío» 8/8 vs 8/4178) = logro/medalla; bit 13 (1.235 filas, todas `+46 = 2` de 1.551) sin lectura cerrada. Igual 2.0.1a↔3.0.0 en 1.353/1.353 | **desconocido** como mascara (sin nombre global); bits con lectura inducida arriba |
| +54 | u8 | 6 valores: 0 (1.989), 8 (1.256), 4 (624), 12 (153), 1 (86), 10 (70); `+54 = 1` → `+30 = 9` (semillas) 86/86; `+54 = 10` → `+46 = 2` 70/70 (brotes de árbol, «tardará/convertirá»); `+54 = 12` = 66 vestibles (`+46 = 5`) + 87 flores/corales (`+46 = 2`); `+54 = 4` = comida 460 + materiales 102 + discos 62; `+54 = 8` = `+46 = 2` 1.092 + `+46 = 1` 164; `+54 = 0` en las 955 gemelas de mobiliario; 93,6 % igual 2.0.1a↔3.0.0 (1267/1353) | desconocido |
| +55 | u8 | 0 en 6.000/6.000 | **reservado** |

Bytes que son cero en las 6.000 filas: `0..7, 10, 11, 14, 15, 25, 29, 49, 50, 55`
(17 bytes; `+25` y `+29` son el byte alto de los u16 `+24` y `+28`).

### Que no se ha demostrado

- La lectura inducida de `+16`/`+20`/`+22`/`+30`/`+36`/`+40`/`+42`/`+43`/`+44`/
  `+46`/`+47`/`+51` no la confirma ninguna tabla de catalogo localizada (5.165
  tablas `records` barridas en `informes/t_02b42898/sondas/scan_run2.py`) ni
  fuente externa: los cruces con Bulbapedia (orden de bolsa, seccion de la
  Collection, Tag de clasificacion; `sonda19.txt`) y Serebii dan coincidencia
  de grupo, no de codigo. Quedan con nombre solo como `inference`.
- `+24`, `+28`: se ve que son funcion de `+30` y que son dos codigos de familia
  distintos (dominios {34, 40, 43, 185} y {34, 39, 41, 42, 108}), pero no que
  codifican ni hay tabla enum con esos indices (`sonda02.txt`: pares
  `(24,28)` con recuento y nombres).
- Barrido repetido con dominios pequenos (`sonda11_barrido_enums.py`, salida
  `sonda11.txt`): 2.463 tablas `records` de 3.0.0 (todas: count 1..17.239,
  stride 4..184, incluida `#1097` fuera), 17.600 columnas u8 y 20.603 u16 (en
  cualquier offset, sin exigir par). El filtro anterior (`scan_run2.py`:
  `inter >= 5`, `|dv| >= 5`, u16 en offsets pares, count 20..20.000) no podia
  ver dominios de 4 o 2 valores; este si. Resultado: 0 columnas con dominio
  identico para `+24`, `+28`, `+52` y `+54`; para `+45` 4 identicas (tabla
  1641, 1024x64, rejilla de bytes 1/2/3/4/6 sin llave con `#1097`) y para `+48`
  530 identicas a {1,2} (cualquier columna booleana: no discrimina; 4.198
  columnas lo contienen). El negativo `sin tabla enum localizada` sigue en pie
  con dominios pequenos; el dominio de {1,2} no es informativo por si solo.
- `+52`/`+53` (mascara), `+54` (0/1/4/8/10/12), `+45`, `+48`: sin semantica
  demostrada; lecturas por bit y por valor en la tabla de arriba (`sonda03.txt`
  tokens con lift, `sonda05.txt` cruces con Bulbapedia, `sonda08.txt`
  prediccion por descripcion). `+52` no es pintable (`paint` de Bulbapedia da
  0x2000 en 268 filas y 0x0 en 563, base 15 % de pintables: lift 3,8 en el bit
  9 y 1,6 en el 13); `+54 = 12` tampoco (`+54` frente a `paint`: 82 «no» y 71
  sin dato, 0 «si»). `+24`, `+28`, `+40`, `+45`, `+48` y `+52` son identicos
  en 2.0.1a y 3.0.0 en 1.353/1.353 filas con el mismo `nameIndex`; `+54`
  cambia en 86 (`sonda07.txt`).
- Las 119 filas cuyo `+26` no apunta a una cabeza (24 destinos; algunos son
  ciclos o filas con `+26 = 0`, p. ej. filas 3500, 3501, 3502, 3503, 806).
- No hay un segundo indice de texto: las 18 tablas de texto son los 9 idiomas
  de nombres y 9 de descripciones, y la descripcion se direcciona con
  `nameIndex` (arriba).

### Hueco para «objeto nuevo = objeto entero»

De los 56 B de la fila: **14 B tienen nombre verificado** (`+8, +12, +18, +26,
+32, +34, +38, +39`), **18 B tienen nombre inducido** (`+16, +20, +22, +30, +36,
+40, +41, +42, +43, +44, +46, +47, +51`), **17 B son ceros medidos** en las
6.000 filas (`0..7, 10, 11, 14, 15, 25, 29, 49, 50, 55`) y **7 B siguen sin
nombre** (`+24`, `+28`, `+45`, `+48`, `+52`, `+53`, `+54`). Con nombre
(verificado o inducido) quedan 32 B = 57,1 % de la fila.
En el censo, `+24` y `+28` son **1 B cada uno** (u8 con valor no nulo; su byte
alto `+25`/`+29` es cero en las 6.000 filas y cuenta en los 17 ceros), y `+52`
/ `+53` son los dos bytes de la mascara u16 (por eso `+53` va en la lista de
sin nombre y no en la de ceros).

Lo que queda acotado (`sonda09.txt`, `sonda10.txt`, `sonda11.txt`):

- **Gemela de colocación (`+38 = 18`)**: receta medida arriba. Para que un
  objeto nuevo tenga las dos filas hay que escribir (1) la fila de bolsillo
  con su `nameIndex` (`+34`, texto en las 9 tablas de nombres) y `classCode`
  (`+42`), y (2) una segunda fila con ese mismo `nameIndex`, `+38 = 18`,
  `+46 = 15`, `+42` igual, `+8 = 1`, `+26 = 11.238 + fila` de la cabeza de la
  familia, `+32 = 9.600` (9.999 si `+42 = 10`), `+16` = bloque `8.400`
  (decoración) / `8.000` (terreno) / `8.800` (material) y el resto de campos a
  cero (lista completa arriba). No se derivan: `+12` de la gemela (u16 1..1064,
  casi unico, 955/1.007 distintos) y `+16` cuando la clase es 10 o 9 (136
  pares: 124 con `+16` suelto de autor y 12 con `+16` de bloque derivable).
  Ninguna de las 914 primarias de los pares tiene
  `+45 = 0` (0/914; 2 primarias de grupos de 3 filas sí).
- **Bloquean** los 7 B sin nombre: `+24`/`+28` (codigos de familia),
  `+45`/`+48` (subclase desconocida; `+45 = 0` no aparece en ninguna de las 914
  primarias de los pares), `+52`/`+53` (mascara de bits) y `+54` (estado/uso) —
  dos de ellos son numeros de autor y cinco son banderas de comportamiento que
  no se derivan de la fila.
- En los 18 B inducidos, `+16`, `+20`, `+22`, `+30`, `+36` y `+40` son numeros
  de autor: copiar una fila repite numero de diseño y grupo de familia, y sin
  la gemela el objeto no tiene fila de colocación.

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

Campos declarados en 3.0.0 (`pkp row 1097 <fila>`) — `verified`: `tradeValue`
(+8), `variationIndex` (+12), `nameGroupHead` (+18), `familyHead` (+26),
`bagSortOrder` (+32), `nameIndex` (+34), `bagPocket` (+38), `discOrdinal` (+39);
`inference`: `designId` (+16), `designGroupId` (+20), `templateId` (+22),
`typeCode` (+30), `variantGroupId` (+36), `colorVariantId` (+40), `dishKind`
(+41), `classCode` (+42), `classSubCode` (+43), `materialClass` (+44),
`useKind` (+46), `useSubKind` (+47), `foodFlavor` (+51).
En 2.0.1a: `tradeValue`, `nameGroupHead`, `bagSortOrder`, `nameIndex`,
`bagPocket` (mismos offsets dentro de `[0:44]`). El resto lo imprime `pkp` como no
declarado: `campos no declarados: N B (sin esquema; ver docs/SPEC-ITEM-ROW.md)`.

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
