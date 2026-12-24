# Lote P — `EditMap` sobre la rejilla de un `STGDATnn` (portado a la base 3.0.0)

**Tarjeta:** `t_739db6cb` · **Fecha:** 2026-12-20 · **Módulos:** `pokopia/save/mapgrid.py`,
`pokopia/mod/editmap_save.py`, `pokopia/cli.py` (`save edit-map`), `pokopia/mod/manifest.py`
(`Mod.grid_maps`), `pokopia/mod/area_edit.py` (deja pasar `Target` cadena), `pokopia/mod/apply.py`
(nota en `notes`).
**Origen del port:** `C:/Proyectos/dev/pokopia-tools`, rama `paridad/p-cp`:
`mapgrid.py` (264 l.), `editmap_save.py` (561 l.), `SPEC-EDITMAP-P.md` (137 l.) y
`tests/test_paridad_p_editmap_grid.py` (331 l.). La rama `p-cp` estaba escrita contra 2.0.1a
(`#40..#44`, tabla `#983`); aquí se adapta al contrato actual del kit (base activa, `bases.py`,
`paths.guard_writable`, `writer.is_live_save`, `Report`) y se mide la base 3.0.0.

## 1. Qué es `[[edit_map]]` y por qué hay dos lotes

Content Patcher 2.9.0 define `EditMap` con tres piezas: `MapProperties`, áreas
(`FromArea`/`ToArea` + `PatchMode`) y `MapTiles`. Pokopia no tiene tilesheets 2D: tiene una
rejilla voxel 2048×128×2048 en cada `STGDATnn.BIN` del save. En el kit conviven dos lectores del
mismo nombre de sección, separados por el tipo de `target`:

| `target` | lote | dónde actúa | lo aplica |
|---|---|---|---|
| entero (`44`, `#1097`…) + `properties[]` | K (`area_edit.py`) | tabla del **contenedor** | `pkp mod apply`, `pkp mod compile` |
| cadena `"STGDAT01".."STGDAT12"` | P (`editmap_save.py`) | zona del **save**, sobre copia | `pkp save edit-map` |

`mod apply` evalúa `when`, ignora los bloques P y lo dice en `notes`
(`apply.py:954-958`); `mod compile`/`mod pack` no llevan edición de save (un `.pkmod` solo lleva
contenido de contenedor). `FromArea`/`ToArea`/`PatchMode` sobre un `target` numérico se siguen
rechazando al cargar como antes (lote K solo tiene `properties[]`).

## 2. Geometría medida en 3.0.0 (mismas constantes que 2.0.1a)

Fuentes citadas: `cycalo/Pokopia-Editor` (`pokopia_island.py`, `tools/extract_block_table.py`,
GPL-3.0) y `berichan/PokoHex` (`StageSave.cs`, `GameMapDumper.cs`, `MapPartInfo.cs`, GPL-3.0).
Medición: dump 3.0.0 (`Recompia-0.25.5/nup_dump/base/romfs`, `LD_C0_R.BIN` md5
`13b92e73…`, `LI_C0_R.IDX` md5 `4b20a316…`) y save 3.0.0 (`G00/STGDAT01..03`, `B00/STGDAT01`).
Evidencia: `evidencia/geometria_zonas.txt`, `evidencia/geometria_cobertura.txt`.

* Fichero `<save>/<page>/STGDATnn.BIN`: cabecera `0x124` B (`magic 0x31227687`, versión
  `0x0300018b`, longitud declarada en `+0x10`), cuerpo zlib de **138.411.448 B**
  (`0x83FFDB8`), cola de 16 B tras el cuerpo (se conserva). Releído con las constantes de
  2.0.1a; el tamaño comprimido varía (p. ej. 3.598.478 B declarados en `STGDAT02` G00).
* Payload: `CHUNK_MAP = 0x58571B` (64×64 u16, `0xFFFF` = chunk libre; índice
  `(z>>5)*64 + (x>>5)`), `CHUNK_COUNT = 0x58771B` (i32), `PART_COUNT = 0x58771F` (i32),
  rejilla en `GRID = 0x23FFEDC`. Slot = valor del mapa de chunks; `0x60000` B por slot
  (`0x20000` celdas × 3 B).
* Celda: `GRID + (slot*0x20000 + ((y<<10) | ((z&31)<<5) | (x&31))) * 3`; `x,z ∈ 0..2047`,
  `y ∈ 0..127`; 3 B little-endian: bits 0..10 = id de bloque, bits 11..23 = flags; `0` = aire,
  `2047` = centinela de objeto (nunca destino).
* `grid_md5` = md5 de `payload[GRID : GRID + chunks_asignados*0x60000]`.
* Zonas medidas (save 3.0.0):

| zona | fichero | chunks | partes | celdas | no-cero | ids (sin centinela) |
|---|---|---|---|---|---|---|
| G00 `STGDAT01.BIN` | 3.455.206 B | 164 | 5.049 | 21.495.808 | 5.298.012 | 102 |
| G00 `STGDAT02.BIN` | 3.568.478 B | 178 | 7.004 | 23.330.816 | 5.963.909 | 106 |
| G00 `STGDAT03.BIN` | 3.690.203 B | 158 | 4.535 | 20.709.376 | 8.451.797 | 90 |
| B00 `STGDAT01.BIN` | 3.452.727 B | 164 | 5.027 | 21.495.808 | 5.279.575 | 103 |

