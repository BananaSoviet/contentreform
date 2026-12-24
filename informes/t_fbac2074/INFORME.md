# t_fbac2074 — Builder GBSound, ronda 3: color del estado, iconos dentro del `.exe` y fuera la «Vista previa»

Fecha: 21-dic-2026. Dump de lectura usado: `C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
(solo lectura; nunca se escribió en el dump, ni en el save, ni en `C:/Games`). Sin commit ni push.

## Resumen

| Punto del feedback | Estado | Dónde se comprueba |
|---|---|---|
| 1. Color verde/rojo del estado del dump | Restaurado: verde cargado, rojo error, en etiqueta, registro y pie | `cap_exe_catalogo.png`, `cap_exe_error.png`, tests `test_estado_del_dump_verde_al_cargar_y_rojo_al_fallar` |
| 2. Imágenes en el PC de Edu sin `imagecodecs` | `GBSoundMixtapes.exe` autocontenido con `imagecodecs`, `numpy`, `PIL` y `ffmpeg` dentro; al correr desde el fuente, la ventana ofrece arreglarlo sola | `cap_exe_catalogo.png` (miniaturas reales), `evidencia/diagnostico_iconos_exe.json`, `evidencia/autofix_python_edu.txt` |
| 3. Quitar la «Vista previa» | Panel, método, textos de ayuda y menciones en guía/README fuera; miniaturas del catálogo e icono del editor se quedan | `evidencia/sin_vista_previa_y_colores.txt`, test `test_sin_vista_previa_y_sigue_el_icono_elegido` |
| 4. Requisito del operador: programa autocontenido descargable de git | `build/builder-exe/GBSoundMixtapes-1.0.0-win64.zip` (70,4 MB), script reproducible `tools/mixtapes/empaquetar.py`; guía reescrita al flujo mínimo | `evidencia/empaquetado.json`, `evidencia/empaquetar.txt`, `docs/GUION-BUILDER-MIXTAPES-1.0.md` |

## 1. Color del estado del dump

`tools/mixtapes/app.py`: constantes `COLOR_OK = "#206020"` y `COLOR_ERROR = "#a00000"` (líneas 65-66).

- Etiqueta del paso 1: al empezar `cargando…` sin color; al cargar **verde**
  (`Pokopia 3.0.0 ✓ · 58 discos · 11 iconos`); si falla, texto `error` en **rojo**
  y el aviso rojo de siempre debajo con «Elegir otra carpeta…».
- Registro: etiquetas Tk `ok` (verde) para `Juego cargado: …` y `error` (rojo) para los
  avisos; el aviso de error del dump ya iba por `error`.
- Pie («4) Construir»): `_fin_ocupado(texto, color)` pinta `Juego cargado` y `Pack listo`
  en verde y `Error` en rojo. En `cap_exe_catalogo.png` y `cap_src_python_edu_catalogo.png`
  la etiqueta y el pie salen en verde; en `cap_exe_error.png` la etiqueta `error` sale en rojo.

## 2. Imágenes sin `imagecodecs`: vía elegida

**Vía elegida: (c) empaquetar la librería que falta dentro del programa**, que la nota
del operador convierte además en requisito (el usuario solo descarga el programa de git y
tiene su Recompia; nada de instalar ni actualizar Python). La vía (a) queda **anulada y no
se ha hecho**: el Python 3.11.15 de Edu (`AppData/Roaming/uv/python/...`) sigue sin
`imagecodecs` (medido con `prueba_autofix.py`: `antes: {"numpy": true, "imagecodecs":
false, ...}`, ver abajo). No se ha tocado su Python.

- **`GBSoundMixtapes.exe`** (PyInstaller 6.22.3, `--windowed`, carpeta `_internal`) lleva
  dentro Python 3.11.15 + tkinter, **numpy 2.4.6**, **Pillow 13.0.0**, **imagecodecs
  2026.3.6** (decodificador BCn con `bcdec`) y **ffmpeg 9.0.2 essentials** (105.423.872 B,
  de la rueda `imageio-ffmpeg 0.8.2`). Versiones fijadas en `tools/mixtapes/empaquetar.py`.
- **Modo fuente (`python tools/mixtapes/app.py`)**: `tools/mixtapes/dependencias.py` (nuevo)
  busca `imagecodecs` en `%LOCALAPPDATA%\GBSoundMixtapes\libs` y `tools/mixtapes/_libs`;
  si falta, la ventana dice «Faltan los gráficos de texturas para pintar los iconos en este
  equipo. ¿Quieres que el builder lo arregle ahora? Se hace una sola vez.» y, si se acepta,
  instala el paquete en esa carpeta (`uv pip install --target`, con `--no-deps` si numpy ya
  está) y recarga el dump. **No pide nada al usuario del `.exe`** (ahí ya está dentro).
- `iconos.py` no cambió de decodificador (sigue `pokopia.textures.decode_rgba` + GOB de
  `t_af82d719`); se le añadió `pagina_debug()` para diagnóstico.

### Fallo real encontrado al empaquetar (y arreglo)

Al primer `.exe` el catálogo salía otra vez `(sin imagen)`. `--diagnostico-iconos` dijo:
`imagecodecs.DelayedImportError: could not import name 'BCN' from 'imagecodecs'`. Motivo:
`imagecodecs` separa cada códec en su propia extensión (`_bcn.pyd`, `_png.pyd`, …) y las
carga bajo demanda; PyInstaller no las metía. Arreglo en `empaquetar.py`:
`--hidden-import imagecodecs._bcn`, `_shared`, `_shared_cython`, `_png`. Después:
`evidencia/diagnostico_iconos_exe.json` → `"bcn_decode": 4`, `"pagina": {"ok": true, "tam":
[2048, 2048]}`, `"miniatura": [96, 96]`.

### Prueba real: el `.exe` en el PC de Edu

Ejecutado con entorno limpio (sin `PYTHONPATH`, sin `VIRTUAL_ENV`, `PATH` solo
`C:/Windows/System32:C:/Windows`, sin ffmpeg en PATH — el de scoop queda fuera):

```
GBSoundMixtapes.exe --diagnostico diag.json
→ {"frozen": true, "python": "3.11.15", "numpy": "2.4.6", "imagecodecs": "2026.3.6",
   "PIL": "13.0.0", "ffmpeg": "...GBSoundMixtapes\\_internal\\ffmpeg.exe",
   "ffmpeg_version": "ffmpeg version 9.0.2-essentials_build-www.gyan.dev …", "bcn_decode": 4}
