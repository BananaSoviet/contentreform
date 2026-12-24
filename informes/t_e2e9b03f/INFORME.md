# t_e2e9b03f — Paridad 🟡 lote objeto y textura (fila 2 y fila 3) · ronda 1 de cambios

Estado: **correcciones de la ronda 1 cerradas**, demo de fila 3 rehecho (R2 en el
bloque del mundo, `#6187`), evidencia regenerada. Juego no lanzado (arranque y
firma: Edu). Sin commit ni push. Dump solo lectura:
`LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`, `LI_C0_R.IDX` md5
`4b20a3165d10e7eb672d527754a5e328` (Recompia 0.25.5, base 3.0.0).

Entorno de los comandos: `PY311=<python 3.11 de hermes>` (el `python` del PATH es
3.14 y no carga numpy cp311), `PYTHONPATH="build/t_e2e9b03f/pylib;."`,
`ROM=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`.

---

## 1. Bloqueante 1 — `g1t.tile_map` y las texturas con relleno GOB

Arreglado en el kit (ya estaba en el árbol al empezar esta ronda; aquí queda
medido y con evidencia):

- `pokopia/g1t.py`: el orden de fichero de los bloques de un mip se decide por el
  **hueco real del payload** (`almacen = tex.mip0_store_size`), no por «llena un
  GOB»: `tile_map(width, height, fmt, almacen=...)`, `tiled_size`, `store_size`,
  `untile(..., almacen=)`, `retile(..., almacen=)`; `Texture.mip0_store_size`.
- `pokopia/mod/area_edit.py`: `apply_image_patch` usa `almacen =
  tex.mip0_store_size`, `tile_map(..., almacen=almacen)` y **rechaza** la textura
  si `data_size < almacen` («truncada»), en vez de caer a orden de filas.
- `tests/test_g1t.py`: `test_orden_gob_pokohex_en_textura_exacta`,
  `test_tiled_size_con_relleno_y_sin_el` y
  `test_tile_map_gob_decide_por_el_relleno_del_payload` (BC7 4x128 y 4x4).

Evidencia (`informes/t_e2e9b03f/evidencia/`):

- `cuenta_gob.py` + `gob-17.txt` — comando y salida literal:
  `texturas totales: 4147, no-GOB-exactas: 17` / `formatos: bc7 1186, dxt5 2961`
  / `gob exacto 4130`, y el listado de las 17 (todas BC7, `0xbc2c37f5`,
  `0x0365923d`, `0xf08014c2`, `0x28a53f91` en `0x00011c54.fdata`) con
  `identidad False` y `no-GOB-exactas con tile_map identidad (deberian ser 0): 0`.
- `gob-17-parche.py` + `gob-17-parche.txt` — las 17 se parchean de verdad con
  `area_edit.apply_image_patch` (PNG 4x8 en `y=24` cuando el alto es >= 32):
  `texturas con relleno GOB parcheadas: 17, fallos: 0, con bloque GOB != fila: 6`.
  En `0xbc2c37f5` tex 10 (4x128 BC7, almacen 2048) el parche cae en los bytes
  160..191 (bloque 10 del GOB; el orden de filas habria escrito el 6, bytes
  96..127) y la relectura pasa la guardia exacta.
- Tests focales: `71 passed, 1 skipped` (el «skipped» es
  `test_rebuild_identico_sobre_un_fdata_real` sin `PKP_ROMFS` exportado en ese
  proceso).

## 2. Bloqueante 2 — BC6H: helper reproducible y verificable

- Se retira `HELPER_SHA256` fijo (`pokopia/textures_bc6h.py`): recompilar con otra
  version de MSVC cambia el hash (visto: `764cadba…`, `037ada8d…`, `c72c9b41…`).
  Ahora el helper se verifica por **conocido-vector** (KAT) la primera vez que se
  usa: bloque 4x4 `((x+y)/8,(x+y)/8,0.5,1)` -> `enc` debe dar exactamente
  `1e488039c51a538e3b2d71f366cc8001` y `dec` quedar a <= 0,15 (medido 0,1055);
  plano 127/255 -> 0,498. `status()` devuelve `{'available': True, 'verificado':
  'kat', 'sha256': …}`; helper ausente, roto o falso = `available: False` con
  motivo, y `[[edit_image]]` sobre BC6H se niega.
- `tools/bc6h_enc/compile.bat`: busca MSVC con `vswhere`, arma INCLUDE/LIB y
  compila `vendor/bc6h_enc/harness.cpp` con `/Brepro` a
  `build/bc6h_enc/harness.exe` (198.144 B). **Dos compilaciones seguidas dan el
  mismo sha** `c72c9b41a5d7aafc6b82d1a184464c33f1914d20151d34601a7c38f2e83f7e72`
  (evidencia `bc6h-helper.txt`).
