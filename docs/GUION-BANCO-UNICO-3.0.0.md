# Guion de banco único 3.0.0 — texto + disco H0 + Shinydex Gyarados en un solo `.pkmod`

> **Ronda 2 (20-dic-2026, `t_0c419417`)** sobre la ronda 1 (`t_a8976b70`). Recompuesto con las
> tres correcciones de la firma de Edu del 19-dic 22:45: texto R1–R3 con el arreglo de punteros de
> `#4919` y glifo vanilla `♪` (`t_f07c376f`), disco H0 con la **canción real** en dos versiones
> (`t_fb09fd5c`) y Gyarados con la **receta de color v2** (`t_7c2d6e45`). Sustituye a
> `docs/GUION-BANCO-EDITDATA-3.0.0.md`, `docs/GUION-BANCO-H0-3.0.0.md` y
> `docs/GUION-BANCO-SHINYDEX-GYARADOS-3.0.0.md` (quedan como referencia histórica).
> Paquetes obsoletos: r1 `f1c6cf19…0dd1` y r2 `81cb3496…d599` (rechazado por Modtopia: ZIP64, ver
> abajo); **el vigente es `60a4994b…cd08`** (ronda 2b, ZIP clásico de 32 bits, 2.864.251.727 B).
>
> **Por qué hay ronda 2b:** Modtopia 0.12.3 lee el ZIP a mano (`mt_zip.c`): no soporta ZIP64 y toma
> el offset de la entrada central como `u32` sin mirar el campo extra (`mt_zip.c:271,297`). Con el
> paquete r2 (2,864 GB), `zipfile` puso el extra ZIP64 y `0xFFFFFFFF` en el offset de `root.rdb`
> (la única entrada con offset ≥ 2 GiB, al ser la última) → `a damaged entry`. El formato ZIP
> clásico admite offsets de 32 bits hasta 4 GiB: `_zip_determinista` sube `ZIP64_LIMIT` a 2**32-1
> mientras escribe (`pokopia/mod/overlay.py:492-524`, `_ZipClasico`) y el paquete r2b sale sin
> ningún registro ZIP64. No se ha tocado ni una celda de la receta.
>
> **Estado del paquete r2b (`60a4994b…cd08`): instalado y probado en arranque — PASA**
> (asistente, 20-dic 05:21-05:22): Modtopia 0.12.3 lo desempaqueta y activa, RomFS sirve los 7
> overlays desde `mods\.modtopia\banco-unico-3-0-0-0.1.0-60a4994bb4ac\payload`, la copia del
> guardado carga (`a save loaded` 42,16 s) y `j.travel: solo past the title` a 64,09 s. Falta la
> firma visual de Edu (tabla del final).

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
| **Gyarados** (5 g1t DXT1 1024×1024, receta v2) | — | `0x738d2a35.fdata` (719.767.549 B, sha256 `5f0a8d08e8a7…`, original `d7103a512d17…`) | `build/shinydex-gyarados/mod.toml` |
| **Iconos Pokodex** de Gyarados (2 g1t BC7) | — | `0x00011c54.fdata` (142.246.378 B, sha256 `352787a43c34…`, original `7f2dc33958b0…`; g1t `0x1969d79c` BC7 256² y `0x41a54d0b` BC7 64²) | `build/shinydex-gyarados/mod.toml` |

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

## Receta de color v2 de Gyarados (`tools/modelos/shinificar.py`, `t_7c2d6e45`)

Se sustituye el giro HSV global de la ronda 1 por reparto por región/color medido en la textura
decodificada (mip0) y en el `ktid`:

- **Anclas** (RGB 0..255): `AZUL=(52,181,233)`, `BLANCO_ALETA=(214,216,214)`,
  `CREMA_VIENTRE=(228,215,126)`.
- **Cabeza** (`0x68f55f96`, `0x255da9c0`, mat0 COLOR + gemela): toda la familia azul pasa a **un solo
  rojo** H=357.24 (conserva S y V); azul oscuro de labios/pliegues → (148,25,31) H357 (mismo tono
  que el cuerpo, ya no marrón/teja); mezclas azul↔blanco → blanco↔rojo.
