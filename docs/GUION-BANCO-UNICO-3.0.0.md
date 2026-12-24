# Guion de banco único 3.0.0 — texto + disco H0 + Shinydex Gyarados en un solo `.pkmod`

> **Ronda 4 (21-dic-2026, `t_38d2d865`, receta v7)**: **solo cambia el color de Gyarados**;
> la ronda 3 (v5) rechazaba en pantalla (cabeza mitad gris, cresta/frillo/cola grises, corona
> marrón) y la v6 dejaba blancas las aletas de cabeza y cola (en pantalla, grises). La receta
> es la **plantilla de serie por color** (sin mapa anatómico): en la región cabeza **todo lo
> opaco** de su atlas (azul claro, azul oscuro de la corona, blanco y gris de frillos, aletas
> dorsales y cola) → **rojo `(233,52,58)`** del cuerpo, salvo boca/lengua conservadas; región
> cuerpo: azul → mismo rojo, crema del vientre intacta, dientes blancos; sombra blanca =
> identidad. **`0x738d2a35.fdata` sha256 `1ef6f12f…`** (719.767.549 B, original `d7103a51…`),
> paquete de prueba `build/pkmod/shinydex-gyarados-0.1.0.pkmod` (711.983.012 B, sha256
> `d60a210b…`, solo el bundle de mundo: los iconos G3 firmados no entran en la receta). El
> **banco único compuesto** (`build/banco-unico-3.0.0`, `4b9ef3c4…1aa8`) aún lleva la v5: hay
> que recomponerlo con el `0x738d2a35.fdata` v7 y conservar los iconos `0x00011c54.fdata`
> (`352787a4…`, G3). Informe de la ronda: `informes/t_38d2d865/INFORME.md`.
>
> **Ronda 3 (20-dic-2026, `t_a8f6fa17`)** sobre la ronda 2b (`t_0c419417`). **Solo cambia el color
> de Gyarados** (receta v5 por pieza anatómica, `t_130cbd5b`); texto R1–R3, disco H0 y todo lo
> demás quedan **igual que en la ronda 2 firmada por Edu** (T1–T3, D1, D2, G3, N1, R). Paquete
> vigente: **`4b9ef3c4…1aa8`** (2.864.031.730 B, ZIP clásico de 32 bits).
> La ronda 2 (`t_0c419417`) partió de la ronda 1 (`t_a8976b70`) con las tres correcciones de la
> firma de Edu del 19-dic 22:45: texto R1–R3 con el arreglo de punteros de `#4919` y glifo vanilla
> `♪` (`t_f07c376f`), disco H0 con la **canción real** en dos versiones (`t_fb09fd5c`) y Gyarados
> con la receta de color v2 (`t_7c2d6e45`). Sustituye a `docs/GUION-BANCO-EDITDATA-3.0.0.md`,
> `docs/GUION-BANCO-H0-3.0.0.md` y `docs/GUION-BANCO-SHINYDEX-GYARADOS-3.0.0.md` (quedan como
> referencia histórica). Paquetes obsoletos: r1 `f1c6cf19…0dd1`, r2 `81cb3496…d599` (rechazado por
> Modtopia: ZIP64), r2b `60a4994b…cd08` (firmado salvo G1/G2; se sustituye por el de esta ronda).
>
> **Por qué hay ronda 2b (historial):** Modtopia 0.12.3 lee el ZIP a mano (`mt_zip.c`): no soporta
> ZIP64 y toma el offset de la entrada central como `u32` sin mirar el campo extra
> (`mt_zip.c:271,297`). Con el paquete r2 (2,864 GB), `zipfile` puso el extra ZIP64 y `0xFFFFFFFF`
> en el offset de `root.rdb` (la única entrada con offset ≥ 2 GiB, al ser la última) → `a damaged
> entry`. El formato ZIP clásico admite offsets de 32 bits hasta 4 GiB: `_zip_determinista` sube
> `ZIP64_LIMIT` a 2**32-1 mientras escribe (`pokopia/mod/overlay.py:492-524`, `_ZipClasico`) y el
> paquete sale sin ningún registro ZIP64. No se ha tocado ni una celda de la receta.
>
> **Estado del paquete r2b (`60a4994b…cd08`): probado en arranque — PASA** (asistente, 20-dic
> 05:21-05:22): Modtopia 0.12.3 lo desempaqueta y activa, RomFS sirve los 7 overlays desde
> `mods\.modtopia\banco-unico-3-0-0-0.1.0-60a4994bb4ac\payload`, la copia del guardado carga
> (`a save loaded` 42,16 s) y `j.travel: solo past the title` a 64,09 s.
>
> **Estado del paquete vigente r3 (`4b9ef3c4…1aa8`): probado en arranque — PASA** (asistente,
> 21-dic 00:41; log `Recompia-0.25.5/pkp-r3.log`): `mods: on banco-unico-3-0-0 0.1.0`,
> `RomFS: 7 of the 61 files … 7 of them replace a game file` desde
> `mods\.modtopia\banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5\payload`, `a save loaded` a 54,36 s y
> `j.travel: solo past the title` desde 75,18 s, sin errores ni watchdog tras la carga (el único
> `watchdog: FREEZE` es el de 10,1 s de todos los logs, antes de cargar). Falta la
> firma visual de Edu de G1–G3 (tabla del final).

