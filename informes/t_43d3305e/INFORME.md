# INFORME t_43d3305e — El DLC 1 en el dump 3.0.0: mapa normal, isla ensueño, especies y assets, hábitats, peticiones y textos

Fecha: 20-dic-2026. Tarjeta `t_43d3305e`. Todo el trabajo es de **solo lectura** sobre el
dump y los saves; no se ha escrito nada fuera de este directorio (`informes/t_43d3305e/`)
ni se ha tocado el repo vivo del kit (HEAD `cc0b8a7`). No se ha lanzado ni instalado el
juego.

## 0. Base y método

| cosa | valor |
|---|---|
| contenedor base 3.0.0 | `C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs` (`LI_C0_R.IDX` 412.704 B md5 `4b20a3165d10e7eb672d527754a5e328`, `LD_C0_R.BIN` 281.570.304 B md5 `13b92e73cb22de116762d9a838a7e4a3`, 12.897 entradas) |
| saves 3.0.0 medidos | `C:/Games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341/` y `…/7e1dc468cceac8f4cddfc8811ec5020e/` |
| `main` 3.0.0 | `build/t_308c246b/nso300/{text,rodata,data}.bin` (segmentos de `nup_dump/base/exefs/main`, md5 `daa7f2edaf33ff5a064f20d9cf151dd4`) |
| recolector | `pokopia.container.ktgl`, `pokopia.tables.textpool` (criterio `es_tabla`), `pokopia.tables.parse_pool`, `pokopia.save.mapgrid` |

Reproducir todo:

```bash
cd /c/Proyectos/dev/contentreform-kit
export PKP_ROMFS="C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
python informes/t_43d3305e/verificar.py          # 56 OK, 0 FALLO
python informes/t_43d3305e/sondas/s2_localiza.py # localiza zona y familias 501
python informes/t_43d3305e/sondas/s4_tablas.py   # tabla de zonas + tablas 32/501
python informes/t_43d3305e/sondas/s5_busca.py    # donde aparece el DLC 1 (solo ids/recuentos)
python informes/t_43d3305e/sondas/s5b_peluches.py
python informes/t_43d3305e/sondas/s3_zones_save.py
python informes/t_43d3305e/sondas/s6_especies_assets.py  # especies -> forma -> pkg -> modelo -> ktid -> g1t -> icono
python informes/t_43d3305e/sondas/s7_misiones.py         # peticiones (#70, #2412..#2429) y kidstask
```

Salidas literales en `informes/t_43d3305e/evidencia/`. Las sondas imprimen el texto del
juego solo con `--mostrar` (no se ha guardado en el repo).

## 1. Qué añade el DLC 1 y dónde se ve en los datos

Cifras medidas hoy sobre la base 3.0.0. `[P]` = medido por mí; `[H]` = hipótesis con
apoyo; `[NP]` = no medido.

### 1.1 Mapa normal del DLC 1 = zona fila 5 (hipótesis fuerte: «Cuenca Coralina»)

`[P]` La tabla de nombres de zona de 3.0.0 es **`#5369`** (textpool, `count` 32, 480 B).
Filas con nombre = **9**: `1,2,3,4,5,11,12,13,17`. Las otras **23 filas están vacías**
(`0,6..10,14..16,18..31`). En 2.0.1a la misma tabla era `#5091`.

| fila | nombre | en qué save aparece |
|---|---|---|
| 1–4 | (las cuatro islas base) | `STGDAT01..04.BIN` |
| **5** | **Cuenca Coralina** | **`STGDAT05.BIN` (los dos saves 3.0.0)** |
| 11 | Isla Ensueño | **ningún `STGDAT11.BIN`** |
| 12, 13 | Pradera Paleta (idénticas, md5 iguales) | `STGDAT12.BIN` (no hay 13) |
| 17 | Isla Nube | ningún `STGDAT17.BIN` |

`[P]` `STGDAT05.BIN` del save `02000…/G00`: 3.330.809 B, cabecera `31227687/0300018b`,
payload 138.411.448 B, **168 chunks, 4.964 partes**, `grid_md5 6697103253b9`. En
`7e1dc…/G00`: 10.728.432 B, 168 chunks, 5.335 partes, `grid_md5 24961b7d7761`. Son
magnitudes idénticas a las de las zonas base (158–178 chunks): **el mapa del DLC 1 es un
`STGDAT` normal, con la misma rejilla 2048×128×2048 y el mismo formato**.

`[H]` «Cuenca Coralina» es el mapa del **DLC 1**: es la única fila de mapa normal fuera de
las cuatro islas base + Pradera, y la propia ayuda de 3.0.0 la nombra junto a la colección,
la Pokédex y el Hábitatdex (`#4793` r46/51/56/64: cuatro temas con el paréntesis
«Cuenca Coralina») y en `#3488` r89 (notas humanas de la colección). El enlace DLC→zona
no está escrito en ningún campo de datos (`[NP]` su confirmación con el add-on apagado).

