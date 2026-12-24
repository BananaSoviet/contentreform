# H3 — reparto de discos nuevos en #69 + estáticos/retirables (>10 discos)

Tarjeta `t_3226fea5` · base 3.0.0 · dump **solo lectura** · sin commit/push · juego no lanzado
Etiquetas: **[P]** medido en esta ronda · **[H]** hipótesis/lectura · **[F]** fuente externa

## 1. Qué se ha implementado

1. **`TableSpec` de #69 y #1227** en `pokopia/tables/registry.py` (solo base 3.0.0,
   `confidence="inference"`, `source` al informe `t_c4abc095` rev. 2). #69: 64+512×12,
   campos `item u16, a u16, b u16, c u16, d u8, e u8, grupo u16`; #1227: 64+5500×28 = 14 u16
   (`count[4], weight[4], item[4], flags u16, reservado u16`) — corregido a u16: el byte
   +0x19 y +0x1A..+0x1B son 0 en las 5500 filas [P]. `_records()` gana `source=`.
   `pkp table 69`, `pkp row 69 280`, `validate` y `doctor` ya los direccionan por fila [P].
2. **`pokopia/reparto.py`** (nuevo): formas de fila, `CELDA_VACIA`, lectura de las 512
   celdas de #69 y las 5500 filas de #1227, estáticos **derivados** de sus sets de #1227
   (coinciden con la lista externa [F]), celdas libres y `celda_disco()`.
3. **`tools/mixtapes/reparto_pack.py`** (nuevo): lógica pura de entrada/retirada.
   - Entrada: **una fila por disco nuevo en cada uno de los 8 grupos medidos** de #69
     (0x0009, 0x0100..0x0500, 0x0C00, 0x1100 = 5×43, 1×10, 1×5 y 1×58 [P]); forma medida
     de las celdas vanilla: `item=fila de #1097, a=1, b=0xFFFF, c=0xFFFF, d=10, e=0`.
     8 casillas libres por disco; 223 libres → hasta **27 discos** [P] (tope de canciones 25).
     Se elige «una fila por grupo» porque el grupo/zona que use el motor es **[H]**: así el
     disco es alcanzable desde cualquier grupo y no se duplica dentro de uno.
   - Retirada (criterio 1 P2): con >10 discos se ofrece la lista de **48 discos vanilla
     no estáticos** (los 10 estáticos nunca, criterio 2). Lo marcado se vacía **solo en #69**
     (sus celdas pasan a `CELDA_VACIA`: `item=0, a=0, b=c=0xFFFF, d=0, e=0, grupo=0x0A00`)
     [H]. No se tocan #1097, #537, #23 ni los textos de los discos retirados [P].
     Tope = nº de canciones insertadas (suma de versiones). Duplicados, filas no vanilla,
     estáticos y discos sin celdas se rechazan.
4. **`tools/mixtapes/inventario.py`**: carga #69/#1227 (solo 3.0.0), `Disco.estatico` y
   `Disco.grupos_69`, `estaticos()`, `retirables()`, `grupos_69()`, `celdas_vacias_69()`,
   `filas_libres_1227()` y claves nuevas en `capacidad()`.
5. **`tools/mixtapes/construir.py`**: parámetro `retirar=()`; valida, planifica, escribe las
   ediciones de #69 en `mod.toml` y deja en `construccion.json` el bloque `reparto` con
   filas de entrada/retirada, estáticos y tabla antes/después. **Corregido**: la fila 0 de
   #1097 (plantilla libre) ya no se asigna a discos nuevos —en #69 `item=0` es casilla vacía y
   el disco 0 desaparecía—; se asigna desde la fila 1 [P].
6. **`tools/mixtapes/app.py`**: proyecto guarda `"retirar": []`; con >10 discos `_construir`
   abre `_dialogo_retirada()` (lista de retirables, tope = canciones, sin estáticos, cancelar
   no construye); `_validar_para_construir` valida estáticos/tope/duplicados; `_tarea_construir`
   pasa `retirar`; ayuda actualizada.