Mod: **`banco-unico-3-0-0@0.1.0`** (carpeta `build/banco-unico-3.0.0`, paquete
`build/pkmod/banco-unico-3-0-0-0.1.0.pkmod`, base **3.0.0**, Recompia 0.25.7 en
`C:/games/switch2/Recompia-0.25.5`, dump `nup_dump/base/romfs` solo lectura). El `.pkmod` y los
derivados viven en `build/` (ignorado por git) y **no son distribuibles** (D-020): nada del juego
entra en el repo.

**Una sola instalación, un solo arranque**: las tres capacidades van en el mismo manifiesto
declarativo y en el mismo `payload/`:

| Capacidad | Ediciones al contenedor (base 3.0.0) | Overlay `[[romfs]]` | Fuente |
|---|---|---|---|
| **Texto** (R1–R3) | `#1097` filas 63 y 64 (`+34 u16` nameIndex 2281→2963, 2282→2962); `#4919` ids 2966/2965 (`Baya de prueba…`), 2282 (`text_ops` Append `♪`, glifo vanilla U+266A); `#4910` filas 2963/2962 | — | `ejemplos/banco-lote-3.0.0/mod.toml` |
| **Disco H0** (ficha + canción real, 2 versiones) | `#1097` fila 54 (clon de la 2283, nameIndex 158, `+38` 19206, `+39` 75); `#537` fila 75 (`619,620` en las 3 listas + cola `2,0,0`); `#23` fila 619 (cue `0xC0FFEE01`, 213 s, bucle 0, flags `0x100`) y fila 620 (cue `0xC0FFEE02`, 218 s, bucle 0, flags `0x100`); textos `#4914..#4922` id 161 y `#4905..#4913` fila 158 | `data/0x272c6efb.file` (srst 145→147 pistas, 954.356.408 B), `0x05d525ae.fdata` (banco `0x3a160928` 121.520→122.288 B, streams 145→147, chunks 312→316, `route=slot`), `root.rdb` (6.156.592 B; 2 entradas al día) | `build/guion-h0-disco-3.0.0/mod.toml` |
| **Gyarados** (5 g1t DXT1 1024×1024, receta v7 por color, ronda 4) | — | `0x738d2a35.fdata` (719.767.549 B, sha256 `1ef6f12f0d49…`, original `d7103a512d17…`; v5 `4b7d80b8466d…` y v6 `d45000ae4f70…` quedan archivadas) | `build/shinydex-gyarados/mod.toml` |
| **Iconos Pokodex** de Gyarados (2 g1t BC7, G3 firmado) | — | `0x00011c54.fdata` (142.246.378 B, sha256 `352787a43c34…`, original `7f2dc33958b0…`; g1t `0x1969d79c` BC7 256² y `0x41a54d0b` BC7 64²) | `build/shinydex-gyarados/mod.toml` de la ronda 3 / `build/banco-unico-3.0.0/gyarados/` (la receta v7 no lo toca) |

Reparto de la canción real (medido en `t_fb09fd5c`; tramos PCM s16le 48 kHz 2 ch):

| | v1 (fila `#23` 619) | v2 (fila `#23` 620) |
|---|---|---|
| Título | «Pasa el canutito (completa)» | «telemist - EL TURBOCANUTO (completo)» |
| cue_id | `0xC0FFEE01` | `0xC0FFEE02` |
| Duración real / `#23` | 212,892 s / 213 s | 217,600 s / 218 s |
| Pista en `0x272c6efb` | idx 146, `doff=0x386c1330`, 3.832.360 B | idx 147, `doff=0x38a68d80`, 3.917.032 B |
| Stream en `0x3a160928` | `BGM_H0_H0NUEVO_000_000` | `BGM_H0_CANUTITO_000_00` |

Celdas disjuntas comprobadas (`componer.py` exit 0): `#1097` filas **54 / 63 / 64**; `#4919` ids
**161 / 2282 / 2965 / 2966**; `#4910` filas **158 / 2962 / 2963**; `#537` fila **75**; `#23` filas
**619 / 620**; 7 rutas de overlay distintas (`LD_C0_R.BIN`, `LI_C0_R.IDX`, `0x05d525ae.fdata`,
`0x738d2a35.fdata`, `0x00011c54.fdata`, `data/0x272c6efb.file`, `root.rdb`). Cualquier cruce habría
hecho fallar `componer.py` antes de escribir.

## Receta de color v7 de Gyarados (plantilla de serie por color, `t_38d2d865`)

Sustituye a la v5 por piezas anatómicas (`t_130cbd5b`), que Edu rechazó en pantalla el
21-dic-2026 («la cabeza está la mitad gris y la otra mitad sigue en el rojo equivocado; la
corona no cambió y la cola ahora es gris»), y a la v6 (misma regla por color, pero el
blanco/gris del atlas de cabeza se quedaba blanco: las aletas de cabeza, dorsales y la mitad
de la cola son **blancas en el normal**, así que en pantalla seguían gris-perla).

Medido texel a texel y sobre el g1m (render con los 4 materiales y UV por píxel,
`informes/t_38d2d865/evidencia/`):

- **v5** forzaba a blanco el frillo (56.375 texeles), las espigas (52.304) y la aleta de cola
  (56.725), que **son azules** en el normal, y la corona (29.882, azul oscuro `(25,97,148)`)
  a `(148,29,33)`. En el render: frillo, espigas, aletas dorsales, aletas de mejilla y punta
  de cola **blancos**; corona/cuernos **granate oscuro**. La v5 validaba contra su máscara.
- **v6** pasaba todos los azules a rojo, pero dejaba el blanco/gris del atlas de cabeza en
  blanco `252`: `aleta_mejilla` (218.094 texeles visibles), `aleta_dorsal` (60.616) y la
  mitad blanca de `aleta_cola` seguían blancas. En el render se leían grises.
