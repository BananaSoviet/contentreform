# t_e9df3c44 — Smeargle's apprentice (demo 3): ¿mover Camuflaje al menú de pintar sin Smeargle es dato o código? Medición 3.0.0 (ronda 2: ruta dato↔código agotada)

**Fecha:** 19-dic-2026 · **Tarjeta:** `t_e9df3c44` (perfil `worker`) · **Kit:** `C:/Proyectos/dev/contentreform-kit`, rama `master`, HEAD `ae968ef`; no se ha tocado nada del árbol existente; lo único nuevo es esta carpeta `informes/t_e9df3c44/`. Sin commit.
**Dump (solo lectura):** romfs 3.0.0; `LD_C0_R.BIN` 281.570.304 B md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` 412.704 B md5 `4b20a3165d10e7eb672d527754a5e328`; `exefs/main` md5 `daa7f2edaf33ff5a064f20d9cf151dd4` [P: md5sum, 2026-12-19].
**Marcas:** `[P: sonda, 2026-12-19]` = medido con la salida de `salidas/`; `[NP]` = no demostrado en esta medición (no se usa como prueba de inexistencia). Los ids de tabla son la posición en `LI_C0_R.IDX`.

## Veredicto

**No se puede con datos.** Tras agotar la ruta con orden y salida (§3): (1) los 374 `kscl` son **layout de UI/escena** (`TextureStage/Pane/Group/ViewInfo/TextureStageDict/Unknown5/AnimTag`), no bytecode: 0 con la fecha del VM, 0 con `kids::`/`mud::`, 0 con sección `TextData`; (2) los **únicos** scripts ejecutables del dump son **36** scripts de bytecode KTGL (`mud`) dentro de entradas `kidsobjdb` (85.898 instrucciones, 359 nombres de host) y ninguno menciona pintura, color, especialidad, skill, diálogo, menú ni pantalla; (3) la pantalla de pintar existe como 3 `kscl` (`0200_prt_itemcolor_base`, `Win_0200_prt_itemcolor_base`) y su único enlace de datos es el **registro genérico de escenas** (`kidsobjdb` `0x208be13a`, 374 registros tipo `0x63336873`, uno por `kscl`, par `0x15be61ad` = `name_hash` del `kscl`), idéntico para las 374 pantallas y sin ningún campo de habilidad ni de especialidad; (4) **ningún** payload del contenedor (12.897) ni de los 31 `.fdata` (85.189) contiene la cadena `itemcolor` fuera de los propios `kscl`/pool de nombres de UI, ni los `name_hash` de esos 3 `kscl` fuera de los propios `kscl` y del registro genérico, ni los ids de registro de esas 3 escenas fuera del registro y del índice de nombres de UI; (5) las únicas tablas de 61 filas (`#1187`, `#1453`) no tienen ningún campo que pueda portar el `name_hash` de la pantalla (máx. u16 5129 ≪ 0xd0dd82e1) y el `main` no contiene `itemcolor` ni los hashes. El enlace «botón de Camuflaje → abrir pantalla» y «diálogo del Maestro Smeargle → abrir pantalla» no está en datos: es **código/runtime** (`main`). CR es declarativo y no tiene dónde engancharlo; **no hay `.pkmod` para la demo 1.0**.

## 1. Dónde viven los movimientos y qué campos tienen (3.0.0)