- Fuente congelada y procedencia: `vendor/bc6h_enc/{bc6h_enc.h,harness.cpp,LICENSE}`
  (MIT, Alexander Samusev, `https://github.com/0xc0de/bc6h_enc`, commit
  `59947031122606cc9926d598454e7e3e9c316e2b`; el `bc6h_enc.h` del arbol es
  identico al `master` sin contar el CRLF) y **`vendor/bc6h_enc/PROCEDENCIA.md`**
  (creado en esta ronda; antes se citaba y no existia). El binario no viaja ni en
  el repo ni en el wheel.
- `tests/test_bc6h_integracion.py`: `test_compile_bat_produce_helper_verificado`
  borra el binario, compila con `compile.bat`, exige `available() is True` y
  `status()['verificado'] == 'kat'`; `test_conocido_vector_y_ronda`,
  `test_helper_falso_se_rechaza`, `test_sin_helper_da_mensaje_claro`,
  `test_helper_por_defecto_del_repo`. No se saltan en Windows (el unico skip es
  `sys.platform != 'win32'`).
- Documentado en `docs/MOD-FORMAT.md` §20 (nuevo: `[[edit_image]]` con `target` o
  `fdata`+`entry`, relleno GOB, BC6H y helper, tabla de `TOLERANCIA`) y en
  `ejemplos/texturas-3-0-0/LEEME.md`.

## 3. Bloqueante 3 — fila 3: textura del contenedor trazada a su pantalla

`#6203` (hoja de sprites DXT5 sin pantalla trazada) se **retira** del demo. La
entrada GT1G del contenedor pasa a ser **`#6187`, albedos de cesped (tex 43 y 44,
DXT1 1024x512)**, que se ven en el campo:

- Traza por datos: las 70 entradas GT1G del contenedor (censo 3.0.0, 6179..6293)
  son el **bloque del mundo**. En el mismo tramo contiguo viven los paquetes g1s
  `#6207` (90 shaders), `#6209` (23), `#6291` (13), `#6292` (3), `#6294` (2) y
  `#6295` (1) = **132 shaders** cuyos nombres, leidos con `pokopia/g1s.py`, son
  de escena 3D: `GridBlock-*` (54), `Block-*` (16), `GridBlockBlend-*` (11),
  `FOCEAN-*` (9, oceano), `WeatherEffect`, `STAR`, `HeightFog`, `SSFOG`,
  `PB2TREE2`. No hay ningun shader de interfaz en el tramo.
- Las texturas del tramo son materiales tileables 1024x512 (albedo DXT1/BC7 +
  normales y mascaras). Recorriendo el contenedor, los **unicos** albedos de
  hierba son `#6187` tex 43 (verde con treboles y banda de borde, media RGB
  [74,132,56]) y tex 44 (verde con emblemas y bordillo, [92,155,110]); el resto
  de verdes son papel pintado (`#6187` tex 59) o detalles.
- Parche: los dos albedos enteros a un tablero cian/magenta de 64 px con marco
  amarillo (`assets/cesped-1024x512.png`, sintetico).
- **Como se firma (R2)**: cargar el `.pkmod` y salir al campo; el suelo de
  bloques de cesped sale a cuadros cian/magenta. Si el suelo de la isla usa solo
  uno de los dos materiales, el otro queda igual y no molesta.

El resto de la fila 3 (sin cambios respecto a la ronda 0):
- **R1** `0x6a2b9701` (BC7 512x256 en `0x00011c54.fdata`, icono de especie 0025
  Pikachu, UV 156x156): se ve en la bolsa/Pokodex; leido de vuelta max 215 /
  media 0.52 contra el PNG; el dump original intacto.
- **R3** `0x593712c0` (BC6H 512x512, 8 mips, `MountPoint_2/0xc884bce7.fdata`):
  parche 32x32 por el helper; leido de vuelta max 1 / media 0.25. Pertenece a las
  texturas HDR de modelos (Gyarados); no se ha trazado a una pantalla concreta.

Evidencia: `tex-validate.txt` (0 errores, 0 avisos), `tex-dryrun.txt`,
`tex-apply.txt` (`#6187: 26114128 -> 26114128 B`, `diff: 5470 tramos, 517734
bytes`, `fdata … (ok)`, md5 despues BIN `006ccfef…`, IDX `311a9486…`),
`tex-verifica.txt` (`tex43` y `tex44` vs PNG `(0, 0.0)`; `#6179/#6180/#6182/#6186/#6190/#6203/#6212`
mismo md5 que el dump; `#6187` distinto; tex 0/42/45/74 de `#6187` intactas),
`tex-compile.txt` (`.pkmod` 4 ediciones, 3 ficheros: BIN, IDX y los dos `.fdata`,
sha `694cc996…`), `tex-try-seco.txt` (validado contra el romfs 3.0.0).

