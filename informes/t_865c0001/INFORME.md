# Medición 3.0.0 (C10 Shinydex, cierre de `[NP]`): iconos de especie y modelo 3D de la Pokodex

Fecha: 2026-12-19. Tarjeta `t_865c0001` (cierra los dos `[NP]` de `informes/t_4f07ea2a/INFORME.md` §3 y §7).
Dump 3.0.0 **solo lectura**: `C:/games/switch2/Recompia-0.25.5/nup_dump/base/` (`LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`, 12.897 entradas; 31 `.fdata`).
Herramientas: `pokopia.fdata`, `pokopia.g1t`, `pokopia.textures` y `tools/modelos/personajes.py` del kit (solo lectura); decodificación BC con `imagecodecs`/`numpy`/`pillow` en un `.venv` CPython 3.11 **del workspace de la tarjeta** (no se añade ninguna dependencia al kit).

Referencias de formato/layout (solo hechos, sin copiar código; ambas GPL-3.0):
- PokoHex (`C:/Proyectos/dev/blocitto/launcher/pokohex/launcher.patch`, extraído de `berichan/PokoHex`): `PokoHex.Parsing/SpriteTable.cs`, `GameTexture.cs` (`Untile`), `GamePictureDumper.cs`, `AssetStore.cs`, `Data/pictures.tsv`.
- gust_stuff (`eArmada8/gust_stuff`, `g1m_export_meshes.py`): parseo de la sección `MATERIALS` de `GM1G`.

## Resumen

- **Q1 — iconos de especie: RESUELTO.** Cada icono es una tabla de sprites `texinfo` (tipo `0xF20DE437`; PokoHex `SpriteTableType`) con **un** registro de 104 B, y su textura es la entrada `g1t` (tipo `0xAFBEC60C`) **inmediatamente anterior** en el mismo `.fdata`. Hay **800 tablas `icon_poke*` con 848 sprites (842 nombres distintos)** repartidas en **4 `.fdata`**; el principal es **`0x00011c54.fdata`** (142.246.378 B, md5 `96873d0e9223054f34d6fab8db5dd1a2`), que tiene 3.602 `texinfo` + 3.919 `g1t` + **0 `g1m`**. **No hay atlas**: 1 `g1t` por icono, **BC7 256×256, 1 mip** (65.588 B descomprimidos) para `icon_poke_NNNN_dd_dd_dd` y **BC7 64×64, 1 mip** (4.148 B) para `icon_poke_uni_NNNN_dd_dd_dd`. Para Gyarados:
  - `icon_poke_0130_00_00_00` → `texinfo` `0xd8fab8d1` (entrada 1406, off `0x2423d30`, 108 B) + `g1t` `0x1969d79c` (entrada 1405, off `0x2421830`, esize 9.471 / csize 9.383 / usize 65.588), 256×256 BC7, recorte UV `0..0.6094` = **156×156**.
  - `icon_poke_uni_0130_00_00_00` → `texinfo` `0xe28fdec0` (entrada 2034, off `0x255e090`, 108 B) + `g1t` `0x41a54d0b` (entrada 2033, off `0x255d900`, esize 1.929 / csize 1.841 / usize 4.148), 64×64 BC7, recorte UV `0..0.75` = **48×48**.
  - El icono **no sale de la ktid `0xefb6f7f0`** del modelo: es un activo aparte.
  - El recorte de 156×156 del `g1t` de 3.0.0 sale **idéntico byte a byte** al PNG que PokoHex generó sobre este mismo dump (`pokohex_data/images/villagers/villager_0087.png`, sha256 de píxeles `e3b51df81d887ec5…`, diff máx 0) usando su `Untile`. **Aviso medido**: el `pokopia.textures.decode_rgba` del kit **no** reproduce ese recorte (diff máx 255, media 46,86; sale un mosaico) porque su `tile_map()` no es el orden de tiles del juego (ver §1.4).
