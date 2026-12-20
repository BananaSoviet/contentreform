# Medición 3.0.0 (C10 Shinydex): forma → definición → paquete → g1m → ktid → g1t → fdata

Fecha: 2026-12-19. Tarjeta `t_4f07ea2a`. Dump 3.0.0 **solo lectura**:
`C:/games/switch2/Recompia-0.25.5/nup_dump/base/` (`LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`, 12.897 entradas; 31 `.fdata`).
Herramienta (solo lectura, stdlib + `pokopia.fdata`/`pokopia.g1t`): `tools/modelos/personajes.py` (subcomandos `formas`, `ruta`, `cadena`, `cuenta`).
Referencia de layout y de formato KOD: `cycalo/Pokopia-Editor` @ `f2bcb97` (`recompia/play-as-pokemon/src/layout.h`, `forms.h`, `pokopia_models.py`; GPL-3.0). Aquí solo se usan los hechos: offsets, nombres de propiedad y el hash 31-base; no se ha copiado código.

## Resumen

- **Q1 — sí está en el dump, y ahora también el número de tabla.** La tabla de definiciones es la entrada de contenedor **#1147** en 3.0.0 (`count=1001`, `version=3`, `stride=296`, 296.360 B; #1030/stride 280 en 2.0.1a). Es la tabla de BD **#0x111** (`DEF_TABLE` en `layout.h`): método 9 de su vtable (`vtB+0x58` = `0xbd34bc`) devuelve `0x47b` = 1147. El mismo mecanismo da la tabla de nombres de paquete: **#0x55** → método 9 (`vtB+0x58` = `0xbbb02c`) devuelve `0x209` = **521**.
- **Q2 — cadena completa, con Gyarados de punta a punta.** Forma 121 → fila 121 de #1147 (`DEF_MODEL_PKG=126`, `DEF_RES=116`) → fila 126 de la tabla de nombres de paquete (#521) = `PM00130_GYARADOSU_00_00` → `kth=0xaf5f1423` → índice 1961 del cargador de personajes (objeto KOD `0x61ad16cf`, eid `0x6d011726`, 2267 nombres) → `0xd186ceeb 0x294e5f8c` → `0xc4b9b28d 0x58f6a03e` → modelo `0xd40b3c8f 0x96e42e0b` → g1m `0x709613eb` → texstate `0xaf5cea0c` → ktid `0xefb6f7f0` (23 pares) → **23 filas g1t** con archivo/offset/tamaño/dimensiones/mips/BC (sección 2.4).
- **Q3 — el bundle de personajes en 3.0.0 es `0x738d2a35.fdata`.** `0xc067728d.fdata` y `0x3c408137.fdata` (los dos que sustituían los skins 2.0.1a) **no existen** en 3.0.0 ni como fichero ni como `name_hash` de entrada; los 11 hashes distintos verificados de esos bundles están en `0x738d2a35.fdata` con los mismos tamaños. Los 23 pares de Gyarados: 21 filas en `0x738d2a35.fdata` y 2 filas (g1t compartido 1×1 r32f `0xfdee9ff5`) en `0x05d525ae.fdata`; 15 g1t distintos por repeticiones. `[NP]` qué `.fdata` guarda los iconos de Pokodex y el modelo de la página de la Pokodex.
- **Q4 — cifras 3.0.0:** 85.189 entradas `.fdata`; **g1m 3.633**, **g1t 16.332**, **ktid 6.297**, kidsobjdb 4.894 (643.288 objetos KOD, 385 tipos; 3.733 objetos modelo `0xd40b3c8f`; 47.968 objetos textura `0xff7dbfd4`; 9.854 texstate `0x3059b9c3`). Del catálogo de *Play as Pokemon* (411 formas): **406** con objeto modelo, **374** con ≥1 `g1t` en `.fdata` (403 modelos distintos); 32 con modelo y 0 `g1t`; 5 sin objeto modelo (atrezzo: dron de cámara, bandera Ditto, Master Ball y las dos torres Rocket).