## 4. Bloqueante 4 — cota de BC4/BC5 medida con texturas reales

`measure_tolerancia.py` acepta ahora texturas multi-mip y con relleno GOB (mide
el mip 0 tal como lo lee `apply_image_patch`). Salida en
`informes/t_e2e9b03f/evidencia/tolerancia.txt`: formatos con textura real
`0x0a 0x0c 0x10 0x12 0x60 0x62 0x63 0x64 0x65 0x66`. BC4 `0x63` 512x512 de
`0x738d2a35.fdata`: ruido max 31 / media 8.69 y 8.78, borde 26/2.06; BC5 `0x64`
256x256 y 512x512: ruido 31/8.50, borde 17/7.83 y 20/8.14. `TOLERANCIA` en
`pokopia/mod/area_edit.py`: `0x63: (34, 10)`, `0x64: (34, 10)` (antes (24, 8)).
El limite «BC4/BC5 sin textura real» queda retirado.

## 5. Fila 2 — objeto nuevo (`[[add]]` / `[[copy]]` + `[[text]]`)

Sin cambios en esta ronda (lo verificado por el revisor no se ha tocado).
`ejemplos/objeto-nuevo-3-0-0/`: `[[add]]` `#1097` fila 6000 `copy_from = 4001`,
`[[copy]]` `new_id = 4001` `source_id = 4` (jp/en/es), `[[text]]` desc `#4910`
id 3998, `#4906` en, `#4905` jp, y slots +3/+5 para que el clon no herede el
texto del id fuente. `validate` 0/0, `apply --dry-run` y `apply --yes` en copia:
fila 6000 = `4001 + u16 +34 = 3998`; filas 0..5999 y las otras tablas de texto
byte a byte iguales (`obj-verifica.txt`, `obj-apply.txt`, `obj-compile.txt`,
`obj-try-seco.txt`). Nombre jp/en del objeto en castellano y desc jp en ingles:
declarado, no es bloqueante.

## 6. Como firma Edu (guion)

1. `PY311 pkp.py mod validate ejemplos/objeto-nuevo-3-0-0 --container $ROM` y lo
   mismo con `ejemplos/texturas-3-0-0` -> `OK (0 errores, 0 avisos)`.
2. Compilar: `tools\bc6h_enc\compile.bat` (una vez) y
   `PY311 pkp.py mod compile <ejemplo> --container $ROM --romfs $ROM -o build/out`.
3. `PY311 pkp.py mod try build/out/<pkg>.pkmod --romfs $ROM --recompia "$RECOMPIA" --seco`.
4. Instalar/activar en Recompia 0.25.5 con los `.pkmod` de `build/out`.
5. En el juego:
   - **fila 2**: en la bolsa, el objeto nuevo «Cesped de Prueba» con su Detalle;
     los demas objetos siguen bien.
   - **fila 3 R1**: icono de Pikachu (especie 0025) a tablero.
   - **fila 3 R2**: salir al campo; el cesped a cuadros cian/magenta.
   - **fila 3 R3**: textura BC6H, no trazada a pantalla (se firma por relectura).
6. Deshacer: `volver`/`undo` desde el backup que imprime `apply` (o quitar el
   `.pkmod` de `mods/`).

## 7. Limites que quedan (medidos, no ocultos)

- BC6H necesita compilar el helper con MSVC (`tools/bc6h_enc/compile.bat`) o
  `PKP_BC6H_HELPER`: sin el, `available() == False` y `edit_image` sobre `0x65` se
  niega con el motivo (no se cae a otro formato).
- R3 (BC6H `0x593712c0`) no tiene pantalla trazada; R2 se firma en el campo pero
  la correspondencia bloque->textura se apoya en el bloque de shaders
  `GridBlock`/`Block` (no hay un indice nombre->entrada del contenedor en los
  datos; el juego no se ha lanzado para capturarlo).
- `jp`/`en` del objeto nuevo usan el nombre castellano de `[[copy]]`; desc `jp`
  en ingles.
- El `.pkmod` de texturas lleva los dos `.fdata` parcheados (~289 MB) y el
  contenedor reempaquetado (281.417.728 B en la copia): el contenedor reescrito
  cambia de tamano respecto al dump (281.570.304 B) porque las entradas
  recomprimidas ocupan otro hueco; los md5/offsets de las demas entradas no
  cambian de payload (`tex-verifica.txt`).