- **Q2 — modelo 3D de la página de la Pokodex: no hay otro paquete de modelo para la forma 121.** Forma 121 → pkg 126 (`PM00130_GYARADOSU_00_00`) → **un único** objeto modelo `0x96e42e0b` → g1m `0x709613eb` en **`0x738d2a35.fdata`** off `0x12a7610` (352.200 B) → texstate `0xaf5cea0c` → ktid `0xefb6f7f0` (23 pares). Barrido de los **491.721 objetos KOD** de los 31 `.fdata`: el g1m `0x709613eb` solo lo referencia `0x96e42e0b`; la ktid `0xefb6f7f0` solo la referencia `0xaf5cea0c`; el modelo solo lo referencian dos charsets (`0x58f6a03e`, cargador idx 1961 = pkg 126, y el huérfano `0x293f8bc7` de eid `0x97485e9b` ya citado en `t_4f07ea2a`). No existe segundo pkg/g1m/ktid para Gyarados: **si la página 3D de la Pokodex pinta el modelo del juego, sale de `0x738d2a35.fdata`** (el mismo del mundo). `[NP]` que la UI lo use de verdad (no se ha trazado código de la Pokodex; en `exefs/main` solo hay la cadena `pokeDex` en el offset 24079823 y ninguna `icon_poke`). Aparte hay un **ktid huérfano** `0xb81a6e13` (6 pares, texstate `0xfc1bc4c9` que ningún objeto referencia) con 5 de los `g1t` de Gyarados + un BC4 `0xb3fb81de`; su papel `[NP]` (§2.3).
- **Q3 — semántica de slots: RESUELTO con la sección `MATERIALS` del g1m.** El g1m `0x709613eb` tiene 4 materiales que reparten los 23 slots: mat0 cuerpo (0..4), mat1 vientre (5..10), mat2 ojos (11..16), mat3 ojos duplicados (17..22, mismos `g1t` que 11..16). Los **5 DXT1 1024×1024 que repintaba `shinificar.py`** son los slots **0, 1, 4, 5, 6** = `0x68f55f96` (color cuerpo), `0x255da9c0` (capa gemela type 19), `0xb25fcecf` (emisión azul), `0xfd33cf35` (color vientre), `0xb99c195f` (capa gemela). No toca normales (slots 3, 8), oclusión BC4 (9), ojos 256×256 (11/12) ni constantes 1×1. Detalle en §3.
- **Para Shinydex: el mod tiene que tocar además `0x00011c54.fdata`** para los iconos (2 `g1t` BC7 de 1 mip: `0x1969d79c` para el icono de 156×156 y `0x41a54d0b` para el de 48×48). El modelo 3D de la página de la Pokodex **no exige nada más** si reutiliza el modelo del mundo (`0x738d2a35.fdata`, ya cubierto por el piloto), pero eso queda `[NP]` hasta verlo en ejecución. Los iconos, al reescribirlos, necesitan el **orden de tiles de PokoHex**, no el `untile` actual del kit.

## 1. Iconos de especie (Q1)

### 1.1 Formato y forma de localizarlos