- **Nombres de movimiento:** familia de 9 tablas `#5220–#5228` (una por idioma), `count = 61`, `version = 2`, 8 B/registro, pool en `+552` (ES). Orden de idiomas medido por la fila 6: `#5220` ja (モノまね), `#5221` en (Camouflage), `#5222` fr, `#5223` it, `#5224` de, `#5225` es (Camuflaje), `#5226` zh-Hant, `#5227` ko, `#5228` zh-Hans [P: probe_02_movimientos.py].
- **Descripciones de movimiento:** familia `#5229–#5237` (9 idiomas), `count = 61`, 8 filas no vacías; ES = `#5234`: filas `1–6, 12, 13`; fila 6 = «Te permite transformarte en el objeto que tengas delante…» (Camuflaje) [P: probe_13_movimientos_extra.py].
- **Filas con nombre en las 9:** `[1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13]` (11 cadenas no vacías de 61). Nombres ES en `#5225`: 1 Follaje, 2 Arar, 3 Pistola Agua, 4 Golpe Roca, 5 Corte, **6 Camuflaje**, 7 Arar (duplicado de nombre con la fila 2), 10 Surf, 11 Planeo, 12 Rodar, 13 Levitón [P: probe_02].
- **Registro por habilidad:** `#1187`, `count = 61`, `version = 0`, stride 48 B = 24 u16. Filas con cuerpo: `[1..7, 10..13, 20, 21, 22, 23, 24, 32]`; **máximo u16 = 5129**; no hay ningún entero/hash de 32 bits ni puntero. Perfil de columnas en las 11 filas con nombre (1,2,3,4,5,6,7,10,11,12,13): cols 0–7 y 23 todo ceros; cols 8–14 enteros pequeños (col 12–14 = tripletas casi consecutivas `(254,268,878), (255,269,879), …`; col 9–10 = parejas `596/524, 527/526, …`); col 15 = `2,5,1,4,3,6,0,0,0,7,8`; cols 16–22 enteros pequeños variables (col 19 = `1,2,3,772,773,6,7,10,11,12,1293`; col 21 = `5125,5129,3075,775,2561,1,5129,3,10,13,4`) [P: probe_02 §B; probe_13 §C]. La semántica campo a campo es `[NP]`: solo se afirma la geometría, que el máximo es 5129 y que **ningún campo puede ser un `name_hash` de `kscl`** (el menor de los tres de pintura es `0xd0dd82e1`).
- **Otra tabla de 61 filas:** `#1453`, `count = 61`, `version = 0`, stride 16 B = 8 u16 por fila; las 61 filas tienen valores (no hay filas vacías): p. ej. fila 0 `(215, 2221, 75, 1, 2, 0,0,0)`, fila 6 (Camuflaje) `(44, 2221, 75, 7, 1, 0,0,0)`, fila 12 `(44, 2227, 75, 1, 1, 0,0,0)`, fila 60 `(215, 2226, 75, 2, 1, 0,0,0)` [P: probe_13 §B]. No identificada `[NP]`. Recuento completo de tablas de registros con 61 y 64 filas en §3 paso 3 [P: probe_11 §A].
- **Los 15 nombres de la wiki no son 15 ranuras:** Salpicadura, Fuerza, Guardar agua, Cascada y Buceo **no** tienen fila propia en `#5220–#5228` ni en `#5229–#5237`. Aparecen solo dentro de textos (`#4901[71]`, `#4928[108]`, `#2543[117–126]`, etc.) [P: probe_02 §C].
- **Concesión al jugador:** no localizada tabla especie→movimiento ni de misión en el contenedor. El `main` nombra campos de guardado/estructura: `m_PokemonSkill`, `m_pokeSkillHistory`, `m_pokeSkillWheelHistory`, `is_hold_skill_wheel`, `speciality_id`, `speciality_stain_parts`, `speciality_stain_cube`, `m_sSpecialtyWorkFlag`, `m_sSpecialtyWorkFlagVer2`, `m_sTownNpcForceSpecialtyWork` [P: probe_06, probe_11 §C]. `[NP]` el registro/estructura que lo decide y la tabla de concesión.
- **Fallo de Camuflaje:** `#5414[183]` «No puedes usar Camuflaje para transformarte en esto.» y `#5414[60]` «No puedes usar eso mientras estás camuflad<…>.» [P: probe_07_mensajes.py].

## 2. La especialidad «pintar» (id 21) y su menú

