# t_1250f4f0 — Shinydex piloto Gyarados: repintar los 2 iconos BC7 y añadirlos al `.pkmod`

Fecha: 2026-12-19 21:50 (+01). Base: 3.0.0, dump de solo lectura
`C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs/`.
Estado: **paquete construido y validado; falta la prueba de arranque del
asistente** (pedida en el comentario de la tarjeta; se bloquea con
`needs_input` hasta tener el log y sólo entonces se pide revisión, como en
`t_f6fb45e7`).

## 1. Entregable

`C:/Proyectos/dev/contentreform-kit/build/pkmod/shinydex-gyarados-0.1.0.pkmod`

- Tamaño: **850.530.797 B**
- sha256: **`852af6dc185ce15f27d3396582c305cca768982dd016356e9bd465527db937de`**
- Contenido (ZIP determinista):

| ruta en el `.pkmod` | tamaño | sha256 |
|---|---:|---|
| `payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata` | 719.767.549 | `652455cb6a2f1d54ec2ef8064b6921dd062af4a7eaa2b84994dec241c78e5fee` |
| `payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x00011c54.fdata` | 142.246.378 | `352787a43c34a6f0926b0af0215cd7ffb4aa163132d7fe0c4056f5c918652b3d` |

El payload del mundo conserva **exactamente** el sha256 del paquete anterior
(`652455cb…`); el único `.fdata` nuevo en el paquete es el de iconos
(`0x00011c54.fdata`), que no se tocaba antes. `original_sha256` del icono:
`7f2dc33958b035eb975fc1bd7028fa1a38086a36ed38e9aa80b0ad4788bfd223`
(dump `0x00011c54.fdata`, 142.246.378 B). El dump del mundo sigue
`d7103a512d173309ffd9af157741398b3ecffb284c498f38caca851e9d452cba`.

`build/shinydex-gyarados/mod.toml` tiene ahora **dos** `[[romfs]]` (el del
mundo, sin cambios, y el de iconos). El manifest dentro del `.pkmod` es el
canónico que genera `empaquetar` (mismos `path/file/size/sha256/original_sha256`
y `why`; `mod validate` y `mod doctor` lo leen sin avisos).

## 2. Qué se repinta en los iconos

Los dos `g1t` BC7 de 1 mip de la especie, con la **misma** regla HSV del piloto
(`tools/modelos/shinificar.py`: S ≥ 0,20, tono [170, 230) → +160°, conservando S
y V) y un filtro de alfa añadido: **sólo se repintan píxeles con alfa > 0**
(el fondo de los iconos trae RGB residual bajo alfa 0 y no se pinta).

| g1t | nombre sprite | entrada / offset | entry_size | compressed_size | uncompressed_size | formato | recorte UV | repintados |
|---|---|---|---:|---:|---:|---|---|---:|
| `0x1969d79c` | `icon_poke_0130_00_00_00` | idx 1405 / `0x2421830` (37.886.000) | 9.471 | 9.383 | 65.588 | BC7 256×256, 1 mip | 0..0.6094 = 156×156 | 3.026 / 65.536 (4,62 %) |
| `0x41a54d0b` | `icon_poke_uni_0130_00_00_00` | idx 2033 / `0x255d900` (39.180.544) | 1.929 | 1.841 | 4.148 | BC7 64×64, 1 mip | 0..0.75 = 48×48 | 520 / 4.096 (12,70 %) |

Cada g1t va seguido de su `texinfo` pareja (idx 1406 `0xd8fab8d1` y idx 2034
`0xe28fdec0`); ambas quedan byte a byte intactas.

Medido antes de repintar (`scratch/evidencia/03_probe_poko.txt`, decoder con el
`Untile` de PokoHex — el `decode_rgba` del kit no da el orden real, ver
`t_865c0001`):

- 256×256: alfa 0 en 57.613 px; 7.923 con alfa > 0, todos dentro del recorte
  156×156 (`villager_0087.png`, diff máx **0**); 3.026 píxeles de banda con
  alfa > 0 (3.020 con alfa ≥ 128; 6 en alfa 1..127; **0 en alfa 0**).
- 64×64: alfa 0 en 2.822 px; 1.274 con alfa > 0, todos en el recorte 48×48;
  520 de banda con alfa > 0 (512 con alfa ≥ 128; 8 en 1..127; había 37 de banda
  en alfa 0 que quedan fuera de la máscara).

