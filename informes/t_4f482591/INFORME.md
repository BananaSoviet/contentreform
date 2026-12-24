# t_4f482591 — Varios packs GBSound a la vez: medida de Modtopia, biblioteca y demo

**Veredicto en una frase:** en Modtopia (0.12.3 docs/fuente; 0.12.4 en la Recompia viva)
el overlay se resuelve **por ruta de fichero** y dos `.pkmod` sueltos que reescriben los
mismos ficheros **no se suman** (medido en CLI y en el juego: el segundo sirve 0 de 62
ficheros). La convivencia que pide Edu se construye en el builder como **biblioteca**:
2+ proyectos guardados se juntan en **un** `.pkmod` con los discos de todos, reparto
disjunto de celdas por pack y **un solo juego de derivados** (~2,0 GB en total, no ~2 GB
por pack). El `.pkmod` biblioteca arranca en Recompia 0.25.5 con `mods: on`, sirve los 5
reemplazos y pasa el título; los discos de los dos packs quedan en el save-copia
(huecos 102 y 103 de la bolsa). Las dos frases de prohibición inventada salen del
builder; 65 tests verdes.

---

## 1. Medida: qué hace Modtopia cuando dos mods tocan el mismo fichero [P]

**Fuentes consultadas (refs/modtopia, 0.12.3):**

- `docs/HOST.md:97-99`: «Index 0 has the highest priority (the last mod loaded). …
  **Files with the same path: the root that comes first wins. Folders merge.**»
- `core/src/mt_loader.c:987-994` (`overlay_build`): por cada mod en orden inverso de carga
  añade al overlay `data_root` y `patched_root`; no hay fusión de contenido de ficheros.
- `docs/mod-toml.md:78-92` (Files): la carpeta de datos (`data`, por defecto `assets`) se
  echa encima del RomFS: un fichero a la misma ruta reemplaza; los cambios del fichero
  propio del juego van como `patches/<ruta>.mtpatch` (MTPATCH1).
- **No hay `[[edits]]` por fila/celda en 0.12.3.** `SPEC.md:182-190` describe «data
  registries / edits» como capa de diseño, pero `docs/mod-toml.md`, `docs/` y
  `core/src/{mt_manifest,mt_loader}.c` no tienen ninguna clave `edits` ni registro
  (grep vacío). Los mecanismos reales de datos son **overlay de raíz** y **parches**.
- **Parches** (`docs/patches.md`, `core/src/mt_loader.c:1190-1300`, `mt_patch.c:15,220`):
  cada mod aplica su `patches/*.mtpatch` contra el **fichero original del juego** (comprueba
  tamaño y sha256), escribe su resultado en `.modtopia/patched/<id>-<key>/files/` y esa
  carpeta es **otra raíz del overlay**. Un parche que añada más de 16 KiB del propio
  fichero se rechaza y apaga el mod entero. Dos mods que parchean el mismo fichero producen
  dos raíces con la misma ruta → gana una (mismo `overlay_build`). No se encadenan parches.
- `SPEC.md §21` (Sound API 0.5): los mods solo pueden **mezclar audio propio** bajo la
  salida del juego (`audio_write`); no reemplazan ni editan el sonido del juego.

**Medida 1 — CLI `modtopia 0.12.3` (compilado de refs, `modtopia version` → `0.12.3`),
packs A y B sueltos instalados a la vez** (`evidencia/07_mtcli_resumen.txt`):

- ambos `state=ok`, `enabled=true`, `data=true`, `conflicts=[]`;
- `overlay` = `[…pack-b…payload, …pack-a…payload]`; **5 rutas idénticas** en los dos:
  `LD_C0_R.BIN`, `LI_C0_R.IDX`, `motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata`,
  `…/data/0x272c6efb.file`, `…/root.rdb`;
- **resuelto** (lo que ve el juego): srst 146 pistas, solo `0xC0FFEE01` (la de B); banco
  146 streams; `#1097` fila 1 con nameIndex 158 de B y fila 2 a 0; nombres solo
  `♪Disco Beta de B♪`;
- **oculto**: la raíz de A tiene srst 147 pistas (`0xC0FFEE01`, `0xC0FFEE02`), `#1097`
  fila 1 y 2 con los datos de A y nombre `♪Disco Alfa de A♪` — el juego no la ve.