- **Nombres de especialidad:** familia `#5355–#5363` (9 idiomas), `count = 64`, `version = 2`, 8 B/registro, 34 filas no vacías. Orden: 5355 ja (ペイント), 5356 en (paint), 5357 fr, 5358 it, 5359 de, **5360 es (pintar)**, 5361 zh-Hant, 5362 ko, 5363 zh-Hans. **Id 21 = pintar (ES) / paint (EN)** [P: probe_03_especialidad.py]. `$spwname(21)`, `$spwfull(21)` y `$spwicon(21)` se usan en 48, 58 y 20 tablas [P: probe_03 §C, probe_04].
- **Qué la dispara (textos):** `#5441[379, 380, 478, 480, 481]` (ayuda: el Pokémon de `$cname(206)` se especializa en `$spwname(21)` y pinta muebles/objetos, «no todos pueden pintarse»); `#3290[50–59]` (diálogo del Maestro Smeargle, ES: «El Maestro Smeargle puede cambiar el color de ciertos objetos y casas gracias a su especialidad `$spwfull(21)`…»); `#5477[166–167]` y mensajes `#5414[179,180,210,211,212]` [P: probe_04, probe_07]. Es texto, no un movimiento del jugador.
- **Compatibilidad de objetos/bloques:** no localizada la tabla/bandera que decide «pintable»; los textos solo dicen «no todos pueden pintarse» y «Necesitas <dgt3> o más para pintar esto» `[NP]`.
- **La pantalla es UI (layout), no tabla de skill:** hay **3** `kscl` con la cadena `itemcolor`: `0x63fbda46` (26.408 B: 64 `Pane`, 18 `TextureStage`, 21 `Group`, cadenas `0200_prt_itemcolor_base`, `Win_0200_prt_itemcolor_base`, `CL_04_0200_parts_sticker_list`, `CL_04_0200_parts_list_sticker_cell_s_0000..0009`, `0200_prt_editing_pattern`), `0xbaa3f21b` (6.049 B, `Win_0200_prt_itemcolor_base`) en `MountPoint_3/0x00184b41.fdata`, y `0xd0dd82e1` (8.776 B, `0200_prt_itemcolor_base`, `itemcolor_base`) en `MountPoint_1/0x00176283.fdata` [P: probe_09 §D]. Sus layouts no llevan código (§3 paso 1).

## 3. ¿Es dato o código? — ruta agotada, con orden y salida

Los pasos se ejecutan en este orden; cada uno imprime lo que se cita. Las órdenes exactas están en `LEEME.md`.

### Paso 1 — ¿Es el `kscl` bytecode? No: layout de UI/escena

`probe_09_kscl_tipo.py` parsea los 374 `kscl` con la cabecera+secciones de `MrIkso/RDBExplorer` (MIT, `Core/Formats/KSCL/*.cs`) y comprueba las invariantes de layout y las marcas de código:

```
kscl (ktid 0x5599aa51): 374
A) firmas: {'LCSK2600': 373, 'LCSK1600': 1}
   invariantes: mosaico_hasta_el_fin=374/374  total=28+dict+tabla=374/374
B) secciones por tipo (n, itemcount):
   0x00 TextureStage     secciones=374  items=1800
   0x01 Pane             secciones=374  items=6547
   0x02 Group            secciones=331  items=8673
   0x03 ViewInfo         secciones=374  items=693
   0x04 TextureStageDict secciones=374  items=2376
   0x05 Unknown5         secciones=374  items=374
   0x09 AnimTag          secciones=346  items=5162
C) marcas de codigo ejecutable en los 374 kscl:
   fecha bytecode VM '2011-04-29T14:26:48+0900' presente en: 0
   'kids::' en: 0   'mud::' en: 0
   seccion TextData (0x06): 0   seccion FCurve (0x08): 0
```