Efecto de la recompresión BC7 (medido, `scratch/evidencia/06_repinta_iconos.txt`):
re-encodear sólo los bloques con máscara (309/4096 bloques en el 256; 61/256
en el 64) cambia el alfa de 352 px (256; máx 90/255) y 225 px (64; máx
104/255) por ser BC7 con pérdida en los bordes semitransparentes/fondo:
- 256: 11 px que tenían alfa 0 pasan a alfa ≤ 11; 1 px con alfa > 0 pasa a 0;
  5 transparentes cambian RGB.
- 64: 41 px con alfa 0 pasan a alfa ≤ 8; 0 alfa > 0 → 0; 21 transparentes
  cambian RGB.
No se pinta ni un píxel transparente (`alfa_transparentes_pintados = 0`); el
leak de alfa es sólo artefacto del codificador BC7 en bloques con cuerpo. A
ojo en la composición sobre blanco no se ve halo azul ni transparencia dañada
(PNG de comprobación en el workspace: `scratch/evidencia/built_1969d79c_blanco.png`
y `built_41a54d0b_blanco.png`).

## 3. El icono en el `.fdata`: layout y `root.rdb`

No se mueve nada. La escritura es `fdata.slot_entry` (misma ranura, mismo
`entry_size`, crc32 de metadatos al día, terminador + ceros) y el paquete se
genera con `fdata.repack` en el `.fdata` completo.

- `0x00011c54.fdata` construido: 142.246.378 B (igual que el dump), **7.872
  entradas** con los 9 campos de cabecera idénticos al dump
  (`offset, entry_size, compressed_size, uncompressed_size, entry_type,
  name_hash, type_ktid, flags, metadata_size`), `entradas_con_campo_distinto =
  0`.
- Bytes distintos: **11.151**, **0 fuera de las dos ranuras**
  (`0x1969d79c` = [37.886.000, 37.895.471); `0x41a54d0b` = [39.180.544,
  39.182.473)). `0xd8fab8d1` y `0xe28fdec0` quedan con 0 bytes distintos.
- crc32 de metadatos de las dos entradas = crc32 del blob guardado.
- Relectura: los dos g1t se vuelven a leer como BC7 256²/64², 1 mip, y su
  sha256 coincide con el informe (`a7794a42…` y `d3c5e233…`).
- `root.rdb` / `root.rdx` (dump): 6.156.592 B, 65.017 registros, 45 índices;
  índice 0 → `0x00011c54`. Los **7.872 registros** del bundle coinciden
  **7.872/7.872** en `(fdata_offset, entry_size, name_hash)` contra el `.fdata`
  construido; 0 entradas sin registro. `file_size` de `root.rdb` para los dos
  iconos = `uncompressed_size` (65.588 / 4.148), que no cambia: **no hace falta
  sustituir `root.rdb` ni `root.rdx`** (sólo se tocan si crece `file_size`, como
  en H0). Evidencia: `scratch/evidencia/14_verificar_iconos.txt/.json`.

## 4. Código tocado (sin commit ni push)

Todo en `C:/Proyectos/dev/contentreform-kit` (árbol de trabajo):

1. `tools/modelos/shinificar.py` (fichero que ya estaba sin seguimiento en git
   de una tarjeta anterior; no se commitea):
   - `ICONOS` con los dos g1t (hash, ancho, alto, texinfo pareja, recorte) y
     `comprobar_iconos()` (verifica que cada uno existe una vez y va seguido de
     su texinfo `0xF20DE437`);
   - `repintar_g1t()` generalizado a BC7 con `formato/ancho/alto`;
   - `regla()` ahora exige `alfa > 0` (en el mundo el alfa es 255 en el 100 % de
     los píxeles: el fdata del mundo sale con el mismo sha256 de antes);
   - **corrección** del reemplazo por bloque: usaba `8` B fijos (DXT1); ahora usa
     `fmt.block` (16 B en BC7). Comprobado que el bloque-replace en orden
     PokoHex coincide con el payload del kit (`Poko-order block-replace == kit
     payload: True` en `06_repinta_iconos.txt`);
   - construye el segundo `.fdata` con `slot_entry`, escribe el `mod.toml` con
     dos `[[romfs]]`, empaqueta y resume en el JSON.