### 1.2 Isla ensueño: **no hay fila propia para el DLC 1**

`[P]` En 3.0.0 hay **una sola** fila de Isla Ensueño en `#5369` (fila **11**, compartida), y
**ningún** save medido la persiste como `STGDAT11.BIN` (el censo de `save/` lo confirma).
Lo que cambia por DLC es el **peluche (tema)**, no la zona:

* `[P]` `#4919` (nombres ES, 4000 filas, 23.995 slots, 10.060 no vacíos): **9 peluches**
  («peluche de …») en las filas 521 (Starmie), 1555 (Ditto), 1557 (sustituto), 1627
  (Pikachu), 1628 (Eevee), 1889 (Dragonite), 1896 (Arcanine), 1973 (Butterfree), 2269
  (Clefairy). `Starmie` es el peluche del DLC 1; **`Butterfree` ya está en 3.0.0** (por eso
  «Butterfree con el DLC 2» no se puede sostener frente al dump: el nombre existe en la
  base 3.0.0).
* `[P]` Actividad de sus filas en la tabla de items `#1097`: `[540, 1270, 1506, 1508, 1564,
  1565, 1682, 1689, 2497]` (id de inventario == índice de fila).
* `[P]` **La lista de peluches está en el ejecutable**: `main` rodata `0x295aa84` contiene
  9 `u16` = `(1565, 1564, 1270, 1689, 1682, 1508, 1506, 540, 2497)` — exactamente esas 9
  filas. La subrutina `0xa68480` la recorre de 2 en 2 hasta `0x12` (9 entradas).
* `[P]` `Travel::RequestPlainDreamIsland` (`0xa68254`) toma el registro del objeto
  examinado (no de una tabla de islas): guarda un `u16` de `[rec+0]` en `+0xa1f0` (`0xa68310`)
  y acota un `u8` de `[rec+0xf]` a 1..30 (`0xa683a8..0xa683b4`). El `stage` sigue siendo
  `0xb` tipo 2 (`[P]` de `t_308c246b`: `Stage::IsDreamStageType 0xa92fe0`, tabla de stages en
  BSS `main+0x373c344`, `RequestPlainDreamIsland 0xa67e80` en aquella nota).
* `[P]` La ayuda de 3.0.0 explica la mecánica y la asocia al peluche: `#5459` (cuerpo, ES)
  r210 cita «peluche» y «Drifloon», r211 la regla de **una Isla Ensueño por día**; sus
  títulos están en `#5468` r210/r211 (`Ensueño` presente).

**Conclusión 1.2**: la Isla Ensueño «propia del DLC 1» no es una zona nueva en los datos,
es **otro tema del mismo stage 0xb** elegido por el peluche. No hay ninguna tabla de islas
ensueño en el contenedor.

### 1.3 Especies

`[P]` Tabla de nombres de especie de 3.0.0 = familia **`#5211..#5219`** (9 idiomas; `count`
**1024**, **402** filas con nombre en las nueve; ES = **`#5216`**, fila 466 = `Starmie`).
`#5220..#5228` (9 idiomas, 61 filas, 11 con nombre; r1 = «Leafage») son nombres de
movimientos; `#5210` (1000 filas; r1 «6.9kg») parece tabla de pesos `[H]`.

`[P]` El contenedor tiene **8 tablas numéricas de 1024 filas** (`#519`, `#540`, `#1181`,
`#1186`, `#1212`, `#1641`, `#1654`, `#1716`) con `version=3`; de todas ellas **solo
`#1654` tiene un campo con semántica medida**, el byte `+8` (grupos de especies, abajo).

**Grupos de especies de `#1654` (`[P]`, sonda `s6_especies_assets.py`)**. `#1654`:
`count` 1024, `version` 3, `stride` 20 (20.544 B). Byte `+8` por fila:

| grupo `+8` | filas | con nombre ES | contenido |
|---|---|---|---|
| 0 | 599 | **5** | solo `Doduo (A/B)`, `Dodrio (A/B/C)` (filas 384–388) — variantes |
| 1 | 340 | 312 | bloque base |
| 9 | 1 | 1 | `Jirachi` (fila 402) |
| **10** | **61** | **61** | filas 400–411 (Feebas, Milotic, Pumpkaboo, Gourgeist, Applin, Flapple, Appletun, Dipplin, Hydrapple) y 450–503 (Shellder … Pincurchin), con **Starmie (466), Corsola (467), Mudkip (468), Marshtomp (469), Swampert (470), Phione (475), Manaphy (476), Primarina (464)** |
| **11** | **23** | **23** | filas 205 (Delibird), 484–485 (Swirlix, Slurpuff), 505–507 (Caterpie, Metapod, **Butterfree**), 508–509 (Doduo, Dodrio), 510–511 (Snubbull, Granbull), 512–513 (Skitty, Delcatty), 514–516 (Turtwig, Grotle, Torterra), **517 (Cresselia)**, 518–519 (Petilil, Lilligant), 520–522 (Fennekin, Braixen, Delphox), 523–524 (Milcery, Alcremie) |