- **v7** (Edu: «cabeza entera y cola al mismo rojo del cuerpo, cero zonas grises»):

- **Cabeza** (`0x68f55f96`, `0x255da9c0`): `proyeccion` cuantizada (umbral 0,5) azul
  `(52,181,233)`↔blanco `(214,217,214)` → **rojo `(233,52,58)`↔rojo `(233,52,58)`**; así
  azul claro, azul oscuro (corona/cuernos), blanco y gris (frillos, aletas dorsales, cola) y
  todas sus mezclas caen en el MISMO rojo del cuerpo. `conservar` boca/lengua originales por
  filtro de tono (h 330..25, s≥0,25, `pisa: true`).
- **Cuerpo** (`0xfd33cf35`, `0xb99c195f`): `proyeccion` cuantizada azul↔crema `(228,215,126)`
  → **rojo `(233,52,58)`**↔crema; `escala` blancos fríos (S≤0,12) → `(252,252,252)`
  (dientes y labios).
- **Sombra** (`0xb25fcecf`): `solido` blanco `(255,255,255)` = identidad.
- **Medido en el atlas construido (huella UV por pieza, `audit_v7.json`)**: `cabeza` 70.856,
  `frillo` 49.448, `espigas` 38.106, `corona` 20.462, `aleta_mejilla` 218.094, `aleta_dorsal`
  60.616 y `aleta_cola` 99.556: todos **`(239,53,58)` exacto, desviación máxima 0,0** (100 %
  de sus texeles). La huella de la región cabeza en mat0 suma 507.609 rojo + 38.522 boca +
  36.782 lengua = 582.913 texeles, sin un solo blanco/gris/azul. De esos, **335.366 texeles
  que en el normal son blanco/gris pasan a rojo** (`aleta_mejilla` 218.045, `aleta_dorsal`
  60.616 y `aleta_cola` 56.705 = blanco 47.709 + gris 8.996); `boca_fondo` 6.537 azules → rojo
  con la lengua (36.782) intacta; boca `(129,50,55)` intacta; crema 239.617 texeles
  `(230,215,123)`; dientes 15.162 crema + 3.470 blancos; `azules_restantes=0`,
  `palidos_frios=0`, `diff_fuera_medio=0.000`.
- **Render del g1m (UV por píxel, 4 materiales, `render_fiel.py`)**: v7 = sólo rojo del
  cuerpo + crema + blanco de ojos/dientes + boca/lengua; v6 = `aleta_mejilla`, `aleta_dorsal`
  y media `aleta_cola` blancas; v5 = además frillo/espigas blancos y corona `(148,28,33)`.
- **Gates**: `azules_restantes=0`, `palidos_frios=0`, `familia_restante=0`,
  `diff_fuera_visible_max≤96`, `diff_fuera_medio≤1,0`, bloques no tocados = 0.
- **Prueba de generalización (sin firmar)**: `tools/modelos/recetas/lapras.json` (forma 28) →
  azul `(93,181,230)` → violeta `(172.5,126.3,211.6)`, crema intacta, `analizar` 3/3 g1t
  100 %, 0 fallos.
- Resto del `ktid` (BC5/BC4/DXT1 256²/1×1) intacto; escritura en la misma ranura.

**Historial**: v5 (`t_130cbd5b`) por pieza anatómica (huella UV de componentes conexas
dilatada 3 texeles; forzaba aletas/espigas/frillo y membrana de cola a `solido` blanco y la
corona a `(150,28,32)`; gates ciegos a grises). v6 (`t_38d2d865`, 01:06) por color puro, con
el blanco/gris de cabeza → blanco 252 (dejaba grises las aletas). Recetas archivadas en
`informes/t_38d2d865/receta_v5.json`, `.../evidencia/receta_gyarados_v6.json` y
`.../evidencia/receta_v6.json.bak`.

## Cómo se compone (no hay `pkp mod merge` para esto)

`pokopia/mod/merge.py:157-160` rechaza con `merge.romfs` cualquier mod que declare `romfs[]`, y las
tres piezas llevan overlay. Se compone **en origen** en un único `mod.toml` declarativo y se compila
una vez:

```sh
cd C:/Proyectos/dev/contentreform-kit
# ronda 3: la fuente H0 es la r2 reconstruida en el workspace (ver nota siguiente)
python3.11 tools/banco_unico/componer.py --h0 <workspace ronda 3>/h0-r2
PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
  python3.11 pkp.py mod compile build/banco-unico-3.0.0 \
  --container C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
  -o build/pkmod --work build/compilados      # 147 s; paquete 2.864.031.730 B
```

- **Nota de la ronda 3 (fuente H0):** el 20-dic 17:02 la tarjeta `t_f44e3fe5` (H0 completo, en
  revisión y **no firmado**) regeneró `build/guion-h0-disco-3.0.0/` (6 filas `#23`, prefijo `CD `,
  srst 967.433.368 B...). Esta ronda solo cambia Gyarados, así que **no usa esa fuente**: recompone
  el H0 de la ronda 2 recuperando su manifiesto del compuesto r2 (`7b4c16e3…`, quitando las
  entradas del lote) en `<workspace>/h0-r2/` y enlazando los 3 derivados de audio r2 que siguen
  intactos en `build/banco-unico-3.0.0/audio/` (sha256 `74719646…`, `60dca338…`, `8431a50a…`,
  iguales al informe de `t_0c419417`). Prueba: `preparar_h0_r2.py` comprueba conteos 4 edits / 44
  text / 3 romfs, fila 54 con `+16=2284`/`+32=7694` y filas `#23` 619/620; el `mod.toml` compuesto
  sale idéntico al r2 salvo el `why`/sha de Gyarados (`diff` en `evidencia/02_componer.txt`).

