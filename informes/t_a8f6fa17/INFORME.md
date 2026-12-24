# t_a8f6fa17 — Banco único 3.0.0 ronda 3: solo el color de Gyarados corregido

Fecha: 2026-12-20 (arranque anotado 2026-12-21 00:44). Worker. Dump, save y Recompia en solo lectura.
Sin instalar ni lanzar juego, sin commit/push. Paquete recompuesto y validado en frío; **prueba de
arranque del asistente: PASA** (21-dic 00:41, `pkp-r3.log`), re-verificada por el worker en solo
lectura (`evidencia/18_arranque_r3.txt`). Listo para revisión y para la firma visual de Edu (G1–G3).

## 0. Resultado

- **Paquete**: `C:/Proyectos/dev/contentreform-kit/build/pkmod/banco-unico-3-0-0-0.1.0.pkmod`
  — **2.864.031.730 B**, sha256
  `4b9ef3c4c1c5cc069f6fedf70c811fb8063809e1dd8b81c98597bc322bc01aa8` (ZIP clásico de 32 bits, sin
  ZIP64; 8 entradas). Sustituye al r2b `60a4994b…cd08` (2.864.251.727 B; −219.997 B).
- **Única pieza cambiada**: Gyarados (`0x738d2a35.fdata` 719.767.549 B, sha256
  `d7103a51…` → `4b7d80b8466dbec5fac9ce2a521512dd7071df6246ba184f0ee07ccbd9ecd8d8`, receta v5 de
  `t_130cbd5b`, `build/shinydex-gyarados/mod.toml` sha `dd3612f2…`). Iconos Pokodex
  (`0x00011c54.fdata` sha `352787a4…`), texto R1–R3, disco H0 y audio quedan **byte a byte** como
  en la ronda 2 firmada.
- **Fuente compuesta**: `build/banco-unico-3.0.0/mod.toml` 21.943 B sha256
  `02821b42c0972990139db11cc46da354ec79cf97a1d142045a400c4a6a6d7a21`; `diff` contra el compuesto
  r2 (`7b4c16e3…`): solo cambia el `why` de Gyarados.

## 1. Fuente H0: se conserva la ronda 2, no la r3 concurrente

El 20-dic 17:02 la tarjeta `t_f44e3fe5` (H0 completo, en revisión y **sin firmar**) regeneró
`build/guion-h0-disco-3.0.0/` (6 filas `#23`, prefijo `CD `, srst 967.433.368 B, etc.). Esta
tarjeta pide recomponer con **misma composición** y «el resto queda igual y ya firmado», así que
se usa el H0 de la ronda 2:

- `preparar_h0_r2.py` (workspace) reconstruye el manifiesto H0 r2 quitando las entradas del lote
  al compuesto r2 (`7b4c16e3…`, sha verificado) y lo escribe en `<ws>/h0-r2/mod.toml`
  (15.910 B sha `0b467d9c…`). Comprobado: `edits=4 text=44 text_ops=0 romfs=3`, fila 54 con
  `+16=2284`/`+32=7694`, fila 75 `6b026c020000…`, filas `#23` 619/620, 3 romfs `audio/...`.
- Derivados de audio r2 intactos en `build/banco-unico-3.0.0/audio/` (enlazados, no copiados):
  srst `0x272c6efb.file` 954.356.408 B `74719646cebf…`, banco `0x05d525ae.fdata` 918.225.824 B
  `60dca3389427…`, `root.rdb` 6.156.592 B `8431a50a8507…` (sha iguales al informe de `t_0c419417`).
- `componer.py --h0 <ws>/h0-r2` (exit 0): `edits: 6 (lote 2 + H0 4)`, `text: 54 (lote 10 + H0 44)`,
  `text_ops: 4`, `romfs: 5` (3 de H0 reutilizados + 2 de Gyarados), celdas disjuntas; re-ejecución
  idempotente (`reutilizado` en todo, mismo sha).

## 2. Validación en frío (salidas en `evidencia/` del workspace y de `informes/t_a8f6fa17/`)

| comprobación | salida | resultado |
|---|---|---|
| `mod validate` de la fuente contra el dump | `03_validate_source.txt` | `OK (0 errores, 0 avisos)`, EXIT=0; 6 ediciones de bytes, 54 de texto, 5 overlays |
| `mod apply --dry-run` sobre copia pristina (`build/banco-unico-3.0.0-copia-contenedor`) | `04`, `05`, `06` | `resultado: OK`, `dry-run: no se ha escrito nada`; md5 BIN/IDX antes = después `13b92e73…`/`4b20a316…` |
| `mod compile` (python3.11, `PKP_ROMFS=<dump>`) | `07_compile.txt` | exit 0, **147 s**; 7 ficheros con sha `8b794ae5…`/`554ca277…`/`352787a4…`/`60dca338…`/`4b7d80b8…`/`74719646…`/`8431a50a…`; paquete 2.864.031.730 B sha `4b9ef3c4…1aa8` |
| estructura ZIP del `.pkmod` (`verificar_zip_pkmod.py`) | `09_zip_estructura.txt` | EOCD `entradas=8 cd_off=2864031003 cd_size=705`, 8 entradas `vneed=20` `extra=0B`, offsets 32 bits (`root.rdb off=2862941186`), CRC32/tamaño/sha256 OK, **sin ZIP64**; `RESULTADO: OK` |
| `mod validate` del `.pkmod` contra el dump | `10_validate_pkmod.txt` | `OK (0 errores, 0 avisos)`, EXIT=0; 7 ficheros de overlay |
| `mod try --seco` | `11_try_seco.txt` | exit 0; `[seco] validado: banco-unico-3-0-0@0.1.0 base 3.0.0`; `instalaria: …\Recompia-0.25.5\mods\banco-unico-3-0-0-0.1.0.pkmod (copiar; mods/ existe)`; mismas celdas que r2 |
| `mod doctor` | `12_doctor.txt` | `resultado: sano (0 fallo(s), 0 aviso(s))` |
| invariantes (`verificar_invariantes.py`) | `13_invariantes.txt` | `RESULTADO: OK (0 fallo(s))`: `root.rdb` 65017/65017 dump y derivado, solo difieren `0x272c6efb` y `0x3a160928`; `0x738d2a35` 719.767.549 B = dump, **7.711/7.711** contra `root.rdb` (idx 24); `0x00011c54` 142.246.378 B = dump, **7.872/7.872** (idx 0); `0x05d525ae` 918.225.824 B = dump; `root.rdb` 6.156.592 B = dump; srst 954.356.408 B vs 946.606.936 B del dump (+7.749.472 B) |
| idempotencia del compose | `14_idempotencia.txt` | todo `reutilizado`, `mod.toml` 21.943 B sha `02821b42…` |
| disco intacto | `00_antes_shas.txt`, `15_shas_finales.txt` | sha dump antes = después: srst `75ebdc87…`, banco `dc57a189…`, `root.rdb` `5001a50d…`, `0x738d2a35` `d7103a51…`, `0x00011c54` `7f2dc339…`; save real G00 `90d86e8b…` |
| tests zip/compilado | `16_tests.txt` | `16 passed` en 2,70 s (`test_mod_zip_sin_zip64`, `test_mod_compiled_package`, `test_mod_compile_payload`) |