7. **`tests/test_reparto_pack.py`** (nuevo): geometría de specs, validación de retirada,
   entrada/retirada en memoria y (con `PKP_ROMFS`) medidas del dump.

## 2. Evidencia en frío [P]

Dump: `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs` (md5 LD `13b92e73…`, LI `4b20a316…`).
Paquete de prueba: 12 discos nuevos × 1 versión, `retirar=[2279, 2595]`, construido con
`saltar_audio=True` (solo ediciones de contenedor; sin tocar el dump) en
`workspace/pack12_retira` (`mod.toml` 210.074 B; 160 `[[edit]]` + 528 `[[text]]`).

| Comprobación | Comando | Salida |
|---|---|---|
| Validación | `pkp --container DUMP mod validate pack12_retira` | `OK (0 errores, 0 avisos)` |
| Aplicar en seco | `… mod apply pack12_retira --dry-run` | `resultado: OK` / `dry-run: no se ha escrito nada` |
| Ensayo completo | `… mod try pack12_retira --seco` | `[seco]` validado / compilaría / instalaría; sin escribir |
| Doctor | `… mod doctor pack12_retira` | `sano (0 fallo(s), 0 aviso(s)); #69 count 512 stride 12` |
| Aplicado a copia | `cp LD/LI a workspace/copia_romfs` + `mod apply --yes` | `resultado: OK`, md5 BIN `3e399525e69298ff09a312ed3ac18862`, IDX `adf6d7f2e7447d5a2fe12ec5e7f1cdb9` |
| Verificación estructural | `informes/t_3226fea5/verificar_reparto.py DUMP copia pack12_retira` | **17/17 checks OK** (`ev/verificacion.json`) |

Tabla antes/después medida sobre el contenedor aplicado:

| Hecho | Antes | Después |
|---|---|---|
| #69 celdas con item | 288 | **380** |
| #69 casillas vacías | 223 | **131** |
| Archivos de #69 | md5 `64069be6…` | md5 `cdab0fc7…` |
| #1227 | md5 `b76e0331b5c3d242b231b6e8e44c2d1e` | **idéntico byte a byte** |
| #1097 filas cambiadas | — | solo las 12 nuevas (filas 1,2,3,4,5,9,10,11,12,13,15,16); las 58 vanilla intactas |
| #537 / #23 cambiadas | — | solo 12 ordinales nuevos / 36 filas cue nuevas |
| Estáticos (10) | 60 celdas en #69; filas de #1097 | **60 celdas y filas idénticas** |
| Retirados 2279 / 2595 | filas #69 259,269 / 280,285 | **0 celdas**; #1097 de ambos intacta |
| Layout | 12.298 entradas; LI 412.704 B | 12.298 entradas; LI 412.704 B; LD +2.304 B (reempaquetado); solo cambian #23,#69,#537,#1097 y los 18 textpool (4905–4913, 4914–4922), que crecen por nombres/Detalles |

Negativos [P] (el dump no se toca; errores de `BuilderError` en `ev/neg_*.out`):
- `retirar=[3751]` → `retirar: 3751 es uno de los 10 discos estáticos de la balda y no se puede quitar (P2 criterio 2)` (exit 1).
- 13 discos retirados con 12 canciones insertadas → `retirar: 13 disco(s) > 12 canción(es) insertada(s): el tope de P2 es el nº de canciones que se insertan` (exit 1).
- `ediciones_entrada(..., fila 0, ...)` → `ValueError: fila de disco 0 inválida: #69 usa item=0 como casilla vacía`.
- Validación GUI con proyecto real (`MixtapeApp._validar_para_construir`): proyecto válido → `OK`; estático → error criterio 2; 13 retirados → error tope.

