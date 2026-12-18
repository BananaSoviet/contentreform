# t_d263c153 — estado PARCIAL (no revisar como cierre)

Fecha: 18-dic-2026. Presupuesto de iteraciones agotado antes de terminar el
re-baseline. **No hay commit**: los cambios están en el working tree de
`C:/Proyectos/dev/contentreform-kit` (rama `master`).

## Hecho (en working tree, sin commit)

- `pokopia/bases.py` ya existía como registro de bases. Se conectó:
  - `pokopia/tables/registry.py`: `activate(name, identificado=False)`;
    `tables.get()` sirve el spec de la base activa; si no hay contenedor
    identificado busca el id en las demás bases registradas (solo si es único).
    Al activar sincroniza `nombres.ITEM_TABLE/TEXT_TABLES` y
    `estructuras.ITEM_TABLE/LOTE_TABLES`.
  - `pokopia/nombres.py`: `ITEM_TABLE`/`TEXT_TABLES` salen de `bases.current()`;
    `NameIndex` acepta `item_table`/`text_table` y usa los valores activos.
  - `pokopia/estructuras.py`: `_spec()` y `variation_chain()` usan la base activa.
  - `pokopia/mod/f21_validate.py`: las nueve tablas de nombres se buscan desde
    `bases.current().text_names_start`.
  - `pokopia/cli.py`: `info` imprime `base` (texto y JSON); `cmd_table` activa
    la base antes de `tables.get()`.
  - `pokopia/mod/manifest.py` y `pokopia/paths.py`: `activate(..., identificado=True)`.
- Fallos propios del port corregidos en working tree:
  - `pkp.py` portado de `pokopia-tools` master (llama a `pokopia.cli.main`).
  - `README.md`: añadida sección `## Bases soportadas` (tabla de 2.0.1a/3.0.0
    con entradas/md5) — destino del ancla que faltaba.
  - `docs/QUICKSTART.md`: 4 enlaces rotos corregidos (`GLOSSARY.md` inexistente
    sustituido por `docs/MOD-FORMAT.md`/nota; ancla `#supported-build` ahora
    `../README.md#bases-soportadas`).
  - `tests/test_estado.py` y `tests/test_parche.py`: los tests que leen
    `docs/ESTADO-VEHICULOS.tsv` o `parches/` llevan `skipif` declarado si el
    fichero no está en este repo (no existen aquí).
- Tests re-baselinados con TablaBase (hecho):
  - `tests/test_cli.py`, `tests/test_container_roundtrip.py`, `tests/test_anim.py`.
  - `tests/test_fdata.py`, `test_rdb_names.py`, `test_scripts_mud.py` están
    pendientes: se midió en 3.0.0:
    - `fdata stat`: pendiente de volcar (el CLI falla antes por diferencia de
      geometría? ver nota suite); `anim`: 18.114 total / 18.081 g2a (medido).
    - `scripts_mud.anatomias`: 374 scripts, 0 sin plantilla; contenedores
      `.:351, MP1:5, MP2:5, MountPoint_3:13`; rey 376 ksc (sin nombres);
      lcsk 361; magics 1.968.
    - `rdb_names censo`: 65.017 entradas, 4.864 con nombre (100% name_hash),
      65.012 en cola, `0x4b657930 name 4864`, 60.130 coinciden
      name_hash+entry_size+tkid+file_size (100.00%), 4.887 sin hash.

## Medido de los campos nuevos

- Ficha de item 3.0.0 (`#1097`): 56 B/fila; cabecera `count=6000, version=3`;
  `+34 u16` = `nameIndex` (4.297/4.600 filas dan mismo nombre que 2.0.1a contra
  `#4919` ES). Los 12 bytes que cambian en una edición de nombre son
  `+34..+35` (`nameIndex`) más los 10 bytes restantes de la fila (ver
  `informes/t_89109161/MEDICION-3.0.0.md`, no rehecho aquí).
- Ficha de pieza 3.0.0 (`#44`): 84 B/fila, 64+4096×84; tablas nuevas `#40–#43`
  sin semántica demostrada aún → **desconocido**.
- `#45` 4096×16 v3, `#46` 1.088, `#47` 4096×8, `#48` 4096×100; `#4919` nombres
  ES 4000×32 pool 128.070; `#4905–#4913` descripciones 4000×32 pool 128.064.

## Estado real de la suite (medido, sin commit)

Con `PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`:

```
87 failed, 894 passed, 42 skipped, 14 errors in 179.09s
```

(volcado en `build/suite_after_core2.txt`; lista en `build/failing_now2.txt`).
Parte de los 87 son los anclas 2.0.1a previos (53) y el resto son tests
sintéticos que usan ids 2.0.1a (`#983`, `#4650`) y ahora no tienen geometría
bajo la base 3.0.0 (p. ej. `test_mod_validate`, `test_mod_toml`,
`test_paridad_g_include`, `test_save_nombres`, `test_text_expect_sha256`).
Con 2.0.1a no se ha vuelto a correr la suite (la copia local `build/dump-2.0.1a`
solo tiene el contenedor; falta el árbol romfs completo).

## Siguiente run (orden recomendado)

1. No partir de este estado sin decidir: o bien adaptar `tests/helpers.py` para
   que los mods sintéticos usen `bases.current()` (item `item_table`, texto
   `text_names_start`, pieza `pieces_table`) y reescribir los literales 983/4650
   de los tests, o revertir `tables.get` al mapa 2.0.1a y hacer el
   re-baseline archivo por archivo.
2. Completar `fdata`, `rdb_names`, `scripts_mud`, `save_nombres` y los ejemplos
   (`ejemplos/*/mod.json`): actualizar `game`, md5s, tablas, ids y `expect_sha`
   medidos contra 3.0.0.
3. Añadir `tests/test_bases.py` (selector por entradas/md5 y `tables.get` por
   base) y cerrar `docs/ESTADO.md` ≤60 líneas.
4. Volver a medir suite en 3.0.0 y 2.0.1a; solo entonces pedir revisión.
