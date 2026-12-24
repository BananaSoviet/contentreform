# Guía del builder GBSound Mixtapes 1.0 (para Edu)

Programa de escritorio de Windows que crea **discos de música nuevos** para
Pokopia 3.0.0 a partir del dump de tu Recompia y de tus canciones, y exporta un
`.pkmod` instalable con Modtopia. Sin programar y sin assets del juego dentro
del repo: lo único que se lee del dump es en solo lectura.

Capturas de la ventana: `informes/t_fbac2074/cap_exe_catalogo.png` (el `.exe`
abierto en el PC de Edu, con las miniaturas reales), `cap_exe_discos.png`,
`cap_exe_ayuda.png`, `cap_exe_error.png` y `cap_src_python_edu_catalogo.png`
(desde el fuente con su Python); y de la ronda 2 en `informes/t_5e6ed9ad/`.

## Lo que necesita el usuario

1. **Tener Recompia instalada** (con su dump dentro: `nup_dump/base/romfs`).
2. **Descargar el builder de git**: el `.zip` de la release
   (`GBSoundMixtapes-1.0.0-win64.zip`), descomprimirlo donde quieras y abrir
   `GBSoundMixtapes.exe`.
3. **Abrirlo → elegir Recompia → discos → construir.**

Nada más: no hay que instalar Python, ni `pip`, ni ffmpeg, ni actualizar nada.
El `.exe` lleva dentro Python 3.11, tkinter, numpy, Pillow, `imagecodecs`
(decodificador de las texturas del dump, para los iconos) y `ffmpeg`
(conversión de audio).

## Novedades de la ronda 3 (21-dic-2026)

- **Color del estado del dump**: verde cuando el juego se carga bien
  (`Pokopia 3.0.0 ✓ · 58 discos · 11 iconos`, mensaje del registro y pie en
  verde) y rojo cuando no hay dump o falla la carga.
- **Los iconos se ven sin instalar nada**: el programa empaquetado trae el
  decodificador de texturas dentro (antes faltaba `imagecodecs` en el Python
  del PC de Edu y el catálogo salía sin imagen). Si se ejecuta desde el fuente
  y faltan los gráficos de texturas, la ventana lo dice y ofrece arreglarlo
  sola.
- **Programa autocontenido**: `GBSoundMixtapes.exe` (sin consola) con todo lo
  necesario dentro; se regenera con `python tools/mixtapes/empaquetar.py --zip`.

## Novedades de la ronda 4 (21-dic-2026)

- **Catálogo de iconos sin lo que no es disco**: los 12 «iconos propios» eran
  10 discos dorados y dos objetos que no son discos (una tienda con rayo y una
  cloche). Ahora solo entra la cabeza cuyo icono medido es un disco (silueta
  redonda y simétrica): **11 apariencias + 10 iconos propios = 21 iconos, todos
  discos**. El núcleo también rechaza cualquier otra apariencia.

## Novedades de la ronda 2 (20-dic-2026)

- **Imágenes de verdad**: el catálogo muestra el dibujo de cada apariencia
  (decodificado del dump; BC7 con el arreglo de tiling GOB) con nombres
  legibles («Apariencia 1», «Propio 1») en vez de ids.
- **Dos bases**: acepta dumps 2.0.1a y 3.0.0 y dice cuál es en la cabecera; solo
  construye sobre 3.0.0 (en 2.0.1a avisa y deja ver catálogo e iconos).
- **Id y versión**: el campo id rechaza lo que no vale al escribir con mensaje
  claro; la versión se normaliza a semver (`0.1` → `0.1.0`).
- **Destino al construir**: pregunta si instalar en la Recompia o guardar en otra
  carpeta; la carpeta de trabajo se crea fuera de `mods` y se borra al acabar (en
  `mods` solo queda el `.pkmod`).
- **Retomar un pack**: «Packs en tu Recompia» lista los packs de discos hechos con
  el builder (incluidos los antiguos) para continuarlos. Si abre un pack con
  versión `0.1`, la normaliza al construir.
- **Textos**: la ayuda es corta y sin jerga; sin marcas de proceso (lo comprueba
  `tests/test_mixtapes_ui.py`).

## Novedades de la ronda 5 (21-dic-2026)

