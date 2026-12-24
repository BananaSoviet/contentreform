# t_630f413c — Reinstalar una versión nueva del mismo proyecto sustituye la anterior

Fecha: 21-dic-2026. Dump y carpeta de Recompia medidos en solo lectura; sin commit ni push.
La prueba en el launcher/juego queda para Edu.

## Causa

`tools/mixtapes/app.py::_tarea_construir` escribía `out_dir/<id>-<version>.pkmod` y solo
borraba su carpeta de trabajo. Nada retiraba de `mods/` el `.pkmod` anterior del mismo `id`,
así que al reconstruir `sh2hits` 0.2.0 quedaban `sh2hits-0.1.0.pkmod` y
`sh2hits-0.2.0.pkmod` juntos y el juego seguía cargando 0.1.0.

## Arreglo

- `tools/mixtapes/app.py:317` `_mover_a_retirados`: mueve un `.pkmod` a `mods/_retirados/`
  sin pisar uno existente (si ya está, añade `-2`, `-3`…).
- `tools/mixtapes/app.py:332` `retirar_pkmods_del_mismo_id`: lee el `id` del `mod.toml`
  dentro de cada `.pkmod` (`leer_manifest_pkmod`, no del nombre del fichero) y mueve a
  `_retirados/` los paquetes del mismo `id` distintos del recién construido; devuelve la
  versión y el destino de cada retirado.
- `tools/mixtapes/app.py:1602` (`_tarea_biblioteca`) y `:1881` (`_tarea_construir`): solo
  cuando `directo=True` (destino «Instalarlo en mi Recompia y usarlo ya») se llama al
  retirado; con «Guardarlo en otra carpeta» (`directo=False`) no se toca `mods/`.
- `tools/mixtapes/app.py:1925` `_hecho_construir`: el mensaje «Pack listo» y el registro
  dicen qué versión anterior se sustituyó, p. ej. «Se sustituyó la versión anterior:
  sh2hits 0.1.0…». La ayuda de la ventana (`:101`) lo resume en una frase.
- `docs/GUION-BUILDER-MIXTAPES-1.0.md:89` y `:127`: explicado para el usuario final:
  reinstalar una versión nueva actualiza el mod y la anterior se retira; guardar en otra
  carpeta no toca la Recompia.
- No se han tocado `ESTADO.md`, `LECCIONES.md`, `CANON.md` ni `PRUEBAS-DE-EDU.md`.

## Modtopia: qué carpetas usa y por qué la versión vieja deja de cargarse

La instalación de Recompia 0.25.5 usa `modtopia/runtime.json` → `tag: v0.12.4`
(`versions/v0.12.4/modtopia.dll`). Se ha comprobado la fuente exacta de ese tag
(`https://raw.githubusercontent.com/Dittobyte/Modtopia/v0.12.4/core/src/mt_loader.c`,
sha256 `4b02a74d4757840f3e8f1205385d2967843e45b66b43df5a2362fba8d3a6a471`, copia en el
workspace `mt_loader_0.12.4.c`):

- `:501` la carpeta extraída es `mods/.modtopia/<id>-<version>-<sha12>`; para `sh2hits`
  0.1.0 es `sh2hits-0.1.0-7fc7d3c712eb`, y para 0.2.0 `sh2hits-0.2.0-a25a83f016db`.
- `:1021` el escaneo recorre `mods/` (`disc_entry`, `:541-546`): solo los `.pkmod` que
  están directamente en `mods/` llaman a `from_zip`. Los directorios que empiezan por `.`
  se ignoran; `_retirados` se lee como carpeta LayeredFS (`fs-retirados`), sin `mod.toml`,
  y sus `.pkmod` no reemplazan ficheros del juego.
- `:514` y `:1026` cada `.pkmod` encontrado marca usada su carpeta de `.modtopia`; luego
  `clean_entry` (`:551-555`) borra toda carpeta de `.modtopia/` que no haya quedado usada
  en ese escaneo.
- Por tanto, al mover el `.pkmod` viejo a `_retirados/`, la versión vieja no se carga y su
  carpeta `mods/.modtopia/sh2hits-0.1.0-7fc7d3c712eb` se borra en el siguiente arranque.
  No se ha tocado a mano `mods/.modtopia` ni `mods/`: los cambios de ficheros de Recompia
  son de Edu; además esa carpeta es caché de Modtopia.

Medido antes del arreglo (`evidencia_recompia_estado.txt`): `mods/` tenía
`sh2hits-0.2.0.pkmod`; `_retirados/` tenía `sh2hits-0.1.0-r5.pkmod` (movido a mano); y
`.modtopia/` aún conservaba `sh2hits-0.1.0-7fc7d3c712eb`. El `pkp.log` de las 15:18
(anterior a la retirada manual) confirma la causa: `mods: on sh2hits 0.1.0` y
`fs: RomFS: 5 of the 62 files come from the mods' folder ...\.modtopia\sh2hits-0.1.0-7fc7d3c712eb\payload`.
Ese `pkp.log` es anterior a la retirada manual (15:56); no hay todavía una partida con
solo 0.2.0.

