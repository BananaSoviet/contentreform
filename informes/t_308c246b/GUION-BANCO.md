# Guion de banco — t_308c246b (Fila 11, `[[aoc]]` índice 2)

> **Decisión de Edu (21-dic-2026): (b).** Fila 11 queda como localización visible con `[[edit_map]]`
> (dato; demo de `t_739db6cb`, `ejemplos/editmap-rejilla-3-0-0/mod.toml`, 19 celdas). `[[aoc]]` solo
> declara/cuenta el add-on y no da mapa. La isla ensueño custom va a `t_54d705f5` (rejilla por parche
> de código; contenido por datos). Este guion ya no es la entrega de Fila 11: queda como prueba de
> falsación de la medida del add-on y de la isla ensueño, por si se quiere ejecutar en banco.

Objetivo del arranque: falsar o confirmar la medida de que un add-on con `STGDAT06` en su RomFS
**no** produce ningún mapa visible. No se ha lanzado nada; lo coordina el asistente/Edu.

## Preparación (fuera del repo, sin tocar dump/save/ini reales)

```bash
cd C:/Proyectos/dev/contentreform-kit
python informes/t_308c246b/demo/preparar_y_validar.py
# deja build/t_308c246b/{demo/,pkmod/aoc-indice2-demo-0.1.0.pkmod,store/,pkp-copia.ini}
```

- `build/t_308c246b/store/aoc/0400A3A01EE4D002/romfs/{STGDAT06 (3.569.708 B), placeholder.txt (0 B)}`
  es el `aoc_dir` del arranque (junto al índice 1 real que ya tenga la instancia).
- `build/t_308c246b/pkp-copia.ini` es copia de `pkp.ini` con `[fs] aoc_dir` apuntando a ese `store/aoc`
  (generada con `pkp mod aoc-ini`; el original no se toca).
- Para que Recompia arranque con esa copia, usar la misma vía del banco único de 3.0.0 (instancia
  copia + `pkp.ini` de trabajo; no se inventa aquí el nombre de la variable de entorno). El
  contenedor sigue siendo el 3.0.0 (`LD_C0_R.BIN` `13b92e73…`, `LI_C0_R.IDX` `4b20a316…`).

## Arranque único

1. Con la instancia 3.0.0 del banco apuntando `aoc_dir` a `build/t_308c246b/store/aoc`.
2. Arrancar hasta el menú/partida (el mismo arranque de siempre, sin instalar el `.pkmod` en
   `mods/`; el `.pkmod` no hace falta para esta prueba, solo el `aoc_dir`).
3. Buscar en el log del arranque:
   - `aoc: add-on content 1 (0x0400A3A01EE4D001) installed …` (ya estaba en el banco).
   - `aoc: add-on content 2 (0x0400A3A01EE4D002) installed from …\store\aoc\0400A3A01EE4D002\romfs`.
   - `aoc: CountAddOnContent: 2`.
   - `aoc: ListAddOnContent(offset 0, count 1): 1 of 2 add-ons` (la llamada pide 1 de 2).
   - `grep -c OpenDataStorageByDataId` → **0** (el juego no abre el romfs del add-on).
4. Mirar en pantalla: mapa/menú, listado de mapas o viaje. Lo esperado: **ningún mapa nuevo**, nada
   atribuible a `STGDAT06`.

## Criterio de lectura

- Si salen las líneas anteriores y **no** aparece mapa: confirmada la medida; `[[aoc]]` solo declara y
  cuenta el add-on (Fila 11 = `[[edit_map]]` por decisión (b) de Edu, 21-dic-2026).
- Si aparece un mapa nuevo: la medida es falsa; pegar extracto de `pkp.log` + pantalla y reabrir la
  investigación (dónde se lee el RomFS del add-on).

## Prueba 2 (opcional) — isla ensueño: inyectar `STGDAT11` en una copia del save

Predicción (ver `INFORME.md` §4-5): la rejilla del stage `0xb` se genera en código desde el seed del
día; el juego no lee `STGDAT11`. Esta prueba intenta falsarla.

```bash
cd C:/Proyectos/dev/contentreform-kit
python informes/t_308c246b/demo/preparar_isla_ensueno.py
# deja build/t_308c246b/isla-ensueno/banco-copia/G00/ con STGDAT11.BIN propio
# (clon de STGDAT02 con celda marcada (991,68,766)=161) y evidencia/isla-ensueno-prueba.txt
```

1. Arrancar la instancia 3.0.0 del banco con esa copia de save (misma vía que el banco único; guardar
   antes la copia del save que use la instancia).
2. En partida, usar un peluche para viajar a una isla ensueño del bioma de la copia.
3. Mirar la rejilla: si la celda marcada `(991,68,766)` (bloque 161, y=68) aparece → **la predicción
   cae**: el juego sí carga `STGDAT11` y la ruta está viva (medir `load_mode`). Si la isla es la
   generada de siempre (nada que ver con el clon) → ruta isla ensueño agotada para datos.
4. Comprobar en `pkp.log` que durante el viaje no hay ninguna carga de `STGDAT11` del save.

## Retirada

- Apagar, volver a la copia de `pkp.ini` sin `aoc_dir` del store o borrar
  `build/t_308c246b/store/aoc/0400A3A01EE4D002/` (el `uninstall` de la demo ya verificó la retirada
  byte a byte: `aoc: retirados 2`). Nada de esto toca `pkp.ini` ni el save originales.
- La copia `build/t_308c246b/isla-ensueno/` se borra entera; el save origen solo se ha leído
  (`origen sha256 antes = despues: True` en `evidencia/isla-ensueno-prueba.txt`).