- **Cuerpo** (`0xfd33cf35`, `0xb99c195f`, mat1 COLOR + gemela): igual con vecino CREMA; mezclas
  azul↔crema → (233,139,101) = medio entre crema y rojo (sin rosas/fucsias); vientre crema y
  blanco de aletas/dientes intactos.
- **Sombra** (`0xb25fcecf`, type 2 de mat0): giro continuo +135,74° (azul eléctrico H221,5 → rojo
  H357); su degradado menta de la boca pasa a violeta H298 (parámetro abierto documentado).
- **Iconos** (`0x1969d79c`, `0x41a54d0b`): regla anterior sin cambios (HSV: S≥0,20, H∈[170,230) →
  +160°), que Edu dio por buena en G3.
- Resto del `ktid` (BC5/BC4/DXT1 256²/1×1) intacto; escritura en la misma ranura (`slot_entry`).

## Cómo se compone (no hay `pkp mod merge` para esto)

`pokopia/mod/merge.py:157-160` rechaza con `merge.romfs` cualquier mod que declare `romfs[]`, y las
tres piezas llevan overlay. Se compone **en origen** en un único `mod.toml` declarativo y se compila
una vez:

```sh
cd C:/Proyectos/dev/contentreform-kit
python3.11 tools/banco_unico/componer.py        # idempotente: copia/reutiliza derivados y escribe build/banco-unico-3.0.0/mod.toml
PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
  python3.11 pkp.py mod compile build/banco-unico-3.0.0 \
  --container C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
  -o build/pkmod --work build/compilados      # 129 s; paquete 2.864.251.727 B
```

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
(mismos overlays y mismas filas). **Estado al 20-dic 05:22:** el asistente ya instaló el r2b con
`mod try` y `C:/games/switch2/Recompia-0.25.5/mods/banco-unico-3-0-0-0.1.0.pkmod` es el
`60a4994b…cd08` (2.864.251.727 B), con `modtopia.toml` `order = ["community_achievements",
"fs-retirados", "banco-unico-3-0-0"]`, `disabled = []` y el payload desempaquetado en
`mods/.modtopia/banco-unico-3-0-0-0.1.0-60a4994bb4ac/`. No hace falta reinstalar para probar; si
se reinstala, `mod try` reemplaza el fichero en `mods/` y deja el mismo sufijo `…-60a4994b…`:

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
| **T3** | Texto R3 (`text_ops`, hueco 2) | El nombre del hueco 2 —el mismo de antes— se ve **con « ♪» pegado al final** (espacio y nota, glifo vanilla U+266A); su descripción no cambia y los huecos 0/1 no se enteran. | Bolsa: hueco 2. | Sin sufijo: `text_ops` no llegó; si se ve «✓» o un hueco, el paquete instalado es el de la ronda 1 (reinstalar `60a4994b…cd08`); con `♪♪`: idempotencia rota (no debería: `validate` la comprueba en frío). |
| **D1** | Disco H0 · ficha | En la bolsa, **página 4, fila 3, posición 8** hay un **disco** (icono de disco) con el nombre **«♪H0-NUEVO♪»** y el Detalle **«H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS»**. | Bolsa, ese hueco y su Detalle. | No aparece: el save-copia no lleva el id 54 en el hueco 117 o el mod no cargó. Nombre en blanco: `#4919` id 161; Detalle vacío: `#4910` fila 158. |
| **D2** | Disco H0 · canción real (2 versiones) | Suena **la canción real de Edu**: v1 «Pasa el canutito (completa)» (~213 s) o v2 «telemist - EL TURBOCANUTO (completo)» (~218 s), según la versión/variante que reproduzca; **no** es ninguna melodía sintética ni música del juego; cerca del reproductor/DJ Rotom sustituye a la BGM de la zona. | Reproductor de CD encendido o área de DJ Rotom. | Silencio, sonido metálico o pista de otro disco: la pista del srst `0x272c6efb` o el stream del banco `0x3a160928` no se sirvieron (mirar `RomFS:` del log: deben ser **7** reemplazos). Anotar qué versión suena y si el juego permite cambiar a la otra. |
| **G1** | Gyarados · mundo | Gyarados se ve con **cuerpo/cabeza de un solo rojo intenso** (H≈357, como el cuerpo que Edu dio por bueno), **azul oscuro de labios/pliegues también rojo** (no marrón/teja), **corona/aletas rojo por el mapa de sombreado** (ya no naranja; la corona se oscurece por sombra), **vientre crema y blanco de aletas/dientes intactos**, contorno azul↔crema en crema-rojo (sin rosas/fucsias), boca violeta (antes menta); silueta y animaciones iguales. | Un Gyarados en el mundo. | Sigue azul: el `.fdata` `0x738d2a35` no se sirvió (debe estar entre los 7 `RomFS:` reemplazos). Sigue con cabeza de otro tono o corona naranja: el paquete instalado es el de la receta v1 (revisar sha `60a4994b…cd08`). |
| **G2** | Gyarados · Pokodex/UI | La ficha de la **Pokodex** de Gyarados, si muestra el modelo en vivo, sale con **los mismos colores que G1**; textos, pestañas, iconos de tipo y de hábitat de la UI se ven **iguales** que antes. | Pokodex → ficha de Gyarados. | Modelo azul en la Pokodex: la página usa otro bundle (anotar); UI dañada: no debería (el mod solo toca `0x738d2a35`/`0x00011c54` y pantallas no). |
| **G3** | Icono Pokodex de Gyarados (rojo) | En la **lista** de la Pokodex (icono pequeño, 48²) y en la **ficha/cabecera** (icono grande, 156²) el icono de Gyarados ya **no es azul/cian**: cuerpo rojo, lomo/detalle naranja, resto intacto. El resto de iconos de la lista no cambian. | Pokodex → lista (icono de Gyarados) y ficha (icono grande). | Icono sigue azul/cian: el overlay `0x00011c54.fdata` no se sirvió (no aparecería en los 7 `RomFS:` reemplazos) o la Pokodex usa otro atlas (anotar). |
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

