# SPEC-ITEM-ROW — la fila de la tabla de items (`#983` en 2.0.1a, `#1097` en 3.0.0)

Fecha de medición: 18-dic-2026. Dumps leídos en solo lectura. Todo lo que no
está demostrado se marca como **desconocido** y el kit no le da nombre.

## Geometría

| base | tabla | bytes | cabecera | fila | count (+0) | version (+4) |
|---|---|---|---|---|---|---|
| 2.0.1a | `#983` | 312.864 | 64 | 68 B | 4.600 | 3 |
| 3.0.0 | `#1097` | 336.064 | 64 | 56 B | 6.000 | 3 |

La fila de 3.0.0 es la de 2.0.1a **sin los 12 B de `+44..+55`**:
`[0:44] + [56:68]` → `[0:56]`.

Evidencia: comparando por número de fila (0..4.599), 2.269 de 4.600 filas son
idénticas byte a byte bajo ese recorte; las hipótesis alternativas de recorte
(`+56..+67`, `+52..+63`, prefijo de 56) dan 2 de 4.600
(`build/probe_campos4.py`). Las filas que no coinciden son datos actualizados
o renumerados entre builds (4.302 de 4.600 filas conservan el mismo
`nameIndex` en `+34`, `build/probe_campos5.py`), no un cambio de formato.

## Campos demostrados

| offset | tipo | nombre | estado | evidencia |
|---|---|---|---|---|
| +34 | u16 | `nameIndex` | **verificado** | id de texto = `nameIndex` + 3 contra la tabla de nombres ES (`#4650` en 2.0.1a, `#4919` en 3.0.0); 4.302/4.600 filas conservan el mismo `nameIndex` que en 2.0.1a (medido 18-dic, `build/probe_campos5.py`; docs/SPEC-NAMES.md §6.3) |

El resto de la ficha **no está demostrado** (nombre nada más; `confidence:
guess` en los mods). Cambios observados al pasar a 3.0.0, sin semántica:

- el u16 de `+16..+17` pasa a `0x270F` (9.999) en filas vacías (3.831/4.600
  filas coinciden con 2.0.1a; el resto cambia).
- `+32` y `+34` cambian de valor en algunas filas (2.998 y 4.303 coinciden
  con 2.0.1a), coherente con renumeración de objetos.

## Leer

```python
from pokopia import bases, tables, nombres
from pokopia.container import read_container, unpack_entry
b = bases.current()                       # 3.0.0 si el dump es el nuevo
spec = tables.get(b.item_table)           # #1097 o #983, según base
e, d = read_container(".../LI_C0_R.IDX", ".../LD_C0_R.BIN")
raw = unpack_entry(d, e[b.item_table], index=b.item_table)
fila = raw[spec.header + fila_i * spec.stride : ...]   # 56 o 68 B
name_index = int.from_bytes(fila[34:36], "little")
tabla_nombres = nombres.TEXT_TABLES["es"]              # #4919 / #4650
```

`pkp` imprime lo no declarado: `campos no declarados: N B (sin esquema; ver
docs/SPEC-ITEM-ROW.md)`.

## Escribir

`pkp mod` escribe por **id y offset**, con `expect` obligatorio:

```json
{"table": 1097, "row": 1324, "offset": 34, "type": "u16",
 "expect": "2278", "value": "2279", "why": "nameIndex ...", "confidence": "verified"}
```

- el `expect` se compara con el dump antes de tocar nada; si no cuadra, el
  mod no se aplica (`tests/test_mod_validate.py`).
- el payload del contenedor se reconstruye y **cambia solo** lo declarado; el
  layout de la fila (56 B, stride) lo fija `tables.get(base.item_table)`.
- los 12 B que 2.0.1a tenía en `+44..+55` **no existen** en 3.0.0: un mod que
  apunte a `offset` 56..67 con base 3.0.0 queda fuera de fila y se rechaza.
- un `offset` 44..55 en 3.0.0 direcciona el antiguo `+56..+67` (ver mapeo de
  arriba); no se ha demostrado semántica de esos bytes en 3.0.0.
