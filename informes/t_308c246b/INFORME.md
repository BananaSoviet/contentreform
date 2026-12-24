# t_308c246b — Fila 11 (`[[aoc]]`) en 3.0.0: medición, demo de banco e isla ensueño

Fecha: 20-dic-2026 (actualizado 21-dic-2026 con la decisión de Edu). Workspace de la tarjeta; sin commit (regla de la tarjeta).
Estado del árbol de `contentreform-kit`: hay cambios sin commitear de **otras** tarjetas
(`pokopia/cli.py`, `pokopia/mod/*.py`, `tools/mixtapes/*`, `informes/t_eac0e123/`); esta tarjeta
solo añade `informes/t_308c246b/`. El dump y los saves se han leído; el `pkp.ini` real no se ha tocado
(sha256 antes/después idéntico, abajo). No se ha instalado nada en el juego ni lanzado.

## DECISIÓN DE EDU (21-dic-2026): **(b)** — aplicada en esta tarjeta

Cita literal de la elección: «(b) Localización visible por EditMap (dato) + Isla Ensueño custom aparte
(rejilla por código; su contenido, por datos)». El «por código» es la **rejilla/mapa**; bloques,
muebles, hábitats y demás contenido nuevo van por **datos (CR)**.

Consecuencias y estado:

1. **Fila 11 = localización visible con `[[edit_map]]`** (dato, ya operativo en el kit). Evidencia: la
   demo de `t_739db6cb` (`ejemplos/editmap-rejilla-3-0-0/mod.toml`, informe `informes/t_739db6cb/INFORME.md`
   §0): sobre copia del `STGDAT02` 3.0.0 cambian **19 celdas** (16 de una copia 4×4 de tierra sobre agua
   + 3 de agua a tierra), `grid_md5 86ad0271… → 42c66812…`, `roundtrip_ok`, backup + `pkp save undo`
   restaura el md5 original. La fila se cierra con eso; no se añade otra demo de «mapa nuevo».
2. **`[[aoc]]` no da mapa**: solo declara, instala y cuenta el add-on (índice 1..2 como «DLC poseído»);
   el juego no abre su RomFS (medido abajo). La demo de banco de `GUION-BANCO.md` queda como prueba de
   falsación de esa medida, no como entrega de Fila 11.
3. **Isla Ensueño custom va a tarjeta aparte**, ya abierta por la coordinación: `t_54d705f5` («Isla
   Ensueño custom (stage 0xb): rejilla/mapa nuevo por parche de código + contenido por datos (CR) —
   medir entrada de código y mínimo demostrable»). Requisito explícito: parche de código para la
   rejilla/generador; su contenido, por datos.

## Veredicto medido

1. **El add-on no puede entregar una localización custom visible en 3.0.0**: el juego nunca abre el
   RomFS de un add-on. `pkp.log` del banco 3.0.0 registra las llamadas `aoc:u` del juego
   (`CountAddOnContent` 2 veces, `ListAddOnContent` 1 vez) y **0** llamadas a
   `OpenDataStorageByDataId` / `MountAddOnContent` / `PrepareAddOnContent` / `NotifyMountAddOnContent`.
   El runtime sirve el RomFS del add-on en `OpenDataStorageByDataId` y **lo registra** (`fs.cpp:937-941`),
   así que la ausencia es prueba de que el juego no lee ni el `STGDATnn` ni ningún fichero del add-on.
   El propio NSP del DLC real (105.616 B) solo lleva un `data` de 5 B (`0000\n`) en su romfs.
