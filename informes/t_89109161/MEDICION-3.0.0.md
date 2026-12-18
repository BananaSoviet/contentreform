# t_89109161 · Medición de la geometría de tablas en 3.0.0 (bloqueo de `pkp mod try`)

Fecha: 18-dic-2026. Base: `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
(solo lectura). Repo: `contentreform-kit` `master` `1b02a96`. No se ha tocado código ni el dump.

## Resultado corto

La ruta `EditData` NO está bloqueada por un fallo acotado: en 3.0.0 **cambian los
índices de tabla y la geometría** de las 24 tablas del registro. La suite contra
3.0.0 da `53 failed, 939 passed, 40 skipped, 5 errors` (237,95 s); 48 de los 53
fallos son anclas 2.0.1a (recuentos, md5, geometría, ejemplos, `expect`) y 5 son
los del port ya conocidos (`check_repo`×2, `estado`, `parche`, `mod_doctor`).
Hace falta una tarjeta de medición/registro multi-base antes de `pkp mod try`.

## Evidencia literal

```
$ PKP_ROMFS=<3.0.0> python -m pokopia.cli info
contenedor : C:\games\switch2\Recompia-0.25.5\nup_dump\base\romfs
  LD_C0_R.BIN  281570304 B  md5 13b92e73cb22de116762d9a838a7e4a3
  LI_C0_R.IDX  412704 B  md5 4b20a3165d10e7eb672d527754a5e328
entradas   : 12897   flags {'0': 4430, '1': 8467}   vacias 2389
problemas  : 0

$ pkp --container <3.0.0> table 983
ERROR: #983: count del header 31 != 4600 declarado

$ pkp --container <3.0.0> table 4650
ERROR: #4650: count del header 51 != 3001 declarado

$ pkp --container <3.0.0> mod validate ejemplos/editar-fila
error: LD_C0_R.BIN: esperaba 358a672d… (2.0.1a) y encontre 13b92e73… — este mod se escribio para otro contenedor
mod.json:9: error: build '2.0.1a' no reconocido; Recompia acepta 2.0.1
resultado: INVALIDO (3 errores, 1 avisos)
```

## Medido sobre las 12.897 entradas (barrido de payloads descomprimidos)

Contraste con la copia 2.0.1a (`12.298` entradas): **7.499 payloads son idénticos
byte a byte** (sha256); los índices se desplazan de forma **no uniforme**:
+4 en 36–60, +114 en 942–1040, +269 en 4608→4877 … 4663→4940, +595 al final
(12.295→12.890). Hay 599 entradas nuevas y 4 tablas nuevas en #40–#43.

| Tabla 2.0.1a | Geometría 2.0.1a | En 3.0.0 | Geometría 3.0.0 | Prueba |
|---|---|---|---|---|
| #40 piezas | 327.744 B = 64+4096×80 | **#44** | **344.128 B = 64+4096×84** (stride 80→84) | tamaño/hdr exactos |
| #41 variaciones | 65.600 B = 64+4096×16 v3 | **#45** | 65.600 B = 64+4096×16 v3 | tamaño/hdr exactos |
| #42 dimensiones | 1.088 B (u32+0=255) | **#46** | 1.088 B (u32+0=255) | tamaño/hdr exactos |
| #43 | 32.832 B = 64+4096×8 | **#47** | 32.832 B = 64+4096×8 | tamaño/hdr exactos |
| #44 modelos | 409.664 B = 64+4096×100 | **#48** | 409.664 B = 64+4096×100 | tamaño/hdr exactos |
| #983 items | 312.864 B = 64+4600×68 v3 | **#1097** | **336.064 B = 64+6000×56 v3** | ver abajo |
| #4636–#4644 desc (9 idiomas) | 3001×32 + pool | **#4905–#4913** | **4000×32 + pool** (pool en 64+4000×32=128.064) | tamaños+hdr v2 |
| #4645–#4653 nombres (9 idiomas) | 3001×32, pool 96.102 | **#4914–#4922** | **4000×32, pool 128.070** (=64+4000×32+6), 24.000 slots | textos |

- En 3.0.0 **no existe ninguna entrada** con `count`=4600 ni `count`=3001 (en
  2.0.1a: 1 y 19). #983 en 3.0.0 es otra tabla: 1.552 B = 64+31×48.
- **#1097 = misma tabla de items** (evidencia): u16 en +34 sigue siendo el
  `nameIndex` (2.555 valores distintos en 1..4000); con `id = nameIndex+3` y
  bloque de 6 slots sobre #4919 (ES), la misma fila 0..4599 da el **mismo nombre
  que 2.0.1a en 4.297/4.600 filas (93,4 %). Las filas 4600..5999 son nuevas.
  `nameIndex@+34`: fila 1324 = 2278 en ambos dumps (coincide con
  `ejemplos/editar-fila`); fila 3982 = 0 en ambos (no 2963).
- **Tablas de texto**: % de slots no vacíos de 2.0.1a presentes en 3.0.0 → JP
  nombres 2114/2114 (#4645→#4914), ES nombres 5362/5365 (#4650→#4919),
  JP desc 833/958 (#4636→#4905, textos editados en 3.0.0).

## Qué falta medir / decidir (bloqueo)

1. **Registro multi-base**: el kit indexa `TableSpec` por id global
   (`pokopia/tables/registry.py:63`); en 3.0.0 los ids son otros y #983/#4650
   existen con otra semántica. Decidir selector de base (nº de entradas 12.298 vs
   12.897, md5 del contenedor, o `game.version`) y hacer `tables.get()` consciente
   de la base (afecta `manifest.validate`, `apply`, `when`, CLI y tests).
2. **Campos**: mapear la fila de 56 B de #1097 (solo +34 está medido) y la de 84 B
   de #44; identificar las 4 tablas nuevas #40–#43.
3. **Re-baseline de 53 fallos + 5 errores**: 8 `ejemplos/` con `container_md5`
   2.0.1a (`mod_validate`), `test_cli::test_table_y_row`, `test_lote_e_dialogo`,
   `test_ejemplo_b3_texto_nuevo`, `test_mod_when`, etc.
4. Con eso, recién se puede fijar el ejemplo de aceptación `EditData` (fila/celda
   3.0.0) y montar `pkp mod try` + guion de banco.