`texinfo` (`0xF20DE437`, 3.602 entradas en `0x00011c54.fdata`): `u32 count` + `count × 104 B`; cada registro = **nombre ASCII de 64 B** (NUL relleno) + `u32 page` + **8 f32** = 4 esquinas `(u,v)` de la caja UV + `u32 1` (último campo). Es exactamente el `SpriteTable` de PokoHex (`SpriteTable.cs`: «u32 count, then 104-byte records of a 64-byte name, u32 page and the box's four corners as eight f32 (u, v), then u32 1»). Se midió que `4 + count*104 == len` en las **4.751** entradas `texinfo` de los 31 `.fdata` (0 que no cuadren).

La pareja con la textura no está en la tabla: **es la entrada `g1t` anterior** (`type_ktid = 0xAFBEC60C`). Medido:
- 4.744 de 4.751 `texinfo` tienen delante un `g1t` en el mismo `.fdata`.
- **800/800** tablas con sprites `icon_poke*` tienen delante un `g1t`.
- Contraste con `Data/pictures.tsv` del parche de PokoHex (2.306 filas: `catalogue` 1, `items` 1.615, `patterns` 100, `photo` 89, `reactions` 72, `villagers` 401, `paint` 18, `skills` 10): set `villagers` (**401 filas**): tabla hex presente en 3.0.0 **401/401**; `g1t` previo con el `name_hash` de la textura del TSV **401/401**; nombre de sprite en la tabla **401/401**. Fila de Gyarados: `villagers  villager_0087  D8FAB8D1  1969D79C  icon_poke_0130_00_00_00`.

Salida literal del contraste (`valida_pokohex.py`):

```
villagers: tabla en 3.0.0 401/401, g1t previo == textura TSV 401/401, sprite en la tabla 401/401
texinfo total 4751 g1t total 16332
```

### 1.2 Censo de iconos `icon_poke*` en 3.0.0

`censo_iconos.py` sobre las 31 `.fdata` (`censo_iconos.json` en el workspace):

| familia | sprites | nombres distintos | textura del `g1t` | `g1t` previo |
|---|---:|---:|---|---|
| `icon_poke_NNNN_dd_dd_dd` (base) | 401 | 398 | BC7 **256×256** ×395 ; BC7 **512×256** ×6 (especies 0025, 0143 y 0465, con y sin sufijo `_nh`) | 401/401 `0xafbec60c` |
| `icon_poke_uni_NNNN_dd_dd_dd` | 402 | 398 | BC7 **64×64** ×396 ; BC7 **128×64** ×6 (las mismas 3 especies, con y sin `_nh`) | 402/402 `0xafbec60c` |
| `icon_pokemon_type_00..18` y `_n_01..18` | 37 | 37 | BC7 2048×2048 / 256×256 | 37/37 |
| otros (`icon_poke_at_home`, `icon_poke_blank`, `icon_poke_uni_hatena`, `icon_pokemon_hatena`, 5 `icon_pokemondetail_category_*_S`) | 8 | 8 | BC7 2048×2048 ×6 / 256×256 ×2 | 8/8 |
| **total** | **848** | **842** | | **848/848** |

- Todas las tablas de icono medidas tienen `page = 0` y último `u32 = 1`. **1 `g1t` por icono** (no hay atlas de especies); 6 sprites base y 6 `uni` (especies 0025, 0143 y 0465, con y sin `_nh`) usan textura doble (512×256 / 128×64), el resto 256×256 / 64×64.
- Reparto por `.fdata` (base + `uni`): **`0x00011c54.fdata`** 316 + 317 (raíz de `motor_asset_re/KIDS_PLATFORM_OUNCE/`, 142.246.378 B, md5 `96873d0e9223054f34d6fab8db5dd1a2`); **`MountPoint_2/0x0017d6e2.fdata`** 61 + 61 (21.929.104 B, md5 `2c0f2a1e019dc25faa492814a199cf5d`); **`MountPoint_3/0x00184b41.fdata`** 23 + 23 (24.950.895 B, md5 `abb078d9d3d912e7b37db6a297ee12b9`); **`MountPoint_1/0x00176283.fdata`** 1 + 1 (2.690.742 B, md5 `ada91aac511c4185617873dc8c5b5e6b`).
- `0x00011c54.fdata`: 7.872 entradas → `g1t` 3.919, `texinfo` 3.602, tipo `0x5599aa51` 351, **`g1m` (0x563bdef1) 0**. `0x738d2a35.fdata`: 7.711 entradas → `g1t` 4.510, `ktid` 1.955, **`g1m` 394**, `mtl` 384, **`texinfo` 0**. Los dos mundos están separados.
- Números de especie base: 388 números distintos (0..1122; faltan, p. ej., 13–15, 19–22, 27–34, 56–57, 72–73, 77…); el mismo conjunto de números tiene `uni` (`base nums == uni nums True`). Nombres de forma no `00_00_00`: 20 nombres (`_nh`, `_11_`, `_12_`, `_01_`, `_00_51_00`, `_13_`), p. ej. `icon_poke_0422_11_00_00`, `icon_poke_1056_12_00_00`, `icon_poke_0194_00_51_00`.
- El `pictures.tsv` de PokoHex **no** trae ninguna fila `icon_poke_uni` (0 coincidencias): los 48×48 son invisibles para su launcher; su significado (`uni` = ¿variante reducida/secundaria?) es `[NP]`.

### 1.3 Gyarados: recorrido literal

Salida de `analiza_resumen.py` (entradas 0-based dentro de `0x00011c54.fdata`):

```
ICON icon_poke_0130_00_00_00 tabla d8fab8d1 0x00011c54.fdata idx 1406 off 0x2423d30 usize 108
     prev afbec60c 1969d79c ntab 1 page 0 uv [0.0, 0.0, 0.6094, 0.0, 0.0, 0.6094, 0.6094, 0.6094] tail 1
ICON icon_poke_uni_0130_00_00_00 tabla e28fdec0 0x00011c54.fdata idx 2034 off 0x255e090 usize 108
     prev afbec60c 41a54d0b ntab 1 page 0 uv [0.0, 0.0, 0.75, 0.0, 0.0, 0.75, 0.75, 0.75] tail 1
```

Y las cabeceras `g1t` (`busca_ktid2.py`):

```
ICON g1t 1969d79c idx 1405 off 0x2421830 esize 9471 csize 9383 usize 65588 | bc7 66 256x256 mips 1 mipsys 0x10 tile 0 flags 0x11011201 mip0 65536 chain 65536
ICON g1t 41a54d0b idx 2033 off 0x255d900 esize 1929 csize 1841 usize 4148 | bc7 66 64x64 mips 1 mipsys 0x10 tile 0 flags 0x11011201 mip0 4096 chain 4096
```

| objeto | tabla `texinfo` | `g1t` | recorte |
|---|---|---|---|
| `icon_poke_0130_00_00_00` | `name_hash 0xd8fab8d1`, idx 1406, off `0x2423d30`, 108 B | `0x1969d79c`, idx 1405, off `0x2421830`, esize 9.471 / csize 9.383 / usize 65.588, BC7 0x66, 256×256, 1 mip, `mip_sys 0x10`, `flags 0x11011201` | `round(0.6094×256)=156` → **156×156** |
| `icon_poke_uni_0130_00_00_00` | `name_hash 0xe28fdec0`, idx 2034, off `0x255e090`, 108 B | `0x41a54d0b`, idx 2033, off `0x255d900`, esize 1.929 / csize 1.841 / usize 4.148, BC7 0x66, 64×64, 1 mip, `mip_sys 0x10`, `flags 0x11011201` | `round(0.75×64)=48` → **48×48** |

### 1.4 Decodificación y verificación cruzada (y aviso sobre `pokopia/g1t.py`)

Las texturas de icono van en **orden GOB de 64 B de ancho × 8 filas** con el orden de bits que documenta PokoHex (`GameTexture.Untile` en `launcher.patch`: `inner = (x & 15) | ((y & 1) << 4) | (((y >> 1) & 1) << 5) | (((x >> 4) & 1) << 6) | (((y >> 2) & 1) << 7) | (((x >> 5) & 1) << 8)`, GOB de 512 B; `gobHeight` potencia de 2). Reimplementado en el probe (`deco_pokohex.py`), el recorte 156×156 del `g1t 0x1969d79c` (BC7 256×256, bloques 4×4) coincide con el PNG de referencia de PokoHex:

```
shapes (156, 156, 4) (156, 156, 4)
diff vs PokoHex PNG: max 0 mean 0.0000 equal True frac diff px 0.0
crop sha e3b51df81d887ec5 ref sha e3b51df81d887ec5
uni shape (64, 64, 4)
```

(`pokohex_data/images/villagers/villager_0087.png` se generó el 2026-12-19 01:50 sobre este mismo dump: `pokohex_data/source.txt` = `C:\games\switch2\Recompia-0.25.5\nup_dump/base/romfs`; es una comprobación cruzada de implementación, no una fuente independiente de píxeles). El icono `uni` decodificado y recortado (48×48) es también un Gyarados a color, distinto dibujo (más pequeño).

**Aviso medido (no se corrige aquí; fuera del alcance de la tarjeta)**: `pokopia.textures.decode_rgba` (que usa `g1t.tile_map`/`untile`, mosaico Morton 8×8 bloques de `gust_g1t.c`) **no** da el orden real de estas texturas:

```
ICON (kit decode_rgba vs PNG PokoHex):  diff ref vs crop: max 255 mean 46.8615 equal False   (sale un mosaico)
g1t 0x68f55f96 1024x1024 dxt1:         kit vs pokohex diff mean 34.86 max 205 equal False
```

O sea: para ver/editar iconos o texturas de Gyarados hay que usar el orden de PokoHex (o portarlo a `pokopia/g1t.py`). Nota: el piloto `shinificar.py` repinta por color (regla invariante a la permutación de bloques) y vuelve a codificar con el mismo `retile` del kit, así que su repintado no se rompe por esto; pero una edición espacial o una verificación visual con el kit saldrían mal. Recomendación: tarjeta aparte para alinear `tile_map()`/`untile()` con el `Untile` de PokoHex y añadir un test contra `villager_0087.png`.

Imágenes de evidencia (adjuntas a la tarjeta y en el workspace): `gyarados_base_pokohex_untile.png` (156×156, 3.0.0), `gyarados_uni_pokohex_untile.png` (48×48, 3.0.0), `sheet_texturas.png` (11 texturas decodificadas del modelo).

### 1.5 `[NP]` de iconos

- `[NP]` **qué icono pinta cada pantalla** (lista de Pokodex vs ficha vs Shinydex): no hay en el dump una tabla UI «especie → icono»; se ha casado por nombre (`icon_poke_0130` ↔ Gyarados/forma 121 vía `pictures.tsv` de PokoHex y `PM00130_GYARADOSU_00_00`). Hay dos candidatos Gyarados: 156×156 y 48×48 (`uni`). Cubrir los dos cuesta 2 `g1t`; recomendado.
- `[NP]` significado de `uni` y de `_nh` (¿variante «no hat»? ¿dos frames?) y por qué 6 sprites tienen textura 512×256 / 128×64.
- `[NP]` confirmación en ejecución (no se ha lanzado el juego).

## 2. Modelo 3D de la página de la Pokodex (Q2)

### 2.1 Cadena de la forma 121 y unicidad en todo el KOD

Cadena ya medida en `t_4f07ea2a` §2.4 (`personajes.py ruta --form 121`):

```
forma 121: DEF_MODEL_PKG=126 DEF_RES=116 run=2.50 walk=1.00
  pkg 126 -> PM00130_GYARADOSU_00_00 (hash 0xaf5f1423, indice 1961 en el cargador)
  modelo 0x96e42e0b -> g1m 0x709613eb -> texstate 0xaf5cea0c -> ktid 0xefb6f7f0 (23 pares)
  g1m: 0x738d2a35.fdata off 0x12a7610 usize 352200
  ktid: 0x738d2a35.fdata off 0x12da1c0 usize 184
```

Barrido de los 491.721 objetos KOD (`busca_refs.py`, `busca_gemelo.py`, `busca_ktid2.py`): referencias a cada eslabón de Gyarados en **todo** el kidsobjdb de los 31 `.fdata`:

| valor buscado | referencias | quién referencia |
|---|---:|---|
| g1m `0x709613eb` | 1 | objeto modelo `0x96e42e0b` (tipo `0xd40b3c8f`) |
| objeto modelo `0x96e42e0b` | 2 | charset `0x58f6a03e` (eid `0x2082ad97`, 106 props; vía cargador idx 1961 = pkg 126) y charset `0x293f8bc7` (eid `0x97485e9b`, 81 props, **sin padre** en el cargador; ya citado en `t_4f07ea2a` §2.3) |
| texstate `0xaf5cea0c` | 1 | objeto modelo `0x96e42e0b` (prop `0xf92c5190` = `kth("TexturesRenderStateObjectHash")`) |
| ktid `0xefb6f7f0` | 1 | texstate `0xaf5cea0c` (prop `0x7a1e1ef8` = `kth("TextureBindTableCSVFileResourceHash")`) |
| g1t `0x68f55f96` (slot 0) | 2 | texobj `0x473f47db` (ktid `0xefb6f7f0`, slot 0) y texobj `0x1910d19d` (ktid huérfano `0xb81a6e13`, slot 0; §2.3) |
| hash paquete `0xaf5f1423` | 1 | cargador `0x61ad16cf` (índice 1961) |

Tabla de nombres de paquete (#521, 1.024 filas): **una sola** fila con `GYARADOS`/`0130`: `126 → PM00130_GYARADOSU_00_00`. Tabla de definiciones (#1147): la fila 121 solo lleva `DEF_MODEL_PKG=126` en `+0xD4` y `DEF_RES=116` en `+0xE6`/`+0xDA` (ningún otro campo = 126/116; no hay segunda columna de modelo). No hay, por tanto, segundo paquete/modelo para 121 en los datos.

### 2.2 Separación de bundles

`0x738d2a35.fdata` (modelos; 394 g1m, 4.510 g1t, 1.955 ktid, 0 `texinfo`) vs `0x00011c54.fdata` (iconos; 3.919 g1t, 3.602 `texinfo`, 0 g1m). El modelo de Gyarados y sus 23 `g1t` viven en el primero (21 filas; las otras 2, slots 15 y 21 = `r32f` 1×1 compartido `0xfdee9ff5`, en `0x05d525ae.fdata`). Los iconos viven en el segundo (y en los MountPoint para otras especies).

### 2.3 Hallazgo: `ktid` huérfano `0xb81a6e13` (6 slots) y su texstate `0xfc1bc4c9`

Buscando «otro paquete» apareció un segundo kit de texturas sobre el cuerpo de Gyarados:

```
ktid b81a6e13 in 0x738d2a35.fdata (entry off 0x12035470, 6 pares):
  slot 0 0x1910d19d g1t 68f55f96 dxt1 1024x1024  (= slot 0 del cuerpo)
  slot 1 0xb262bdc4 g1t b25fcecf dxt1 1024x1024  (= slot 4, emisión)
  slot 2 0x8e7666cf g1t a11f03a4 bc5  1024x1024  (= slot 3, normal cuerpo)
  slot 3 0x9847ba55 g1t b3fb81de bc4  1024x1024  (nuevo; media 237.5, distinto de 0x4839f17d)
  slot 4 0xbc2d7333 g1t 255da9c0 dxt1 1024x1024  (= slot 1, gemelo type 19)
  slot 5 0xf41e4e52 g1t ff13f726 rgba32f 1x1    (= slot 2, gris 0.5)
```

Su texstate `0xfc1bc4c9` (eid `0xd956e4a2`) **no lo referencia ningún objeto KOD** (0 referencias a `0xfc1bc4c9` y ninguna a `0xb81a6e13` salvo el propio texstate). No tiene `g1m` asociado medible. `[NP]` para qué lo usa el juego (¿copia para otro modo/vista, resto de build?); no se puede afirmar que sea el de la Pokodex. Lo medible es que **no hay otro g1m ni otro modelo** para 121.

### 2.4 Conclusión de Q2

- Único modelo 3D de Gyarados en el dump: g1m `0x709613eb` en **`0x738d2a35.fdata`** + ktid `0xefb6f7f0` (23 `g1t`). Si la página 3D de la Pokodex enseña el modelo del juego, **sale del mismo bundle que ya sustituye el piloto `shinydex-gyarados`**; no hace falta un tercer `.fdata` de modelo.
- `[NP]` la parte de UI: no se ha trazado en `exefs/main` qué pantalla pide el modelo; en `main` solo aparece `pokeDex` (cadena suelta, offset 24079823) y no aparece `icon_poke`. Tampoco se ha ejecutado el juego. `[NP]` qué hace el ktid huérfano `0xb81a6e13`.

## 3. Semántica de slots del modelo (Q3)

### 3.1 `MATERIALS` del `GM1G` (layout de gust_stuff)

`g1m_export_meshes.py` (eArmada8/gust_stuff, GPL-3.0) parsea la sección `MATERIALS` (`0x00010002`) así: por cada material, `4×u32 (unknown1, textureCount, unknown2, unknown3)` y luego `textureCount × 6×u16 (id, layer, type, subtype, tilemodex, tilemodey)`. Aplicado al g1m `0x709613eb` (`analiza_chunks.py` / `tabla_slots.py`): 352 B parseados = 352 B de la sección (`MATERIALS parsed bytes 352 section size 352`), 4 materiales (`count 4`):

| material | texturas | `(id, type, subtype)` | submeshes que lo usan |
|---:|---:|---|---|
| 0 | 5 | (0,1,1) (4,2,59) (3,3,8) (1,19,0) (2,73,0) | 0 y 2 (184 v / 2.566 v) |
| 1 | 6 | (5,1,1) (10,2,59) (8,3,8) (9,5,5) (6,19,0) (7,73,0) | 1 y 5 (1.365 v / 142 v) |
| 2 | 6 | (11,1,1) (16,2,59) (14,3,8) (15,5,5) (12,19,0) (13,73,0) | 3 (46 v, 222 idx) |
| 3 | 6 | (17,1,1) (22,2,59) (20,3,8) (21,5,5) (18,19,0) (19,73,0) | 4 (46 v, 222 idx) |

(SUBMESH: 6 submeshes con `material_index/shader_index` = 0,1,0,2,3,1; `layer=0` y `tilemodex=tilemodey=4` en las 23 texturas). El campo `id` de cada textura del material es el **slot de la ktid** (0..22): los 4 materiales suman las 23 filas de `0xefb6f7f0` sin repetir ni faltar.

### 3.2 Tabla de slots: tipo declarado + contenido decodificado

Lectura semántica: los tipos `1/2/3/5` son los que gust_stuff documenta para sus juegos (1 color, 2 emisivo, 3 normal, 5 oclusión) y aquí casan con el formato y el contenido; `19` y `73` y los subtipos no están documentados → su nombre es `[NP]`. Contenido decodificado con `Untile` de PokoHex + `imagecodecs` (`deco_slots.py`; medias RGB en `sheet_texturas.png`).

| slot | mat | tipo/sub | `g1t` | formato / dims | contenido medido | lectura |
|---:|---:|---|---|---|---|---|
| 0 | 0 | 1/1 | `0x68f55f96` | dxt1 1024² 9 mip | cuerpo azul/cian (media RGB 125.8,175.3,200.1) | **color cuerpo** |
| 1 | 0 | 19/0 | `0x255da9c0` | dxt1 1024² 9 mip | casi igual a slot 0 (3,24 % de píxeles difieren) | capa de color gemela `[NP nombre]` |
| 2 | 0 | 73/0 | `0xff13f726` | rgba32f 1×1 | constante (0.502, 0.502, 0.502, 1.0) | gris constante |
| 3 | 0 | 3/8 | `0xa11f03a4` | bc5 1024² 9 mip | mapa normal (2 canales, media 127.4/127.5) | **normal cuerpo** |
| 4 | 0 | 2/59 | `0xb25fcecf` | dxt1 1024² 9 mip | azul eléctrico sobre negro (media RGB 6.3,103.3,238.1) | **emisión** (¿brillo/ojos?) |
| 5 | 1 | 1/1 | `0xfd33cf35` | dxt1 1024² 9 mip | cian + amarillo pálido (media 120.5,194.5,194.9) | **color vientre/panza** |
| 6 | 1 | 19/0 | `0xb99c195f` | dxt1 1024² 9 mip | casi igual a slot 5 (3,42 % difieren) | capa de color gemela `[NP nombre]` |
| 7 | 1 | 73/0 | `0xff13f726` | rgba32f 1×1 | igual a slot 2 | gris constante |
| 8 | 1 | 3/8 | `0x355d7343` | bc5 1024² 9 mip | mapa normal (media 126.9/127.0) | **normal vientre** |
| 9 | 1 | 5/5 | `0x4839f17d` | bc4 1024² 9 mip | máscara 1 canal, casi blanca (media 242.4, 105..255) | **oclusión/AO** `[NP nombre exacto]` |
| 10 | 1 | 2/59 | `0x469e3e6e` | rgba32f 1×1 | constante (0.0264, 0.0264, 0.0264, 0.312) | emisión casi negra constante |
| 11 | 2 | 1/1 | `0xe49f318e` | dxt1 256² 7 mip | ojo: banda gris + iris rojo/magenta y pupila negra (media 219.7,210.7,214.1) | **color ojos** |
| 12 | 2 | 19/0 | `0x5e4ffa24` | dxt1 256² 7 mip | **idéntico píxel a píxel** a slot 11 (diff 0) | gemela de ojos |
| 13 | 2 | 73/0 | `0xff13f726` | rgba32f 1×1 | gris constante | gris constante |
| 14 | 2 | 3/8 | `0x51c9d3c0` | bc5 256² 7 mip | normal suave (media 119.9/133.7) | **normal ojos** |
| 15 | 2 | 5/5 | `0xfdee9ff5` | r32f 1×1 | constante 1.0 (`0x05d525ae.fdata`) | oclusión constante |
| 16 | 2 | 2/59 | `0x3948b442` | rgba32f 1×1 | constante (0.0255, 0.0255, 0.0255, 0.0) | emisión constante |
| 17 | 3 | 1/1 | `0xe49f318e` | dxt1 256² | = slot 11 (mismo `name_hash`) | color ojos (2º material) |
| 18 | 3 | 19/0 | `0x5e4ffa24` | dxt1 256² | = slot 12 | gemela ojos |
| 19 | 3 | 73/0 | `0xff13f726` | rgba32f 1×1 | = slot 13 | gris constante |
| 20 | 3 | 3/8 | `0x51c9d3c0` | bc5 256² | = slot 14 | normal ojos |
| 21 | 3 | 5/5 | `0xfdee9ff5` | r32f 1×1 | = slot 15 | oclusión constante |
| 22 | 3 | 2/59 | `0x3948b442` | rgba32f 1×1 | = slot 16 | emisión constante |

Comprobación de gemelos (`analiza_resumen.py`):

```
twins 68f55f96 vs 255da9c0: equal False, frac diff 0.0324 mean diff 0.069 max 65
twins fd33cf35 vs b99c195f: equal False, frac diff 0.0342 mean diff 0.114 max 66
twins e49f318e vs 5e4ffa24: equal True, frac diff 0.0000 mean diff 0.000 max 0
```

### 3.3 Qué repintaba el piloto y qué queda fuera

`tools/modelos/shinificar.py` (docstring, líneas 26–28) repinta los **5 `g1t` DXT1 1024×1024 distintos**: slots **0, 1, 4, 5, 6** → `0x68f55f96`, `0x255da9c0`, `0xb25fcecf`, `0xfd33cf35`, `0xb99c195f`. Con la tabla 3.2 eso es: color cuerpo (0), gemela type 19 (1), emisión (4), color vientre (5), gemela (6). **No toca**:
- normales BC5 1024²: slots 3 (`0xa11f03a4`) y 8 (`0x355d7343`), oclusión BC4 1024²: slot 9 (`0x4839f17d`);
- ojos 256×256: slots 11/12 = 17/18 (`0xe49f318e`, `0x5e4ffa24`) y su normal 14/20 (`0x51c9d3c0`);
- constantes 1×1: slots 2/7/13/19 (`0xff13f726`), 10 (`0x469e3e6e`), 15/21 (`0xfdee9ff5`), 16/22 (`0x3948b442`).

Consecuencias medibles: un Gyarados shiny (cuerpo rojo) se consigue con los 5 repintados; si además hay que cambiar el color de ojos, faltaría repintar `0xe49f318e` (y opcionalmente su gemela `0x5e4ffa24`); las normales y la máscara no llevan color. `[NP]` semántica exacta de `type 19`, `type 73` y de los `subtype` (59, 8, 5); `[NP]` validación en motor de qué slot es «albedo» (la lectura es por tipo declarado + contenido decodificado).

## 4. Para Shinydex: qué tiene que tocar el mod

1. **Iconos (obligatorio si la Pokodex debe enseñar a Gyarados shiny)**: añadir al pkmod un overlay de **`0x00011c54.fdata`** (bundle de iconos, 142.246.378 B, `motor_asset_re/KIDS_PLATFORM_OUNCE/`) con los dos `g1t` de Gyarados repintados:
   - `0x1969d79c` (opposite a `texinfo 0xd8fab8d1`, `icon_poke_0130_00_00_00`): BC7 256×256, **1 mip**, 65.588 B descompuestos; el icono está en el recorte `(0,0)-(156,156)`.
   - `0x41a54d0b` (opuesto a `texinfo 0xe28fdec0`, `icon_poke_uni_0130_00_00_00`): BC7 64×64, **1 mip**, 4.148 B descompuestos; recorte `(0,0)-(48,48)`.
   Es necesario porque los iconos **no** salen de `0x738d2a35.fdata`. Son 2 entradas (no hace falta tocar las demás tablas de iconos; cada especie tiene su `g1t` propio). Se reescriben con la misma maquinaria de ranura/`inject(route="slot")` del piloto, conservando cabecera G1T y tamaño de payload; al volver a codificar BC7, usar el `Untile`/retile de PokoHex (§1.4).
2. **Modelo 3D de la página de la Pokodex**: no hace falta tocar nada más **si** usa el modelo del mundo — único g1m/ktid/objetos para 121 en el dump: `0x738d2a35.fdata` (g1m `0x709613eb` + ktid `0xefb6f7f0`, ya cubierto por el piloto). `[NP]` confirmar en ejecución que la página 3D bebe de ese modelo; si no, el siguiente sitio a mirar es el ktid huérfano `0xb81a6e13`/texstate `0xfc1bc4c9` (§2.3), que no tiene modelo KOD asociado.
3. **Color**: los 5 `g1t` DXT1 1024² que ya repinta `shinificar.py` (slots 0,1,4,5,6) son color cuerpo, gemela, emisión y color vientre + gemela; no incluyen ojos (11/12/17/18, 256²) ni normales/oclusión.

## 5. Reproducir

Dump solo lectura; los probes están en el workspace de la tarjeta (`...\kanban\boards\pokopia-mods\workspaces\t_865c0001\`; no entran al kit) y usan `.venv` propio (CPython 3.11.15, numpy 2.4.6, imagecodecs 2026.3.6, pillow 13.0.0):

```
cd <workspace t_865c0001>
.venv/Scripts/python.exe analiza_iconos.py      # barrido 31 fdata: 4751 texinfo, 842 nombres icon_poke, hits Gyarados
.venv/Scripts/python.exe valida_pokohex.py      # contraste pictures.tsv -> 3.0.0: 401/401 en tabla, g1t y sprite
.venv/Scripts/python.exe censo_iconos.py        # censo por familia/fichero/dims + censo_iconos.json
.venv/Scripts/python.exe analiza_resumen.py     # las dos tablas de 0130, conteos de familias, gemelos
.venv/Scripts/python.exe deco_pokohex.py        # Untile PokoHex + BC7: recorte 156 == PNG de PokoHex (diff 0)
.venv/Scripts/python.exe deco_compare.py        # kit decode_rgba vs Untile PokoHex en 0x68f55f96 (media 34.86)
.venv/Scripts/python.exe tabla_slots.py         # MATERIALS (gust_stuff) + ktid + texobjs -> slots.json
.venv/Scripts/python.exe analiza_chunks.py      # secciones GM1G, MATERIALS, SHADER_PARAMS, SUBMESH del g1m
.venv/Scripts/python.exe deco_slots.py          # decodifica los 11 g1t distintos y hoja sheet_texturas.png
.venv/Scripts/python.exe busca_refs.py          # 491.721 objetos KOD: referencias a la cadena de Gyarados
.venv/Scripts/python.exe busca_ktid2.py         # 2º ktid b81a6e13 + cabeceras de los g1t de icono
.venv/Scripts/python.exe busca_texstate2.py     # refs al texstate/ktid huérfanos + BC4 b3fb81de
```

## 6. Solo lectura y límites

- No se ha escrito en el dump (`nup_dump`), ni en el save, ni en `C:/games/switch2/Recompia-0.25.5/mods/`; no se ha lanzado ni tocado Recompia/juego; `ESTADO.md`, `docs/*`, `LECCIONES.md`, `PRUEBAS-DE-EDU.md`, `CANON.md` y `hermes-transicion` del kit quedan intactos. El árbol de trabajo del kit ya traía cambios sin commitear de tarjetas anteriores (35 entradas de `git status`, con mtime anterior a esta sesión; no tocadas aquí); lo único añadido por esta tarjeta es este `informes/t_865c0001/INFORME.md`; sin commit ni push. Las dependencias de decodificación viven en `.venv` del workspace de la tarjeta, no en el kit.
- `[NP]`: pantalla/pantallas que usan cada icono (156 vs 48) y su confirmación en ejecución; significado de `uni`, `_nh` y de los sprites de textura doble; código de UI de la Pokodex (en `main` solo `pokeDex` en el offset 24079823; ninguna cadena `icon_poke`); papel del ktid huérfano `0xb81a6e13`/texstate `0xfc1bc4c9`; semántica exacta de los tipos 19/73 y subtipos 59/8/5 (solo el tipo 1/2/3/5 tiene nombre documentado en gust_stuff); papel real de cada slot en el shader (validado por tipo declarado + contenido, no en motor).
- Hallazgo colateral no corregido (fuera de alcance): `pokopia.g1t.tile_map()`/`untile()` y `pokopia.textures.decode_rgba` no reproducen el orden de tiles del juego en las texturas medidas (icono BC7 256² y DXT1 1024² `0x68f55f96`); PokoHex sí (diff 0 contra su PNG). Recomendación: tarjeta aparte para corregirlo en el kit con test de regresión contra `villager_0087.png`.