`[H]` Los grupos 10 y 11 son los bloques de especies añadidas por contenido (DLC 1 y
DLC 2 por tema acuático y por el resto); ningún campo de `#1654` dice «DLC». El número de
fila de `#5216` es un **id interno de especie**, no el número de Pokédex nacional (Delibird
es la fila 205 y su paquete es `PM00225_DERIBADO_00_00`, dex 225; Pikachu aparece en las
filas 1 y 111).

**Formas (`#1147`) y su correspondencia con `#1654` (`[P]`)**. `#1147`: `count` 1001,
`version` 3, `stride` 296. El `u16` en `+0x10E` da grupos de formas:

| grupo `+0x10E` | formas | paquetes | correspondencia con `#1654` |
|---|---|---|---|
| 0 | 64 | 4–65 | base |
| 1 | 849 | 66–400 | base |
| 9 | 1 | 385 `PM00385_JIRACHI_00_00` (forma 334) | grupo 9 (1 fila, Jirachi) |
| **10** | **61** (formas 341–403) | 401–463 | **61 = 61** por nombre (`SUTAMI`↔Starmie, `SANIGO`↔Corsola, `MIZUGORO`↔Mudkip, `HIMBASU`↔Feebas…) |
| **11** | **25** (formas 207, 386, 387, 420–441) | 446–518 | **23 especies → 24 formas** por nombre (`DERIBADO`↔Delibird, `PEROPPAFU`↔Swirlix, `BATAFURI`↔Butterfree, `KURESERIA`↔Cresselia…; **Alcremie** ocupa dos formas, 438 y 441, mismo pkg 517) **+ 1 dron** (forma 420, pkg 499 `BP02737_A08_DRONE_CAMERA00_00`, no es especie) |

La asociación especie ↔ forma se hace **por el nombre del paquete**, no por una clave
foránea: no hay ninguna columna que ligue la fila de `#5216` con la forma.

#### 1.3.1 Cadena forma → paquete → modelo → `ktid` → `g1t` → icono (`[P]`)

Medido para **todas** las formas de los grupos 10 y 11 (86 formas) con
`pokopia`/`tools/modelos/personajes.py` (Kod: 4.894 entradas kidsobjdb, 491.721 oids;
índice de 85.189 entradas `.fdata`):

* **85 formas tienen modelo** (61 del grupo 10 + 24 del grupo 11 útil); la forma 420 es el
  dron `BP02737_A08_DRONE_CAMERA00_00` y no resuelve objeto `0xd40b3c8f` (`sin_objeto`).
* **85 `g1m`** y **85 `ktid`** resueltos (todos menos el dron); **2.246 pares** `ktid`;
  **2.142 g1t** resueltos (**104 pares sin `g1t` en el índice**), **1.277 g1t distintos**,
  **1.267 con algún lado >1 px** (los 10 restantes son 1×1).
* Los modelos de las dos familias viven en bundles distintos: grupo 10 en
  `0xc884bce7.fdata` (58 formas con `g1t`; 3 formas —358, 380, 402— quedan con 17 pares y
  **0 `g1t`** resueltos) y grupo 11 en `0xb6a6f383.fdata` + `0xfd6af828.fdata` (21 formas).
* **Ejemplo verificado (Starmie)**: forma 376 → pkg 436 `PM00121_SUTAMI_00_00` (idx 1954)
  → `model` `0xb9390357` → `g1m` `0x0d71961f` → `ktid` `0xee4bbc3c` → **12 pares, 12 g1t**
  (7 con lado >1 px) en `0xc884bce7.fdata`.
* **Iconos**: censo de los 31 `.fdata` = **4.751 tablas texinfo**, 10.033 nombres de sprite
  indexados, **842 sprites `icon_poke*`**. De los **82 dex distintos** que aparecen en los
  paquetes de los grupos 10/11, **55 dex** tienen `icon_poke_%04d_00_00_00` **y**
  `icon_poke_uni_%04d_00_00_00` (256×256 bc7 y 64×64 bc7 en `0x0017d6e2.fdata` para los
  dex altos; `0x00184b41.fdata` para 10/12); **27 dex no tienen entrada** en ninguno de los
  31 `.fdata`: 653, 654, 655, 684, 685, 686, 687, 710, 711, 728, 729, 730, 747, 748, 768,
  779, 781, 833, 834, 840, 868, 869, 871, 960, 961, 1011, 1019. Control base: dex 25 =
  Pikachu, 130 = Gyarados, 133 = Eevee tienen icono.