## Evidencia de validación en frío (20-dic-2026; salidas en el workspace `t_0c419417`)

Salidas `00_*`..`16_*` = ronda 2 tal como se compiló y verificó el 20-dic 00:25 (paquete
`81cb3496…d599`, luego rechazado por ZIP64; se conservan como historial). Salidas `17_*`..`27_*` =
ronda 2b: estructura del r2 roto (`17_pkmod_roto_estructura.txt`), recompilación
(`18_compile_r2b.txt`), sha/tamaño nuevos (`19_pkmod_sha.txt`, `19_pkmod_stat.txt`), estructura
ZIP clásica (`20_zip_estructura.txt`) y validación en frío re-ejecutada (`21_*`..`27_*`).

- **Compose** (`01_componer.txt`; `python3.11 tools/banco_unico/componer.py`, exit 0):
  `id: banco-unico-3-0-0@0.1.0  game: ['3.0.0']  contract: 1`;
  `edits: 6 (lote 2 + H0 4)  celdas disjuntas: si`; `text: 54 (lote 10 + H0 44)  celdas disjuntas: si`;
  `text_ops: 4 (lote); no pisa ningun text: si`; `romfs: 5` (3 de H0 + `0x738d2a35.fdata` +
  `0x00011c54.fdata` de Gyarados; + `LD_C0_R.BIN`/`LI_C0_R.IDX` del contenedor = 7 overlays);
  `mod.toml: 21830 B sha256 7b4c16e39d0944fa137484df3141467eb1125a960758fc6749b7044e66b2cd89`.
  Fuentes: `ejemplos/banco-lote-3.0.0/mod.toml` sha `3636ace3976f…`, `build/guion-h0-disco-3.0.0/mod.toml`
  sha `ce38849e8e16…`, `build/shinydex-gyarados/mod.toml` sha `e0476a2f620c…`.
- **`mod validate` en frío** (`03_validate_source.txt`):
  `mod: banco-unico-3-0-0@0.1.0  (6 ediciones de bytes, 54 de texto, 5 fichero(s) de overlay)` …
  `resultado: OK (0 errores, 0 avisos)`.