- **ZIP sin ZIP64 a propósito** (`pokopia/mod/overlay.py`, `_ZipClasico`): Modtopia 0.12.3 no lee
  ZIP64 (`a zip64 file (over 4 GB or 65,535 files): not supported`) y su lector usa el offset de
  32 bits de la entrada central tal cual (`mt_zip.c:271`) con su extra ignorado; si `zipfile`
  marca la entrada (offset ≥ 2 GiB) el `offset` vale `0xFFFFFFFF` y `mt_zip_read` corta con
  `<ruta>: a damaged entry` (`mt_zip.c:297`). `_ZipClasico` sube `ZIP64_LIMIT` a 2**32-1 durante la
  escritura para que el `.pkmod` salga en ZIP clásico (válido hasta 4 GiB) mientras quepa.
  Comprobación reproducible: `python3.11 <workspace>/verificar_zip_pkmod.py
  build/pkmod/banco-unico-3-0-0-0.1.0.pkmod` (estructura a mano: EOCD, directorio central,
  cabecera local de cada entrada, `vneed`, offsets y extra sin campo 1; descomprime en flujo y
  valida CRC32, tamaño y sha256 de las 8 entradas).

- El compose lee las tres fuentes sin tocarlas y saca la carpeta `build/banco-unico-3.0.0/` con
  `mod.toml`, `audio/` (3 derivados de H0: `0x272c6efb.file`, `0x05d525ae.fdata`, `root.rdb`) y
  `gyarados/0x738d2a35.fdata` + `gyarados/0x00011c54.fdata`. El derivado obsoleto de la ronda 1
  (`audio/0x9d464c3c.file`, pista sintética) se retiró de `build/banco-unico-3.0.0/audio/` antes
  de recomponer: el H0 nuevo no lo referencia.
- `tools/banco_unico/overlays-extra.toml` queda **sin entradas activas** (solo para overlays futuros
  que no vengan de las tres fuentes; declarar ahí `0x00011c54.fdata` duplicaría su
  `romfs[].path`, por eso los iconos entran por el manifiesto del Shinydex).
- `python3.11` (3.11.15, zlib 1.3.2) es el intérprete declarado por el kit; no se usa el `python`
  3.14 del sistema (zlib-ng) para compilar.
- La copia pristina del contenedor para `apply --dry-run` vive en
  `build/banco-unico-3.0.0-copia-contenedor/` (**fuera** de la carpeta del mod: dentro dispara
  F19-C1 «el paquete trae el contenedor»).

## Instalar y arrancar con la copia del guardado (lo hace el asistente/Edu; el worker no toca Recompia ni lanza el juego)

Primero **retirar los dos mods individuales** si siguen instalados, para que no pisen al único
(mismos overlays y mismas filas). **Estado al 20-dic 17:40 (medido, `15_shas_finales.txt`):**
`Recompia-0.25.5/mods/` no tiene el banco (tiene `paridad-lote-datos-3-0-0-0.1.0.pkmod` y
`sh2hits-0.1.pkmod` de otras tarjetas), así que el asistente debe instalar el paquete de esta
ronda con `mod try`: queda en `mods/banco-unico-3-0-0-0.1.0.pkmod` (sha `4b9ef3c4…1aa8`,
2.864.031.730 B), activo en `modtopia.toml`, con el payload en
`mods/.modtopia/banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5/`. **Estado ya instalado (21-dic 00:44,
medido, `18_arranque_r3.txt`):** el banco está en `mods/` con ese sha, `modtopia.toml`
`order = ["community_achievements", "fs-retirados", "banco-unico-3-0-0"]`, `disabled = []`,
payload desplegado con los 7 sha del compile, y probado en arranque (PASA). Antes de arrancar, comprobar que no queda
otro mod activo que pise las mismas rutas (los dos individuales de arriba; los de otras tarjetas
si tocan `0x738d2a35`/`0x00011c54`/`root.rdb`/srst):

```sh
cd C:/Proyectos/dev/contentreform-kit
python pkp.py mod uninstall guion-h0-disco --recompia C:/games/switch2/Recompia-0.25.5
python pkp.py mod uninstall shinydex-gyarados --recompia C:/games/switch2/Recompia-0.25.5
# instalar el único (reemplaza el paquete r1 si estaba, lo copia a mods/ y lo activa en modtopia.toml):
python pkp.py mod try build/pkmod/banco-unico-3-0-0-0.1.0.pkmod --recompia C:/games/switch2/Recompia-0.25.5
# retirar al terminar:
python pkp.py mod uninstall banco-unico-3-0-0 --recompia C:/games/switch2/Recompia-0.25.5
```

La partida de la prueba es la **copia** `build/h0-banco-3.0.0/save-copia` (foto del save real de Edu
de las 22:45:49, 130 ficheros; hueco 117 = `Item.Set(54, 1)`, 112→113 huecos ocupados;
`account/.../G00/CMNDAT.BIN` md5 `6131104cf881174b323f2966f2d9ab9b`, versión `0x02000258`).