* **Starmie iconos**: `icon_poke_0121_00_00_00` → texinfo `0xf9b0a0c2` → g1t `0xdfeb600d`
  256×256 bc7 (usz 65.588 B) en `0x0017d6e2.fdata`; `icon_poke_uni_0121_00_00_00` →
  texinfo `0x73b986b1` → 64×64 bc7 (usz 4.148 B).


`[P]` La ayuda de 3.0.0 trae **«Pokédex Nube (Cuenca Coralina)»** (`#4793` r64) además de
Pokédex y Hábitatdex de la Cuenca: el DLC 1 añade una segunda Pokédex ligada a «Isla Nube»
(fila 17 de `#5369`, sin save propio).

### 1.4 Hábitats

`[P]` Tres familias de 501 filas (`count` 501, `version` 2), 9 idiomas cada una:

| familia (ids) | qué es | ES | filas con texto ES |
|---|---|---|---|
| `#4797..#4805` | nombres de hábitat (bloque de 6 slots por fila, como la tabla de nombres; `tables.get` **no los conoce**) | 4802 | `[NP]` (el kit no sabe leerlos) |
| `#4806..#4814` | descripciones de hábitat | **4811** | **277** de 501 |
| `#5454..#5462` | cuerpo de la ayuda | 5459 | 220 |
| `#5463..#5471` | títulos de la ayuda | 5468 | 245 |

`[P]` `#4811` r210/r211 de la ayuda hablan de la Isla Ensueño (ver 1.2). `[NP]` No hay en
los datos un campo demostrado que diga «este hábitat es de la Cuenca»: la pertenencia no
se ha medido (la ayuda de `#4793` sí tiene temas con paréntesis de zona).

### 1.5 Peticiones y misiones: el sistema sí está en datos; la pertenencia al DLC 1 no

`[P]` En 3.0.0 el sistema de peticiones se localiza entero (sonda `s7_misiones.py`), y su
estructura coincide con la ficha del vault para 2.0.1a
(`C:/proyectos/cerebro/wiki/pokopia/peticiones-grafo-de-datos.md` L15-24, `tareas-del-juego.md` L7):

| pieza | 2.0.1a (vault) | **3.0.0 medido** |
|---|---|---|
| definición de petición | `#65` count 1201 ver 3 (64+1201×56 B) | **`#70`** count **1201** ver **3** stride **56** (67.320 B) |
| filas con id propio (`+18 != 0`) | 652 | **686** |
| raíces (`+12 == +18`) | 580 | **614** |
| hijos | 72 en 4 raíces (31+21+11+9) | **72** en 4 raíces (**708×31, 710×21, 707×11, 151×9**) |
| `u16 +6` | 470×325, 466×259, 467×60, 468×7, 0×1 | **470×332, 466×264, 467×83, 468×7, 0×515** |
| títulos / descripciones | 18 tablas `#2233–#2250` (1201, ver 2) | **`#2412–#2429`** (1201, ver 2): 9 con **614** filas no vacías (desc) y 9 con **686** (títulos) |
| ES | — | títulos **`#2426`** (686), descripciones **`#2417`** (614) |

`[P]` Las 4 raíces con hijos son las mismas 4 cadenas de 2.0.1a (31+21+11+9); el número
de filas definidas sube **+35** (652→686) y son **+7 / +5 / +23** en los grupos `+6`
470/466/467, mientras **468 queda igual (×7)** y el grupo 0 (plantillas) pasa de 1 a 515
filas (las 515 plantillas no tienen id, `+0=0`, `+2=0xFFFF`, `+6=0`). El grupo `+6` sigue
teniendo **4 valores no nulos**: no aparece un quinto grupo para la Cuenca Coralina.

`[P]` **Las 18 tablas de peticiones no nombran la Cuenca**: 0 filas con «Cuenca»,
«Coralina», «coral» ni «buce» en títulos ni descripciones. En todo el contenedor
«Cuenca Coralina» aparece **3 tablas / 6 veces** (`#3488` 1, `#4793` 4, `#5369` 1);
«Coralina» **4 / 7** (añade `#3479` r33, felicitación de Pokédex de la Cuenca completada);
«limpiar perlas» **1 / 1** (`#2417`). «fondo del mar» 17 tablas / 24 y «bajo el mar»
4 tablas / 5, con una sola fila de peticiones en cada uno (`#2417`).

`[P]` **Filas con acción submarina o de isla ensueño en la descripción ES (`#2417`)**:
son 4, y las 4 son raíces de su cadena (`+12 == +18`), con su título en `#2426`:

| fila | def `#70` (`+0,+2,+4,+6,+14,+18`) | md5 título / desc (12) | gancho |
|---|---|---|---|
| **720** | 37, 1, 255, 467, 20, 720 | `a443cd613ad7` / `8dfe68fa5770` | peluche + Drifloon → Isla Ensueño (tarea «Rumbo a una Isla Ensueño», la 1193 de 2.0.1a según el vault) |
| **741** | 6, 436, 2, 466, 36, 741 | `4c74d9f54d70` / `d6ae30b035b2` | recoger 2 unidades del ítem 436 **en el fondo del mar** |
| **742** | 62, 1, 255, 467, 37, 742 | `0542f461865d` / `21d8b5a7f0ec` | remolinos relucientes **bajo el mar** |
| **743** | 16, 37, 1, 467, 38, 743 | `f7f85addc23f` / `9639270227ed` | especialista 37 ayuda a **limpiar perlas** |