- **`mod apply --dry-run` sobre copia pristina** (`build/banco-unico-3.0.0-copia-contenedor`,
  md5 BIN `13b92e73…` / IDX `4b20a316…`; `04_apply_dryrun.txt`): `resultado: OK`,
  `dry-run: no se ha escrito nada`; la copia pristina queda intacta (md5 antes = después,
  `02_apply_antes_md5.txt` / `05_apply_despues_md5.txt`). Toca `#23` (2 tramos/10 B: filas 619 y 620),
  `#537` (4/13 B), `#1097` (12/22 B: filas 54, 63, 64), `#4905..#4913` (slot 158),
  `#4910` (2962, 2963), y `#4919` **356.232 → 356.428 B** en una sola pasada: `text_ops` Append `♪`
  a ids 2282 slots 0/2/3/5 (`<valor compuesto por text_ops>`), `Baya de prueba 2` (id 2965),
  `Baya de prueba` (id 2966), `♪H0-NUEVO♪` (id 161); `reempaquetado: ok  registros de texto: ok` en todas.
- **Compile** (`06_compile.txt`, ronda 2: `python3.11`, 141 s; **`18_compile_r2b.txt`**, ronda 2b:
  `python3.11`, **129 s**, exit 0): contenido idéntico (mismos 7 ficheros y sha256: `LD_C0_R.BIN
  281570560 sha 8b794ae54718…`, `LI_C0_R.IDX 412704 sha 554ca277a53c…`, `0x00011c54.fdata 142246378
  sha 352787a43c34…`, `0x05d525ae.fdata 918225824 sha 60dca3389427…`, `0x738d2a35.fdata 719767549
  sha 5f0a8d08e8a7…`, `data/0x272c6efb.file 954356408 sha 74719646cebf…`, `root.rdb 6156592 sha
  8431a50a8507…`); solo cambia el ZIP: `ediciones: 64  tablas: #23, #537, #1097, #4905..#4922`,
  `game: 3.0.0`, avisos solo los 3 de `sin --img` de H0. Paquete vigente
  `build/pkmod/banco-unico-3-0-0-0.1.0.pkmod` **2.864.251.727 B** (88 B menos: sin extra ZIP64 de
  `root.rdb` y sin los 76 B de los EOCD ZIP64), sha256
  `60a4994bb4ac7f4c688d135a93400b68f6c9efac34d8a8ee8495611172d8cd08`; 8 entradas.
- **Estructura ZIP del `.pkmod`** (`20_zip_estructura.txt`; `verificar_zip_pkmod.py`, 21 s, exit 0):
  `fichero 2864251727 B (2.668 GiB)`; EOCD `entradas=8 cd_off=2864251000 cd_size=705
  comentario=0`, **sin hueco ni registros ZIP64** (el r2 roto tenía 76 B de EOCD ZIP64 + locator y
  `root.rdb` con `vneed=45`, `off=0xffffffff`, extra `010008005f5fa8aa00000000`:
  `17_pkmod_roto_estructura.txt`); las 8 entradas `vneed=20`, `extra=0B`, offsets 32 bits
  (`root.rdb off=2863161183 = 0xaaa85f5f`), cabecera local `PK\x03\x04` y nombre coincidentes,
  y descomprimidas en flujo dan el CRC32, tamaño y sha256 de cada una. `RESULTADO: OK`.
- **`mod validate` del `.pkmod`** (`22_validate_pkmod.txt`; el de la ronda 2 era
  `08_validate_pkmod.txt`): `mod: banco-unico-3-0-0@0.1.0  (6 ediciones de bytes, 54 de texto, 7
  fichero(s) de overlay)` … `resultado: OK (0 errores, 0 avisos)`.
  `mod validate` de la fuente (`21_validate_source.txt`): 0/0; `apply --dry-run` sobre el dump
  (`23_apply_dryrun.txt`): `resultado: OK`, `dry-run: no se ha escrito nada`, md5 del contenedor
  antes = después (`13b92e73…` / `4b20a316…`).
