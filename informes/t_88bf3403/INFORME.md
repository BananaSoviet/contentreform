# t_88bf3403 — Builder GBSound Mixtapes: el disco nuevo salía con id 0 (hueco vacío del guardado)

Fecha: 21-dic-2026. Todo `[MEDIDO]` salvo lo marcado. Dump de lectura:
`C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs` (3.0.0; LD md5 `13b92e73cb22de116762d9a838a7e4a3`,
LI md5 `4b20a3165d10e7eb672d527754a5e328`, sin cambios antes/después).
Save real de Edu (cuenta `0200…`, G00) md5 `0cf4d07f8597f96969ed5b9974d948a7` antes y después.
Sin commit ni push; sin lanzar el juego; `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md` y `CANON.md` sin tocar.

## 1. Causa `[MEDIDO]`

- El id del objeto en la bolsa ocupa 13 bits (`raw & 0x1FFF`) y **0 = hueco vacío**
  (`pokopia/save/items.py:5`). En `#69` `item=0` es la casilla vacía.
- El builder asignaba a cada disco nuevo la primera fila libre de `#1097`, con
  `range(6000)` → podía devolver la **fila 0** (plantilla vacía), o sea **id 0**.
  `README`/guía de H0 ya usaban fila 54 (id ≥ 1).
- Reproducido en copia de partida (`save-id0`, `evidencia/02_write_id0.log` y
  `03_read_id0_all.txt`): `pkp save write --slot 102 --id 0 --count 1 --yes` deja
  `hueco 102  id 0  cant 1` pero `save read` sigue en `112 / 130 huecos`: el disco
  no existe para el inventario (no se puede inyectar ni obtener).

## 2. Arreglo

- **`tools/mixtapes/construir.py`**: la asignación parte de `range(1, 6000)` (nunca
  fila 0). Nuevo `validar_asignacion(plan)` (se llama tras montar el plan) que lanza
  `BuilderError` si una fila de `#1097` es 0, si se repite cualquier celda entre
  discos/versiones, o si el plan pisa alguna celda del disco H0 del banco único
  firmado. Además el reparto salta esas celdas al elegir filas, ordinales, filas de
  `#23`, nameIndex y cue_id.
- **`pokopia/discos.py`**: constantes medidas del H0 firmado (ronda 3,
  `docs/GUION-BANCO-UNICO-3.0.0.md:62` y `:76-79`): fila `#1097` **54**, ordinal
  `#537` **75**, filas `#23` **619/620**, nameIndex **158** (texto **161**) y cue_id
  **0xC0FFEE01 / 0xC0FFEE02**. Así un pack del builder y el banco único pueden ir
  juntos sin pisarse las celdas.
- **`tools/mixtapes/inventario.py`** (`capacidad()`): en 3.0.0 descuenta la fila 0 y
  las celdas del H0 (quedan `[MEDIDO]` **1820** filas de objeto, **140** ordinales,
  **556** filas de `#23` y **1416** nameIndex libres; primeras filas `[1, 2, 3, 4,
  5, 9, 10, …]`).
- **`docs/GUION-BUILDER-MIXTAPES-1.0.md`**: «Novedades de la ronda 5»: los discos
  nuevos salen con número ≥ 1; los packs hechos antes con el número 0 hay que
  reconstruirlos (y se actualizan los topes 556/140).

## 3. Pruebas y aceptación

| Prueba | Resultado | Evidencia |
|---|---|---|
| `pytest tests/test_mixtapes_id_disco.py` (con `PKP_ROMFS` al dump 3.0.0) | `12 passed in 2.81s` | `evidencia/11_pytest_id_disco.txt` |
| Mismo sin `PKP_ROMFS` | `10 passed, 2 skipped in 0.15s` (se saltan las 2 que necesitan dump) | literal en el log de la sesión |
| `pytest tests/test_mixtapes_* tests/test_reparto_pack.py` (con backend numpy/PIL/imagecodecs) | `95 passed, 3 skipped in 13.02s` | `evidencia/12_pytest_mixtapes.txt` |
| Suite completa (`tests/`, Python 3.11.15) | `3 failed, 1140 passed, 131 skipped in 76.85s`; los 3 fallos son deuda previa, ajenos a esta ronda (ver §6) | `evidencia/13_pytest_full_resumen.txt` |
| Pack de prueba (2 discos, 3 versiones, `saltar_audio=True`) | construido en `1.2 s`; disco 1 → **fila 1**, ordinal 0, nameIndex 252, texto 255, `#23` 0/2/4,6/8/10, cue `0xC0FFEE03/04`; disco 2 → **fila 2**, ordinal 44, nameIndex 284, `#23` 12/14/16, cue `0xC0FFEE05`; ninguna celda del H0 | `evidencia/10_pack_prueba_celdas.txt`, `construccion.json` |
| Compilar el pack de prueba (`compilar_pkmod`) | `35.4 s` → `prueba-id-disco-0.1.0.pkmod` 150.277.438 B sha256 `6e09c4d8…95ea6`; `mod.toml` de la fila 1 con `expect` = plantilla y `+34=252`, `+39=0` | `evidencia/08_pkmod_prueba_sha256.txt`, `09_pkmod_prueba_zip.txt`, `10_pack_prueba_celdas.txt` |
| `pkp.py --container <dump> mod validate <pkmod prueba>` | `resultado: OK (0 errores, 0 avisos)` | `evidencia/07_mod_validate_prueba.txt` |
| `pkp save write --slot 102 --id 1 --count 1 --yes` en **copia** de la partida (`save-id1`) | `inventario: 113 / 130 huecos   109 ids distintos`; `hueco 102  id 1  cant 1`; con `--nombres`: `hueco 102  id 1  cant 1  Disco de prueba uno` | `evidencia/01_save_read_antes.txt`, `04_write_id1.log`, `05_read_id1_all.txt`, `06_read_id1_nombres.txt` |
| `pkp save read` antes / con id 0 / con id 1 (misma copia, mismo método) | `112/130` → `112/130` (id 0 no cuenta) → `113/130` | `evidencia/01…06` |