- **Arranque con la copia**: doble clic en
  `C:\Proyectos\dev\contentreform-kit\build\h0-banco-3.0.0\Jugar-con-copia.bat` (pone
  `NXRT_FS_SAVE_DIR=…\build\h0-banco-3.0.0\save-copia` y llama a
  `C:\games\switch2\Recompia-0.25.5\Play.bat`). En el log debe verse
  `fs: fsp-srv: … save data in 'C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/save-copia'`.
  Ver `build/h0-banco-3.0.0/README.md`. El mecanismo de la variable está probado en los dos
  arranques con la copia (`pkp-h0-2016.log:8` y `pkp.log:8` del 20-dic 05:21); que el asistente
  haya pulsado el `.bat` en sí no consta en el log (arrancó con la misma variable) — es inocuo:
  solo pone `NXRT_FS_SAVE_DIR` y llama a `Play.bat` (ver el `.bat`, 8 líneas).
- El save real (`C:/games/switch2/Recompia-0.25.5/save/account/.../G00/CMNDAT.BIN`) sigue con md5
  `90d86e8bfbeb4f0c8cc5d7069772cc1f`, mtime 2026-12-19 22:45:49; no se toca.
- Las 2 versiones del disco: fila `#23` 619 = v1 «Pasa el canutito (completa)» (213 s),
  fila `#23` 620 = v2 «telemist - EL TURBOCANUTO (completo)» (218 s); ambas bucle 0.

## Pasos de sesión

1. Retirar los mods individuales (si están) e instalar el único (§ anterior). Abrir
   `C:/games/switch2/Recompia-0.25.5/Recompia.exe` **con la copia del guardado**
   (`Jugar-con-copia.bat`), **Play** → partida de un jugador. El juego lo enciende y lo apaga
   **Edu**.
2. **Bolsa** (texto R1–R3 y ficha del disco H0):
   - hueco 0: nombre **«Baya de prueba»** y Detalle **«Descripción de prueba»** (texto R1);
   - hueco 1: nombre **«Baya de prueba 2»** y Detalle **«Descripción de prueba 2»** (texto R2);
   - hueco 2: nombre **con « ♪» pegado al final** (texto R3; glifo vanilla U+266A);
   - **página 4, fila 3, posición 8** (hueco 117): disco H0, nombre **«♪H0-NUEVO♪»** y Detalle
     **«H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS»** (D1).
3. **Mundo**: Gyarados (color), un Pokémon cualquiera de control.
4. **Pokodex**: lista y ficha de Gyarados (modelo, icono pequeño y grande ya repintados; UI igual).
5. **Disco H0**: con el disco en la bolsa, ponerlo en el **reproductor de CD** o llevarlo al **DJ
   Rotom** y escuchar la pista (D2). Es la canción real de Edu, no una melodía sintética.
6. Al acabar: retirar el único, reiniciar y comprobar que Gyarados vuelve a sus colores.

## Qué mira Edu — una firma por fila