`[P: probe_09_kscl_tipo.py → salidas/09-kscl-tipo.txt]`. El 374/374 de mosaico y `total = 28 + dict + tabla` confirma que el lector (externo, MIT) encaja con estos bytes: los `kscl` son ficheros de layout (paneles, texturas, grupos, tags de animación), **no hay bytecode que trazar dentro**. (La sonda previa `probe_05` solo hacía `grep` de cadenas; esta parsea la estructura y comprueba invariantes.) Los 374 se reparten: `0x00011c54.fdata` 351, `0x00176283.fdata` 5, `0x0017d6e2.fdata` 5, `0x00184b41.fdata` 13 [P: probe_08 §D].

### Paso 2 — ¿Dónde está la capa ejecutable? En 36 scripts `mud` dentro de `kidsobjdb`

`probe_08_scaneo_fdata.py` recorre las **85.189** entradas de los 31 `.fdata` y busca la firma de versión del bytecode KTGL (`2011-04-29T14:26:48+0900`), `itemcolor`, y los `name_hash` de los 3 `kscl`:

```
entradas .fdata recorridas: 85189
A) entradas con la fecha del bytecode: 36
   (todas kidsobjdb en 0x2943e4da.fdata, 0x4b13d561.fdata, 0x52482d03.fdata; offset=125, len_previo=24)
B) entradas con cadena itemcolor: 6
   KIDS_PLATFORM_OUNCE/0x00011c54.fdata 0xbe5bf183 tipo=kscl offset=5906
   KIDS_PLATFORM_OUNCE/0x2943e4da.fdata 0x6d011726 tipo=kidsobjdb offset=41995
   MountPoint_1/0x00176283.fdata 0xd0dd82e1 tipo=kscl offset=174
   MountPoint_1/0x00176283.fdata 0x9ebdbde2 tipo=texinfo offset=13
   MountPoint_3/0x00184b41.fdata 0x63fbda46 tipo=kscl offset=615
   MountPoint_3/0x00184b41.fdata 0xbaa3f21b tipo=kscl offset=141
C) u32 name_hash buscados:
   0x63fbda46 ...: 1 aciertos  -> 0x2943e4da.fdata 0x208be13a tipo=kidsobjdb offset=76432
   0xbaa3f21b ...: 1 aciertos  -> 0x2943e4da.fdata 0x208be13a tipo=kidsobjdb offset=191696
   0xd0dd82e1 ...: 1 aciertos  -> 0x2943e4da.fdata 0x208be13a tipo=kidsobjdb offset=301296
D) kscl por fichero: ... total kscl con firma LCSK: 374
```

`[P: probe_08_scaneo_fdata.py → salidas/08-scaneo-fdata.txt]`. Es decir: `itemcolor` solo aparece en los `kscl` (nombre de recurso), en una entrada `kidsobjdb` (`0x6d011726`, pool de nombres de UI con `02_0200_parts_itemcolor_base` entre otros 380 nombres) y en un `texinfo` del mismo montaje; los `name_hash` de los 3 `kscl` solo aparecen en el registro `kidsobjdb` `0x208be13a` (paso 4).

`probe_10_bytecode.py` parsea esos 36 scripts con la estructura de `ScriptParser` (RDBExplorer, MIT) y camina sus opcodes con el mapa de argumentos del mismo parser:

```
A) scripts de bytecode KTGL (fecha 2011-04-29T14:26:48+0900) en 3.0.0: 36
   (por script: names, syms, exts, tablas, builtins, lits, bc, instr, fin_exacto, desc, resto)
   total: 85898 instrucciones, 4638 fuera del enum (94.60% conocidas), 359 nombres de host distintos
B) nombres de host (tabla names) que casan con los tokens buscados:
   'kids::graph::CopyColorRenderTarget'  en 1 script(s)
   'kids::graph::EnableRenderColor'  en 1 script(s)
   coincidencias: 2 de 359 nombres distintos
C) muestra de nombres de host ... (dominio: kids::impl, kids::math, kids::placeable, kids::camerarig,
   kids::graph, kids::fe4, kids::ce1chain, kids::ope, RtRig*, mud::from_kidshost, ...)
D) literales de cadena de los 36 scripts: solo formatos de depuracion
   ('%03d v4(%.06f, ...)', 'fTexelSize', 'vControlParam', 'fHeightBias')
E) suma de tokens en literales: paint 0, color 0, special 0, skill 0, talk 0, dialog 0,
   skit 0, menu 0, screen 0, itemcolor 0, wheel 0, ui:: 0, ::ui 0
```