2. **Lo único que hace un add-on es anunciar el índice como "DLC poseído"**. Código del juego 3.0.0
   (`main`, md5 `daa7f2edaf33ff5a064f20d9cf151dd4`):
   - `Item::InitAddOnEntries` (`0x14dc14`) pre-registra entradas de índice **1, 2 y 3**.
   - `Item::RefreshAddOns` (`0x14dec0`) recorre `ListAddOnContent` y marca `owned` (`+0x18`) en cada
     entrada listada.
   - `Item::IsAddOnOwnedHere` (`0x1243c0`) solo acepta argumento `1..2` (`sub w9,w9,#1; cmp w9,#1;
     b.hi → 0`); el helper offline `0x3f809c` también acepta `1..2`; `Item::IsAddOnUsableInWorld`
     (`0xba1c08`) lo llama en `0xba1c4c` y `0xba1e78`; `Session::IsAddOnOwnedForSession` (`0x59c918`)
     en online. 76 llamadas BL a `IsAddOnOwnedHere` en el binario.
   - El índice **1** es el DLC real (`0400A3A01EE4D001`, reservado en el kit); el **2**
     (`0400A3A01EE4D002`) es el primer hueco. No se ha medido en los datos de 3.0.0 ningún mapa/área
     asociada al índice 2; los datos de 3.0.0 no traen DLC 2 (Edu, canon 20-dic: «El 2 es solo
     cosmético y fotografía»).
3. **Qué es un mapa/localización realmente**: un **STGDATnn es una zona del save**, no un fichero de
   romfs. Formato (referencia: `cycalo/Pokopia-Editor`, `pokopia_island.py`, citado en
   `pokopia/save/mapgrid.py`): cabecera de **`0x124` B** (magic `0x31227687` en +0, version en +4,
   longitud en +0x10) y cuerpo **zlib de 138.411.448 B** desde `0x124`; rejilla
   2048×128×2048 por chunks; `STGDAT%02d.BIN` se formatea desde un índice de byte del sistema de
   guardado (`main` `0x613168`: `ldrb w3,[x8,#0x118]; bl 0x1268e70`; también `0x6140bc/0x61604c/0x616170`).
   Censo de **todas** las carpetas de save del emulador (`Recompia-0.25.5/save`, 15 carpetas con
   `CMNDAT.BIN`): las únicas zonas vistas son **01, 02, 03, 04, 05 y 12**; **nunca 11** (ni 06-10, 13-17).
   Evidencia: `evidencia/save-zonas.txt` y `evidencia/isla-ensueno-generador.txt` §7.
4. **Isla Ensueño = stage `0xb` (11), tipo 2 de la tabla de stages; rejilla GENERADA en código, no leída
   de STGDAT ni de romfs (medido en 3.0.0, 2.ª vuelta)**. Cadena ejecutada y verificada
   (`herramientas/medir_isla_ensueno.py`, 34 checks, salida en `evidencia/isla-ensueno-generador.txt`):
   - **Tipo 2**: `Stage::IsDreamStageType` (`0xa92fe0`) lee el byte de tipo de la fila de stage en
     **`+2`** (`0xa93064: ldrb w8,[x8,#2]; cmp w8,#2; cset w0,eq`), con fila por defecto en
     `main+0x373c344`. Esa dirección cae en **BSS** (`data` acaba en `0x364c520`; `main+0x373c344` está
     982.564 B por encima) → la tabla de stages se inicializa en runtime, no es una entrada directa del
     contenedor.
   - **Petición**: `Event::CbIslandTrip` (`0x4f2d68`) saca tema y seed del objeto del viaje y llama a
     `Travel::RequestIslandTrip` (`0xa6fc4c`), que si el tema es 0 hace *tail* a
     `Travel::RequestPlainDreamIsland` (`0xa67e80`: `cbz w2,#...`; `bl 0x2473dc`; `str w8,[x19,#4]`;
     `strb wzr,[x19,#0x1dc]`; si seed==0 deja fase `0x11`; anuncia con `0x44f258(p,8)`) y si hay tema
     pasa por `Travel::IslandRequestMachine` (`0xa67740`). Ambos requests escriben el seed en
     `[[0x36e30c50]+0xb8]+0xa1ec` con el setter `0x2473dc` (solo esos dos llamantes en todo el binario);
     el tema lo deja `0xa68254` en `+0xa1f0`.
   - **Seed del día**: cuando el seed no viene dado, `0x162924` lo deriva del **reloj** (`0x126ee7c` /
     `0x2e325c`, hash con constantes `0x9e3779b9`/`0xc6ef3720`) y lo guarda en `+0xa1ec`; sus dos
     llamantes son el FSM del viaje (`0xa64bc8` y `0xa66510`, dentro de `0xa65958`). Encaja con el canon
     de Edu: «una isla por día».
   - **Generador** (no hay carga de STGDAT en esta cadena): `0x163de0` (lee el tema de `+0xa1f0`, resuelve
     filas de stage, **reintenta hasta `0x62` veces** si el intento se descarta) → `0x164120` (valida
     rango `0x20..0x100`, llena una **tabla hash de 0x100 B** en `+0xa010` con `strb w27,[x9,x8]`) →
     `0x168440` (pasa el puntero al seed) → `0x16ff20`, que **escribe celdas** en la rejilla
     (`0x17014c: strh w15,[x8]`, `0x170150: strh w12,[x8,#2]`, `0x170158: strb w8,[x5,x12]`) con alturas
     derivadas del hash de seed+coordenadas. Llamantes: `0x163de0`←`0x2464a0`←`0x2461a0`←`0x245c4c`
     (tarea lanzada por vtable, sin BL directo; el eslabón que la dispara no está identificado).
   - **Vuelta**: el FSM (`0xa65958`) guarda el stage actual en el byte de save `R+0x75f7c2`
     (`0xa66680`), y `FileStageMove` (`0xc7ae0`) solo se usa para **volver** (a `0xc`
     en `0xa666b4`; al stage de estado `+0x1f0` en `0xa66930`, que escribe `0xa6a720`/`0xa6a97c`; y
     desde `R+0x75f7c2` con `0x11 → 0xc` en `0xa67214`). No hay `FileStageMove` a `0xb` en la isla.
   - **No persiste**: no hay `STGDAT11.BIN` en ninguna de las 15 carpetas de save medidas, mientras
     `STGDAT12.BIN` (stage `0xc`, town) aparece en 12 de las 15. Además el save solo escribe STGDAT en kinds
     distintos de 2..4 (`Save::WriteSaveRequest`) y el autosave de visitante es kind 3
     (`ChooseAutosaveKind`), que «nunca STGDAT».