`[P]` **Estado de misión en el código**: `main` 3.0.0 rodata nombra los campos de save
`m_storyQuestDLC1History`, `m_storyQuestDLC2History` y `m_storyQuestDLC3History` (1
aparición cada uno), además de `m_storyQuestHistory` (×2), `m_storyQuestHistoryVer2`,
`m_storyQuestUIState`, `m_GeneralQuestHistoryVer3.m_RequestId/RequestType/RequestNum/
RewardItem/RewardNum/State/ReceiveStage/...` y `m_contentsQuestSaveData` (×2). Es decir:
el progreso de misión de cada DLC vive en **campos del save**; las definiciones no están
en esas cadenas.

`[P]` **`kidstask` no es la tabla de misiones (demostrado con tipos)**: cargando
`C:/Proyectos/dev/pokopia-tools/build/t_2097af8d/kidstypeinfodb.yml` (1.374 tipos, 3.583
propiedades), el fichero `motor_asset_re/KIDS_PLATFORM_OUNCE/0x38f972af.fdata` (3.868 B)
resuelve sus **33 nodos** y **58 aristas**: 7 sin tipo, 7
`TaskNode::View::3D::RegisterScenePlaceableByListContainer`, 5
`RegisterLightByListContainer`, 2 `Behavior::Update`, y uno cada uno de `Util::FrameSync`,
`Physics::Simulate`, `Util::UpdateLevelEvent`, `Util::EvaluateScript`,
`Util::UpdatePlaceable`, `Util::ApplicationCallback`, `View::3D::BeginRegisterLight`,
`RegisterWindByOctreeManager`, `EndRegisterLightAndBeginRegisterPrimitive`,
`System::Empty`, `EndRegisterPrimitive`, `CommitToNextRender`; 137 propiedades y
**ninguna** con `Request`/`Quest`/`Task` en el nombre. Es un grafo de tareas **por frame**
del motor (coincide con lo que ya concluía `GRAFO-MISIONES.md` §5-6 en 2.0.1a).

`[H]` **Por qué no se puede aislar la cadena de misiones del DLC 1**: el DLC 1 (Bubbly
Basin) salió con el parche **2.0.0 (5-ago-2026)** y el dump viejo es **2.0.1a**, que ya
trae la fila 5 de la Cuenca (vault `isla-ensueno.md` L87-90 y L215). No existe dump previo
al DLC 1 para diferenciar sus peticiones; los +35 de 3.0.0 son del parche 3.0.0. Sin campo
de zona en `#70` y sin texto que nombre la Cuenca, lo único atribuible al DLC 1 por
contenido son las 3 filas de acción submarina (741-743). `[NP]` la cadena oficial de
peticiones de la Cuenca y las definiciones de misión de historia.

### 1.6 Objetos y textos

* `[P]` `#1097` (items 3.0.0): `count` 6000, fila 56 B; **4.011 filas con `nameIndex != 0`**
  y **3.919 con nombre ES resuelto** contra `#4919`.
* `[P]` `#4910` (descs ES): 4000 filas, **1.746 con texto**; `#4919` nombres ES: 4000
  filas, **2.515 singulares no vacíos**.
* `[P]` `#4793` (temas de ayuda, ES): 101 filas, 69 con texto; **4 son de la Cuenca**
  (r46, 51, 56, 64) más el mapa de notas de `#3488` r89.
* `[P]` `#5369`: sólo 3 tablas del contenedor contienen «Cuenca Coralina» (`#5369`,
  `#4793`, `#3488`). «Isla Ensueño» aparece en 19 tablas (textos de ayuda, desc, etc.).
* `[P]` `kidstask`: 1 fichero (`motor_asset_re/KIDS_PLATFORM_OUNCE/0x38f972af.fdata`,
  3868 B), 33 nodos, 58 aristas; con `kidstypeinfodb.yml` resuelven sus tipos de motor
  (`TaskNode::...`, ver 1.5): **no es la tabla de misiones**.

### 1.7 «Marca de DLC» en los datos