`[P: probe_10_bytecode.py → salidas/10-bytecode.txt]`. Los 36 scripts (el único bytecode del dump) son **comportamiento de objetos/animación/cámara/render** (`kids::placeable`, `kids::camerarig`, `kids::graph`, `kids::impl`); las dos únicas coincidencias con `color` son de render (`CopyColorRenderTarget`, `EnableRenderColor`). **Ninguno** invoca UI, diálogo, menú, especialidad ni skill: no hay script del diálogo del Maestro Smeargle ni script que abra la pantalla.

### Paso 3 — ¿Hay tabla habilidad→pantalla / especialidad→pantalla en el contenedor? No

`probe_11_referencias.py` recorre las **12.897** entradas del contenedor KTGL:

```
A) contenedor KTGL: 12897 entradas
   u32 0x63fbda46 (kscl 0200_prt_itemcolor_base (0x184b41)): 0 acierto(s) []
   u32 0xbaa3f21b (kscl Win_0200_prt_itemcolor_base (0x184b41)): 0 acierto(s) []
   u32 0xd0dd82e1 (kscl 0200_prt_itemcolor_base (0x176283)): 0 acierto(s) []
   cadena 'itemcolor': 0 entrada(s) []
   tablas de registros (no textpool) count=61: [(1187, 48, 2992), (1453, 16, 1040)]
   tablas de registros (no textpool) count=64: 26
     [(6,4,320), (18,4,320), (43,4,320), (65,4,320), (66,16,1088), (67,12,832), (541,4,320),
      (545,20,1344), (590,28,1856), (1047,16,1088), (1070,56,3648), (1075,8,576), (1132,4,320),
      (1169,12,832), (1229,29,1920), (1320,16,1088), (1329,8,576), (1332,16,1088), (1340,24,1600),
      (1620,4,320), (1639,12,832), (1645,4,320), (1672,8,576), (1711,16,1088), (1712,4,320),
      (5784,4,320)]
```

`[P: probe_11_referencias.py → salidas/11-referencias.txt]`. Resultado de la búsqueda de la tabla que la tarjeta pedía («tablas habilidad→pantalla/efecto»): **ninguna** tabla del contenedor contiene el `name_hash` de la pantalla ni la cadena `itemcolor`. Las únicas tablas de registros de 61 filas son `#1187` (24 u16, máx 5129: no cabe un `name_hash`) y `#1453` (16 B); las 26 de 64 filas (candidatas a tabla de especialidades) tampoco contienen ninguno de los 3 hashes (0 aciertos en el contenedor completo). La semántica de esas 26 tablas y de `#1453` queda `[NP]`.

### Paso 4 — ¿Quién apunta a la pantalla de pintar? Solo el registro genérico de escenas