2. `pokopia/fdata.py`:
   - `chunked_compress`/`chunked_size`: parámetro `strategy` (constantes
     `zlib.Z_*`, por defecto la estándar);
   - `slot_blob`/`slot_entry`/`inject`: parámetro `strategies` (por defecto
     sólo la estándar) y `SlotFit.strategy`. El recorrido es estrategia × nivel
     y devuelve el primero que cabe. Con los valores por defecto el
     comportamiento y los bytes son los anteriores (mundo `652455cb…` sin
     cambios). Motivo: el icono de 64×64 no cabe en su ranura de 1.841 B con
     zlib estándar (nivel 6: 1.851 B; nivel 9: 1.846 B), pero con `Z_FILTERED`
     nivel 6 da **1.837 B** (+4 B de relleno). El 256² cabe con nivel 6 estándar
     (9.346 B + 37 B de relleno en 9.383).
3. `tests/test_fdata_write.py`: test nuevo
   `test_slot_blob_prueba_estrategias_en_orden` (el flujo filtrado y el orden de
   estrategias). `tests/test_fdata_write.py`: **25 passed**.

No se tocaron `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md`, ni
docs vivos, ni `pyproject.toml`. Sin dependencias nuevas en el repo (las de
decodificación/BC7 siguen sólo en `.venv` del workspace de la tarjeta).

## 5. Validación y suites

- `pkp mod validate build/shinydex-gyarados --container <romfs dump>`:
  `resultado: OK (0 errores, 0 avisos)` (`09_validate.txt`).
- `pkp mod validate build/pkmod/shinydex-gyarados-0.1.0.pkmod --container <romfs dump>`:
  `resultado: OK (0 errores, 0 avisos)` (`09_validate_pkmod.txt`).
- `pkp mod apply build/shinydex-gyarados --container <romfs dump> --dry-run`:
  `resultado: OK` (`10_apply_dryrun.txt`).
- `pkp mod try build/shinydex-gyarados --container <romfs dump> --recompia
  C:/games/switch2/Recompia-0.25.5 --seco`: validado 3.0.0, compilaría el
  `.pkmod`, lo instalaría en `mods/` y añadiría `shinydex-gyarados` a `order`
  (`11_try_seco.txt`).
- `pkp mod doctor build/pkmod/shinydex-gyarados-0.1.0.pkmod --dump <romfs dump>`:
  `resultado: sano (0 fallo(s), 0 aviso(s))` (`15_doctor.txt`).
- Suite del kit, intérprete 3.11.16 / zlib 1.3.2 (= declarada), `PKP_ROMFS` a
  cada base, `PYTHONPATH=`:
  - 3.0.0: **1038 passed, 54 skipped, 0 failed** en 163,17 s
    (`12_suite_3.0.0.txt`). Línea base de la tarjeta 1019+/54/0: sin bajar (el
    árbol compartido tiene tests de otras tarjetas).
  - 2.0.1a: **1028 passed, 65 skipped, 0 failed** en 163,94 s
    (`13_suite_2.0.1a.txt`, lanzada con `scratch/suite_201a.py` contra
    `.../Pokopia_v2.0.1a/updates/655360/romfs`; no contra
    `build/dump-2.0.1a/romfs`, que es una copia parcial sin directorios).
    Línea base reciente 1000/64/0: sin bajar.
- `tests/test_fdata_write.py`: **25 passed** (`16_test_fdata_write.txt`).

## 6. Qué debe verse (comprobación visual) y qué falta

Con el paquete instalado, en la **Pokodex / icono de especie** de Gyarados el
cuerpo debe verse **rojo/naranja** (no azul) en los dos tamaños (156×156 de la
ficha y 48×48 de la lista/unidad), con la barriga crema y las aletas blancas
intactas. Medido sobre el recorte ya construido:

| icono | antes: píxeles de cuerpo azul [170,230) | después: azul | antes rojo/naranja | después rojo/naranja |
|---|---:|---:|---:|---:|
| 256² (cuerpo con alfa ≥ 128, S ≥ 0,2) | 3.020 | **13** | 707 | **3.743** |
| 64² (mismo criterio) | 512 | **5** | 49 | **566** |