- **`mod try --seco`** (`09_try_seco.txt`; ronda 2b re-ejecutado en `24_try_seco.txt`, exit 0,
  mismas celdas): `[seco] validado: banco-unico-3-0-0@0.1.0 base 3.0.0
  contra …\nup_dump\base\romfs`; `[seco] usaria el paquete: …\banco-unico-3-0-0-0.1.0.pkmod`;
  `[seco] instalaria: …\Recompia-0.25.5\mods\banco-unico-3-0-0-0.1.0.pkmod  (reemplazar; mods/ existe)`;
  `[seco] modtopia.toml: order += "banco-unico-3-0-0"; disabled -= "banco-unico-3-0-0"  (no se escribe nada)`;
  celdas: `#4919 id 2282 slots 0,2,3,5 Append value='♪'`, `id 2965 -> "Baya de prueba 2" / "Bayas de prueba 2"`,
  `id 2966 -> "Baya de prueba" / "Bayas de prueba"`, `#23 filas 619/620` cues `01eeffc0d500…`/`02eeffc0da00…`,
  `#537 fila 75 -> 6b026c0200006b026c0200006b026c020000020000000000`, `#1097 fila 54` clon con `nameIndex 158`.
- **`mod doctor`** (`10_doctor.txt`; ronda 2b: `25_doctor.txt`): `resultado: sano (0 fallo(s), 0 aviso(s))`; tablas `#23` 1001×12 B,
  `#537` 201×24 B, `#1097` 6000×56 B, payloads 12080/4888/336064 B.
- **Invariantes** (`11_invariantes.txt`; ronda 2b: `26_invariantes.txt`, `RESULTADO: OK (0 fallo(s))`,
  exit 0): `root.rdb` dump 6.156.592 B (65017 declaradas =
  65017 leídas) y derivado 6.156.592 B (65017/65017, solo 2 entradas con bytes distintos:
  `0x272c6efb` y `0x3a160928`); `0x738d2a35.fdata` 719.767.549 B = dump, **7.711/7.711** contra
  `root.rdb` (idx 24); `0x00011c54.fdata` 142.246.378 B = dump, **7.872/7.872** contra `root.rdb`
  (idx 0); `0x05d525ae.fdata` 918.225.824 B = dump; `root.rdb` 6.156.592 B = dump;
  srst `0x272c6efb.file` 954.356.408 B frente a 946.606.936 B del dump (+7.749.472 B, crece con las
  2 pistas).
- **Aplicado sobre copia** (`12_apply_copia.txt` + `13_aplicado.txt`; `apply --yes --no-backup` sobre
  copia del contenedor pristina → md5 BIN `07e0a26d…` / IDX `fc1266d2…`): `nameIndex` `#1097`
  `{54:158, 61:2279, 63:2963, 64:2962}`; hueco 0 → `['Baya de prueba','','Bayas de prueba','Baya de prueba','','Bayas de prueba']`;
  hueco 1 → `['Baya de prueba 2','','Bayas de prueba 2','Baya de prueba 2','','Bayas de prueba 2']`;
  hueco 2 (registro 2279) → slots 0/2/3/5 = pristino + `' ♪'` (4 B; longitudes 10/11 → 14/15),
  slots 1/4 iguales; `#4919` aplicado con punteros al inicio del chunk `6*(r-1)+j` **23.994/23.994**;
  `#537[75]` = `6b026c0200006b026c0200006b026c020000020000000000`; `#23[619]` = `01eeffc0d500000000010000`;
  `#23[620]` = `02eeffc0da00000000010000`; fila 54 (`nameIndex=158`, `+38=19206`, `+39=75`).
- **Suite**: `python3.11 -m pytest -q tests/test_mod_zip_sin_zip64.py
  tests/test_mod_compiled_package.py tests/test_mod_compile_payload.py` → **15 passed** (incluye el
  test nuevo `tests/test_mod_zip_sin_zip64.py`: con `ZIP64_LIMIT` bajado a 64 B, `_zip_determinista`
  no emite ZIP64 y el control con `zipfile` a secas sí; los 2 tests de estructura fallan si se
  quita `_ZipClasico` —medido: con `_ZipClasico = nullcontext` reaparece `PK\x06\x06`—, el tercero
  solo comprueba que el tope se restaura). No se re-ejecutó la suite entera en esta tarjeta. Última medida de `t_f07c376f`:
  3.0.0 `1039 passed, 54 skipped, 3 failed` (los 3 de `test_mod_try` son ambientales con
  Recompia.exe en marcha).