```

`evidencia/diagnostico_exe.json` (literal completo). Capturas tomadas por el propio `.exe`
(`--captura`, sin el Python de desarrollo):

- `cap_exe_catalogo.png` — abierto **sin argumentos** (usa la última carpeta de `prefs.json`,
  como al doble clic): estado verde, catálogo con las 11 apariencias y los 12 iconos propios
  con su dibujo real.
- `cap_exe_discos.png` — proyecto demo con 2 discos: miniatura elegida junto a «Icono:»
  («Apariencia 1 … como «♪ El mar ♪»»), sin panel de vista previa.
- `cap_exe_error.png` — carpeta inexistente: etiqueta `error` en rojo y aviso rojo.
- `cap_exe_ayuda.png` — ayuda de usuario sin menciones a vista previa ni a instalar Python.
- `cap_src_python_edu_catalogo.png` — el modo fuente con el **Python 3.11.15 de Edu** (sin
  `imagecodecs` en su Python) tras el arreglo automático en un `LOCALAPPDATA` de prueba:
  miniaturas reales, estado verde.

### Arreglo automático en modo fuente, medido con el Python de Edu

`informes/t_fbac2074/prueba_autofix.py` con `cpython-3.11.15` de Edu y `LOCALAPPDATA` de
prueba (`build/t_fbac2074/localappdata_prueba`, no se tocó el del usuario):

```
antes: {"numpy": true, "imagecodecs": false, "PIL": true, ...}
instalar: ok=True seg=0.8 destino=...\GBSoundMixtapes\libs bytes=46661604
  + imagecodecs==2026.3.6