- **Los discos nuevos ya no salen con el número 0**: en el inventario del
  guardado el 0 es «hueco vacío», así que un disco con ese número no se podía
  tener en la bolsa ni obtener. El builder asigna ahora a cada disco nuevo un
  número libre a partir del 1, y además deja libres las casillas que ya ocupa
  el disco del banco único firmado (así un pack tuyo y ese banco pueden ir
  juntos en el mismo `.pkmod` sin pisarse).
- **Packs hechos antes de esta ronda**: si construiste un pack con un disco en
  el número 0, vuelve a construirlo (abre el proyecto o «Packs en tu Recompia»
  y pulsa «Construir .pkmod»): el disco recibe un número válido. El pack viejo,
  con el 0, no sirve.

## Novedades: discos nuevos con pistas válidas

- **El disco nuevo tampoco puede salir con las pistas en la casilla 0**: igual
  que el número de objeto de la bolsa, el índice del disco en la tabla de
  canciones (`#537`) y las fichas de audio (`#23`) usaban la casilla 0, que en
  esas tablas quiere decir «nada». Con eso el disco no se comportaba como
  disco: no entraba en el reproductor de CD ni en el Rotom. Ahora el índice y
  las fichas de audio se asignan desde el 1, como en los discos del juego.
- **Packs hechos con la versión anterior**: vuelve a construirlos (abre el
  proyecto o «Packs en tu Recompia» y pulsa «Construir .pkmod»).

## Novedades: reinstalar una versión nueva actualiza el mod

- **La versión anterior se retira**: si construyes otra vez el mismo pack con
  una versión nueva y eliges «Instalarlo en mi Recompia y usarlo ya», el
  paquete de la versión anterior sale de la carpeta `mods` (se guarda en
  `mods/_retirados/` y ya no se carga) y queda solo la nueva. Antes quedaban
  los dos y el juego seguía usando el viejo.
- **Guardar en otra carpeta no toca tu Recompia**: si eliges «Guardarlo en otra
  carpeta», no se mueve ni se borra nada de `mods`.

## Los pasos de la ventana

1. **Juego** (fila de arriba): pulsa **«Elegir carpeta…»** y señala la carpeta
   donde instalaste Recompia (la que tiene `nup_dump`, `pkp.exe`, `mods`…),
   p. ej. `C:/games/switch2/Recompia-0.25.5`. También acepta `nup_dump`,
   `nup_dump/base`, el propio `romfs` o el fichero `LD_C0_R.BIN`. Pulsa
   **«Cargar»**.
   - Si va bien, la etiqueta se pone **verde**: `Pokopia 3.0.0 ✓ · 58 discos ·
     11 iconos`, y el registro escribe `Juego cargado: …` en verde.
   - Si no hay dump en esa carpeta, la etiqueta se pone **roja** (`error`) y
     aparece el aviso en rojo con el botón **«Elegir otra carpeta…»**.
   - La ventana recuerda la última carpeta y el último proyecto: al abrirla otra
     vez ya carga sola.
2. **Datos del pack**: id, nombre, versión (tres números, como `0.1.0`),
   autor(es) y descripción del pack (opcional, multilínea).
3. **Discos y canciones**: «+ Nuevo disco» crea un disco con un nombre y una
   descripción (es lo que se lee en el juego: nombre y Detalle). El icono se
   elige en la pestaña **«Catálogo de iconos»**: pulsa la miniatura que quieras
   (las 11 apariencias que usan los discos del juego y los 10 iconos propios de
   disco sin uso; solo entra lo que está medido como disco: 3694 y 3700 son
   otros objetos y no aparecen). «Añadir canciones…» acepta cualquier archivo de audio (mp3, wav, ogg,
   flac, m4a…) y lo convierte solo; de 1 a 3 canciones por disco; la misma
   canción no se repite dos veces.
4. **Proyecto**: «Guardar proyecto…» y «Abrir proyecto…» (arriba). Un pack ya
   hecho en tu Recompia aparece en «Packs en tu Recompia»; se abre, se le añaden
   discos y se vuelve a construir (se reemplaza el pack con el mismo id).