### Prueba de arranque (obligatoria antes de entregar)

- **Ronda 1 (paquete `f1c6cf19…0dd1`, obsoleto)** — asistente, 19-dic 22:10-22:11, **PASA**:
  `fs: RomFS: 7 of the 53 files come from …\mods\.modtopia\banco-unico-3-0-0-0.1.0-f1c6cf19a44e\payload`;
  `a save loaded` 38,08 s; `j.travel: solo past the title` 61,90 s. Se conserva como historial; no
  aplica al paquete de esta ronda.
- **Ronda 2 (paquete `81cb3496…d599`, obsoleto)** — asistente, 20-dic 05:02-05:03, **NO PASA**:
  `mods: error banco-unico-3-0-0 0.1.0 [gameplay]: cannot unpack:
  payload/motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb: a damaged entry` → `3 found, 1 on` (solo
  `fs-retirados`), sin línea `RomFS:` del payload, título a 75,6 s **sin mod**. Causa medida: el
  paquete r2 llevaba ZIP64 en `root.rdb` (la única entrada con offset ≥ 2 GiB) y Modtopia 0.12.3
  no lo lee (`mt_zip.c:258,271,297`); ver `17_pkmod_roto_estructura.txt` y el bloque «Por qué hay
  ronda 2b». Ese fichero de `mods/` lo reemplazó el asistente con el r2b el 20-dic 05:21.
- **Ronda 2b (paquete `60a4994bb4ac…cd08`, VIGENTE)** — asistente, 20-dic 05:21-05:22, **PASA**
  (verificado en frío por el worker sobre `Recompia-0.25.5/pkp.log`, `modtopia.toml` y md5 de los
  saves; salida literal en `29_arranque_r2b.txt`):
  - `mods: on banco-unico-3-0-0 0.1.0`, `mods: 3 found, 2 on, 0 code` (el otro activo es
    `fs-retirados`; `community_achievements` queda `off` por ser de 2.0.1) y **cero** líneas
    `mods: error` / `cannot unpack` / `damaged`;
  - `fs: RomFS: 7 of the 53 files come from the mods' folder
    C:\games\switch2\Recompia-0.25.5\mods\.modtopia\banco-unico-3-0-0-0.1.0-60a4994bb4ac\payload,
    7 of them replace a game file` → todos los overlays servidos;
  - `fs: fsp-srv: RomFS from 'nup_dump/base/romfs', save data in
    'C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/save-copia'` (copia, no save real);
  - `a save loaded` (tabla de misiones) a 42,16 s; `j.travel: solo past the title` a 64,09 s;
    1 `FREEZE` de carga inicial (sin frame aún, no cuelga);
  - el `.pkmod` instalado en `mods/` tiene sha256 `60a4994bb4ac…cd08` y el save real sigue en
    `90d86e8bfbeb4f0c8cc5d7069772cc1f`. La causa del r2 (`mt_zip.c`) queda confirmada.
  Con esto la prueba de arranque está cerrada; lo que queda es la **firma visual de Edu** (tabla
  siguiente), en especial qué versión del disco suena (D2) y los colores de Gyarados (G1–G3).
  El detalle de la ronda está en `informes/t_0c419417/INFORME.md` §0b y §0c.

## Firma por fila (Edu: sí / no)

| Fila | ¿Se ve lo predicho? | Nota de Edu |
|---|---|---|
| T1 · texto R1 (hueco 0: «Baya de prueba» + Detalle) |  |  |
| T2 · texto R2 (hueco 1) |  |  |
| T3 · texto R3 (`text_ops` hueco 2, sufijo ` ♪`) |  |  |
| D1 · disco H0 ficha (bolsa pág. 4, fila 3, pos. 8) |  |  |
| D2 · disco H0 canción real (2 versiones) |  |  |
| G1 · Gyarados repintado en el mundo (receta v2) |  |  |
| G2 · Gyarados en la Pokodex + UI intacta |  |  |
| G3 · icono Pokodex rojo (lista 48² y ficha 156²) |  |  |
| N1 · control negativo (resto de discos, objetos, Pokémon, UI) |  |  |
| R · retirada (todo vuelve al retirar el único) |  |  |
