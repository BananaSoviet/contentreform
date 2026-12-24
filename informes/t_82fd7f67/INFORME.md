# Informe t_82fd7f67 — Builder 1.0 UX: señalar Recompia y listo

Fecha: 20-dic-2026. Encargo: aceptar la carpeta de instalación de Recompia
(encontrar el dump dentro: `nup_dump/base/romfs`), bases múltiples, mensaje
útil con botón para reintentar y recordar la última ruta/proyecto.

Etiquetas: `[P]` probado con salida de comando (fichero en `evidencia/`),
`[I]` inferencia, `[NP]` no probado (con lo que lo cerraría).

## 0. Resumen

- **Fallo cerrado** `[P]`: señalar `C:/Games/switch2/Recompia-0.25.5` (la
  carpeta de instalación) ya carga el dump; el builder resuelve
  `nup_dump/base/romfs` dentro y deja la ventana en `3.0.0 OK · 58 discos ·
  LD 13b92e73…` (`evidencia/prueba_ux.log` líneas B).
- **Acepta cualquier nivel razonable** `[P]`: carpeta de instalación,
  `nup_dump`, `nup_dump/base`, `romfs`, el fichero `LD_C0_R.BIN`, una
  subcarpeta de la instalación (`mods`) y una carpeta padre con instalaciones
  (`C:/Games/switch2`). Medido en `evidencia/casos_reales.txt` y en los 15
  tests nuevos.
- **Varias bases sin fallar** `[P]`: al señalar `C:/Games/switch2` se listan
  las demás bases encontradas (2.0.1a en `nup_dump-201/romfs` y otros dos
  dumps 3.0.0) y se usa la 3.0.0 de la instalación más cercana
  (`Recompia-0.25.5`); el registro explica que 3.0.0 es la base activa.
- **Mensaje útil + Reintentar** `[P]`: carpeta sin dump → aviso rojo con el
  texto de la tarjeta y botón `Reintentar`; al corregir la ruta, Reintentar
  carga el dump y oculta el aviso (`evidencia/prueba_ux.log` E1, E2, B).
- **Recuerda ruta/proyecto/salida** `[P]`: preferencias en
  `%LOCALAPPDATA%\GBSoundMixtapes\prefs.json` (JSON atómico). Una ventana
  nueva restaura el último proyecto y el dump; sin proyecto restaura solo la
  ruta (`evidencia/prueba_ux.log` F).
- **Tests y guardián** `[P]`: `tests/test_mixtapes_dump.py` **15 passed**
  (0,24 s); `tools/check_repo.py` **OK** (195 ficheros); `py_compile` exit 0.
- **Sin tocar lo aprobado**: `inventario.py` y `construir.py` no se han
  modificado; no se ha recompilado `.pkmod` ni se ha lanzado el juego; sin
  commit/push; sin dependencias nuevas.

## 1. Localización del dump (`tools/mixtapes/dump.py`)

`resolver(ruta)` devuelve `Resultado(romfs, base, candidatos, notas)` y solo
hace `stat`/`listdir` (no abre el contenedor ni escribe). Si no hay dump:
`DumpNoEncontrado` con el mensaje exacto de la tarjeta; si hay dump pero
ninguno es 3.0.0: `DumpBaseNoCompatible` explicando qué se encontró.

Entradas aceptadas (medidas sobre las rutas reales del PC;
`evidencia/casos_reales.txt`):

| Lo que señala el usuario | Resultado |
|---|---|
| `C:/Games/switch2/Recompia-0.25.5` | `…/nup_dump/base/romfs` (3.0.0), 0,00 s |
| `…/Recompia-0.25.5/nup_dump` | `…/nup_dump/base/romfs` (3.0.0) |
| `…/Recompia-0.25.5/nup_dump/base` | `…/nup_dump/base/romfs` (3.0.0) |
| `…/Recompia-0.25.5/nup_dump/base/romfs` | el mismo romfs (3.0.0) |
| `…/nup_dump/base/romfs/LD_C0_R.BIN` | su carpeta `romfs` (3.0.0) |
| `…/Recompia-0.25.5/mods` (subcarpeta) | sube a la instalación y encuentra `nup_dump/base/romfs` |
| `C:/Games/switch2` (carpeta padre) | `Recompia-0.25.5/nup_dump/base/romfs`; lista otras 4 bases y elige la 3.0.0, 0,60 s |
| `…/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs` | error explicativo: dump 2.0.1a, el builder 1.0 usa 3.0.0 |
| carpeta sin dump | `DumpNoEncontrado` con el mensaje útil exacto |

Cómo elige:

- Primero busca dentro de lo señalado (`ruta/romfs`, `ruta/nup_dump/…`,
  `ruta` si es `nup_dump`, o los ficheros del dump si eligió un fichero).
- Además busca alrededor: sólo si lo señalado no es ya el propio `romfs`
  (nunca recorre el interior de un dump); sube hasta 3 ancestros y hace un
  recorrido acotado (profundidad 6) saltando carpetas pesadas de la
  instalación (`mods`, `assets`, `build`, `fonts`, `licenses`, `modtopia`,
  `saves`, `emulador`, `nativo`, …).
- Si hay varios candidatos 3.0.0: manda el señalado directamente, luego el de
  menor profundidad y por último orden alfabético de ruta. Si hay 2.0.1a y
  3.0.0, las dos aparecen en el registro y se usa la 3.0.0; las líneas dicen
  cuál es la base activa del builder y cuál no usa la 1.0.

Salida real con varias bases (`evidencia/prueba_ux.log` líneas C):

```
3.0.0 es la base activa del builder (vive en nup_dump/base/romfs); 2.0.1a no se usa en la 1.0
otras bases encontradas (4):
  · 2.0.1a en C:/Games/switch2/pokopia/recomp/0.21/nup_dump-201/romfs — no la usa el builder 1.0 (necesita 3.0.0)
  · 2.0.1a en C:/Games/switch2/pokopia/recomp/0.25.3-split/nup_dump-201/romfs — no la usa el builder 1.0 (necesita 3.0.0)
  · 3.0.0 en C:/Games/switch2/pokopia/recomp/0.21/nup_dump/base/romfs — base activa del builder
  · 3.0.0 en C:/Games/switch2/pokopia/recomp/0.25.3-split/nup_dump/base/romfs — base activa del builder
se usa la 3.0.0 de C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs
```

## 2. Ventana (`tools/mixtapes/app.py`)

- Paso 1: etiqueta `1) Carpeta de Recompia:`; botón
  `Elegir carpeta de Recompia…`; el diálogo se titula
  `Elige la carpeta donde instalaste Recompia` (sin rutas internas en el
  título) y abre en la última carpeta usada.
- Al cargar: `proy["romfs"]` y `var_romfs` pasan a ser el romfs **resuelto**
  (es lo que guardan proyecto, validación y construcción), y el registro
  escribe las notas del resolvedor.
- Error de dump: aviso rojo en una franja bajo el paso 1 con el texto exacto
  de la tarjeta y botón `Reintentar` (invoca la carga otra vez); no bloquea
  con un diálogo modal. Al acertar se oculta la franja.
- Preferencias (`tools/mixtapes/prefs.py`): guarda `ultimo_romfs`,
  `ultima_carpeta`, `ultimo_proyecto` y `ultima_salida`; al abrir la ventana,
  sin `--romfs`/`--proyecto`, restaura la última ruta y, si existe, el último
  proyecto (y carga su dump). `GBSOUND_MIXTAPES_PREFS` permite otro fichero en
  pruebas.
- Texto de ayuda de la pestaña «Límites y ayuda» y guía actualizados al flujo
  «señala Recompia y listo».

No se ha tocado `inventario.py` ni `construir.py` (núcleo aprobado en
`t_eac0e123`), ni el compilador del kit, ni el dump, ni el save, ni el juego.

## 3. Ficheros de esta tarjeta

- Nuevos: `tools/mixtapes/dump.py`, `tools/mixtapes/prefs.py`,
  `tests/test_mixtapes_dump.py`, `informes/t_82fd7f67/INFORME.md`,
  `informes/t_82fd7f67/prueba_ux.py`, `informes/t_82fd7f67/casos_resolver.py`,
  `informes/t_82fd7f67/captura-recompia.png`,
  `informes/t_82fd7f67/evidencia/{prueba_ux.log,prueba_ux.json,pytest_mixtapes_dump.txt,casos_reales.txt,cli_romfs_instalacion.log,verificar_decidido.txt}`.
- Modificados: `tools/mixtapes/app.py`, `tools/mixtapes/README.md`,
  `docs/GUION-BUILDER-MIXTAPES-1.0.md` (los dos últimos ya estaban sin
  versionar desde `t_eac0e123`).
- **Aviso de convivencia** (`hotspot`): durante esta tarjeta otra tarjeta
  tocó a la vez `tools/mixtapes/app.py`, `inventario.py` y `construir.py` en
  el árbol principal (catálogo de iconos propios / cabezas `cd_visual`). Mi
  cambio vive en las líneas de dump/prefs/UX (`dump.py`, `prefs.py`, botón
  `Elegir carpeta de Recompia…`, franja `frm_error_dump`, `_restaurar_ultimo`,
  `_recordar`); no toqué el núcleo ni las líneas de iconos. Las mediciones de
  este informe se hicieron sobre el árbol combinado a las 16:57.
