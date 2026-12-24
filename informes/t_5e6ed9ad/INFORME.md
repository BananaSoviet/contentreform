# t_5e6ed9ad — Builder GBSound, ronda 2 (UX con feedback de Edu y fallo de `sh2hits`)

Fecha: 20-dic-2026. Copias de lectura usadas para las pruebas: dump 3.0.0
`C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs` y dump 2.0.1a
`C:/Games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs`; nunca se escribió en ellos.

## Qué se ha cambiado

### `tools/mixtapes/app.py` (ventana reescrita y luego pulida)

| Punto del feedback / del operador | Qué hace ahora | Cómo se ve |
|---|---|---|
| Título | `GBSound Mixtapes 1.0 — Builder de discos`, sin «base 3.0.0» | `cap_discos2.png` (barra de título) |
| Dos bases | Acepta 2.0.1a y 3.0.0 y dice cuál hay: «Pokopia 3.0.0 ✓ · 58 discos · 11 iconos» | cabecera de `cap_catalogo.png` |
| Campo id | Sin reglas en el rótulo; al escribir algo que no vale lo devuelve al último bueno y avisa en letra pequeña («solo minúsculas, números, guion y guion bajo; 2 a 64») | test `test_id_rechaza_al_escribir_con_mensaje` |
| Versión | Se normaliza a semver al salir del campo y al construir (`0.1` → `0.1.0`); si no vale, mensaje claro | `cap_catalogo.png` pie del bloque Pack |
| Descripción del pack | `Text` multilínea de 3 líneas (era un `Entry` de una línea) | `cap_catalogo.png` |
| Descripción del disco | `Text` de 4 líneas + contador `n / 600`; el tope es real: 600 y lo comprueba la construcción | `cap_discos2.png` |
| **Imágenes** | Catálogo con miniaturas reales decodificadas del dump (11 apariencias usadas de 96 px con «la usan N discos» + 12 iconos propios de 64 px), selección con marco azul, icono elegido al lado del editor y **vista previa del disco** (icono + nombre + descripción tal como se leerán) | `cap_catalogo.png`, `cap_discos2.png` |
| Cero jerga | Fuera `item_3674`, `#1097`, `#69`, `#537/#23`, `criterio 1/2`, `P2`, `H3`, `base 3.0.0`; nombres «Apariencia 1 / Propio 1» y texto llano en ayuda y en la lista de retirada | test que recorre todos los textos visibles |
| Retomar pack | «Packs en tu Recompia» lista solo los packs de discos hechos con este builder (por marca en `mod.toml` o por su contenido típico, funcionando también con `sh2hits-0.1.pkmod`), con su proyecto si lo hay | `test_packs_en_directorio`, `test_pack_viejo_sin_proyecto_entra_por_gbsound` |
| Destino al construir | Pregunta: instalar directamente en la Recompia o guardar en otra carpeta (explorador); opción de abrir la carpeta al acabar | `_preguntar_destino` |
| Progreso | Barra con 4 pasos contados de verdad (preparar 2N, insertar N, guardar 1, empaquetar) y texto «Paso 2 de 4 · Pista 1 de 1 · Insertando en tu juego» | `Avance` + test |
| Campo nombre/descripción no se pierde | Corregido: antes de añadir/quitar canción se volcaban los campos al modelo (se perdía lo escrito). Ahora se conservan los textos y la selección | `test_nombre_y_descripcion_no_se_pierden_al_quitar_cancion` |
| Fallo `sh2hits-0.1.pack/` en `mods` | La carpeta de trabajo vive en `%LOCALAPPDATA%\GBSoundMixtapes\build\` (fuera de `mods`) y se borra al terminar; en `mods` solo queda el `.pkmod` | E2E abajo |

### Otros ficheros

- `tools/mixtapes/iconos.py` (nuevo): miniatura real de una apariencia con `pokopia.textures.decode_rgba` + `g1t.tile_map` (GOB, el arreglo de `t_af82d719`), recorte por `uv` del sprite y escalado a cuadrado; caché de páginas. Si falta backend devuelve `None` y la UI muestra «(sin icono)».
- `tools/mixtapes/inventario.py`: tabla `GEOMETRIA` para 2.0.1a y 3.0.0 (`GEOMETRIA["3.0.0"]`/`["2.0.1a"]`), `capacidad()` con claves neutras, reparto solo en 3.0.0.
- `tools/mixtapes/dump.py`: acepta las dos bases, prefiere 3.0.0 si hay varias, mensajes nuevos.
- `tools/mixtapes/construir.py`: `SEMVER_RE` + `normalizar_version()`, aplicada al construir; comprueba base 3.0.0 con mensaje claro. (Conserva lo que añadió la tarea hermana `t_f44e3fe5`: `biblioteca.py`, `reparto_pack.py`.)
- `tests/test_mixtapes_dump.py` actualizado a dos bases (17 tests).
- `tests/test_mixtapes_ui.py` (nuevo, 32 tests): texto visible sin lenguaje de proceso, título, id, semver, campos, contador, catálogo, avance, packs en mods y carpeta de trabajo fuera de mods.
- `tests/test_mixtapes_iconos.py` (nuevo, 5 tests con dumps reales): inventario 3.0.0 (58 discos, 11+12 apariencias) y 2.0.1a (53, 11+12), 23 miniaturas por base no vacías y distintas entre sí, y `construir()` rechaza 2.0.1a con mensaje que nombra 3.0.0.
- `docs/GUION-BUILDER-MIXTAPES-1.0.md`: sección «Novedades de la ronda 2» y capturas nuevas.

## Evidencia

- `pytest_mixtapes.txt`: `65 passed in 22.28s` (dump + biblioteca + ui + iconos).
- `cap_catalogo.png`, `cap_discos2.png`, `cap_discos.png`, `cap_ayuda.png`: capturas reales de la ventana (driver `driver_gui.py`, proyecto de prueba con 2 discos y un wav de 3 s).
- `e2e_construir.txt`: construcción completa en carpeta temporal con versión `0.1` y salida a una carpeta `mods` simulada: `mods` contiene solo `mixtape-e2e-0.1.0.pkmod`, manifest con `version 0.1.0`, build solo con `.log`, `avance 4 100`.
- `driver_gui.py`, `driver_construir.py`: los dos drivers usados (sin instalar nada en la Recompia real ni tocar `C:/Games`).

## Límites / lo que no he probado

- No se ha instalado ni arrancado el juego con un pack nuevo (la tarjeta lo prohíbe). El arranque con Modtopia de un pack con versión semver lo dio por bueno el informe de `t_f44e3fe5`/el operador; aquí solo se comprueba el archivo y su manifest.
- En 2.0.1a la ventana carga catálogo e iconos pero **no construye** (el núcleo solo está medido en 3.0.0); avisa en llano.
- Los textos de «Retirada» que añadió `t_f44e3fe5` se han pasado a lenguaje llano, pero no se ha ejercitado esa pantalla con más de 10 discos (sí la lógica de validación).
- `imagecodecs` hace falta para decodificar BC7 y está instalado con `pip install --user` en el Python 3.12 del usuario (no en el 3.14 por defecto); sin él la ventana se abre sin miniaturas y dice «(sin icono)».
- `tests/test_mixtapes_iconos.py` tarda ~22 s y se salta solo si falta el dump.