5. **La ruta Isla Ensueño se agota para un mod de datos (CR) en 3.0.0**: la rejilla del stage `0xb` no
   existe como dato en ningún sitio que CR pueda escribir (ni STGDAT en el save, ni tabla de stages en
   el contenedor); la sintetiza el código a partir de seed (reloj) y tema. Un «isla ensueño custom»
   exigiría **parche de código** (generador `0x163de0`/`0x164120`/`0x16ff20`, o forzar seed/tema en
   `0xa67e80`/`0xa68254`) o una entrada de stage nueva con su STGDAT y su load_mode=1, que tampoco
   existe en los datos de 3.0.0 medidos.
6. **Discrepancia con la nota del mapping (medida)**: el mapping 3.0.0 dice «romfs table 1183, filas de
   8 B, +2 = tipo». Medido en el contenedor **3.0.0** (`LD_C0_R.BIN` md5 `13b92e73…`,
   `LI_C0_R.IDX` md5 `4b20a316…`, **12.897 entradas**): la entrada **#1183** tiene `raw=128`, `packed=256`,
   `flag=1`, payload de **128 B** (`10 00 00 00 00 00 00 00` en 0, ceros en 1..8, `64 64 0a 04` repetido en
   `0x4c..0x58`, `03 06 00 00` en `0x50`/`0x54`, y filas 0x0b/0x0c a cero), **sin fila de stage 0xb con
   tipo 2** en ninguna lectura de filas de 4/8/16 B. Barrido de las 12.897 entradas (payload 96..4096 B,
   strides 4/8/16/24/32, firma «filas 1..5 tipo 1 y 0xb tipo 2 o 0xc tipo 3»): **0 candidatas**. La nota
   parece referirse al contenedor de **2.0.1a** (12.298 entradas), que este perfil no puede leer por el
   fusible de solo lectura del dump; queda como **corrección pendiente para el dueño del mapping**, no
   afecta a la conclusión de tipo 2 (medida en el código: `ldrb [x8,#2]; cmp #2`).

## Propuesta de redefinición de Fila 11 (resuelta: Edu eligió **(b)** el 21-dic-2026)