| Fila | Capacidad | Predicción LITERAL | Dónde se mira | Qué significa si falla |
|---|---|---|---|---|
| **T1** | Texto R1 (hueco 0) | En la bolsa, el hueco 0 muestra el nombre **«Baya de prueba»** (en plural, **«Bayas de prueba»**); su Detalle dice **«Descripción de prueba»**. | Bolsa: hueco 0 y panel Detalle. | Nombre viejo, en blanco o recorta el nombre (`E prueba`): el `#1097`/`#4919` no llegó (mirar `mods:` del log). Nombre sí y Detalle viejo: `#4910` fila 2963. |
| **T2** | Texto R2 (hueco 1) | El hueco 1 muestra **«Baya de prueba 2»** (plural **«Bayas de prueba 2»**) y en Detalle **«Descripción de prueba 2»**; el hueco 0 no cambia. | Bolsa: hueco 1 y su Detalle. | R1 sí y R2 no: mapeo de la fila 64 / `#4910` fila 2962; comprobar que no queda `editdata-nombre-es` en `order`. |
| **T3** | Texto R3 (`text_ops`, hueco 2) | El nombre del hueco 2 —el mismo de antes— se ve **con « ♪» pegado al final** (espacio y nota, glifo vanilla U+266A); su descripción no cambia y los huecos 0/1 no se enteran. | Bolsa: hueco 2. | Sin sufijo: `text_ops` no llegó; si se ve «✓» o un hueco, el paquete instalado es el de la ronda 1 (reinstalar `4b9ef3c4…1aa8`); con `♪♪`: idempotencia rota (no debería: `validate` la comprueba en frío). |
| **D1** | Disco H0 · ficha | En la bolsa, **página 4, fila 3, posición 8** hay un **disco** (icono de disco) con el nombre **«♪H0-NUEVO♪»** y el Detalle **«H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS»**. | Bolsa, ese hueco y su Detalle. | No aparece: el save-copia no lleva el id 54 en el hueco 117 o el mod no cargó. Nombre en blanco: `#4919` id 161; Detalle vacío: `#4910` fila 158. |
| **D2** | Disco H0 · canción real (2 versiones) | Suena **la canción real de Edu**: v1 «Pasa el canutito (completa)» (~213 s) o v2 «telemist - EL TURBOCANUTO (completo)» (~218 s), según la versión/variante que reproduzca; **no** es ninguna melodía sintética ni música del juego; cerca del reproductor/DJ Rotom sustituye a la BGM de la zona. | Reproductor de CD encendido o área de DJ Rotom. | Silencio, sonido metálico o pista de otro disco: la pista del srst `0x272c6efb` o el stream del banco `0x3a160928` no se sirvieron (mirar `RomFS:` del log: deben ser **7** reemplazos). Anotar qué versión suena y si el juego permite cambiar a la otra. |
| **G1** | Gyarados · mundo (receta v7 por color) | Gyarados se ve **entero del rojo vivo del cuerpo**: cabeza, cresta/corona, cuernos, frillo, espigas, bigotes, **aletas dorsales y aleta caudal** (textura `(233,52,58)`, medido `(239,53,58)`), **sin ninguna zona gris, blanca ni azul** en cabeza ni cola (los frillos y aletas de la cabeza y la cola son rojos, no gris-perla), **vientre y manchas crema intactos**, **ojos y dientes blancos**, boca/lengua conservadas (salmón), sombra neutra; silueta y animaciones iguales. | Un Gyarados en el mundo. | Sigue azul: el `.fdata` `0x738d2a35` no se sirvió (debe estar entre los overlays `RomFS:`). Cabeza o cola con gris/blanco: paquete v5 (`4b7d80b8…`), v6 (`d45000ae…`) o v2 (`60a4994b…`), no el v7 (`1ef6f12f…`). Cuernos granate oscuro: paquete v5. |
| **G2** | Gyarados · Pokodex/UI | La ficha de la **Pokodex** de Gyarados, si muestra el modelo en vivo, sale con **los mismos colores que G1** (todo el cuerpo, cabeza, frillos, aletas y cola rojos del mismo tono, vientre crema, ojos/dientes blancos, boca/lengua conservadas); textos, pestañas, iconos de tipo y de hábitat de la UI se ven **iguales** que antes. | Pokodex → ficha de Gyarados. | Modelo azul en la Pokodex: la página usa otro bundle (anotar); colores v5/v6/v2: paquete instalado viejo; UI dañada: no debería (el mod solo toca `0x738d2a35` y, en el banco único, `0x00011c54` y audio/texto). |
| **G3** | Icono Pokodex de Gyarados (rojo, sin cambios en r3) | En la **lista** de la Pokodex (icono pequeño, 48²) y en la **ficha/cabecera** (icono grande, 156²) el icono de Gyarados ya **no es azul/cian**: cuerpo rojo, lomo/detalle naranja, resto intacto. El resto de iconos de la lista no cambian. Misma regla y mismos g1t que la ronda 2 (`352787a4…`), Edu ya la dio por buena. | Pokodex → lista (icono de Gyarados) y ficha (icono grande). | Icono sigue azul/cian: el overlay `0x00011c54.fdata` no se sirvió (no aparecería en los 7 `RomFS:` reemplazos) o la Pokodex usa otro atlas (anotar). |
| **N1** | Control negativo (no daño) | Los **58 discos** de 3.0.0 (53 de la base 2.0.1a + 5 nuevos) conservan nombre, Detalle y música; los demás objetos de la bolsa conservan su nombre; **cualquier otro Pokémon** conserva sus colores; la UI general y demás pantallas quedan igual; sin cuelgues ni errores de carga. | Resto de la bolsa, otro Pokémon, UI general. | Texto raro en otros objetos: el pool `#4919` se desplazó (retirar y anotar). Otro Pokémon cambia de color o el juego falla: revisar `RomFS:`/`mods:`. |
| **R** | Retirada | Tras retirar el único y reiniciar, Gyarados vuelve a verse **azul/cian** y la bolsa/disco vuelven a su estado sin mod. | Mundo y bolsa tras `mod uninstall` + reinicio. | Sigue repintado: el `.pkmod` no salió de `mods/`/`modtopia.toml` o Recompia cacheó el payload en `mods/.modtopia/`. |

## Qué NO debe cambiar

- Los **58 discos** de 3.0.0 (medido: 58 filas con datos en `#537`) y sus nombres (`#4919` y las
  otras 8 tablas), descripciones (`#4910` y las otras 8) y audio: las **145 pistas previas** del
  srst `0x272c6efb` y los **145 streams originales** del banco `0x3a160928` (medido byte a byte en
  `t_fb09fd5c`). Las filas 50 y 51 de `#537` no se tocan.
- Los **demás objetos** de la bolsa (huecos distintos de 0/1/2 y del 117) y sus nombres.
- **Otros Pokémon** y su Pokodex: solo Gyarados se repinta; la UI de la Pokodex no se toca.
- Los **discos estáticos** y el **save real** (`md5 90d86e8bfbeb4f0c8cc5d7069772cc1f`): la inyección
  del hueco 117 está solo en la copia (`6131104c…ab9b`).
- El dump (`nup_dump/base/romfs`): solo lectura; todos los derivados salen de copias en `build/`.

## Evidencia de validación en frío (ronda 3, 20-dic-2026; salidas en el workspace `t_a8f6fa17`, copiadas a `informes/t_a8f6fa17/evidencia/`)

Ronda 3 = ronda 2b con **solo** la pieza nueva de Gyarados (`0x738d2a35.fdata` sha256
`4b7d80b8466d…` de la receta v5, `t_130cbd5b`). **Ronda 4 (`t_38d2d865`): la pieza de
Gyarados pasa a la receta v7 por color, `0x738d2a35.fdata` sha256 `1ef6f12f0d49…`; el
paquete de prueba de esta ronda es `build/pkmod/shinydex-gyarados-0.1.0.pkmod`
(`d60a210b…`, 711.983.012 B), sin iconos; el banco único compuesto aún no se ha recompuesto
con el v7.**
La evidencia de la ronda 2b sigue en
`informes/t_0c419417/INFORME.md` y `evidencia/00..30`; aquí va la de esta ronda:

- **Fuente H0 r2** (`01_h0_r2_reconstruido.txt`, `preparar_h0_r2.py`): reconstruido el manifiesto
  H0 de la ronda 2 desde el compuesto r2 (`7b4c16e3…`) menos las entradas del lote:
  `edits=4 text=44 text_ops=0 romfs=3`; fila 54 con `+16=2284`/`+32=7694`, fila 75
  `6b026c020000…` y filas `#23` 619/620; los 3 derivados de audio con sha r2 (`74719646…`,
  `60dca338…`, `8431a50a…`). No se usa `build/guion-h0-disco-3.0.0/` porque el 20-dic 17:02 lo
  regeneró `t_f44e3fe5` (H0 completo, en revisión, sin firmar).
- **Compose** (`02_componer.txt`; `python3.11 tools/banco_unico/componer.py --h0 <ws>/h0-r2`,
  exit 0): `id: banco-unico-3-0-0@0.1.0  game: ['3.0.0']  contract: 1`; `edits: 6 (lote 2 + H0 4)
  celdas disjuntas: si`; `text: 54 (lote 10 + H0 44) celdas disjuntas: si`; `text_ops: 4 (lote)`;
  `romfs: 5` (3 de H0 `reutilizado` + `0x738d2a35.fdata` `4b7d80b8466d…` + `0x00011c54.fdata`
  `352787a43c34…`); `mod.toml: 21943 B sha256 02821b42c0972990139db11cc46da354ec79cf97a1d142045a400c4a6a6d7a21`.
  `diff` contra el `mod.toml` r2 (`7b4c16e3…`): solo cambia el `why` de Gyarados (mismo orden y
  mismas celdas). Re-ejecución idempotente (`14_idempotencia.txt`): todo `reutilizado`, mismo sha.
- **`mod validate` de la fuente** (`03_validate_source.txt`): `mod: banco-unico-3-0-0@0.1.0
  (6 ediciones de bytes, 54 de texto, 5 fichero(s) de overlay)` … `resultado: OK (0 errores, 0
  avisos)`, EXIT=0.
- **`mod apply --dry-run` sobre la copia pristina** (`build/banco-unico-3.0.0-copia-contenedor`;
  `04_apply_antes_md5.txt` / `05_apply_dryrun.txt` / `06_apply_despues_md5.txt`): `resultado: OK`,
  `dry-run: no se ha escrito nada`; md5 BIN/IDX antes = después `13b92e73…` / `4b20a316…`; celdas
  `#1097` 54/63/64, `#537` 75, `#23` 619/620, `#4905..#4913` 158, `#4910` 2962/2963 y `#4919`
  356.232 → 356.428 B con `reempaquetado: ok  registros de texto: ok`.
- **Compile** (`07_compile.txt`; `PKP_ROMFS=<dump> python3.11 pkp.py mod compile
  build/banco-unico-3.0.0 --container <dump> -o build/pkmod --work build/compilados`): exit 0,
  **147 s**, `ediciones: 64  tablas: #23, #537, #1097, #4905..#4922`, `game: 3.0.0`, avisos solo los
  3 de `sin --img` de H0; 7 ficheros con sha: `LD_C0_R.BIN 8b794ae5…`, `LI_C0_R.IDX 554ca277…`,
  `0x00011c54 352787a4…`, `0x05d525ae 60dca338…`, `0x738d2a35 4b7d80b8…`, `data/0x272c6efb
  74719646…`, `root.rdb 8431a50a…`. Paquete **`build/pkmod/banco-unico-3-0-0-0.1.0.pkmod`
  2.864.031.730 B** (219.997 B menos que r2b), sha256
  **`4b9ef3c4c1c5cc069f6fedf70c811fb8063809e1dd8b81c98597bc322bc01aa8`** (`08_pkmod_sha_stat.txt`).
- **Estructura ZIP del `.pkmod`** (`09_zip_estructura.txt`; `verificar_zip_pkmod.py`, exit 0):
  `fichero 2864031730 B (2.667 GiB)`; EOCD `entradas=8 cd_off=2864031003 cd_size=705
  comentario=0`; las 8 entradas `vneed=20`, `extra=0B`, offsets 32 bits
  (`root.rdb off=2862941186`), cabecera local coherente y CRC32/tamaño/sha256 correctos al
  descomprimir en flujo; **sin registros ZIP64**. `RESULTADO: OK`.
- **`mod validate` del `.pkmod`** (`10_validate_pkmod.txt`): `(6 ediciones de bytes, 54 de texto,
  7 fichero(s) de overlay)` … `resultado: OK (0 errores, 0 avisos)`, EXIT=0.
- **`mod try --seco`** (`11_try_seco.txt`, exit 0): `[seco] validado: banco-unico-3-0-0@0.1.0 base
  3.0.0`; `[seco] usaria el paquete: …banco-unico-3-0-0-0.1.0.pkmod`; `[seco] instalaria:
  …\Recompia-0.25.5\mods\banco-unico-3-0-0-0.1.0.pkmod (copiar; mods/ existe)`; `order +=
  "banco-unico-3-0-0"; disabled -= ... (no se escribe nada)`; mismas celdas que r2 (texto, disco
  `♪H0-NUEVO♪`, `#23` 619/620 con cues `01eeffc0d5…`/`02eeffc0da…`, `#537` 75, `#1097` fila 54).
- **`mod doctor`** (`12_doctor.txt`): `resultado: sano (0 fallo(s), 0 aviso(s))`; tablas `#23`
  1001×12 B, `#537` 201×24 B, `#1097` 6000×56 B, payloads 12080/4888/336064 B.