Nota: el pack de prueba se construyó con `saltar_audio=True`: valida manifiesto y
contenedor, **no** lleva audio y no es para instalar en partida. El nombre se leyó con
`--nombres` usando el contenedor extraído de su payload (`build/t_88bf3403/pack-prueba/`).
Los `write` de prueba se hicieron en copias del workspace; el `write` deja su backup
automático en `build/backups/` (ignorado por git). El save real solo se leyó (md5 arriba).

## 4. Regeneración del pack de Edu (`sh2hits`) `[MEDIDO]`

Regenerado desde `%LOCALAPPDATA%/GBSoundMixtapes/proyectos/sh2hits.proyecto.json` con
el árbol corregido y audio real (script `regenerar_sh2hits.py` del workspace):
`total 438.8 s`; `build/t_88bf3403/sh2hits-r5/sh2hits-0.1.0.pkmod` **2.050.401.603 B**
sha256 `7fc7d3c712ebc3117aa4d9f8eed9e1ae1a28ede5d15a86bba37756268a2bcc5f`;
`mod validate` → `OK (0 errores, 0 avisos)` (`evidencia/18…`, `21…`).

- Celdas del nuevo: `#1097` fila **1** (`+16=2600`, `+32=7779`, `+26=14922` cabeza 3684,
  `+34=252`, `+38=6`, `+39=0`), `#537` fila **0**, `#23` filas 0,2,4,…,16, cue_id
  `0xC0FFEE03/04/05`. Ninguna celda del H0 firmado (comprobado por grep: 0 coincidencias).
- El pack **instalado** en Recompia (`mods/sh2hits-0.1.0.pkmod`, 02:33, 2.050.401.777 B,
  sha256 `b7677e20…`) **no se ha tocado**: ya tenía fila 1 (id 1, válido) pero nameIndex
  158 y cue_id `0xC0FFEE01/02/03`, que chocan con el banco único. Para dejar Recompia con
  el paquete nuevo, Edu (o quien instale) copia el de `build/t_88bf3403/sh2hits-r5/` sobre
  `mods/` o vuelve a construir desde el builder regenerado.

## 5. Programa empaquetado `.exe` `[MEDIDO]`

Reempaquetado con `tools/mixtapes/empaquetar.py --sin-instalar --zip` (13,0 s) en
**`build/builder-exe-r5/`** (gitignored): `GBSoundMixtapes.exe` 6.217.868 B sha256
`efabf2b909e7fd4917eb41aeb0fdf0d1fea3fde72043cf50dd8c2dea3a970569`; `.zip`
`GBSoundMixtapes-1.0.0-win64.zip` 70.462.872 B sha256
`f7deed72903365bd4c91540de1d64c8a89356bbc0da48fc2b12b1365c094aabf`; `--diagnostico`
responde `frozen: true`, Python 3.11.15, numpy 2.4.6, Pillow 13.0.0, imagecodecs 2026.3.6
(`evidencia/15_empaquetado_r5.json`, `16_diag_exe_r5.json`, `20_empaquetar_r5.log`).
`build/builder-exe/` (r3) y `builder-exe-r4/` (r4) quedan como estaban.

## 6. Límites y lo no agotado

- **No se ha jugado**: no se lanza el juego; que el disco aparezca en la bolsa y salga
  en el reparto de tesoros en partida queda `[NO PROBADO]` (el id 1 sí se lee en el
  guardado con su nombre y el reparto `#69` valida).
- **Packs viejos con fila 0**: la guía dice que hay que reconstruirlos; no se han
  buscado/borrado packs antiguos en `%LOCALAPPDATA%` ni en Recompia (fuera de alcance).
- **Convivencia con el banco único**: se ha garantizado por celdas (reserva + validación);
  no se ha compuesto un `.pkmod` único banco+sha2hits ni probado en partida `[NO PROBADO]`.
- **Fallos previos de la suite** (no de esta ronda): `test_los_tests_que_viajan_no_contienen_las_semillas`
  (`test_mixtapes_ui.py:258` 'restos') y 2 de `test_check_repo.py` por 6 rutas absolutas
  con letra de unidad en `tests/test_mixtapes_biblioteca.py:25`,
  `tests/test_mixtapes_iconos.py:14,15` y `tests/test_mixtapes_ui.py:275,292,354`
  (de rondas anteriores; el test nuevo usa `paths.configured_romfs()` y no añade rutas).
- El test de aceptación de guardado se hace con el CLI `pkp` sobre copia, no desde la UI
  del emulador.