Se conserva el texto de las tres opciones como registro. Con lo medido, la fila 11 tal como estaba
(«mapa nuevo vía add-on + rejilla STGDAT propia que se vea en el mundo») **no es alcanzable con datos
en 3.0.0**: ni el add-on se lee (punto 1) ni la isla ensueño se apoya en una rejilla almacenada
(puntos 4-5). Opciones que se propusieron:

- **(a) redefinir Fila 11 como «add-on declarado, instalado y listado»** (lo que el kit ya hace y lo
  único que el juego consume: `CountAddOnContent`/`ListAddOnContent` → `owned` para índices 1..2). Se
  firma con la demo de banco de `GUION-BANCO.md`/`evidencia/validacion.txt`.
- **(b) mover «localización custom visible» a `[[edit_map]]` sobre zona del save**, que sí es una
  rejilla que se ve y se retira (ya operativo en el kit; ver `ejemplos/editmap-rejilla-3-0-0/` y
  `informes/t_739db6cb/INFORME.md`), y abrir tarjeta aparte «isla ensueño custom (stage 0xb)» con el
  requisito real: **parche de código** en el generador o el par de seed/tema, fuera de CR.
- **(c) descartar `[[aoc]]` como vía de mapa** (ya demostrado); un mapa nuevo real por tabla de stages
  exigiría además tocar la tabla de stages, que en 3.0.0 es de runtime (BSS) y no se ha localizado en
  el contenedor.

## Qué se entrega

- `informes/t_308c246b/demo/mod.toml` — mod de demo `aoc-indice2-demo`: `[[aoc]] index=2`, `name`,
  `grid = mapas/STGDAT06` (sin binarios en el repo).
- `informes/t_308c246b/demo/preparar_y_validar.py` — genera en `build/t_308c246b/` (fuera del repo) una
  rejilla **real 3.0.0** (clon de `STGDAT02` con celda propia) y ejecuta toda la validación en frío.
- `informes/t_308c246b/demo/preparar_isla_ensueno.py` — prueba de falsación de la ruta isla ensueño:
  copia el save 3.0.0 del banco a `build/t_308c246b/isla-ensueno/banco-copia/G00` y escribe ahí un
  `STGDAT11.BIN` propio (clon con celda marcada); la predicción está en `evidencia/isla-ensueno-prueba.txt`.
- `informes/t_308c246b/herramientas/` — `extraer_nso.py` (main 3.0.0 → segmentos en `build/`),
  `d.py`/`win.py`/`xref.py` (desensamblado/xref con capstone), `medir_isla_ensueno.py` (34 checks y
  evidencia). Requieren `python3` con capstone (5.0.7).
- `informes/t_308c246b/evidencia/` — `aoc-runtime.txt`, `dlc-nsp.txt`, `main-addon.txt`,
  `isla-ensueno.txt`, `isla-ensueno-generador.txt` (nueva), `isla-ensueno-prueba.txt` (nueva),
  `save-zonas.txt`, `validacion.txt`, `tests-aoc.txt`.
- `informes/t_308c246b/GUION-BANCO.md` — pasos y resultado esperado en el banco (prueba 1 add-on y
  prueba 2 isla ensueño).

## Validación en frío (evidencia literal en `evidencia/`)

- `pkp mod validate` → `{"ok": true, "errors": []}`.
- `pkp mod apply --dry-run` → `ok: true`, `written: false`; md5 del contenedor antes = después.
- `pkp mod try --seco` → exit 0.
- `pkp mod pack` → `build/t_308c246b/pkmod/aoc-indice2-demo-0.1.0.pkmod` sha256 `6635c90d…e6c8`;
  dentro: `aoc/0400A3A01EE4D002/romfs/STGDAT06` (3.569.708 B) y `placeholder.txt` (0 B).
- `pkp mod install --overlay build/t_308c246b/store --crear --forzar` → ok.
- `pkp mod aoc-ini pkp.ini --copia build/t_308c246b/pkp-copia.ini --aoc-dir <store>/aoc` → copia con
  `aoc_dir = …` en `[fs]`; sha256 original `ef17d95d…2474` intacto.