Los 13/5 que quedan en azul son píxeles fuera de la banda o artefactos de
borde; a ojo no hay halo azul. En la **página 3D** de la Pokodex el modelo de
Gyarados ya sale del mismo `g1m 0x709613eb` del paquete del mundo; sus 5 g1t
DXT1 siguen siendo los del piloto anterior (mismo sha256 `652455cb…`), así que
el cuerpo del modelo debe verse rojo igual que antes; esta tarjeta no cambia
ese `.fdata`.

**Pendiente (bloqueante antes de revisión):** la prueba de arranque del
asistente. Instalar el `.pkmod` nuevo (sha256 `852af6dc…`, 850.530.797 B) en
Recompia 0.25.7/3.0.0, arrancar y pasar el log. Debe aparecer:
`mods: on shinydex-gyarados 0.1.0`, `RomFS: 2 of the 48 files … payload, 2 of
them replace a game file` (el paquete anterior decía 1 de 48; ahora son dos
`.fdata`), `a save loaded` y `j.travel: solo past the title` (≈26 s de control;
con el paquete del mundo dio 40,31 s por el FREEZE inicial de 10 s), y abrir
la Pokodex para ver el icono rojo. Sin ese log no se pide revisión.

## 7. Evidencia del workspace

Workspace `C:\Users\eduar\AppData\Local\hermes\kanban\boards\pokopia-mods\workspaces\t_1250f4f0`:

- `scratch/probe_iconos.py`, `01_probe_iconos.txt`: entradas del dump alrededor
  de los iconos, histogramas y recortes.
- `scratch/probe_poko.py`, `03_probe_poko.txt`: `Untile` de PokoHex,
  `villager_0087.png` diff 0 y conteos por alfa.
- `scratch/probe_repinta_iconos.py`, `06_repinta_iconos.txt`: alfa antes/después
  y equivalencia Poko-order.
- `scratch/probe_fit64.py`, `08_fit64.txt`: niveles/estrategias zlib contra la
  ranura de 1.841 B.
- `scratch/verificar_iconos.py`, `14_verificar_iconos.txt/.json`: verificación
  contra dump y `root.rdb` (7.872/7.872), layout y sha.
- `scratch/probe_rdb.py`, `02_rdb.txt`: `root.rdb`/`root.rdx` del dump.
- `scratch/evidencia/05_analizar.json`, `07_construir.json`: medidas del
  repintado (mundo + iconos) y del build.
- `scratch/evidencia/09_*.txt`, `10_apply_dryrun.txt`, `11_try_seco.txt`,
  `15_doctor.txt`, `12_suite_3.0.0.txt`, `13_suite_2.0.1a.txt`,
  `16_test_fdata_write.txt`.
- PNGs de comprobación: `scratch/evidencia/antes_*.png`,
  `despues_*.png`, `built_*_crop.png`, `built_*_blanco.png` (assets derivados
  del juego: quedan sólo en el workspace, **no** en el repo).
- `scratch/suite_201a.py`: lanzador de la suite 2.0.1a por ruta armada.


## 8. Prueba de arranque (asistente, 2026-12-19 21:52) — PASA

Fuente: comentario del `asistente` en la tarjeta `t_1250f4f0` (21:52).

- Desinstalado el banco único (comparte `0x738d2a35.fdata`); `mod try
  build/pkmod/shinydex-gyarados-0.1.0.pkmod` → instalado **850.530.797 B**,
  sha256 **`852af6dc185c…`**; `order = ["community_achievements",
  "fs-retirados", "shinydex-gyarados"]`.
- Log con el save de la instalación: `fs: RomFS: 2 of the 52 files come from
  …\mods\.modtopia\shinydex-gyarados-0.1.0-852af6dc185c\payload, 2 of them
  replace a game file`; `a save loaded` 18,21 s; **`j.travel: solo past the
  title 0xa88214` a 39,15 s** (824 repeticiones); 1 `FREEZE` de 10 s de carga
  inicial + hitches; `pkp.exe` cerrado.
- `mods on` sólo quedó en la línea general (`mods: 3 found, 2 on, 0 code`); la
  línea literal `on shinydex-gyarados 0.1.0` no se extrajo, pero los 2 `romfs`
  servidos (`2 of them replace a game file`) y el `past the title` confirman
  los dos overlays (mundo + iconos).
- La comprobación visual del icono rojo en la Pokodex queda pendiente para Edu
  (no se capturó pantalla en esta prueba); lo verificado aquí es carga con el
  paquete de iconos instalado y paso del título.