* Catálogo de bloques destino: en 3.0.0 la tabla de items es `#1097` (6000×56 B, versión 3);
  la regla medida es **todo `u16` en `+12` con valor 1..2046** (la fila encogió 12 B y ya no
  tiene el byte `group` de `#983`): **1.454 ids**. Cubre 169 de los **180** bloques no centinela
  vistos en las cuatro zonas; faltan 11 (1232, 1246, 1424, 1582, 1602, 2016, 2019, 2026, 2027,
  2030, 2033) y se rechazan como destino. En 2.0.1a se conserva la regla de `#983`
  (`kind`/`sort`/`group +58`, desempate `(sort, item)`, 235 ids).
* Catálogo de piezas (`PartCatalog`): 3.0.0 lee `#44` piezas (4096×84 B), `#45` variaciones
  (4096×16 B, v3), `#46` dimensiones (255 filas de 4 B), `#48` aspecto (4096×100 B) — 2.163
  entradas con pieza no vacía. 2.0.1a lee `#40` (4096×80), `#41`, `#42`, `#44`.
  Variación → `partId` u16 `+4` de `#45` → item u16 `+6` de `#44` → `shape` u8 en
  `+0x5B` de `#48` → `(w,h,d)` = primeros 3 B de la fila `shape` de `#46` (0 → 1). El flag
  de mobiliario (`soft`) solo se calcula en 2.0.1a; en 3.0.0 queda `False` (sin verificar).
  `bounds(variation,x,y,z,direction)` = `MapPartInfo.GetBounds` (4 direcciones).

## 3. Operaciones (`[[edit_map]]` con `target` cadena)

* `expectgridmd5` opcional: si no coincide con el `grid_md5` actual, no se escribe nada.
* `[[edit_map.mapproperties]]`: `name` ∈ `PartCount`, `ChunkCount`; `expect` = i32 actual,
  `value` = nuevo. `ChunkCount` es solo lectura: `value` debe igualar los chunks asignados.
  `PartCount` admite 1..`0xC8000`. `actual != expect` → rechazo antes de escribir.
* `[[edit_map.maptiles]]`, tres formas excluyentes:
  * celda: `x,y,z,block[,flags[,expect]]`. `block` en el catálogo (`2047` prohibido);
    `expect` (si está) compara `valor & 0x7FF` antes de escribir; se escribe
    `block | (flags<<11)`.
  * copia: `fromarea`/`toarea` (mismo tamaño, `x,z≤2047`, `y≤127`, lados ≤32),
    `patchmode` = `Replace` o `ReplaceByLayer` (omite celdas de origen con bloque 0),
    `expect` opcional sobre la celda destino (bajo 11 bits), `fromzone` opcional
    (`STGDATnn`, misma página). Lee el buffer **ya editado** (encadenado en orden, como CP).
  * huella de pieza: `variation,x,y,z,direction,block[,expect]`; valida la variación en el
    catálogo de piezas y escribe la caja de `bounds()` solo sobre celdas de aire o centinela
    2047 (si pisa un bloque existente, rechaza). **No crea registro de objeto** (el pool de
    objetos no se toca a ciegas).
* La rejilla no se redimensiona (las áreas son de igual tamaño y la rejilla fija): no hay
  operación de redimensionar; no se crean objetos ni se edita el pool `PartPool`/`Points`.

## 4. Escritura segura

`write_zone(zone, payload_nuevo, destino, dry_run=True, level=1, memlevel=8)`:

1. `paths.guard_writable(destino)` y `writer.is_live_save(destino)` → `SaveReadOnlyError` si
   cae dentro del save configurado (`PKP_SAVE`) o árboles protegidos. **No hay
   `--allow-live-save`** en `save edit-map`.
2. `build_zone_raw` re-comprime el payload con zlib (nivel 1, memLevel 8, estrategia default;
   los mismos parámetros del juego), actualiza `+0x10` y conserva cabecera y cola.
3. `roundtrip_ok` = descomprimir lo reconstruido da exactamente el payload pedido; si no,
   `GridError` sin escribir.
4. En `--yes`: copia de seguridad en `PKP_BACKUP_DIR` (o `build/backups`) + manifiesto
   `<backup>.json` (`md5_before/after`, `grid_md5_before/after`, `roundtrip_ok`, `undo`),
   y la línea `pkp save undo <backup> --yes`. `save undo` solo restaura si el fichero actual
   sigue siendo el que dejó la escritura (si no, `safe_to_undo=false`).

## 5. Límites (honestos)

* Un `.pkmod` no lleva ediciones de save: `pkp mod pack` rechaza un mod sin contenido de
  contenedor. El `.pkmod` de la demo se empaqueta con `_zip_determinista` (ZIP determinista con
  `mod.toml`) y **solo sirve con `pkp save edit-map --mod <fichero>.pkmod`**; en Modtopia sería
  inerte. La vía normal es `--mod <carpeta>` o el `.pkmod`.
* La rejilla no se redimensiona; no se crean objetos ni se edita el pool `PartPool`/`Points`.
* El efecto en juego de cambiar `PartCount` no está medido: la demo lo usa como identidad.
* La semántica del flag `soft` en 3.0.0 no está verificada (se deja `False`).
* `pkp save edit-map` requiere un contenedor con las tablas de la base (`--container` o
  `PKP_ROMFS`) para los catálogos de bloques y piezas.
* Sin dependencias nuevas: solo stdlib (`zlib`, `struct`, `hashlib`, `json`, `re`).
* No hay validación online; la validación es `pkp mod validate` (sin `ExpectGridMd5`/expect de
  celdas, que se comprueban al abrir la zona en `save edit-map`).
