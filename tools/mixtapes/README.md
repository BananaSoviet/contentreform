# tools/mixtapes — GBSound Mixtapes 1.0 (builder de discos, base 3.0.0)

Ventana de escritorio y núcleo para crear discos de música nuevos para Pokopia
3.0.0 a partir del dump de Recompia (solo lectura) y de canciones del usuario.

- `inventario.py` — lee el dump: 58 discos vanilla, sus 11 apariencias (icono +
  modelo heredados de la fila cabeza de familia, sprite `item_<cabeza>` en las
  tablas texinfo del atlas), 10 iconos propios de disco sin uso (cabezas
  cd_visual anónimas 3684..3693, solo si el sprite tiene silueta de disco
  medida), capacidad libre (filas/ordinales/cues/nameIndex). 3694 (tienda con
  rayo) y 3700 (cloche) quedan fuera: no son discos (t_db6b111a).
- `construir.py` — núcleo: convierte audio (ffmpeg → WAV PCM16 48 kHz estéreo),
  deduplica por sha256, clona filas plantilla de `#1097` del disco donante,
  ocupa ordinal libre en `#537` y filas de cue en `#23`, escribe nombre y
  Detalle en los 9 textpools, añade al final del srst `0x272c6efb` las pistas
  nuevas con cue_id propio, clona cfg+sound por pista en el banco `0x3a160928`
  (`fdata.inject(route="slot")` si el payload comprimido cabe en la ranura;
  `route="grow"` si no: la ranura se amplía y las 29 entradas que van detrás en
  el `.fdata` se desplazan) y parchea `root.rdb` (`pokopia.rdb.derivar_root_rdb`:
  file_size/entry_off del banco, file_size+size_in_container del srst y el
  fdata_offset de cada entrada desplazada); genera `mod.toml` y lo
  compila a `.pkmod` con `pokopia.mod.compile_payload.compilar`. Sin tope por
  el banco; el tope real es `inventario.capacidad()` (filas libres de `#23`,
  una por pista).
- `app.py` — ventana tkinter (la cara del builder 1.0); usa lo anterior.
- `biblioteca.py` — varios packs a la vez: fusiona 2+ proyectos guardados (o
  `python -m tools.mixtapes.biblioteca`) en un solo `.pkmod` con los discos de
  todos, reparto disjunto de filas/ordinales/cues por pack y un único juego de
  derivados. Dos packs sueltos no se suman: Modtopia resuelve un fichero por
  ruta (gana el último mod cargado) y el otro queda oculto.
- `dump.py` — localiza el dump 3.0.0 dentro de lo que señala el usuario
  (carpeta de instalación de Recompia, `nup_dump`, `nup_dump/base`, `romfs`,
  el fichero `LD_C0_R.BIN`, o alrededor); lista varias bases (3.0.0 activa y
  2.0.1a) sin fallar y da un mensaje útil con Reintentar si no hay dump.
- `prefs.py` — recuerda la última ruta, el último proyecto y la última
  carpeta de salida en `%LOCALAPPDATA%\GBSoundMixtapes\prefs.json`.
- `dependencias.py` — piezas externas: numpy+imagecodecs (iconos) y ffmpeg
  (conversión de audio). Dentro del programa empaquetado viajan dentro; al
  correr desde el fuente se buscan en `tools/mixtapes/_libs` o en
  `%LOCALAPPDATA%\GBSoundMixtapes\libs`, y si faltan la ventana ofrece
  instalarlas ahí (solo en modo fuente: el usuario del `.exe` no instala nada).
- `empaquetar.py` — construye el programa autocontenido de Windows
  (`build/builder-exe/GBSoundMixtapes/GBSoundMixtapes.exe` + `.zip`), con
  Python 3.11, tkinter, numpy, Pillow, imagecodecs y ffmpeg dentro.
- `README` de uso y guía: `docs/GUION-BUILDER-MIXTAPES-1.0.md`.
- Informes y evidencia: `informes/t_eac0e123/` (builder 1.0),
  `informes/t_82fd7f67/` (UX: señalar Recompia y listo), `informes/t_5e6ed9ad/`
  (ronda 2: imágenes y textos), `informes/t_fbac2074/` (ronda 3: colores del
  estado y programa empaquetado con los iconos dentro) y `informes/t_db6b111a/`
  (ronda 4: fuera del catálogo los dos iconos que no eran discos: 3694 y 3700).

## Para el usuario

Solo necesita tener Recompia instalada y el programa descargado de la release
(`GBSoundMixtapes-1.0.0-win64.zip`): se descomprime y se abre
`GBSoundMixtapes.exe`. No hace falta Python, ni `pip`, ni ffmpeg.

## Para desarrollar (desde el fuente)

```bash
python tools/mixtapes/app.py
python tools/mixtapes/empaquetar.py --zip     # regenera el .exe y el .zip
```

Desde el fuente hacen falta Python 3.11 con tkinter y, para los iconos y el
audio, numpy + imagecodecs + ffmpeg (el mismo venv que usa `empaquetar.py`:
`uv venv --python 3.11 build/builder-venv` y los `REQUISITOS` del script). Si
faltan los iconos, la propia ventana ofrece instalarlos en
`%LOCALAPPDATA%\GBSoundMixtapes\libs`.