- `pkp mod uninstall aoc-indice2-demo --forzar --sin-verificar` → `removed: true`, `aoc: declarados 2,
  verificados 2, retirados 2`, `errores: []`.
- Suites: `pytest tests/test_mod_aoc.py tests/test_mod_aoc_zip_slip.py` → **21 passed**.
- **2.ª vuelta (nueva)**: `python3 informes/t_308c246b/herramientas/medir_isla_ensueno.py` → `TODO OK
  (34 checks)`, escribe `evidencia/isla-ensueno-generador.txt`
  (`python3 informes/t_308c246b/herramientas/extraer_nso.py` antes, si `build/t_308c246b/nso300/` no existe:
  `main md5 daa7f2ed…`, 3 segmentos con `sha256_match=True`).
- `python informes/t_308c246b/demo/preparar_isla_ensueno.py` → `origen sha256 antes = despues: True`;
  `STGDAT11.BIN` 8.349.081 B, `roundtrip=True`, celda `(991,68,766)=161` releída 161.

## Límites y lo que falta

- No se ha hecho el arranque en banco (lo coordina el asistente). Predicción fuerte: **no aparece
  ningún mapa**; `CountAddOnContent: 2`, `1 of 2 add-ons`, 0 `OpenDataStorageByDataId`.
- La decisión de Edu (21-dic-2026) fue **(b)**: Fila 11 cerrada como `[[edit_map]]` (dato); la isla
  ensueño custom sigue en `t_54d705f5` con requisito de parche de código para la rejilla y el
  contenido por datos. Lo que aquí queda de la isla es la medición que justifica el parche (puntos 4-5).
- No se ha identificado el eslabón que dispara la tarea `0x245c4c` (se entra por vtable) ni el
  `mov ... #0xb` que pondría el stage 0xb en el viaje; sí está medido que el generador consume
  `+0xa1ec/+0xa1f0` (solo escritos por los requests de isla) y que no hay STGDAT11 en 15 carpetas de save.
- La tabla de stages no se ha localizado en el contenedor 3.0.0 (punto 6); el contenedor 2.0.1a no es
  legible por este perfil (fusible del dump), así que la nota «table 1183» no se ha podido contrastar
  en su contenedor original.
- El índice 2 del add-on puede desbloquear algo tras `IsAddOnOwnedHere(…,2)` (8 sitios de llamada en el
  binario, sin cadena que los nombre); no medido en partida.
- No se ha ejecutado la suite completa del kit (solo tests aoc: 21 passed); no se ha tocado código del kit.

## Qué mira el revisor (cómo firmar)

1. Decisión de Edu: comentario de `asistente` del 21-dic-2026 en esta tarjeta — **(b)**. Fila 11 =
   localización visible con `[[edit_map]]`; evidencia en `informes/t_739db6cb/INFORME.md` §0 y
   `ejemplos/editmap-rejilla-3-0-0/mod.toml` (19 celdas, `grid_md5` 86ad0271… → 42c66812…, `undo`
   restaura); isla ensueño custom en `t_54d705f5` (parche de código para la rejilla; contenido por datos).
2. Add-on (medición): `grep -n 'aoc' C:/Games/switch2/Recompia-0.25.5/pkp.log` → 202-203, 770-771;
   `grep -c OpenDataStorageByDataId …/pkp.log` → 0; leer `evidencia/aoc-runtime.txt` y
   `evidencia/main-addon.txt`; reejecutar `python informes/t_308c246b/demo/preparar_y_validar.py`.
3. Isla ensueño (medición): `python3 informes/t_308c246b/herramientas/extraer_nso.py` (si hace falta)
   y `python3 informes/t_308c246b/herramientas/medir_isla_ensueno.py` → `TODO OK (34 checks)`; contrastar
   con `evidencia/isla-ensueno-generador.txt` (cadena de llamadas, seed del reloj, generador, BSS,
   entrada #1183 y censo de saves).
4. Prueba de falsación: `python informes/t_308c246b/demo/preparar_isla_ensueno.py` y leer
   `evidencia/isla-ensueno-prueba.txt`; en banco (opcional) viajar a una isla ensueño con esa copia y
   comprobar que la rejilla no es la inyectada.
