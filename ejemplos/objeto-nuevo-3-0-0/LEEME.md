# objeto-nuevo-3-0-0 — fila 2 del banco 3.0.0 (`[[add]]` + `[[copy]]` + `[[text]]`)

Objeto nuevo en la bolsa base 3.0.0 (`#1097`), con nombre y descripción propios.
Los textos son inventados para el banco: no existe en el juego ni lleva texto suyo.

| pieza | dónde | qué hace |
|---|---|---|
| `[[add]]` | `#1097` fila `6000` (`copy_from = 4001`) | añade una fila nueva al final (count 6000 → 6001); las 6000 previas quedan byte a byte iguales |
| `[[copy]]` | `#1097` fila `6000`, `new_id = 4001`, `source_id = 4` | pone `nameIndex` (`+34`, u16) = 3998 (nombre id 4001, descripción fila 3998) y clona el bloque de textos del id 4 en jp/en/es |
| `[[text]]` | `#4919`/`#4915` id `4001` slots 0, 2, 3, 5 | nombre singular/plural propios (es/en); el clon del id 4 traía sus slots +3/+5 y se sobrescriben |
| `[[text]]` | `#4910` (es), `#4906` (en), `#4905` (jp) fila `3998` | descripción propia |

Cadena medida: `nameIndex` 3998 → nombre id `3998 + 3 = 4001` (`#4919` jp `#4914`,
en `#4915`) y descripción fila `3998` (`#4910` es, `#4906` en, `#4905` jp).
Ids libres: 3997..4002 (4003 no cabe: pool truncado).

## Validar y ver (sin tocar el dump)

```bash
PY311=<python 3.11>
ROM=<romfs de Recompia 0.25.5>
RECOMPIA=<carpeta de Recompia 0.25.5>
$PY311 pkp.py mod validate ejemplos/objeto-nuevo-3-0-0 --container $ROM
$PY311 pkp.py mod compile  ejemplos/objeto-nuevo-3-0-0 --container $ROM --romfs $ROM -o build/out
$PY311 pkp.py mod try      build/out/objeto-nuevo-3-0-0-1.0.0.pkmod --romfs $ROM --recompia "$RECOMPIA" --seco
```

Para aplicar sobre la copia del contenedor:
`$PY311 pkp.py mod apply ejemplos/objeto-nuevo-3-0-0 --container <copia> --yes`
(escribe backup en `<copia>/.pkp-backup/<fecha>/` y dice el `cp` para deshacer).

## Cómo se firma

En la bolsa, el objeto de la fila 6000 aparece con nombre «Césped de Prueba» /
«Céspedes de Prueba» y Detalle «Un césped inventado para el banco: no existe en el
juego.»; los demás objetos de la bolsa siguen igual (filas 0..5999 idénticas).