- Temporales de la prueba: `build/t82-ux/` (ignorado por git).

## 4. Evidencia

| Prueba | Comando | Resultado |
|---|---|---|
| Tests unitarios | `$PY -m pytest -v tests/test_mixtapes_dump.py` | `15 passed in 0.24s` `[P]` (`evidencia/pytest_mixtapes_dump.txt`) |
| Prueba de UX (tkinter real) | `$PY informes/t_82fd7f67/prueba_ux.py` | `PRUEBA UX OK` `[P]` (`evidencia/prueba_ux.log`) |
| Casos con rutas reales | `$PY informes/t_82fd7f67/casos_resolver.py` | cualquiera de los niveles resuelve; 2.0.1a se rechaza con mensaje `[P]` (`evidencia/casos_reales.txt`) |
| CLI con carpeta de instalación | `$PY tools/mixtapes/app.py --romfs "C:/Games/switch2/Recompia-0.25.5" --captura …png` | `captura: … (1180, 820)` exit 0 `[P]` (`evidencia/cli_romfs_instalacion.log`) |
| Guardián del repo | `$PY tools/check_repo.py` | `OK - 195 ficheros revisados` exit 0 `[P]` |
| Guardián de decisiones | `$PY C:/proyectos/scripts/verificar_decidido.py informes/t_82fd7f67/INFORME.md` | `FALLOS: 0`, 0 líneas de gate `[P]` (`evidencia/verificar_decidido.txt`) |
| Sintaxis | `$PY -m py_compile tools/mixtapes/{dump,prefs,app}.py` | exit 0 `[P]` |
| Captura de ventana | incluida en `prueba_ux.py` | `captura-recompia.png` 1180×820 `[P]` |

`$PY` = `C:/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe`
(3.11.15, pytest 9.2.0, tkinter y PIL). La suite completa del kit no se ha
lanzado: los cambios no tocan el paquete `pokopia`; los tests nuevos son los
de los módulos tocados.

Detalle de la prueba de UX (`evidencia/prueba_ux.log`):

- `A botón='Elegir carpeta de Recompia…' · título diálogo='Elige la carpeta donde instalaste Recompia' · aviso oculto al inicio`
- `E1 sin dump -> aviso visible: En …/build/t82-ux/carpeta-sin-dump no hay dump de Pokopia; ...` (texto literal completo, con la frase de la tarjeta, en `evidencia/prueba_ux.log` y en `evidencia/prueba_ux.json`)
- `E2 botón Reintentar visible, estado=normal`
- `B Reintentar con C:/Games/switch2/Recompia-0.25.5 -> romfs=C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
- `B etiqueta='3.0.0 OK · 58 discos · LD 13b92e73…' · 11 apariencias · proyecto.romfs es el romfs resuelto`
- `C padre C:/Games/switch2 -> elige …/Recompia-0.25.5/nup_dump/base/romfs` y lista las otras 4 bases
- `D nup_dump`, `D nup_dump/base`, `D romfs` → los tres resuelven al mismo romfs
- `F ventana nueva: … proyecto restaurado id='gbsound-ux-demo' · dump=3.0.0 OK …`
- `F sin proyecto: restaura solo la ruta …`

## 5. Límites y `[NP]`

- El builder 1.0 solo lee la base **3.0.0**; si se señala directamente un
  romfs 2.0.1a se explica en el aviso que no es la base que usa la 1.0 y qué
  carpeta buscar `[P]`.
- La autodetección alrededor no sale de la carpeta señalada ni de tres
  ancestros; si la instalación está en otro sitio, se señala a mano (sigue
  funcionando el botón y `--romfs`) `[I]`.
- `[NP]`: no se ha recompilado un `.pkmod` tras este cambio para no repetir
  la prueba de 2,5 min y 2 GB ya aprobada en `t_eac0e123`; el único cambio
  que llega a construcción es que `proy["romfs"]` ya es el romfs resuelto
  (antes lo era solo si el usuario acertaba la ruta interna). Cerrarlo con
  `$PY informes/t_eac0e123/prueba_gui.py` en un hueco sin partida abierta.

## 6. Reproducir

```bash
cd C:/Proyectos/dev/contentreform-kit
PY=C:/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe
$PY -m pytest -q tests/test_mixtapes_dump.py
$PY informes/t_82fd7f67/prueba_ux.py
$PY informes/t_82fd7f67/casos_resolver.py
$PY tools/check_repo.py
$PY tools/mixtapes/app.py --romfs "C:/Games/switch2/Recompia-0.25.5"
```