`[P]` **No se ha encontrado ninguna marca por fila** que diga «esto es DLC»: ni en `#1097`
(sólo `+34` `nameIndex` está demostrado, `docs/SPEC-ITEM-ROW.md`), ni en `#5369`, ni en las
familias de hábitat/especie. La puerta es **de código**, tal como midió `t_308c246b`:
`Item::IsAddOnOwnedHere 0x1243c0` acepta índices 1..2, `Item::InitAddOnEntries 0x14dc14`
(1,2,3), `Item::RefreshAddOns 0x14dec0` (`owned +0x18`), 76 `BL` a `IsAddOnOwnedHere`.
Lectura propia de hoy: `Item::IsAddOnUsableInWorld 0xba1c08` acota el id del add-on a
`1..0xf` (`0xba1c18 sub w8,w0,#1; 0xba1c20 cmp w8,#0xe; 0xba1c24 b.hi`) y acaba en
`0x3f809c` o en `0x59c918` según flags de sesión. El RomFS del add-on real tiene **5 B**
(`0000\n`), y el juego nunca lo abrió (`t_308c246b`, `0` llamadas a
`OpenDataStorageByDataId`).

## 2. Cómo está montado el DLC 1

```
#5369 fila 5 (Cuenca Coralina, texto)
   └─ misma numeración que el fichero de save: save/G00/STGDAT05.BIN
         └─ cabecera 0x124 + payload zlib 138.411.448 B
               └─ rejilla 2048×128×2048 por chunks (168 asignados en el save medido)
   └─ ayuda: #4793 (4 temas «(Cuenca Coralina)») + #3488 r89
   └─ islas: #5369 r17 «Isla Nube», con «Pokédex Nube» en #4793 r64
Isla Ensueño (r11, sin STGDAT):
   peluche del ítem #1097 → tabla rodata 0x295aa84 (9 u16, 9 entradas)
   → registro del objeto (u16 +0 → +0xa1f0; u8 +0xf acotado 1..30)
   → stage 0xb tipo 2 generado en código (t_308c246b)
```

`[P]` El código acota el id de zona a **1..31** (`0xa681a4 sub w8,w21,#1; 0xa681a8 cmp
w8,#0x1e; 0xa681ac b.ls` y `0xa68218` igual), lo que cuadra con las 32 filas de `#5369`.
`[P]` Existe un id de zona 17 (Isla Nube) sin `STGDAT17` en ningún save.

`[H]` Diferencias con la base: **ninguna de formato**. El DLC 1 es una fila más en la
tabla de zonas, un `STGDAT` más, temas de ayuda y textos; el resto son filas/plazas de las
mismas tablas. La diferencia es de **contenido y de puerta de código**.

### 2.1 Un hallazgo que afecta al escritor: versión nueva de `STGDAT`

`[P]` En el save `02000…/G00` **3 de 6** ficheros de zona (01, 04, 12) llevan cabecera
`31227687/**0300025d**`; el resto (02, 03, 05) y los del save `7e1dc…` llevan
`0300018b`. El payload descomprimido mide igual (138.411.448 B) pero **la tabla de chunks
ya no está en `0x58571B`** (leída ahí da `count=0` y 4096 slots ocupados).
`pokopia.save.mapgrid.ZoneGrid.open` **rechaza** hoy esos ficheros:

```
GridError: …: magic/version 0x31227687/0x0300025d no son de STGDAT 2.0.1
```

Es un frente abierto del escritor (`[NP]` el esquema de `0300025d`). `STGDAT05` del save
medido sí es `0300018b`, así que `mapgrid` lo abre trivialmente.

### 2.2 Cruce con la wiki `isla-ensueno.md` y anclas de `t_308c246b`

**Dónde está la ficha y dónde se buscó (`[P]`; búsqueda con `search_files`, solo lectura)**:

* En el repo `C:/Proyectos/dev/contentreform-kit`, nombre `isla-ensueno*` → 4 resultados,
  **todos** bajo `informes/t_308c246b/` (`evidencia/isla-ensueno.txt`,
  `evidencia/isla-ensueno-generador.txt`, `evidencia/isla-ensueno-prueba.txt` y
  `build/t_308c246b/isla-ensueno/`). **No existe `docs/isla-ensueno.md`** ni ficha con ese
  nombre en el repo (si buscaba `docs/`, ahí solo hay 7 documentos, ninguno de isla ensueño).
* En el vault `C:/proyectos/cerebro` (contenido `isla-ensueno`) → **`wiki/pokopia/isla-ensueno.md`**
  (352 líneas, 29.131 B) y `wiki/pokopia/juego-en-conexion.md`. La ficha es del vault, no
  del repo.

**Puntos de la ficha que esta medición confirma o matiza**:

| ficha del vault (`wiki/pokopia/isla-ensueno.md`) | esta medición 3.0.0 |
|---|---|
| L20: la zona es `5091·11` = «Isla Ensueño» | `#5369` r11 = «Isla Ensueño»; `5091` es el id de la tabla en **2.0.1a**, en 3.0.0 es `#5369` con el mismo contenido |
| L87-90: tabla `5091` con 9 filas (1–5, 11, 12, 13, 17), 5 = Cuenca Coralina, 12/13 Pradera, 17 Isla Nube | idéntico en `#5369` (ver 1.1), 23 filas vacías |
| L56: Cuenca Coralina (DLC 1), se entra con el pase, petición y `Dive` | sin campo de datos; la petición no aparece en `#70`/`#2412..#2429`; la puerta es código (`IsAddOnOwnedHere`/`IsAddOnUsableInWorld`, 1.7) |
| L120 y L143-144: peluche Starmie → Basin Dream Island, bioma Basin | Starmie es fila 466 del grupo 10 de `#1654` y forma 376 de `#1147`; la Isla Ensueño sigue siendo `#5369` r11 (sin fila propia del DLC) |
| L197: legendario Phione en la isla Basin | Phione = fila 475 de `#5216`, dentro del **grupo 10** de `#1654` |
| L215: DLC 1 = Bubbly Basin, parche 2.0.0 (5-ago-2026) | explica por qué 2.0.1a ya trae la Cuenca y no sirve de «antes del DLC 1» (1.5) |
| L271-272: pregunta abierta 5, encargada a `t_43d3305e` | contestada en parte: peticiones en `#70`/`#2412..#2429`; no hay tabla de islas ensueño; `kidstask` descartado |
| L180-182 y L263: generación de la isla `[NP]` | sigue `[NP]`: no se ha localizado catálogo de variantes ni semilla en datos |

**Afirmaciones del generador de isla que usa este informe, ancladas por ruta y línea**:

| afirmación | ancla |
|---|---|
| Isla Ensueño = stage `0xb` (11), tipo 2; `Stage::IsDreamStageType` `0xa92fe0` lee el byte de tipo y lo compara con 2 | `informes/t_308c246b/INFORME.md:40-45`; `informes/t_308c246b/herramientas/medir_isla_ensueno.py:87-90` |
| la fila por defecto de la tabla de stages está en `main+0x373c344`, en BSS (data acaba en `0x364c520`) | `INFORME.md:45`; `medir_isla_ensueno.py:93-102` |
| `Travel::RequestPlainDreamIsland` `0xa67e80`; seed en `[[0x36e30c50]+0xb8]+0xa1ec`, setter `0x2473dc` | `INFORME.md:50-53`; `medir_isla_ensueno.py:107-116` |
| la gemela temática `0xa68254` lee el tema y lo guarda en `+0xa1f0` | `medir_isla_ensueno.py:123` |
| ruta agotada para un mod de datos: sin fila de stage 0xb, 0 tablas candidatas | `INFORME.md:74-78, 84-86`; `medir_isla_ensueno.py:193, 214` |
| `STGDAT11` ausente en todos los saves medidos | `medir_isla_ensueno.py:233`; y `verificar.py` en el save 3.0.0 |

La lista de 9 peluches en `main` rodata `0x295aa84` y la subrutina `0xa68480` (1.2) y la
tabla `[rec+0xf]` acotada 1..30 (`0xa683a8..0xa683b4`) son medición **propia de esta
tarjeta**, no de `t_308c246b`.

## 3. Qué enseña para un mapa / isla ensueño custom

**Reutilizable tal cual (datos)**:

1. `#5369` tiene **23 filas libres** para un nombre de zona nuevo (rango de id 1..31 que
   el código acepta). El nombre de fichero es `STGDAT%02d.BIN` (99 huecos de nombre).
2. La rejilla del mapa es exactamente la base: `STGDAT05` del save tiene 168 chunks y
   4.964 partes, dentro de las mismas constantes que ya usa `mapgrid` (`GRID`, `CHUNK_MAP`,
   `CHUNK_BYTES`).
3. Las familias de ayuda (`#4793`, `#5454..#5462`, `#5463..#5471`) son el patrón de texto
   con el que el juego presenta una zona nueva al jugador (títulos + cuerpo + temas).
4. `#4793` r64 («Pokédex Nube») prueba que el juego admite una segunda Pokédex de zona:
   el patrón «una zona, un Pokédex/Hábitatdex propio» existe en los datos.
5. **Cadena de especie completa y verificada (1.3.1)**: `#5216` (nombre) + `#1654` (grupo)
   + `#1147` (forma, `+0x10E` grupo, `+0xD4` paquete) + `#521` (`PM<dex>_<nombre>_<forma>_<variante>`)
   → `model` → `g1m` → `ktid` → `g1t` → iconos `icon_poke_%04d_00_00_00` y
   `icon_poke_uni_%04d_00_00_00`. El grupo 10 (61 especies) es el plano exacto del bloque
   acuático del DLC 1: 61 formas, 85 `g1m`/`ktid`, 2.142 `g1t`, Starmie con 12 `g1t`.
6. **Patrón de peticiones (1.5)**: `#70` (fila de 56 B, 1201 filas) + `#2412..#2429` (18
   tablas de 1201 filas por idioma y variante). Una petición nueva es una fila más en esas
   19 tablas; la estructura de 2.0.1a está descrita en el vault
   (`peticiones-grafo-de-datos.md`).

