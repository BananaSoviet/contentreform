# update-zona-3-0-0 — fila 14 (`Update`): una condicion que se reevalua en partida

Mod de la base 3.0.0 en el que el efecto **cambia cuando cambia la condicion**:
el objeto del hueco 0 de la bolsa (id 63) se llama «Baya de prueba» en la
zona 4 y «Baya de noche» en la zona 12; al cambiar de zona, el runtime reevalua
`when` y reescribe el nombre en pantalla sin reiniciar ni recargar.

Textos inventados para el banco; no contiene texto del juego.

## Piezas

| fichero | que es |
|---|---|
| `mod.toml` | 1 `[[edits]]` (`#1097` fila 63, `+34 u16` `nameIndex` 2281 → 2963) y 8 `[[text]]` sobre `#4919` id 2966 (`nameIndex + 3`), slots 0/2/3/5, en pares `when = { zona = ["4"] }` / `when = { zona = ["12"] }` con `update = "OnLocationChange"` |
| `runtime.toml` | `[source] zona = "area"`: la fuente de partida del token `zona` (`area`, `clock` o `day` son las tres medidas; ver `pokopia/mod/update_runtime.py`) |

El `.pkmod` compilado añade dos piezas que **no** viven en el repo (van en
`build/`): `update_plan.txt` (las 8 reglas, una por slot y zona, con el largo
del hueco en `#4919`) y `bin/windows-x64/mod.dll` (el runtime C compilado de
`tools/update_runtime/update_runtime.c`).

Cadena medida: hueco 0 → id 63 → `#1097` fila 63 → `+34` u16 `nameIndex` 2281
→ id de texto `2281 + 3 = 2284`; el mod apunta el `nameIndex` a 2963, cuyo id
de texto es `2963 + 3 = 2966` (bloque vacío en 3.0.0, `sha256 e3b0c442…`).

## Por que hace falta el runtime

- Recompia compone el RomFS **una vez al montar** (`modtopia_host.cpp`
  `lay_overlay` antes de `loader_start`): un `.pkmod` de datos no puede cambiar
  a mitad de partida.
- El kit valida `Update` (`include.py:40 UPDATE_RATES`, `:159 _update`;
  `when.py:382 parse_update`, `:1077 update_key`, `:1122 evaluate(..., cache)`)
  y memoiza el veredicto con `evaluate(..., cache)` (`apply.py:969` lo llama
  sin `cache`), pero no habia quien reevaluara en juego.
- Modtopia 0.12.3 (el de Recompia 0.25.5) da a un **mod de codigo** eventos
  (`SaveLoaded`, `AreaEntered`, `FrameStart`), `mem_read`/`mem_write`,
  `call_guest` y `draw_text`/`notify` (`docs/api.md`). El runtime usa eso y
  nada mas: **sin hooks** (`hooks built: 0`).

## Validar y ver (en frio, sin tocar dump ni juego)

```bash
PY=<python 3.11 con pytest>
ROM="<ruta al romfs de 3.0.0: Recompia-0.25.5/nup_dump/base/romfs>"
$PY pkp.py mod validate ejemplos/update-zona-3-0-0 --container "$ROM"      # OK 0 errores, 0 avisos
$PY pkp.py mod apply    ejemplos/update-zona-3-0-0 --dry-run --container "$ROM"
$PY pkp.py mod try      ejemplos/update-zona-3-0-0 --seco
$PY tools/update_runtime/build.py                                         # DLL + simulador (MSVC BuildTools)
$PY pkp.py mod compile  ejemplos/update-zona-3-0-0 --container "$ROM" -o build/t_c8258cdd
$PY informes/t_c8258cdd/prediccion_update.py build/t_c8258cdd/demo-update-zona-0.1.0.pkmod
```

Evidencia y prediccion paso a paso: `informes/t_c8258cdd/INFORME.md` y
`informes/t_c8258cdd/GUION-BANCO.md`.

## Que se ve en el banco

1. Arranca Recompia con el `.pkmod` instalado (lo instala Edu; aqui no se
   instala ni se lanza). HUD arriba a la izquierda:
   `Update  zona=4  hora=HH:MM  dia=1  2966.0@zona=4, 2966.2@zona=4, …`.
2. El objeto del hueco 0 de la bolsa se llama **«Baya de prueba»** / «Bayas de
   prueba» (sustituye al objeto que suele estar en ese hueco).
3. Al estar en una zona **id 12** (el HUD pinta `zona=12`), el nombre pasa a
   **«Baya de noche»** / «Bayas de noche»; al volver a la 4 vuelve al primero.
   Sin cambio de zona no hay reevaluacion (`evaluaciones` del plan no suben).
4. `notify` avisa cuando cambia el conjunto de reglas activas; en el log de
   Recompia salen `Update: area N`, `Update: nameIndex=2963 form=… -> "…"`.

## Como se firma (y el permiso de codigo)

- El `.pkmod` lleva **codigo**: Recompia lo marca `[new code]` y, si esta
  activo sin permiso, **retiene todos los mods de codigo ese arranque**
  (`modtopia_host.cpp`: `code_held`). En la pagina de Mods del lanzador, al
  activarlo hay que aceptar el permiso (`set_enabled(..., allow=true)` →
  `trust_mod` escribe `mods/.modtopia/known-code.toml`); el arranque siguiente
  ya lo ejecuta. Sin ese si, el HUD no sale y el nombre no cambia.
- Firma en `docs/PRUEBAS-DE-EDU.md`: fecha/hora, `zona=4` → «Baya de prueba»,
  cambio a `zona=12` → «Baya de noche» y vuelta a 4.
- Para revertir: quitar el `.pkmod` de `mods/` (o `pkp mod uninstall`).

## Limites

- Solo base 3.0.0 (mappings de 3.0.0; `Save.time_of_day` en `SaveRoot+0x1400b04`).
- Solo nombres: `[[text]]` de `#4919` con `when` + `update`; el runtime no
  escribe descripciones ni otros campos.
- `dia` es un contador del runtime (1 al cargar, +1 si el reloj retrocede mas
  de 600 s), no un campo `Save.day` confirmado; `clock` sale de
  `Save.time_of_day`; `area` del evento `AreaEntered`.
- Solo escribe si el hueco vivo mide lo que anoto el plan (`largo`), y si el
  texto nuevo cabe; si no, avisa y no toca.