Recompia no se toca desde el worker. Estado observado en `mods/` (17:40): `paridad-lote-datos-3-0-0-0.1.0.pkmod`
y `sh2hits-0.1.pkmod` de otras tarjetas; **el banco no está instalado**, hay que `mod try` del
paquete nuevo.

## 3. Guion actualizado

`docs/GUION-BANCO-UNICO-3.0.0.md` (29.068 B sha `c8bdc17c…` antes de anotar el arranque; shas
finales en `evidencia/19_shas_cierre.txt`):
cabecera con la ronda 3 y el paquete vigente; tabla de capacidades con Gyarados receta v5
(`4b7d80b8…`); § «Receta de color v5»; § «Cómo se compone» con la nota de la fuente H0 r2
reconstruida y 147 s; § «Instalar y arrancar» con el estado de `mods/` y el sufijo esperado
`4b9ef3c4c1c5`; predicciones **G1–G3 nuevas** (G3 sin cambios de regla/sha); evidencia de la ronda
3; prueba de arranque de la r3 **PASA** (21-dic 00:41) anotada en cabecera, § «Instalar y arrancar»
y § «Prueba de arranque»; firma por fila con «receta v5». T1–T3, D1, D2, N1 y R quedan igual que en
la ronda 2.

## 4. Prueba de arranque (asistente, 21-dic 00:41): PASA

Comentario del asistente en la tarjeta (21-dic 00:41) y log `C:/games/switch2/Recompia-0.25.5/pkp-r3.log`,
re-verificado por el worker en solo lectura (`evidencia/18_arranque_r3.txt`):

- Instalado `mods/banco-unico-3-0-0-0.1.0.pkmod` 2.864.031.730 B sha256 `4b9ef3c4…1aa8` (retirado
  antes `paridad-lote-datos-3-0-0`); `mods/modtopia.toml` `order = ["community_achievements",
  "fs-retirados", "banco-unico-3-0-0"]`, `disabled = []`.
- Arranque con la copia (`build/h0-banco-3.0.0/save-copia`): `mods: on banco-unico-3-0-0 0.1.0`
  (49,93 s); `fs: RomFS: 7 of the 61 files come from …\mods\.modtopia\banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5\payload,
  7 of them replace a game file` (50,86 s; 16 de `mods\_retirados`, 0 reemplazos); `a save loaded`
  (54,36 s); `j.travel: solo past the title` desde 75,18 s (601 líneas hasta 85,18 s). Cero
  `mods: error`/`damaged`/`cannot unpack`. Único `watchdog: FREEZE`: el de 10,1 s presente en todos
  los logs (`frame count 0`, antes de cargar).
- Payload desplegado = los 7 sha del compile; tras el arranque, dump y save real intactos (sha/md5
  iguales a `15_shas_finales.txt`).
- Nota del asistente: `mods\_retirados` lo lee Modtopia (0 reemplazos); conviene no dejar restos.
- Queda la firma visual de Edu de G1–G3 (tabla en `docs/GUION-BANCO-UNICO-3.0.0.md`).

## 5. Reproducir

```sh
cd C:/Proyectos/dev/contentreform-kit
PY=python3.11
ROMFS="C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
WS=C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_a8f6fa17
$PY "$WS/preparar_h0_r2.py" "$WS"
$PY tools/banco_unico/componer.py --h0 "$WS/h0-r2"
$PY pkp.py mod validate build/banco-unico-3.0.0 --container "$ROMFS"
$PY pkp.py mod apply build/banco-unico-3.0.0 --container build/banco-unico-3.0.0-copia-contenedor --dry-run
PKP_ROMFS="$ROMFS" $PY pkp.py mod compile build/banco-unico-3.0.0 --container "$ROMFS" \
    -o build/pkmod --work build/compilados
$PY pkp.py mod validate build/pkmod/banco-unico-3-0-0-0.1.0.pkmod --container "$ROMFS"
$PY "$WS/verificar_zip_pkmod.py" build/pkmod/banco-unico-3-0-0-0.1.0.pkmod
$PY "$WS/verificar_invariantes.py"
```

No tocados: dump, save real, Recompia, `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`,
`CANON.md`. Sin commit/push (regla de firma de Edu).