```
B) registro de escenas kidsobjdb 0x208be13a (0x2943e4da.fdata)
   registros=762 pares=4899
   tipos: [('0x63336873', 374), ('0xa1a84f2c', 374), ('0x9c1ced03', 7), ('0x8361f814', 2), ...]
   kscl en el dump: 374 ; name_hash en el registro (par 0x15be61ad): 374
   todos los kscl tienen registro: True
   valores distintos de (par 0xc6e534d4, par 0xf3d15462) en los 374: [((2873505534,), (0,)), ((2873505534,), (1,))]
   itemcolor -> rec id=0x3b6a4a42 type=0x63336873 par0x15be61ad=0x63fbda46 par0xc6e534d4=0xab4636fe par0xf3d15462=1 n_pares=11
   itemcolor -> rec id=0x8e97a64d type=0x63336873 par0x15be61ad=0xbaa3f21b par0xc6e534d4=0xab4636fe par0xf3d15462=0 n_pares=11
   itemcolor -> rec id=0xe38e17c7 type=0x63336873 par0x15be61ad=0xd0dd82e1 par0xc6e534d4=0xab4636fe par0xf3d15462=0 n_pares=11
```

`[P: probe_11_referencias.py §B]`. El registro `0x208be13a` es el **catálogo de escenas/pantallas**: 374 registros `0x63336873` = uno por `kscl`, con el `name_hash` del `kscl` en el par `0x15be61ad` (kind 5) y el resto de pares idénticos entre pantallas (solo cambia un booleano `0xf3d15462`: 1 en la base de itemcolor y en 89 más, 0 en las otras 284). **No hay campo de habilidad, ni de especialidad, ni de quién abre la pantalla**: es el mismo registro para las 374 pantallas.

`probe_12_ids_escena.py` busca los ids de esos 3 registros de escena en todo el dump:

```
A) contenedor: 12897 entradas
   0x3b6a4a42 ...: 1 entradas [(6222, 1721397)]      <- falso positivo: entrada 6222 = g1t (cabecera GT1G00, 10 MB)
   0x8e97a64d ...: 0 entradas []
   0xe38e17c7 ...: 0 entradas []
B) .fdata: 31 ficheros ; entradas recorridas: 85189
   0x3b6a4a42: 2 aciertos -> 0x2943e4da.fdata 0x6d011726 kidsobjdb off=35732 ; 0x208be13a off=76288
   0x8e97a64d: 2 aciertos -> 0x2943e4da.fdata 0x6d011726 off=35748 ; 0x208be13a off=28548
   0xe38e17c7: 2 aciertos -> 0x2943e4da.fdata 0x6d011726 off=35348 ; 0x208be13a off=58336
```

`[P: probe_12_ids_escena.py → salidas/12-ids-escena.txt; probe_14_registro_ui.py → salidas/14-registro-ui.txt]`. El único acierto en el contenedor cae dentro de una textura `g1t` (entrada 6222, cabecera `GT1G0600…`, 10.097.480 B, offset `0x1a4435`) → coincidencia de bytes, no referencia. En `.fdata`, los ids solo aparecen en el propio registro y en `0x6d011726` (base `kidsobjdb` de 82 registros con el pool de nombres de UI: contiene **374/374** ids de escena en offsets 34660–36152 y 381 cadenas con forma de nombre, entre ellas `parts_itemcolor_base`, `screen_talk`, `screen_skilllist`, `screen_chip_color_pattern_m_s_ss`): es un índice/catálogo de UI, no lo usa ninguna habilidad [P: probe_14 §B–C]. `[NP]` qué campo de ese índice significaría «abrir».

### Paso 5 — El «enlace» solo puede estar en el `main`: no hay nombre ni hash en datos

`probe_11` §C sobre el `main` 3.0.0 descomprimido (`nso_dump.py`, md5 verificado):

```
C) main 3.0.0 (...)
   u32 0x63fbda46: {'text': -1, 'rodata': -1, 'data': -1}
   u32 0xbaa3f21b: {'text': -1, 'rodata': -1, 'data': -1}
   u32 0xd0dd82e1: {'text': -1, 'rodata': -1, 'data': -1}
   'itemcolor': {'text': -1, 'rodata': -1, 'data': -1}
   rodata speciality 'speciality'  'speciality_id'  'speciality_stain_parts'  'speciality_stain_cube'
   rodata Specialty  'm_sTownNpcForceSpecialtyWork'  'm_sSpecialtyWorkFlag'  'm_sSpecialtyWorkFlagVer2'
   rodata skill      'is_hold_skill_wheel'
```