Antes/después de la corrección de la fila 0 (mismo paquete, solo `range(0,6000)`→`range(1,6000)`):
la primera prueba dio **372** celdas con item (8 filas del disco en fila 0 se confundían con
casillas vacías por `item=0`) y la verificación lo detectó; tras empezar en la fila 1 da 380 [P].

## 3. Pruebas

- `PKP_ROMFS=… python3.11 run-tests.py -q tests/test_reparto_pack.py` → **4 passed**.
- Suite completa (`run-tests.py -q`): **1110 passed, 6 failed**;
  los 6 fallos **no son de este cambio** y quedan anotados:
  - 3 × `tests/test_mod_try.py`: `Recompia.exe` está **en marcha** desde las 17:04 (proceso
    4212284 de Edu); el propio kit protege `mods/` ante el juego abierto. No se cierra ni toca.
  - 2 × texturas (`test_paridad_k_editarea`, `test_shinificar_regresion`): falta el extra
    `imagecodecs` en el intérprete.
  - 1 × `test_check_repo.py` (luego 2 al reejecutar): `tests/test_mixtapes_biblioteca.py:25`
    tiene una ruta absoluta con letra de unidad. Ese fichero lo está creando **otra tarjeta en
    paralelo** (mtime 17:25), no esta.

## 4. Límites y lo que queda para partida

- **Semántica de #69 sin demostrar [H]**: que el motor use `grupo`=zona, `d`=peso, `item=0`
  se ignore y la renovación diaria; `Drops::Roll` podría seguir leyendo #1227 (no tocada).
  Si en partida la retirada no surte efecto, el paso siguiente es poner a peso 0 el set de
  #1227 del disco retirado (§6 del informe H3, plan A/B con 40–50 tesoros). El disco nuevo
  solo se sabrá obtenible cuando Edu lo vea caer en partida; el agente no lanza el juego (D-021).
- Capacidad de #69: 223 casillas libres / 8 por disco = **27 discos** máximo; el tope real de
  versiones es 25. Si se quisiera más, habría que buscar más casillas o reutilizar grupos.
- **#69 no se toca para #1227**; ni #1097 de estáticos/retirados. Los discos retirados siguen
  teniendo sus filas de #1097/#537/#23 (solo salen del reparto de #69).
- No se ha ejecutado el binario de la GUI (solo compilación y validación de su método); el
  diálogo de retirada es Tk y no se probó con ventana.
- **Colisión de árbol**: `tools/mixtapes/app.py`, `inventario.py` y `construir.py` los están
  tocando a la vez las tarjetas concurrentes `t_5e6ed9ad`/`t_4f482591` (v2 multi-base +
  biblioteca). La primera integración de app.py se perdió al reescribirla ellos a las 17:21 y
  se reaplicó a las 17:28–17:30. Si el revisor mira el diff, esos dos workers también dejan
  cambios ajenos en `inventario.py` (geometría multi-base) y `app.py`.

## 5. Cómo se deshace

Sin commit. Revertir con `git checkout -- pokopia/tables/registry.py tools/mixtapes/inventario.py tools/mixtapes/construir.py tools/mixtapes/app.py` y borrar los nuevos
(`pokopia/reparto.py`, `tools/mixtapes/reparto_pack.py`, `tests/test_reparto_pack.py`,
`informes/t_3226fea5/`). El dump no se ha escrito: la copia aplicada vive en
`workspace/copia_romfs` y el paquete en `workspace/pack12_retira`.

## 6. Evidencia adjunta (workspace → adjuntos de la tarjeta)

`ev/verificacion.json` (17 checks), `ev/verificacion.out`, `ev/validate.out`, `ev/apply_dry.out`,
`ev/try_seco.out`, `ev/doctor.out`, `ev/apply_yes.out`, `ev/build12.log`, `ev/neg_estatico.out`,
`ev/neg_tope.out`, `pack12_retira/construccion.json`, `pack12_retira/mod.toml`,
`proy12_retira.json`. Script reproducible: `informes/t_3226fea5/verificar_reparto.py`.