- **Invariantes** (`13_invariantes.txt`, `verificar_invariantes.py`, `RESULTADO: OK (0 fallo(s))`,
  exit 0): `root.rdb` dump 6.156.592 B (65017/65017) y derivado 6.156.592 B (65017/65017), solo 2
  entradas con bytes distintos (`0x272c6efb`, `0x3a160928`); `0x738d2a35.fdata` 719.767.549 B =
  dump, **7.711/7.711** contra `root.rdb` (idx 24) y sha `4b7d80b8466d`; `0x00011c54.fdata`
  142.246.378 B = dump, **7.872/7.872** (idx 0); `0x05d525ae.fdata` 918.225.824 B = dump;
  `root.rdb` 6.156.592 B = dump; srst `0x272c6efb.file` 954.356.408 B frente a 946.606.936 B del
  dump (+7.749.472 B, crece con las 2 pistas).
- **Disco intacto** (`00_antes_shas.txt` / `15_shas_finales.txt`): srst del dump
  `75ebdc878780…`, banco `dc57a18966c7…`, `root.rdb` `5001a50d6c5e…`, `0x738d2a35`
  `d7103a512d17…` y `0x00011c54` `7f2dc33958b0…` con el mismo sha antes y después. Save real
  `020000000000000070636552484e4341/G00/CMNDAT.BIN` `90d86e8bfbeb4f0c8cc5d7069772cc1f`, intacto.
  Recompia (`Recompia-0.25.5/mods/`) no se toca desde el worker; `mods/` tiene en este momento
  `paridad-lote-datos-3-0-0-0.1.0.pkmod` y `sh2hits-0.1.pkmod` (de otras tarjetas), no el banco.
- **Suite** (`16_tests.txt`; `python3.11 -m pytest -q tests/test_mod_zip_sin_zip64.py
  tests/test_mod_compiled_package.py tests/test_mod_compile_payload.py`): **16 passed** en 2,70 s.

### Prueba de arranque (obligatoria antes de entregar)

- **Ronda 1, 2 y 2b**: cerradas; detalle literal en `informes/t_0c419417/INFORME.md` §0b, §0c y
  `evidencia/29_arranque_r2b.txt`. Ronda 2b (`60a4994b…cd08`): **PASA** (Modtopia 0.12.3
  desempaqueta, RomFS sirve los 7 overlays, `a save loaded` 42,16 s, título a 64,09 s).
- **Ronda 3 (paquete `4b9ef3c4…1aa8`): PASA** (asistente, 21-dic 00:41; re-verificado por el
  worker en solo lectura sobre el log y el disco, `evidencia/18_arranque_r3.txt`). Instalado con
  `mod try` en `Recompia-0.25.5/mods/banco-unico-3-0-0-0.1.0.pkmod` (sha `4b9ef3c4…1aa8`,
  2.864.031.730 B; `mods/modtopia.toml`: `order = ["community_achievements", "fs-retirados",
  "banco-unico-3-0-0"]`, `disabled = []`). Arranque con la copia (`build/h0-banco-3.0.0/save-copia`;
  `fs: fsp-srv: … save data in 'C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/save-copia'`):
  `mods: on banco-unico-3-0-0 0.1.0` a 49,93 s; `fs: RomFS: 7 of the 61 files come from
  …\mods\.modtopia\banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5\payload, 7 of them replace a game file`
  a 50,86 s (sufijo `4b9ef3c4c1c5`; 16 de `mods\_retirados`, 0 reemplazos); `a save loaded` a
  54,36 s; `j.travel: solo past the title` desde 75,18 s (601 líneas hasta 85,18 s). Cero
  `mods: error`/`damaged`/`cannot unpack`. El único `watchdog: FREEZE` es el de 10,1 s de todos
  los logs (`frame count 0`, antes de cargar; también en 2b `pkp.log` y en los arranques buenos).
  Payload desplegado = los 7 ficheros del compile (`LD_C0_R.BIN 8b794ae5…`, `LI_C0_R.IDX
  554ca277…`, `0x00011c54 352787a4…`, `0x05d525ae 60dca338…`, `0x738d2a35 4b7d80b8…`,
  `data/0x272c6efb 74719646…`, `root.rdb 8431a50a…`). Tras el arranque el dump sigue intacto (srst
  `75ebdc87…`, banco `dc57a189…`, `root.rdb` `5001a50d…`, `0x738d2a35` `d7103a51…`, `0x00011c54`
  `7f2dc339…`) y el save real G00 `md5 90d86e8bfbeb4f0c8cc5d7069772cc1f`. Nota del asistente:
  `mods\_retirados` lo lee Modtopia (0 reemplazos); conviene vaciarlo. Queda la firma visual de
  Edu de G1–G3.

## Firma por fila (Edu: sí / no)

| Fila | ¿Se ve lo predicho? | Nota de Edu |
|---|---|---|
| T1 · texto R1 (hueco 0: «Baya de prueba» + Detalle) |  |  |
| T2 · texto R2 (hueco 1) |  |  |
| T3 · texto R3 (`text_ops` hueco 2, sufijo ` ♪`) |  |  |
| D1 · disco H0 ficha (bolsa pág. 4, fila 3, pos. 8) |  |  |
| D2 · disco H0 canción real (2 versiones) |  |  |
| G1 · Gyarados repintado en el mundo (receta v5) |  |  |
| G2 · Gyarados en la Pokodex + UI intacta |  |  |
| G3 · icono Pokodex rojo (lista 48² y ficha 156²) |  |  |
| N1 · control negativo (resto de discos, objetos, Pokémon, UI) |  |  |
| R · retirada (todo vuelve al retirar el único) |  |  |