`[P: probe_11_referencias.py §C]`. El binario no lleva literalmente ni el nombre ni el hash de la pantalla, ni hay cadena de enum de acciones de habilidad/especialidad: en `rodata` solo están los nombres de campo de guardado/estructura (ya vistos en `probe_06`). `[NP]` la dirección/función exacta de `main` que abre la pantalla (queda fuera de esta medición: no hay desensamblado del `main` en esta tarjeta y el binario no da el nombre).

### Veredicto de la ruta (lo que se pedía)

- **¿La definición del movimiento referencia por id una función/`Effect`/script?** No en datos: `#1187` (24 u16, máx 5129) no porta hashes ni ids de 32 bits; ningún `name_hash` de `kscl` ni id de registro de pantalla aparece en ninguna tabla del contenedor; los 36 scripts del dump no mencionan habilidad/especialidad/UI/diálogo/menú/pantalla.
- **¿Existe «abrir menú de pintar» como valor de datos al que apuntar Camuflaje?** No localizado en datos: la única entrada a esa pantalla en todo el dump es el registro genérico de escena `0x3b6a4a42` (par `0x15be61ad` = `0x63fbda46`), y no hay ningún campo/tabla que lo referencie desde una habilidad (61 filas) ni desde una especialidad (64 filas).
- **¿O el menú solo lo invoca el flujo de diálogo del NPC, en código?** Lo medido apunta a código nativo: el diálogo es texto (`#3290[50–59]`, `#5441[379–482]`), sus pantallas son layout (`kscl`), no hay script de diálogo (los 36 no lo son), ni tabla que una NPC/especialidad→pantalla, y el `main` no nombra la pantalla. La invocación de `itemcolor` desde el flujo de conversación (y desde un botón de habilidad) es comportamiento del `main`: **código/runtime**, no dato. `[NP]` la función exacta.
- **Pieza mínima que lo cubriría (fuera de CR):** un hook de runtime sobre la activación de la habilidad 6 (Camuflaje) — parche del `exefs/main` (`daa7f2ed…`) o hook en el emulador/recomp — que llame a la rutina que abre la pantalla `kscl` `0x63fbda46`/`0xbaa3f21b` (la que usa el flujo de conversación con el Maestro Smeargle). CR (`docs/MOD-FORMAT.md`: solo `mod.toml` con `[[edits]]`, `[[text]]`, etc.; «there are no scripts for the user to run») no tiene celda ni gancho para comportamiento. No hay `.pkmod` para la demo 1.0.

## 4. Lo que sí sería un mod de datos (y no cumple la demo)

Retocar los nombres/descripciones de la ranura 6 en `#5220–#5228` y `#5229–#5237` (p. ej. renombrar Camuflaje → Pintar) y los textos de ayuda asociados; el botón seguiría haciendo la transformación de Camuflaje (su comportamiento es del `main`). No se propone `mod.toml`: no satisface el objetivo.

## 5. Límites y pendientes ([NP])

- `[NP]` La dirección/función de `main` que abre la pantalla `itemcolor` (no hay desensamblado; el binario no contiene el nombre ni el hash).
- `[NP]` Semántica campo a campo de `#1187`, `#1453` y de las 26 tablas de 64 filas; y de los pares del registro de escenas (`0xc6e534d4`, `0xf3d15462`, `0x16ac4d88`, …).
- `[NP]` La tabla/bandera de compatibilidad «pintable» de objetos/bloques y la tabla de asignación especie→especialidad.
- `[NP]` Qué campo del índice/pool `0x6d011726` (o del registro) significaría «abrir esta pantalla»; se ha medido que contiene los 374 ids de escena y los nombres de UI, pero no su semántica.
- No se ha ejecutado el juego ni el emulador; ninguna predicción de pantalla se ha validado en runtime. No se ha tocado el save.
- Lo que **no** es prueba de inexistencia: estos `[NP]` no se usan para concluir «no existe»; la conclusión de código se apoya en las medidas positivas de §3 (0 referencias en contenedor y `.fdata`, 0 en los 36 scripts, 0 en `main`).