5. **Construir**: «Construir .pkmod» prepara el pack (barra de progreso por
   pasos reales: preparar canciones → codificar → escribir el pack → empaquetar)
   y pregunta si instalarlo directamente en tu Recompia o guardarlo en otra
   carpeta. Si lo instalas y ya tenías otra versión del mismo pack, la anterior
   se retira y queda solo la nueva. Tarda unos minutos.

### Varios packs a la vez

Puedes tener varios packs a la vez: pulsa **«Juntar packs…»** (fila Proyecto),
elige 2 o más proyectos y el builder hace un solo `.pkmod` con los discos de
todos. Instala ese `.pkmod` (no los packs sueltos: comparten los ficheros del
juego y se pisan). Vuelve a juntarlos si añades discos.

### Reparto de tesoros

Cada disco nuevo entra en el reparto de tesoros del juego. Si el pack pasa de
10 discos, al construir se abre una lista de discos que puedes retirar del
reparto: marca como máximo tantas como canciones insertes (o ninguna). Los 10
discos fijos de la balda no se tocan; a los marcados solo se les quita su sitio
en el reparto.

## Detalle técnico (para quien lo quiera)

- **Qué lleva el `.exe`**: Python 3.11 + tkinter, numpy 2.4.6, Pillow 13.0.0,
  imagecodecs 2026.3.6 (BCn con `bcdec`), ffmpeg de `imageio-ffmpeg` 0.8.2. El
  empaquetado es PyInstaller 6.22.3 (`--windowed`, carpeta `_internal`).
  Tamaños y sha256 medidos en `informes/t_fbac2074/INFORME.md` y
  `build/builder-exe/empaquetado.json`.
- **Reproducirlo**: `python tools/mixtapes/empaquetar.py --zip` (crea el venv
  3.11 en `build/builder-venv` con `uv` e instala los `REQUISITOS` fijados del
  script). No toca el Python del usuario. Diagnóstico del programa:
  `GBSoundMixtapes.exe --diagnostico diag.json` escribe versiones y rutas de
  las piezas que lleva dentro.
- **Desde el fuente**: `python tools/mixtapes/app.py` (Python 3.11 con tkinter;
  para iconos y audio, numpy + imagecodecs + ffmpeg: el venv de
  `build/builder-venv` los tiene). Si faltan los gráficos de texturas, la
  ventana pregunta y los instala en `%LOCALAPPDATA%\GBSoundMixtapes\libs`.
  `empaquetar.py` también acepta `--python`, `--venv`, `--salida` y `--zip`.
- **Dónde guarda el trabajo**: proyectos y caché en
  `%LOCALAPPDATA%\GBSoundMixtapes\` (`proyectos/`, `audio/`, `build/`,
  `prefs.json`).
- **Límites reales** (detalle en el informe): sin tope por el banco desde
  `t_15db2ada`; el tope son las filas libres de `#23` (555 pistas, ya sin las
  del banco único) y 139 ordinales de `#537` (139 discos como mucho); 65.535 s
  por canción; 1–3
  versiones por disco; el `.pkmod` ronda 1,9–2,0 GB (copia derivada del
  `.fdata` de 918 MB + srst de 954 MB + contenedor de 281 MB, ZIP clásico) y
  tarda ~2,5 min en construirse.
- **Varios packs**: `tools/mixtapes/biblioteca.py`; Modtopia resuelve un solo
  fichero por ruta (gana el último mod cargado), así que dos `.pkmod` sueltos no
  se suman: la convivencia es N packs dentro de un `.pkmod` biblioteca con
  reparto disjunto de filas/ordinales/cues y un único juego de derivados.
- **Límite declarado de la 1.0**: el reparto de tesoros está medido en las
  tablas del juego, pero no se ha probado en partida; el modelo 3D (g1m) no se
  toca y no se crea ningún icono nuevo (se elige entre los del juego).
- **Evidencia**: `informes/t_eac0e123/` (builder 1.0), `informes/t_82fd7f67/`
  (señalar Recompia y listo), `informes/t_5e6ed9ad/` (ronda 2, imágenes),
  `informes/t_fbac2074/` (ronda 3: colores del estado e iconos dentro del
  `.exe`), `informes/t_4f482591/` (biblioteca de varios packs).