despues: {"numpy": true, "imagecodecs": true, ...}
backend_iconos_ok: True
```

(`evidencia/autofix_python_edu.txt`).

### Audio: ffmpeg va dentro

`construir.preparar_wav` ahora usa `dependencias.ffmpeg_exe()` (empaquetado → variable
`GBSOUND_FFMPEG` → PATH) en vez de `shutil.which("ffmpeg")`. Medido con el binario del
`.exe` (`evidencia/prueba_ffmpeg_bundled.txt`): un `tono.ogg` (Vorbis, 8.598 B) →
`tono_a96cd8b85d.wav` de 576.044 B, 48.000 Hz, 2 canales, 3,0 s, `sha256` del origen.

## 3. Quitar la «Vista previa»

Fuera de `tools/mixtapes/app.py`:

- docstring del módulo (mención «con vista previa de cómo se leerá el disco»), línea 14-15;
- `AYUDA_TEXTO` («Abajo verás la vista previa del disco tal como se leerá.»);
- el `LabelFrame` «Vista previa: así se leerá en el juego» con `lbl_prev_icono`,
  `lbl_prev_nombre`, `lbl_prev_desc` (y se renumeraron las filas de la rejilla del editor);
- `_actualizar_preview` y sus 3 llamadas (`_elegir_ap`, `_editor_cambiado`, `_cargar_editor`),
  y `TAM_PREV`;
- las cadenas de `cargar_editor` que limpiaban los rótulos de la vista previa.

`grep -rin 'vista previa' tools/mixtapes/*.py docs/GUION-BUILDER-MIXTAPES-1.0.md
tools/mixtapes/README.md` → **sin resultados** (`exit=1`);
`grep -nE 'lbl_prev|_actualizar_preview|TAM_PREV' tools/mixtapes/app.py` → sin resultados.
Evidencia literal: `evidencia/sin_vista_previa_y_colores.txt`.

Se quedan (lo pedido en la ronda 2): miniaturas del catálogo (96 px apariencias, 64 px
propios), selección con marco azul y miniatura del icono elegido junto a «Icono:» en el
editor, que es lo que usa el botón «Elegir icono…». `limpiar_texto()` sigue: la usan los
nombres vanilla del catálogo/retirada.

## 4. Programa autocontenido y guía

- `tools/mixtapes/empaquetar.py` (nuevo): crea el venv 3.11 en `build/builder-venv` con
  `uv` si falta, instala los `REQUISITOS` fijados, descarga el ffmpeg de
  `imageio-ffmpeg`, lanza PyInstaller con los `--hidden-import` y escribe
  `build/builder-exe/GBSoundMixtapes/` + `.zip` + `empaquetado.json`. Reejecutar:
  `python tools/mixtapes/empaquetar.py --zip`. Medido: **25,5 s** con `--zip`.
- Artefacto actual (final, tras todos los cambios):
  - `build/builder-exe/GBSoundMixtapes/GBSoundMixtapes.exe` — 6.212.524 B,
    sha256 `2f7c53e06f0d6de1a02da7c3cecbd74631dbbdd9441129728d16d22656ea427e`
  - carpeta completa `GBSoundMixtapes/` — **180.926.566 B** (≈172,5 MiB)
  - `GBSoundMixtapes-1.0.0-win64.zip` — **70.458.572 B** (≈67,2 MiB),
    sha256 `1d9ca750dac886b44838164cd07efa1d148ee00cbb6643a07d6ae4c550bac8fd`
  - (`evidencia/empaquetado.json`, `evidencia/sha256_artefactos.txt`)
- **No se ha publicado la release**: la publicación va con el OK de Edu. El `.zip` está listo
  en `build/builder-exe/` (gitignored: el binario no entra en el repo; sí el script).
- Guía reescrita (`docs/GUION-BUILDER-MIXTAPES-1.0.md`): arriba «Lo que necesita el usuario»
  = 1) tener Recompia, 2) descargar el `.zip` de la release y abrir
  `GBSoundMixtapes.exe`, 3) abrirlo → elegir Recompia → discos → construir. Nada de instalar
  Python ni paquetes; lo técnico (qué lleva dentro, cómo se reproduce, límites, desde el
  fuente) va debajo y en `tools/mixtapes/README.md`.
- Tests nuevos de dependencias: `tests/test_mixtapes_dependencias.py` (10 tests: estado,
  `dirs_libs` en modo fuente y empaquetado, `ffmpeg_exe` con prioridad al del programa,
  `preparar_wav` usa `ffmpeg_exe`, `instalar_imagecodecs` no hace nada si está empaquetado,
  `--diagnostico` escribe el JSON). `tests/test_mixtapes_ui.py`: +3 tests (sin vista previa,
  colores del estado, oferta de arreglo).

## Evidencia

- `evidencia/pytest_mixtapes_venv_build.txt` → **78 passed in 7.36s** (venv del build:
  Python 3.11.15 + numpy + PIL + imagecodecs + pytest 9.2.0; incluye las 2 pruebas de
  miniaturas reales de 3.0.0 y 2.0.1a).
- `evidencia/pytest_mixtapes_python_edu.txt` → **76 passed, 2 skipped in 5.78s** con el
  Python 3.11.15 de Edu (sin `imagecodecs` en su Python: se saltan solo las 2 de miniaturas,
  con motivo explícito).
- `evidencia/empaquetar.txt`, `evidencia/empaquetado.json`, `evidencia/sha256_artefactos.txt`.
- `evidencia/diagnostico_exe.json`, `evidencia/diagnostico_iconos_exe.json`.
- `evidencia/prueba_ffmpeg_bundled.txt`, `evidencia/autofix_python_edu.txt`.
- `evidencia/sin_vista_previa_y_colores.txt`.
- Capturas: `cap_exe_catalogo.png`, `cap_exe_discos.png`, `cap_exe_ayuda.png`,
  `cap_exe_error.png`, `cap_src_python_edu_catalogo.png`.
- Scripts de prueba: `proy_demo.json`, `prueba_autofix.py`, `prueba_ffmpeg_exe.py`.

## Ficheros cambiados en el repo (sin commit)

- Nuevos: `tools/mixtapes/dependencias.py`, `tools/mixtapes/empaquetar.py`,
  `tests/test_mixtapes_dependencias.py`, `informes/t_fbac2074/*`.
- Modificados respecto a la ronda 2 (todo seguía sin commitear): `tools/mixtapes/app.py`,
  `tools/mixtapes/iconos.py`, `tools/mixtapes/construir.py`, `tests/test_mixtapes_ui.py`,
  `tests/test_mixtapes_iconos.py`, `tools/mixtapes/README.md`,
  `docs/GUION-BUILDER-MIXTAPES-1.0.md`.

## Límites / lo que no he probado

- **No se ha construido un `.pkmod` completo desde el `.exe`**: la construcción es la de la
  ronda 2 (intacta salvo la ruta de ffmpeg) y se probó punta a punta con el fuente
  (`informes/t_5e6ed9ad/e2e_construir.txt`). Lo nuevo del `.exe` en ese camino (ffmpeg
  empaquetado) sí se probó: conversión ogg→WAV 48 kHz estéreo con el binario de
  `_internal` y `preparar_wav` (`evidencia/prueba_ffmpeg_bundled.txt`).
- No se ha lanzado el juego ni instalado el pack en la Recompia.
- El `.exe` pesa ~172 MiB descomprimido (67 MiB en `.zip`): es Python + tkinter + numpy +
  Pillow + imagecodecs + ffmpeg 9.0.2 essentials. Si se quisiera más pequeño habría que
  recortar imagecodecs o ffmpeg; no se ha hecho.
- Las capturas se tomaron en el escritorio de este PC; en una primera pasada otra ventana
  tapaba una franja y se repitieron forzando la ventana arriba (`-topmost` en `--captura`):
  las cinco capturas adjuntas están limpias.
- El `.zip` no se ha subido a ninguna release (va con OK de Edu) ni commiteado.