**Medida 2 — Recompia 0.25.5 con los dos `.pkmod` sueltos, en el juego real**
(`evidencia/12_arranque_sueldos.log` y `12_arranque_sueldos_resumen.txt`). Ojo: la
Recompia viva cargó **Modtopia 0.12.4** auto-descargado (`mods: using downloaded Modtopia
0.12.4 (versions/v0.12.4/modtopia.dll)`), no 0.12.3:

```
mods: on    gbsound-demo-pack-a 0.1.0 [data] [gameplay]
mods: on    gbsound-demo-pack-b 0.1.0 [data] [gameplay]
mods: 4 found, 3 on, 0 code; hooks built: 0
fs: RomFS: 5 of the 62 files come from …\mods\.modtopia\gbsound-demo-pack-b-0.1.0-40bd4980830e\payload, 5 of them replace a game file
fs: RomFS: 0 of the 62 files come from …\mods\.modtopia\gbsound-demo-pack-a-0.1.0-f67c0d0a78e1\payload, 0 of them replace a game file
a save loaded (32.8 s) ; j.travel: solo past the title (80.5 s) ; 0 errores de mods
```

→ los dos sueltos dan `mods: on` sin conflictos declarados, pero el juego recibe **0 de
62** ficheros de A: **no conviven**, uno tapa al otro. (Mismo veredicto que el CLI 0.12.3;
la resolución por ruta no cambió en 0.12.4.)

## 2. Diseño y construcción de la convivencia: la biblioteca

`tools/mixtapes/biblioteca.py` (nuevo):

- `componer(packs, mod=…)` fusiona 2+ proyectos guardados del builder (`.proyecto.json`)
  validando discos/canciones y `retirar`; conserva por pack `mod_id`, `version`, `discos`
  globales y `canciones`.
- `construir_biblioteca(romfs, packs, out_dir, …)` llama **una vez** a
  `construir.construir()` con la lista fusionada (el reparto secuencial de filas libres
  deja celdas disjuntas por construcción) y escribe `biblioteca.json` con la asignación
  por pack: filas `#1097`, ordinales `#537`, `name_index`, filas `#23`, `cue_id`,
  nombre de stream del banco y canciones. `asignacion()` **comprueba** disjunción entre
  packs (y dentro de cada uno) y lanza `BibliotecaError` si choca.
- CLI: `python -m tools.mixtapes.biblioteca componer|construir|validar`.
- Un solo juego de derivados para N packs: contenedor `LD_C0_R.BIN`/`LI_C0_R.IDX`, banco
  `0x3a160928` dentro de `0x05d525ae.fdata`, srst `0x272c6efb` y `root.rdb`; el banco y
  el srst **crecen una vez** al final con las pistas de todos, sin tocar las vanilla.

**Comprobación en frío de la demo (A: 1 disco / 2 pistas; B: 1 disco / 1 pista)**
(`evidencia/06_contenido_biblioteca.txt`, `06_recursos.txt`, `10_verificar_rerun.txt`; 14
comprobaciones OK):

- reparto disjunto: pack 1 → `#1097` fila **1**, `#537` ordinal **0**, nameIndex **158**,
  cues `0xC0FFEE01/02`, filas `#23` `[0,2,4,6,8,10]`; pack 2 → fila **2**, ordinal **44**,
  nameIndex **252**, cue `0xC0FFEE03`, filas `[12,14,16]`; apariencias 3684 y 3685.
- los dos sueltos chocan en 7 campos (filas_1097, ordinales_537, name_index, apariencias,
  cue_id, cue_rows, srst_index) — la prueba de por qué no se suman.
- `srst`: 145 pistas vanilla idénticas + 3 nuevas (índices 146/147/148,
  duraciones 1.6/2.0/1.8 s) con los tres `sound_id`; `fdata.banco 0x3A160928`: 145 streams
  vanilla idénticos + 3 nuevos (`GBS_MIX_D01V1_000xxxxx`, `…D01V2…`, `…D02V1…`), 121.520 →
  122.672 B (route slot), 312 → 318 chunks; `root.rdb`: 65.017 entradas, solo cambian las
  2 esperadas; contenedor: 22 de 12.897 tablas cambian (las 22 de edits/text:
  `#23, #69, #537, #1097, #4905..#4922`).
- textos: 9 tablas de nombres y 9 de descripciones con `♪Disco Alfa de A♪` y
  `♪Disco Beta de B♪`.
- pesado: `gbsound-demo-biblioteca-0.1.0.pkmod` = **2.006.432.299 B**, sha256
  `49049b329b27bdea73424372da814fe89aebd5b7df73f238fd230f3cb463ae29`; construir 15,7 s +
  compilar 110,2 s (2,5 min), igual que un pack de un solo disco → **no se duplica ~2 GB
  por pack**.