**Lo que no se puede hacer sólo con datos** (el gate es código, `t_308c246b` + 1.7):

* Declarar la zona como «de DLC»: no hay campo; habría que parchear
  `IsAddOnOwnedHere`/`IsAddOnUsableInWorld` o el llamador (gate humano, CR).
* Registrar un `stage` nuevo: la tabla de stages vive en BSS (`main+0x373c344`, 8 B/fila),
  se construye en código.
* Una Isla Ensueño nueva: va por peluche (`rodata 0x295aa84`, 9 u16 fijos, sin hueco
  demostrado) + generador de `0xa67e80`; no hay fila/tabla de islas ensueño que copiar.
* Leer los nombres de hábitat `#4797..#4805`: el kit no los conoce (`tables.get` → `None`);
  hay que añadir el lector (mismo bloque de 6 slots de `#4919`).
* Abrir `STGDAT` `0300025d`: `mapgrid` lo rechaza (ver 2.1).
* Colgar una petición nueva de la zona de la Cuenca: `#70` no tiene campo de zona
  (`+6` solo toma 4 valores no nulos) y los textos no nombran la Cuenca (1.5).
* Iconos de 27 dex de los grupos 10/11 no están en los 31 `.fdata` (lista en 1.3.1): una
  especie nueva necesitaría texinfo + g1t propios (y su `uni`).

**Ruta add-on**: sigue agotada según `t_308c246b` (el add-on real sólo trae 5 B y el juego
nunca abre su RomFS). El DLC 1 vive entero en la base 3.0.0.

## 4. Límites de este informe (lo no medido)

* `[NP]` Semántica de las 7 tablas numéricas de 1024 filas restantes (`#519`, `#540`,
  `#1181`, `#1186`, `#1212`, `#1641`, `#1716`) y de las columnas no demostradas de
  `#1097` (no hay campo «DLC» identificado).
* `[NP]` Qué hábitats son de la Cuenca (no hay campo zona en las familias de 501).
* `[NP]` Mapeo peluche → tema concreto de isla ensueño (la lectura de `[rec+0xf]` existe; el
  catálogo de temas no está localizado).
* `[NP]` Qué peticiones de `#70` son del DLC 1 más allá de las 3 filas de acción submarina
  (741-743): no hay dump previo al DLC 1, ni campo de zona, ni texto que nombre la Cuenca;
  las definiciones de misión de historia no se han localizado en datos (los campos
  `m_storyQuestDLC*History` son del save).
* `[NP]` Asociación especie ↔ forma: es por nombre de paquete, sin clave foránea; y qué
  significan exactamente los grupos 10/11 de `#1654`/`#1147` (se marca `[H]` DLC 1/DLC 2).
* `[NP]` 104 pares `ktid` sin `g1t` en el índice y 27 dex sin icono en los 31 `.fdata`;
  no se ha abierto ninguna textura (`g1t`) ni modelo (`g1m`) más allá de cabeceras.
* `[NP]` Esquema de `STGDAT` versión `0300025d`.
* `[H]` «Cuenca Coralina = DLC 1»: apoyado en la tabla de zonas y la ayuda, no en una
  prueba con el add-on apagado.

## 5. Evidencia

| fichero | qué contiene |
|---|---|
| `informes/t_43d3305e/sondas/s0_explora.py` … `s5b_peluches.py`, `s6_especies_assets.py`, `s7_misiones.py` | sondas de solo lectura (ids, filas, digests; texto solo con `--mostrar`) |
| `informes/t_43d3305e/evidencia/s2_localiza.txt` | tabla de zonas y familias de 501 filas |
| `informes/t_43d3305e/evidencia/s3_zones_save.txt` | censo de `STGDAT` de los saves (versiones, chunks, partes) |
| `informes/t_43d3305e/evidencia/s4_tablas.txt` | filas de `#5369` (longitudes, sin texto) y tablas de 32/501 filas |
| `informes/t_43d3305e/evidencia/s5_busca.txt` | tablas del contenedor donde aparecen «Cuenca Coralina», «Isla Ensueño», «Starmie» |
| `informes/t_43d3305e/evidencia/s5b_peluches.txt` | recuento de desc y nombres ES |
| `informes/t_43d3305e/evidencia/s6_especies_assets.txt` | grupos `#1654`/`#1147`, cadena pkg→modelo→g1m→ktid→g1t de las 86 formas y censo de iconos |
| `informes/t_43d3305e/evidencia/s7_misiones.txt` | `#70`, las 18 tablas `#2412..#2429`, literales del contenedor, campos de main y kidstask con tipos |
| `informes/t_43d3305e/evidencia/verificar.txt` | `verificar.py`: **56 OK, 0 FALLO** |
| `informes/t_43d3305e/verificar.py` | comprueba las cifras clave (zonas, familias, peluches, tabla de main, `#1097`, grupos de especies, `#521`, icono Starmie, `#70`/textos, literales, kidstask, saves) |