## 6. Evidencia y reproducción

Scripts y salidas en `informes/t_e9df3c44/` (`LEEME.md` con órdenes, `resumen.json` con cifras):

| fichero | qué mide | sello |
|---|---|---|
| `probe_01_textpool.py` → `salidas/01-textpool.txt` | 2.693 tablas textpool; tablas de 61 y 64 filas | [P: probe_01, 2026-12-19] |
| `probe_02_movimientos.py` → `salidas/02-movimientos.txt` | `#5220–#5228`, `#1187`, búsqueda de los 15 nombres | [P: probe_02] |
| `probe_03_especialidad.py` → `salidas/03-especialidad.txt` | `#5355–#5363` (pintar = 21), textos con «pintar», macros | [P: probe_03] |
| `probe_04_pintura_textos.py` → `salidas/04-pintura-textos.txt` | tablas/filas con «pint» y sus macros | [P: probe_04] |
| `probe_05_kscl.py` → `salidas/05-kscl.txt` | 374 `kscl`: tokens `itemcolor`/`skilllist` (grep de cadenas) | [P: probe_05] |
| `probe_06_nso_strings.py` → `salidas/06-nso-strings.txt` | cadenas de `main` (NSO descomprimido, md5 verificado) | [P: probe_06] |
| `probe_07_mensajes.py` → `salidas/07-mensajes.txt` | `#5409–#5417`, mensajes de Camuflaje/pintar | [P: probe_07] |
| `probe_08_scaneo_fdata.py` → `salidas/08-scaneo-fdata.txt`, `salidas/08-barrido.json` | 85.189 entradas `.fdata`: 36 bytecode, `itemcolor`, 3 hashes kscl, kscl por fichero | [P: probe_08, 2026-12-19] |
| `probe_09_kscl_tipo.py` → `salidas/09-kscl-tipo.txt` | 374 `kscl` con layout RDBExplorer (MIT): 7 tipos de sección, sin código; los 3 `itemcolor` | [P: probe_09, 2026-12-19] |
| `probe_10_bytecode.py` → `salidas/10-bytecode.txt` | 36 scripts `mud` (ScriptParser, RDBExplorer MIT): 85.898 instr., 359 nombres de host, 0 de paint/skill/UI | [P: probe_10, 2026-12-19] |
| `probe_11_referencias.py` → `salidas/11-referencias.txt` | contenedor (12.897): 0 hashes/`itemcolor`; registro `0x208be13a` (374 escenas); `main`: 0 hashes/`itemcolor` | [P: probe_11, 2026-12-19] |
| `probe_12_ids_escena.py` → `salidas/12-ids-escena.txt` | 3 ids de registro de escena en contenedor + 31 `.fdata` (85.189) | [P: probe_12, 2026-12-19] |
| `probe_13_movimientos_extra.py` → `salidas/13-movimientos-extra.txt` | descripciones `#5229–#5237`, `#1453`, perfil de columnas de `#1187` | [P: probe_13, 2026-12-19] |
| `probe_14_registro_ui.py` → `salidas/14-registro-ui.txt` | entrada 6222 = g1t (falso positivo); 374/374 ids de escena en `0x6d011726`; nombres de UI | [P: probe_14, 2026-12-19] |

Los bloques de salida citados en §3 son extractos literales (se omiten líneas repetidas de detalle); la salida íntegra está en `salidas/08-scaneo-fdata.txt`, `09-kscl-tipo.txt`, `10-bytecode.txt`, `11-referencias.txt`, `12-ids-escena.txt`.
