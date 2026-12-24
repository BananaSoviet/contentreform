# compuesto-merge-3-0-0 — fila 14 (`composicion`): un `.pkmod` hecho con `pkp mod merge`

Demo propia de composicion: dos mods pequenos y kit-nativos se funden con
`pkp mod merge` en un solo `mod.toml` que conserva **todas** las secciones
declaradas (la `[[edits]]` y los `[[text]]` de las dos piezas) y se compila a
un `.pkmod` instalable.

| pieza | que declara |
|---|---|
| `pieza-nombre/mod.toml` | `[[edits]]`: `#1097` fila 64 (`+34 u16` `nameIndex` 2282 → 2962) y 4 `[[text]]` en `#4919` id 2965 (`2962 + 3`), slots 0/2/3/5 → «Baya de prueba 2» / «Bayas de prueba 2» |
| `pieza-desc/mod.toml` | `[[text]]`: `#4910` id 2962 slot 0 → «Descripción de prueba 2» (descripcion del objeto del hueco 1; la fila del textpool es el `nameIndex`) |

Las dos piezas son kit-nativas (sin `contract`): es lo que `merge` compone hoy.
Textos inventados; ningun texto del juego.

## Por que la pieza no tiene `contract`

`pkp mod merge` compone `edits`, `text` y `files` (mas `merged_from`) y **para
con `merge.<seccion>`** si un mod declara una seccion que no compone: `text_ops`,
`load`, `include`, `token_context`, `ConfigSchema`, `aoc`, `migrate_ids`,
`add`/`copy`, `[[set]]`/`contract` (celdas F19) o cualquier clave desconocida.
Prefiere negarse antes que descartar una seccion en silencio (docs/MOD-FORMAT.md
§4). Por eso las piezas de esta demo no llevan `contract`; ver la evidencia de
las guardas en `informes/t_c8258cdd/evidencia/compuesto-guardas.txt`.

## Validar y ver (en frio)

```bash
PY=<python 3.11 con pytest>
ROM="<ruta al romfs de 3.0.0: Recompia-0.25.5/nup_dump/base/romfs>"
OUT=build/t_c8258cdd
$PY pkp.py mod merge ejemplos/compuesto-merge-3-0-0/pieza-nombre \
    ejemplos/compuesto-merge-3-0-0/pieza-desc -o $OUT/compuesto \
    --name compuesto-merge-3-0-0 --container "$ROM"            # merge OK: 1 ediciones, 5 textos
$PY pkp.py mod validate $OUT/compuesto --container "$ROM"      # OK 0 errores, 0 avisos
$PY pkp.py mod apply    $OUT/compuesto --dry-run --container "$ROM"
$PY pkp.py mod try      $OUT/compuesto --seco
$PY pkp.py mod compile  $OUT/compuesto --container "$ROM" -o $OUT/pkmod \
    --work build/compilados-t_c8258cdd
$PY pkp.py mod try      $OUT/pkmod/compuesto-merge-3-0-0-0.1.0.pkmod --seco
```

## Que se ve en el banco y como se firma

- El objeto del **hueco 1** de la bolsa (el segundo) se llama **«Baya de prueba
  2»** / «Bayas de prueba 2» y su detalle es **«Descripción de prueba 2»**.
  Los demas objetos siguen igual.
- Firma en `docs/PRUEBAS-DE-EDU.md`: fecha/hora + nombre del hueco 1 +
  detalle; los dos textos vienen de piezas distintas y el `.pkmod` lleva el
  `merged_from` con las dos.
- **Comparte celdas con `ejemplos/banco-lote-3.0.0` (R2)**: no instalar los dos
  a la vez; este compuesto va solo.