## 1. Tabla de definiciones de personaje

### Dónde, geometría y número de tabla

`python tools/modelos/personajes.py formas --romfs <romfs> --form 1 --form 2 --form 121 --form 292 --form 438`

```
tabla de definiciones: entrada contenedor #1147, count 1001, version 3, stride 296 (3.0.0)
  forma    1: DEF_MODEL_PKG=1     DEF_RES=1     run=3.50 walk=1.00
  forma    2: DEF_MODEL_PKG=10    DEF_RES=2     run=3.00 walk=1.20
  forma  121: DEF_MODEL_PKG=126   DEF_RES=116   run=2.50 walk=1.00
  forma  292: DEF_MODEL_PKG=307   DEF_RES=285   run=3.00 walk=0.80
  forma  438: DEF_MODEL_PKG=517   DEF_RES=408   run=2.50 walk=0.70
```

`tabla_definiciones()` la localiza por geometría (cabecera `u32 1001 | u32 3 | 56 B a cero`, `(len-64) % 1001 == 0`, stride 296 o 280): única en cada dump (#1147 en 3.0.0; #1030 en 2.0.1a).

Cómo se numera (lo que quedaba `[NP]` en la primera versión de este informe): cada tabla de BD de 3.0.0 es una clase con constructor (`fnB`) y vtable (`vtB`) propios; **el método 9 de la vtable (`vtB+0x58`, con el primer método en `vtB+0x10`) devuelve el número de entrada de contenedor**. Medido en `main` 3.0.0:

| tabla BD | constructor `fnB` / `vtB` | método 9 (`vtB+0x58`) | constante | entrada contenedor |
|---|---|---|---|---|
| `0x111` (`DEF_TABLE`) | `0xbd3370` / `0x340b490` | `0xbd34bc` | `0x47b` | **1147** |
| `0x55` (nombres de paquete) | `0xbbaee0` / `0x3400a30` | `0xbbb02c` | `0x209` | **521** |

```
00bd34bc: mov      w0, #0x47b
00bd34c0: ret
00bbb02c: mov      w0, #0x209
00bbb030: ret
```

Estructura por fila (offsets de `ref/pap_layout.h`, líneas 40–46):

| campo | 3.0.0 (stride 296) | 2.0.1a (stride 280) | tipo | fila 1 | fila 121 (Gyarados) |
|---|---|---|---|---|---|
| `DEF_MODEL_PKG` | +0xD4 | +0xC6 | u16 | 1 | 126 |
| `DEF_RES` | +0xE6 | +0xD8 | u16 | 1 | 116 |
| velocidad de carrera `[NP nombre exacto]` | +0x8C | +0x80 | f32 | 3.50 | 2.50 |
| velocidad de andar `[NP nombre exacto]` | +0xB8 | +0xAC | f32 | 1.00 | 1.00 |

Verificación cruzada 2.0.1a (misma herramienta sobre la tabla #1030): stride 280; forma 1 → pkg 1 / res 1; forma 2 → 10 / 2; forma 121 → 126 / 116; forma 292 → 307 / 285; run/walk idénticos. Desplazamiento 2.0.1a→3.0.0: +0x0E en ambos campos.

Contraste con el catálogo: `ref/pap_forms.h` declara `POKEMON_COUNT 398`, `FORM_COUNT 411`, `FORM(121, "Gyarados", 8, 2)`, `FORM(2, "Pikachu", …)`, `FORM(292, "Cramorant", …)`, `NEW_300(438, "Alcremie", …)`.

`[NP]` semántica de otras columnas (`+0xDA`, `+0xDC`, `+0x104`). `[NP]` validación «de campo»: no se ha ejecutado el juego con la tabla parcheada; la evidencia es estructural + el código.

## 2. Cadena hasta la textura

### 2.1 Código que enlaza paquete → cargador (main 3.0.0)

`0x98d4a0` es `FN_PKG_REQ` (layout de *Play as Pokemon*): recibe `(mgr, w1=pkg)`, exige `1 ≤ pkg ≤ 0x3fe`, elige la tabla **#0x55** de la BD (`ldr w9,[x8,#0x2e50]; cmp w9,#0x55; mov w9,#0x2a8; csel`) y lee la fila `pkg`:

```
0098d4b8: and      w20, w1, #0xffff        ; w20 = pkg
0098d4bc: sub      w8, w20, #1
0098d4c0: cmp      w8, #0x3fe
0098d4c4: b.hi     #0x98d5fc               ; fuera de 1..0x3fe -> sale
0098d4d8: ldr      w9, [x8, #0x2e50]       ; DB_COUNT
0098d4dc: cmp      w9, #0x55
0098d4e0: mov      w9, #0x2a8
0098d4e4: csel     x9, x9, xzr, hi          ; tabla #0x55 = offset 0x2a8
0098d4ec: ldr      x0, [x8, #0x10]          ; objeto de la tabla #0x55
0098d4fc: ldr      x8, [x8, #0x38]; blr x8  ; vt+0x38(0)  -> h->pkg[0] (registro)
0098d510: ldr      x8, [x8, #0x30]; blr x8  ; vt+0x30(pkg) -> registro pkg
0098d51c: ldr      x8, [x0, #8]             ; puntero a la fila (datos)
0098d530: ldrsw    x23, [x22]               ; offset relativo a la fila
0098d534: add      x0, x22, x23             ; dirección de la cadena
0098d548: mov      w9, #1
0098d554: mov      w11, #0x3c1              ; 31^2 = 961
0098d558: ldursb   w12, [x8, #-1]
0098d564: sub      w13, w21, w12
0098d568: add      w21, w13, w12, lsl #5    ; h += 31*c
...
0098d5b0: mov      w1, #6                   ; kind de peticion
0098d5d8: ldr      x4, [x4, #0x930]
0098d5dc: bl       #0x937688               ; encola peticion kind=6, w2=hash, w3=pkg
```

El hash es `h = Σ byte_i · 31^(i+1) mod 2^32` (el mismo `kt_hash`/`kth()` del kit; bytes con signo, los nombres son ASCII).

### 2.2 Tabla de nombres de paquete: contenedor #521

Entrada #521 del contenedor (`LD_C0_R.BIN`): 22.184 B; cabecera `count=1024`, `version=3`, 56 B a cero; **1024 filas de 8 B** desde +0x40: `i32 offset` relativo al inicio de la fila + `u32 flags` (`0x0101` si hay nombre, `0` si vacía). 610 filas con nombre: 400 `PM…`, 110 `AP…`, 95 `PC…`, 4 `BP…`, 1 `BI…`. La cadena está dentro de la propia entrada (zona de cadenas).

Ejemplos (fila = `DEF_MODEL_PKG`):

| pkg | nombre | forma que lo usa |
|---|---|---|
| 1 | `PC00000_00_00` | forma 1 (humano) |
| 3 | `PM00006_RIZADON_00_00` | forma 3 (Charizard) |
| 10 | `PM00025_PIKACHU_00_00` | forma 2 (Pikachu) |
| 126 | `PM00130_GYARADOSU_00_00` | **forma 121 (Gyarados)** |
| 307 | `PM00845_UUU_00_00` | forma 292 (Cramorant) |
| 517 | `PM00869_MAHOIPPU_00_01` | forma 438 (Alcremie) |

(El número del nombre es el nº de Pokédex nacional: 130 Gyarados, 25 Pikachu, 6 Charizard, 845 Cramorant, 869 Alcremie. Es un hecho observado en los 610 nombres; el patrón exacto `PM`/`AP`/`PC`/`BP`/`BI` `[NP]`.)

`tabla_paquetes()` la localiza por geometría (`count=1024`, `version=3`, ≥500 cadenas `[A-Z0-9_]+`); única en 3.0.0.

### 2.3 Cargador de personajes: paquete → objeto modelo

Entrada KOD `0x6d011726` (kidsobjdb en `0x2943e4da.fdata`), objeto **`0x61ad16cf`** (tipo `0xdac911d7`, 29 propiedades). Contiene:

- `0x8af6c2ab`: 2267 hashes de nombre de paquete (`CharacterSettingLoaderObjectNameHashArray` en la nomenclatura de los informes previos).
- `0x8f9f2da6`: 2267 oids de objetos `0xd186ceeb` (uno por paquete; todos existen en la entrada KOD `0x2082ad97`, 4534 objetos de ese tipo).
- `0x1e132334`, `0x4c52fe59`: otras dos listas de 2267 hashes; `[NP]` su semántica (solo 1316 de los 2267 coinciden con `name_hash` de entradas kidsobjdb, y el camino usado aquí no las necesita).

Cadena desde el índice del nombre (comprobada en el objeto KOD con el parser de `personajes.py`):

1. `nombres.index(kth(nombre_paquete))` → índice `i` (Gyarados: 1961; Pikachu: 1883; Charizard: 1871; Cramorant: 2224; Alcremie: 2230).
2. `0x8f9f2da6[i]` → oid de objeto **`0xd186ceeb`** (en eid `0x2082ad97`).
3. Propiedad `0x68a6f779[0]` (singular) → oid de objeto **`0xc4b9b28d`** (character setting; 106 props en Gyarados/Pikachu, 81 en el objeto homónimo de eid `0x97485e9b`).
4. Propiedad **`0x0b6e1578[0]`** → oid de objeto modelo **`0xd40b3c8f`** (en eid `0xb290631c`, junto con el resto de modelos).

De ahí sigue `cadena()` ya conocida: modelo (`0xd40b3c8f`) → `.KTGLModelDataResourceHash` (g1m) y `.TexturesRenderStateObjectHash` (texstate `0x3059b9c3`) → `.TextureBindTableCSVFileResourceHash` (ktid `0x8e39aa37`) → pares `(slot, texobj)` → objeto textura `0xff7dbfd4` → `.KTGLTexContextResourceHash` → g1t `0xafbec60c` → entrada `.fdata`, offset, tamaño, dimensiones, mips y formato BC.

`[NP]` semántica de las propiedades `0x8af6c2ab`/`0x8f9f2da6`/`0x68a6f779`/`0x0b6e1578` más allá de lo observado (los nombres entre paréntesis son solo de los informes previos; no se ha descompilado el juego para bautizarlas). `[NP]` qué son los otros 3 nombres del objeto `0x22a5e641` y las dos listas de 2267 restantes.

### 2.4 Gyarados: recorrido literal

`python tools/modelos/personajes.py ruta --romfs <romfs> --form 121`

```
forma 121: DEF_MODEL_PKG=126 DEF_RES=116 run=2.50 walk=1.00
  pkg 126 -> nombre PM00130_GYARADOSU_00_00 (hash 0xaf5f1423, indice 1961 en el cargador de personajes)
  0xd186ceeb 0x294e5f8c -> 0xc4b9b28d 0x58f6a03e -> modelo 0xd40b3c8f 0x96e42e0b
  (tabla de definiciones: entrada contenedor #1147, stride 296; paquetes: #521)
modelo   oid 0x96e42e0b eid 0xb290631c type 0xd40b3c8f  g1m=0x709613eb texstate=0xaf5cea0c
  g1m    entrada 0x738d2a35.fdata off 0x12a7610 usize 352200
  texstate oid 0xaf5cea0c type 0x3059b9c3  ktid=0xefb6f7f0
  ktid   entrada 0x738d2a35.fdata off 0x12da1c0 usize 184  pares=23
```

Las 23 filas de textura (todas las cifras salen de la orden anterior; `off` es el offset de la entrada dentro del `.fdata`):

| slot | texobj | g1t (`name_hash`) | `.fdata` | off | usize | formato | dims | mips |
|---:|---|---|---|---:|---:|---|---|---:|
| 0 | `0x473f47db` | `0x68f55f96` | `0x738d2a35.fdata` | `0x120354f0` | 700468 | dxt1 (0x60) | 1024×1024 | 9 |
| 1 | `0x2b160771` | `0x255da9c0` | `0x738d2a35.fdata` | `0x12040ed0` | 700468 | dxt1 (0x60) | 1024×1024 | 9 |
| 2 | `0xe6bf3590` | `0xff13f726` | `0x738d2a35.fdata` | `0x03b8a010` | 564 | rgba32f (0x0d) | 1×1 | 1 |
| 3 | `0x0be4e70d` | `0xa11f03a4` | `0x738d2a35.fdata` | `0x1204c970` | 1399348 | bc5 (0x64) | 1024×1024 | 9 |
| 4 | `0xe7e8ef02` | `0xb25fcecf` | `0x738d2a35.fdata` | `0x12141af0` | 700468 | dxt1 (0x60) | 1024×1024 | 9 |
| 5 | `0x4ac6eadc` | `0xfd33cf35` | `0x738d2a35.fdata` | `0x12181f40` | 700468 | dxt1 (0x60) | 1024×1024 | 9 |
| 6 | `0x2e9daa72` | `0xb99c195f` | `0x738d2a35.fdata` | `0x1218ded0` | 700468 | dxt1 (0x60) | 1024×1024 | 9 |
| 7 | `0xea46d891` | `0xff13f726` | `0x738d2a35.fdata` | `0x03b8a010` | 564 | rgba32f (0x0d) | 1×1 | 1 |
| 8 | `0x0f6c8a0e` | `0x355d7343` | `0x738d2a35.fdata` | `0x12199c40` | 1399348 | bc5 (0x64) | 1024×1024 | 9 |
| 9 | `0xd07d2b94` | `0x4839f17d` | `0x738d2a35.fdata` | `0x12246ce0` | 700468 | bc4 (0x63) | 1024×1024 | 9 |
| 10 | `0xeb709203` | `0x469e3e6e` | `0x738d2a35.fdata` | `0x1228ac30` | 564 | rgba32f (0x0d) | 1×1 | 1 |
| 11 | `0x5302eae3` | `0xe49f318e` | `0x738d2a35.fdata` | `0x1228ad50` | 45108 | dxt1 (0x60) | 256×256 | 7 |
| 12 | `0x942ae08d` | `0x5e4ffa24` | `0x738d2a35.fdata` | `0x1228c630` | 45108 | dxt1 (0x60) | 256×256 | 7 |
| 13 | `0x47a3f28e` | `0xff13f726` | `0x738d2a35.fdata` | `0x03b8a010` | 564 | rgba32f (0x0d) | 1×1 | 1 |
| 14 | `0xbc739d71` | `0x51c9d3c0` | `0x738d2a35.fdata` | `0x1228df10` | 88628 | bc5 (0x64) | 256×256 | 7 |
| 15 | `0xa1a5b32b` | `0xfdee9ff5` | `0x05d525ae.fdata` | `0x25964da0` | 564 | r32f (0x0b) | 1×1 | 1 |
| 16 | `0xa28442dc` | `0x3948b442` | `0x738d2a35.fdata` | `0x08e96ae0` | 564 | rgba32f (0x0d) | 1×1 | 1 |
| 17 | `0x4b6fc01d` | `0xe49f318e` | `0x738d2a35.fdata` | `0x1228ad50` | 45108 | dxt1 (0x60) | 256×256 | 7 |
| 18 | `0x8c97b5c7` | `0x5e4ffa24` | `0x738d2a35.fdata` | `0x1228c630` | 45108 | dxt1 (0x60) | 256×256 | 7 |
| 19 | `0x4010c7c8` | `0xff13f726` | `0x738d2a35.fdata` | `0x03b8a010` | 564 | rgba32f (0x0d) | 1×1 | 1 |
| 20 | `0xb4e072ab` | `0x51c9d3c0` | `0x738d2a35.fdata` | `0x1228df10` | 88628 | bc5 (0x64) | 256×256 | 7 |
| 21 | `0x9a128865` | `0xfdee9ff5` | `0x05d525ae.fdata` | `0x25964da0` | 564 | r32f (0x0b) | 1×1 | 1 |
| 22 | `0x9af11816` | `0x3948b442` | `0x738d2a35.fdata` | `0x08e96ae0` | 564 | rgba32f (0x0d) | 1×1 | 1 |

Resumen: 23 filas, **15 g1t distintos** (los 1×1 y algunos 256×256 se repiten por slot); 21 filas en `0x738d2a35.fdata` y 2 en `0x05d525ae.fdata`. `[NP]` el papel de cada slot (difuso/albedo/normalmáscara/emisión): el dump no lleva etiqueta de uso en la ktid; se puede inferir por formato/dims pero no se ha verificado en motor.

### 2.5 Contraste con otras formas

Mismas órdenes (`ruta --sin-detalle` / `cadena`), mismo resultado de estructura:

| forma | especie | pkg | nombre de paquete | modelo oid | g1m | texstate | ktid | pares | g1t presentes |
|---:|---|---:|---|---|---|---|---|---|---:|
| 1 | humano (catálogo no lo lista) | 1 | `PC00000_00_00` | `0xda6d038b` | `0xda3bae6b` (0x738d2a35.fdata @0x1555d0, 887840) | `0xbfe2248c` | `0xbac4ad70` | 110 | — (medido: 110 pares; g1t `[NP]` en este informe) |
| 2 | Pikachu | 10 | `PM00025_PIKACHU_00_00` | `0x53631766` | `0x0beb7570` (0x738d2a35.fdata @0x7898b0, 226368) | `0x2432bed1` | `0xbf0dc70b` | 42 | 42 |
| 3 | Charizard (`RIZADON`) | 3 | `PM00006_RIZADON_00_00` | `0x6f0de14d` | `0xff3bd5e9` (0x738d2a35.fdata @0x5ea760, 347108) | `0xcc10578a` | `0x35c975b2` | 31 | 31 |
| 121 | **Gyarados** | 126 | `PM00130_GYARADOSU_00_00` | `0x96e42e0b` | `0x709613eb` (0x738d2a35.fdata @0x12a7610, 352200) | `0xaf5cea0c` | `0xefb6f7f0` | 23 | 23 |
| 292 | Cramorant (`UUU`) | 307 | `PM00845_UUU_00_00` | `0xe5c4d280` | `0x600fa696` (0x738d2a35.fdata @0x3531330, 454492) | `0xbf3ef577` | `0xef6fbaa5` | 29 | 29 |
| 438 | Alcremie | 517 | `PM00869_MAHOIPPU_00_01` | `0x6fbeda65` | `0x686b9bd1` (**0xfd6af828.fdata** @0x193b1f0, 808116) | `0x3e9ba772` | `0xf2926cca` | 42 | 42 |

Alcremie es `NEW_300` (solo 3.0.0) y su g1m/ktid viven en `0xfd6af828.fdata`, no en `0x738d2a35.fdata`: el dump reparte modelos entre varios bundles. Gyarados y los 2.0.1a están en `0x738d2a35.fdata`.

## 3. Bundles de personajes e hipótesis (Q3)

- `0xc067728d.fdata` y `0x3c408137.fdata` **no existen** en 3.0.0: no hay fichero con ese nombre entre los 31 `.fdata` ni entrada con `name_hash` igual a `0xc067728d`/`0x3c408137` en las 85.189 entradas.
- Los 11 hashes distintos de los bundles 2.0.1a verificados (`0x28273292, 0x342a17cf, 0x92a38772, 0x98a752d1, 0x9f3abac8, 0xa53e8627, 0xa7c9fe8d, 0xe21e15fe, 0xe5cf21bc, 0xeac81fe8, 0xa375cf21`: 2 g1m + 9 g1t) están todos en `0x738d2a35.fdata` con los mismos `uncompressed_size`; los dos g1m (`0x342a17cf`, `0xa7c9fe8d`) son los modelos de Ditto de 3.0.0.
- Por tanto **`0x738d2a35.fdata` es el bundle de personajes en 3.0.0** y contiene también las texturas de Gyarados (21 de sus 23 filas; las otras 2 son el g1t 1×1 compartido `0xfdee9ff5` en `0x05d525ae.fdata`).
- `[NP]` **qué `.fdata` guarda los iconos de Pokodex y el modelo 3D de la página de la Pokodex.** No se ha localizado tabla de iconos ni referencia a «Pokodex»; lo único que se puede decir: el modelo de juego de Gyarados (g1m `0x709613eb` + sus g1t) está en `0x738d2a35.fdata`, y el modelo oid `0x96e42e0b` solo aparece referenciado por dos objetos `0xc4b9b28d` (`0x58f6a03e` en eid `0x2082ad97` y `0x293f8bc7` en eid `0x97485e9b`). Si la ficha de Pokodex reutiliza ese mismo modelo, saldría de este bundle; no está demostrado. Falta: la tabla de la Pokodex (especie → icono/preview) o ejecutar el juego y volcar qué entradas lee la UI.

## 4. Cifras globales 3.0.0

`python tools/modelos/personajes.py cuenta --romfs <romfs> --catalogo <ref/pap_forms.h>` (salida literal):

```
entradas .fdata: 85189
  g1m          3633
  g1t         16332
  ktid         6297
  kidsobjdb    4894
  g1a         18114
  mtl             0
kidsobjdb: 4894 entradas, 643288 objetos, 385 tipos distintos
  objetos con KTGLModelDataResourceHash (modelos): 3733
  objetos 0xff7dbfd4 (textura): 47968 ; 0x3059b9c3 (texstate): 9854
catalogo pap_forms.h: 411 formas
  con objeto modelo 0xd40b3c8f: 406
  con >=1 g1t en .fdata: 374
  modelos distintos: 403 ; errores: {'sin_objeto_d40b3c8f': 5}
```

- Catálogo (`pap_forms.h`, 411 formas = 386 `FORM` + 25 `NEW_300`): **406** resuelven a objeto modelo; **374** a ≥1 `g1t`; 403 modelos distintos; 32 formas tienen objeto modelo y 0 `g1t` en `.fdata` (los pares ktid faltan o apuntan a objetos sin g1t; ejemplos: form 257 `PM00531_TABUNNE_00_00`, 219 `PM00184_MARIRURI_00_00`, 300 `PM00438_USOHACHI_00_00`); 5 sin objeto modelo (form 420 dron de cámara, 327 bandera Ditto, 324 Master Ball, 325 y 323 torres Rocket).
- Forma 1 (humano, fuera del catálogo) también resuelve: pkg 1 `PC00000_00_00` → `0xd186ceeb 0x7769b50c` → `0xc4b9b28d 0x86887abe` → modelo `0xda6d038b` (g1m `0xda3bae6b` en `0x738d2a35.fdata`, ktid `0xbac4ad70`, 110 pares). Se lista solo como control del método.
- Objetos por tipo (barrido KOD, medido en la primera entrega): 3.733 modelo `0xd40b3c8f`, 47.968 textura `0xff7dbfd4`, 9.854 texstate `0x3059b9c3`.

## 5. Cómo se ve un lote shiny con este mapa

Con la cadena cerrada, para Gyarados el mapa es exacto y verificable:

1. **Forma**: 121; fila 121 de la tabla de definiciones (entrada contenedor #1147, stride 296, `LD_C0_R.BIN`). `DEF_MODEL_PKG=126`; `DEF_RES=116`.
2. **Paquete**: fila 126 de la entrada contenedor #521 = `PM00130_GYARADOSU_00_00`; la resolución se puede repetir con `ruta --form 121`.
3. **Modelo**: g1m `0x709613eb` en `0x738d2a35.fdata` offset `0x12a7610`, 352.200 B; ktid `0xefb6f7f0` en `0x738d2a35.fdata` offset `0x12da1c0`, 184 B (23 pares `(slot, texobj)`).
4. **Texturas a repintar**: las filas de la tabla 2.4. Las candidatas evidentes por tamaño/formato son las 1024×1024 DXT1 (`slot 0, 1, 4, 5, 6`, 700.468 B cada una), BC5 `slot 3, 8` (1.399.348 B) y BC4 `slot 9` (700.468 B), más las 256×256 (`slot 11, 12, 14`, 45.108/88.628 B) y las 1×1. **No hay etiqueta de «albedo» en las ktid**: el papel de cada slot es `[NP]`; para un Shinydex habría que repintar al menos las DXT1 de 1024 y validar en el emulador qué slot corresponde al color base.
5. **Cómo se tocaría**: el dump y el save no se tocan. Un mod tendría que sustituir en una copia de `0x738d2a35.fdata` el contenido de las entradas `g1t` elegidas (tipo `0xafbec60c`, `name_hash` = columna g1t) en su `offset` y `usize` exactos, conservando cabecera G1T, dimensiones, mips y formato BC (DXT1/BC5/BC4). No se tocan las 1×1 compartidas (`0xff13f726`, `0xfdee9ff5`, `0x3948b442`): están referenciadas por otros personajes. Ojo: `0x738d2a35.fdata` mide 719.767.549 B y es el bundle común de personajes; el repintado debe ser por entrada, no reemplazando el `.fdata` entero.
6. **Lo que queda `[NP]` operativamente**: (a) si el loader 3.0.0 acepta un `.fdata` de sustitución con las mismas entradas y un índice recalculado (no se ha probado); (b) si el motor toma algún mipmap generado por hardware o todos del g1t; (c) qué slots son albedo/emisión; (d) iconos de Pokodex (sección 3).

## 6. Reproducir

```
cd C:/Proyectos/dev/contentreform-kit
export PYTHONDONTWRITEBYTECODE=1
R=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs
python tools/modelos/personajes.py formas --romfs $R --form 1 --form 2 --form 121 --form 292 --form 438
python tools/modelos/personajes.py ruta   --romfs $R --form 121
python tools/modelos/personajes.py ruta   --romfs $R --form 2 --form 3 --form 292 --form 438 --sin-detalle
python tools/modelos/personajes.py cadena --romfs $R --model-oid 0x96e42e0b
python tools/modelos/personajes.py cuenta --romfs $R --catalogo <ruta>/ref/pap_forms.h
```

`ruta` hace: fila de definición → fila de la tabla de nombres de paquete (#521) → `kth` → índice en el cargador (objeto `0x61ad16cf` de eid `0x6d011726`) → `0xd186ceeb` → `0xc4b9b28d` → modelo `0xd40b3c8f` → `cadena`.

Evidencia de código (desensamblado con capstone en `scratch/venv`, VA de `main` 3.0.0): `0x98d4a0` (FN_PKG_REQ, tabla #0x55 → fila pkg → hash 31-base → petición kind 6), `0x937688` (cola de peticiones), `0xbbb02c` (`mov w0,#0x209` = contenedor #521), `0xbd34bc` (`mov w0,#0x47b` = contenedor #1147). Scripts de exploración en `scratch/` del workspace del task (no entran al kit).

## 7. Solo lectura y límites

- No se ha escrito en el dump, el save ni `C:/games/switch2/Recompia-0.25.5/mods/`; no se ha lanzado ni tocado Recompia/juego; `ESTADO.md`, `docs/*`, `LECCIONES.md` y `hermes-transicion` del kit están intactos.
- Nota de higiene: durante la sesión se creó por error un script temporal en `romfs/scratch/` del dump y se borró en el acto (`rm` + `rmdir`; `ls` del romfs confirma que no queda). El dump queda sin cambios.
- Lo no demostrado va marcado `[NP]`: semántica de columnas de la tabla de definiciones; nombres/semántica de propiedades KOD más allá de los oids observados; papel de cada slot de textura; `.fdata` de iconos y vista 3D de la Pokodex; comportamiento del loader con `.fdata` sustituidos; prueba en ejecución del juego (todo es lectura estática + código desensamblado).