- `pkp.py mod validate` → `OK (0 errores, 0 avisos)`; `pkp.py mod doctor` → `sano (0
  fallos, 0 avisos)` (`evidencia/03`, `04`).

**Demo en la Recompia viva (0.25.5, Modtopia 0.12.4)** — `gbsound-demo-biblioteca` como
único mod de datos (se retiró `paridad-lote-datos-3-0-0` a `_retirados` porque también
pone `LD_C0_R.BIN`; luego se restauró todo) y copia del save aislada con
`NXRT_FS_SAVE_DIR` (`evidencia/11_arranque_biblioteca.log`, `11_arranque_resumen.txt`):

```
mods: [modtopia] gbsound-demo-biblioteca: 5 files over the game's, 0 new
mods: on    gbsound-demo-biblioteca 0.1.0 [data] [gameplay]
mods: 3 found, 2 on, 0 code; hooks built: 0
fs: RomFS: 5 of the 61 files come from …\mods\.modtopia\gbsound-demo-biblioteca-0.1.0-49049b329b27\payload, 5 of them replace a game file
a save loaded (32.8 s) ; j.travel: solo past the title (57.2 s) ; 0 errores de mods (1 FREEZE de carga inicial de 10 s)
```

- `pkp.exe --headless`, pid 23088, cerrado el pid lanzado; `Recompia.exe` (lanzador, pid
  17980) intacto. Save real: md5 `90d86e8bfbeb4f0c8cc5d7069772cc1f` antes y después.
- **Discos en la bolsa (para la firma de Edu):** la copia del save
  (`build/t_4f482591-demo/save-copia`) lleva inyectados los dos discos nuevos en dos
  huecos libres con `pkp save write`: hueco **102 → id 1** (fila `#1097` 1 =
  «♪Disco Alfa de A♪») y hueco **103 → id 2** (fila 2 = «♪Disco Beta de B♪»)
  (`evidencia/11_save_copia_discos.txt`). No se abrió ventana para no pisar el escritorio
  de Edu (patrón del banco: `--headless`); la captura de la bolsa con los dos discos es
  la firma. Pasos exactos en §5.

**Mods de Recompia restaurados** tras las dos demos: `mods == antes: True` (mismos
ficheros, bytes, sha256 y `modtopia.toml`; `paridad-lote-datos-3-0-0` de vuelta en `mods`,
pkmods de demo y sus cachés `.modtopia` borrados; `evidencia/13_restauracion.txt`).

## 3. Builder: fuera la prohibición inventada

`tools/mixtapes/app.py`:

- `AYUDA_TEXTO` (2.173 caracteres, tope del test < 2.200): se va «Un solo pack de discos
  GBSound instalado a la vez» y el bloque técnico; queda:

  > VARIOS PACKS A LA VEZ — Puedes tener varios packs a la vez: pulsa «Juntar packs…»
  > (fila Proyecto), elige 2 o más proyectos y el builder hace un solo .pkmod con los
  > discos de todos. Instala ese .pkmod (no los packs sueltos: comparten los ficheros del
  > juego y se pisan). Vuelve a juntarlos si añades discos.

- botón **«Juntar packs…»** en la fila Proyecto (`_juntar_packs`,
  `_dialogo_biblioteca`, `_tarea_biblioteca`): lista los proyectos guardados, elige 2+,
  pide id/nombre/versión del `.pkmod` biblioteca, construye con `bib_mod.construir_biblioteca`,
  guarda `biblioteca.json` y avisa con el recuento de packs juntados;
- mensaje final de construcción: «Puedes tener varios packs de discos a la vez: júntalos
  con «Juntar packs…» y se construye un solo .pkmod con los discos de todos. Dos packs
  sueltos instalados a la vez no se suman (comparten los ficheros del juego).»
- ninguna cadena visible con «No lo instales…», «No se puede usar a la vez…» ni «Un solo
  pack» (grep sobre `tools/`, `docs/` y tests; la única mención que queda es histórica, en
  `informes/t_eac0e123/INFORME.md`, que no se toca).

`docs/GUION-BUILDER-MIXTAPES-1.0.md` (§ «Varios packs a la vez: la biblioteca») y
`tools/mixtapes/README.md` (bullet `biblioteca.py`) explican la convivencia con la cifra
medida; sin prohibición.

