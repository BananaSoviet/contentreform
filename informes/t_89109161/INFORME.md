# t_89109161 — `pkp mod try`: rebanada vertical `EditData` en 3.0.0
## Qué hace
- `pkp mod try <carpeta|.pkmod>` (`pokopia/cli.py` + `pokopia/mod/recompia.py`): valida con
  `pkp mod validate` (reutilizado), compila con `compilar()` (`game = ["3.0.0"]` si el dump es
  3.0.0: `compile_payload._game_version_de`), pasa `doctor_paquetes` y deja el `.pkmod` en
  `<recompia>/mods/` + `mods/modtopia.toml` (`order`, `disabled`). `--seco` no escribe nada;
  `pkp mod uninstall <id> --recompia <ruta>` lo mueve a `mods/_retirados/` y limpia `order`.
- Overlay de Recompia = `mods/*.pkmod` + `modtopia.toml` (`modtopia.dll`/`pkp_rt.dll` 0.25.5:
  «no mods folder (%s): nothing to load»; `DM_ROMFS_OVERLAY` ausente en los binarios, 0). Dump:
  `[fs] romfs` de `pkp.ini` o `nup_dump/base/romfs`. Instalación: `--recompia`, `PKP_RECOMPIA`
  o `<unidad>/games/switch2/Recompia-0.25.5` (compuesta en ejecución: `check_repo.py` veta rutas
  locales en el árbol publicable).
## Ejemplo (`ejemplos/editdata-nombre-es/mod.toml`)
- `#1097` fila 63 `+34` u16 `2281 -> 2963` (`nameIndex`; id texto 2966) y `#4919` (nombres es)
  id 2966 slots 0/2/3/5 desde bloque vacío `e3b0c442…` a «Baya de prueba» / «Bayas de prueba».
  `pkp mod validate`: 0 errores, 0 avisos. `apply --dry-run`: fila 63 +34 `e9 08` -> `93 0b`
  (+3626/+3627); `#4919` 356.232 -> 356.290 B; slots 17.772/17.774/17.775/17.777. id 2963 sin uso
  en `#1097`; id 2966 vacío en las 9 tablas [P: 18-dic].
## `pkp mod try ejemplos/editdata-nombre-es --seco`
```
[seco] validado: editdata-nombre-es@0.1.0 base 3.0.0 contra C:\games\switch2\Recompia-0.25.5\nup_dump\base\romfs
[seco] celdas: #1097 fila 63 +34 u16 2281 -> 2963; #4919 id 2966 slots 0,2,3,5 -> "Baya de prueba" / "Bayas de prueba"
[seco] compilaria: C:\Proyectos\dev\contentreform-kit\build\pkmod\editdata-nombre-es-0.1.0.pkmod
[seco] instalaria: C:\games\switch2\Recompia-0.25.5\mods\editdata-nombre-es-0.1.0.pkmod  (copiar; mods/ no existe, se crearia)
[seco] modtopia.toml: order += "editdata-nombre-es"; disabled -= "editdata-nombre-es"  (no se escribe nada)
[seco] mira en pantalla: EditData en es: renombra el objeto del hueco 0 de la bolsa (id 63) a «Baya de prueba».
```
## Ejecución real (`build/try_real.txt`, 39 s)
```
mod: editdata-nombre-es@0.1.0  base 3.0.0  validado OK
celdas: #1097 fila 63 +34 u16 2281 -> 2963; #4919 id 2966 slots 0,2,3,5 -> "Baya de prueba" / "Bayas de prueba"
instalado: C:\games\switch2\Recompia-0.25.5\mods\editdata-nombre-es-0.1.0.pkmod  150271465 B  sha256 f672e473d84e  (copiar)
modtopia.toml: order = ["editdata-nombre-es"]; disabled = []  (escrito)
mira en pantalla: EditData en es: renombra el objeto del hueco 0 de la bolsa (id 63) a «Baya de prueba».
revertir: pkp mod uninstall editdata-nombre-es --recompia C:\games\switch2\Recompia-0.25.5
```
- 2.ª ejecución (`build/try_real_2.txt`): `(ya estaba)` y `modtopia.toml … (sin cambios)`; un solo `.pkmod`.
- Payload en `build/verify_try/`: base 3.0.0; fila 63 `+34` = 2963; bloque 2966 = «Baya de prueba»,
  vacío, «Bayas de prueba», «Baya de prueba», vacío, «Bayas de prueba». `.pkmod` 150.271.465 B
  (`game = ["3.0.0"]`, `compiled_payload = true`, `license = GPL-3.0-or-later`).
- `pkp.ini` sha256 `2f3a7853fec8…` antes y después; copia previa en
  `build/backups-recompia/20261218/pkp.ini`. Dump, save y `pkp.ini` sin tocar.
## Tests
- `tests/test_mod_try.py` (4): seco sin escrituras (snapshot de `tmp_path`), ruta real con copia en
  `tmp_path` (paquete, `mods/`, `modtopia.toml`, idempotencia, `uninstall --recompia`),
  `uninstall --dry-run`, `.pkmod` a `try`; `test_mod_validate.py` acepta `mod.toml`.
- Suite 3.0.0: **1004 pasan / 54 saltan / 0 fallan** (`build/suite_300_try.txt`, 167 s);
  2.0.1a: **999 / 59 / 0** (`build/suite_201a_try.txt`, 181 s). `tools/check_repo.py`: OK.
## Guion de banco (`docs/GUION-BANCO-EDITDATA-3.0.0.md`, 6 líneas)
1. `python pkp.py mod try ejemplos/editdata-nombre-es` (ya hecho; `--seco` para solo mirar).
2. `Recompia.exe` → Set up si lo pide → Play → partida de un jugador (`save/account/7e1dc468…/G00`).
3. Bolsa → hueco 0: «Baya de prueba» / «Bayas de prueba».
4. `python pkp.py mod uninstall editdata-nombre-es --recompia C:/games/switch2/Recompia-0.25.5`.
## Límites
- No se ha lanzado el juego: demo en pantalla pendiente de Edu. Recompia 0.25.5 no tiene `pkp.exe`,
  `shader_cache` ni `save/` (setup del 15-dic solo hizo preflight); el guion pide Set up una vez.
- Hueco 0 = id 63 en `01-recompia-vivo/account/…` (7e1dc468… cant 27; 0200… cant 9) y en
  `Pokopia Native/2.0.1/save`; el `G00` de raíz lleva id 2340 [P: 18-dic, `pkp save read`].
- `try` no toca save ni elige partida; el commit queda en `master` sin push (espera firma de Edu).