## Tests

Nuevo `tests/test_mixtapes_reinstalar.py` (8 pruebas):

- `test_v1_a_retirados_al_construir_v2_mismo_id`: queda solo v2 en `mods/` y v1 en `_retirados/`.
- `test_id_se_lee_del_mod_toml_no_del_nombre`: un `.pkmod` con nombre arbitrario y `id="sh2hits"`
  se retira; uno llamado `sh2hits-truco.pkmod` con `id="otro"` se conserva.
- `test_id_distinto_no_toca_paquetes_ajenos`: construir `sh2hits` no toca `ajeno`.
- `test_retirados_no_pisa_uno_que_ya_estaba`: colisión resuelta con sufijo `-2`.
- `test_construir_v1_y_luego_v2_deja_solo_v2_en_mods`: recorre `_tarea_construir` real con
  compilador falso; v1 directo, después v2 directo.
- `test_destino_otra_carpeta_no_toca_mods`: destino «otro» (`directo=False`) deja `mods/`
  intacto y sin `_retirados/`.
- `test_construir_en_mods_no_toca_otros_ids`: `sh2hits` no toca `ajeno`.
- `test_mensaje_pack_listo_dice_la_version_sustituida`: el mensaje y el registro citan
  `sh2hits 0.1.0`.

Resultados (Python 3.11.15, `C:/Users/eduar/AppData/Roaming/uv/python/...`):

- `tests/test_mixtapes_reinstalar.py`: **8 passed** (`evidencia_pytest_reinstalar.txt`).
- Suite Mixtapes completa (`tests/test_mixtapes_*.py tests/test_reparto_pack.py`):
  **102 passed, 6 skipped** (`pytest_mixtapes_todos.txt`).
- `tests/test_mixtapes_ui.py` junto con las pruebas nuevas: **43 passed**
  (`pytest_mixtapes.txt`), incluidas las que comprueban que el código y la ventana no
  contienen lenguaje de proceso interno y que `AYUDA_TEXTO` sigue por debajo de 2200.

## Ejecutable rehecho

`python tools/mixtapes/empaquetar.py --zip --sin-instalar` (21-dic-2026), salida en
`empaquetar_r7.txt` y `build/builder-exe/empaquetado.json`:

- `build/builder-exe/GBSoundMixtapes/GBSoundMixtapes.exe`: 6.220.073 B,
  sha256 `24fc1ed462da8a3d7eb7b5c9d229f92e8d6ba010deecabfeb41bae930914f217`.
- `build/builder-exe/GBSoundMixtapes-1.0.0-win64.zip`: 72.035.248 B,
  sha256 `91a8ac7fce25e56e6aba8f8a5c7e37391c1e97734074a47e521001f0337bfdec`.
- `GBSoundMixtapes.exe --diagnostico` y `--diagnostico-iconos` (dump de Recompia en solo
  lectura): `frozen=true`, Python 3.11.15, `bcn_decode=4`, 11 apariencias y miniatura
  96×96 correctas (`diag_exe_r7.json`, `diag_iconos_exe_r7.json`).

## Ficheros cambiados / creados

- `tools/mixtapes/app.py` (sha256 `ac478dc6aa32e4b23b67e05c6bb3910620557a71fbcec298cb7454e880d2a525`)
- `docs/GUION-BUILDER-MIXTAPES-1.0.md` (sha256 `3f3c00ef6b4c1fe27b9a8ee7bcc36371f86005bb95670dfe42e2c5fc776edb6c`)
- `tests/test_mixtapes_reinstalar.py` (sha256 `e357addc049c7611b02bc7ea5832f06526fcbfebae9d6b7fe9032e25af6b2393`)
- `build/builder-exe/` reconstruido (ignorado por git)

## Límites / pendiente

- La prueba real en el launcher/juego con `sh2hits` 0.2.0 la hace Edu. Al arrancar, se
  espera `mods: on sh2hits 0.2.0` y que desaparezca de `.modtopia` la carpeta
  `sh2hits-0.1.0-7fc7d3c712eb`.
- `mods/_retirados` sigue siendo leído por Modtopia como LayeredFS `fs-retirados`
  (0 reemplazos en `pkp.log`); es el comportamiento ya existente en el kit y no se ha
  cambiado. Conviene vaciarlo cuando Edu quiera recuperar espacio.
- No se ha tocado `modtopia.toml`; el `order` ya tiene `"sh2hits"` y el id no cambia.