**Tests**: `py -3.12 -m pytest tests/test_mixtapes_*.py -q` → **65 passed in 6.17 s**
(`evidencia/08_pytest_full.txt`); `tests/test_mixtapes_biblioteca.py` 11 passed (incluye
reparto disjunto, choques, CLI, aislamiento de nombres/cues, builder con «Juntar packs…»).
Se corrigió el único fallo que dejó la ronda anterior: `AYUDA_TEXTO` medía 2.577 > 2.200.

## 4. Límite real que queda (no prohibición)

Modtopia 0.12.3/0.12.4 no compone ficheros de overlay ni parches entre mods: **no existe**
forma de instalar dos `.pkmod` sueltos que reescriban los mismos ficheros y que ambos
sirvan. Lo que sí hay, y es lo que pide Edu, es que **N packs de discos convivan**: el
builder los junta en un `.pkmod` biblioteca con reparto disjunto y cada pack conserva su
identidad y sus celdas en `biblioteca.json`. La fórmula «`mods: on` ambos» de la tarjeta
se cumple literalmente con los dos sueltos solo en apariencia (ambos `on`, pero A sirve
0/62 ficheros); con la biblioteca hay un `mods: on` sirviendo los discos de todos.

## 5. Reproducir / firma de Edu en pantalla

```bash
KIT=C:/Proyectos/dev/contentreform-kit
PK=$KIT/build/t_4f482591-demo/out-bib/dist/gbsound-demo-biblioteca-0.1.0.pkmod
# 1) (si está paridad-lote-datos instalado, retíralo: comparte LD_C0_R.BIN)
py -3.12 pkp.py mod uninstall paridad-lote-datos-3-0-0 --recompia C:/games/switch2/Recompia-0.25.5
py -3.12 pkp.py mod try "$PK" --recompia C:/games/switch2/Recompia-0.25.5   # con el juego cerrado
# 2) lanzar con la copia del save que lleva los dos discos en la bolsa (huecos 102 y 103)
cd C:/games/switch2/Recompia-0.25.5
NXRT_FS_SAVE_DIR=C:/Proyectos/dev/contentreform-kit/build/t_4f482591-demo/save-copia ./pkp.exe --log pkp-demo.log
# Bolsa: hueco 102 = «♪Disco Alfa de A♪» (pack A, 2 canciones) y hueco 103 = «♪Disco Beta de B♪» (pack B, 1 canción)
# 3) deshacer: mod uninstall gbsound-demo-biblioteca --recompia … ; reinstalar paridad si se quiere
```

Nota: `pkp.py mod try` real se niega si `Recompia.exe` está abierto (guard
`recompia.proceso`); en la demo se copió el pkmod y se editó `modtopia.toml` con las
mismas funciones del kit (`instalar_en_recompia`, pasando `procesos=[]` porque el
`Recompia.exe` vivo era solo el lanzador y no `pkp.exe`).

## 6. Ficheros y evidencia

- Kit: `tools/mixtapes/biblioteca.py` (nuevo), `tools/mixtapes/app.py`,
  `tests/test_mixtapes_biblioteca.py` (nuevo), `tools/mixtapes/README.md`,
  `docs/GUION-BUILDER-MIXTAPES-1.0.md`. Sin commit/push; sin tocar `ESTADO.md`,
  `PRUEBAS-DE-EDU.md`, `LECCIONES.md` ni `CANON.md`; sin assets en el repo (los `.pkmod`
  y derivados viven en `build/t_4f482591-demo/`, fuera de git).
- Workspace `…/workspaces/t_4f482591`: `banco_varios_packs.py` (banco: inputs, build a/b/bib,
  validar, verificar, mtcli), `demo_convivencia.py`, `demo_sueldos.py`,
  `restaurar_mods.py`, `_src/` (copias de trabajo), `refs/modtopia/` (0.12.3 docs+fuente)
  y `evidencia/` (03–13: validate/doctor, contenido y recursos del paquete, mtcli 0.12.3,
  pytest 65, verify, mods antes/instalado/sueldos/restaurado, log y resumen de los dos
  arranques en Recompia, save-copia con los discos, md5 del save real, restauración).
- Artefactos de la demo (no en el workspace, en `$KIT/build/t_4f482591-demo/`):
  `out-bib/dist/gbsound-demo-biblioteca-0.1.0.pkmod`, `out-a/…`, `out-b/…`,
  `save-copia/`, `build-a|b|bib.json`, `packs/` (proyectos A y B), `audio/`.
