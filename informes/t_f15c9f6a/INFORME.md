# Fila 10 `MigrateIds` — migración de ids de `Items` en el save visible 3.0.0: demo, motor corregido y banco

**Tarjeta:** `t_f15c9f6a` (`worker`) · **Fecha:** 2026-12-20 · **Repo:** `C:/Proyectos/dev/contentreform-kit`
(HEAD `cc0b8a7`; árbol de trabajo compartido con otras tarjetas, hay cambios ajenos sin commitear, §7).
**Base medida:** 3.0.0 (`LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`,
`LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`).
**Naturaleza:** dump y save **solo lectura**; todas las escrituras de prueba van sobre copias en el
workspace `C:\Users\eduar\AppData\Local\hermes\kanban\boards\pokopia-tools\workspaces\t_f15c9f6a`.
Sin commit, sin push, sin tocar `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md`.
No se ha instalado ni lanzado el juego.

> Sin contenido del juego: solo ids, offsets, tamaños, md5 y textos propios. Los ids de objeto
> 2035/2036 y los de texto 979/606 son números medidos, no cadenas del juego.

---

## 0. Resumen

- **Qué es `MigrateIds`** (Content Patcher 2.9.0, `Pathoschild.ContentPatcher_MigrateIds`): trigger
  action de 8 tipos con formato `<type> [<old id> <new id>]+`; solo corre desde
  `Data/TriggerActions` con `HostOnly: true` y `Trigger: "DayStarted"`. Para `Items`, el original
  migra **todos** los objetos del estado del juego y valida que el id nuevo exista (§1).
- **El kit porta solo `Items`** y solo la region `inventory` del save (130 registros × 5 B), porque
  es el único anclaje medido. **No hay motor de triggers** en el kit: la orden es el CLI explícito
  `pkp save migrate-ids`; los otros 7 tipos, el `catalogue` y todo lo no medido quedan fuera (§5).
- **Medido en 3.0.0**: la region `inventory` está en el payload en `0x479AA2` (4.692.642), 130 × 5 B
  = 650 B (`0x479AA2..0x479D2C`); el fichero `G00/CMNDAT.BIN` real mide 80.894 B (md5
  `90d86e8bfbeb4f0c8cc5d7069772cc1f`, versión `0x02000258`), payload 4.700.837 B, 112 huecos ocupados
  y 108 ids distintos. La tabla de objetos es `#1097` (6.000 filas × 56 B, v3) y los nombres ES
  `#4919` (4.000 filas × 32 B, v2): `+34` de `#1097` es `nameIndex`, y `nameIndex + 3` es el id de
  texto (`2035 → 979`, `2036 → 606`; §2).
- **Demo**: `ejemplos/migrate-ids-3-0-0/mod.toml` (`[[migrate_ids]] type="Items" pairs=[[2035, 2036]]`)
  empaquetado como `.pkmod` mínimo de **721 B** (sha256 `7e9f2168…`; ZIP determinista con solo
  `mod.toml`, sin contenedor: D-020). Sobre copia de `G00`: hueco **13** pasa de id **2035** (52
  unidades) a **2036** (52 unidades, variante 0); el payload cambia **1 byte** de 4.700.837 en
  `0x479AE3`; el fichero recompuesto mide **80.894 B** y md5 pasa de `90d86e8b…` a `01c46c94…`;
  `undo` restaura `90d86e8b…`; reaplicar tras migrar da **0 cambios** y no toca el fichero (§3).
- **Motor corregido (lo que faltaba para el `.pkmod`)**: `pkp save migrate-ids --mod <x>.pkmod`
  caía con `UnicodeDecodeError` porque `cmd_save_migrate_ids` usaba `load_mod()` (solo lee carpeta o
  `mod.toml` suelto) en vez de `Origen` como `save edit-map`. Ahora se lee con `Origen`; 1 test
  nuevo cubre `.pkmod` + base 3.0.0 + variante conservada. **No he añadido** runtime de triggers ni
  migración de nada sin anclaje (§4, §5).
- **Validación en frío**: `mod validate` 0 errores/0 avisos (carpeta y `.pkmod`), `mod apply
  --dry-run` OK sin escritura, `mod try --seco` rc 0; `save migrate-ids` dry-run/`--yes`/idempotencia/
  `undo` OK; `verificar.py` rc 0 antes y después; 12/12 tests de los dos ficheros tocados; suite
  completa **1087 pasan, 57 se saltan, 6 fallan** (los 6 en módulos de otras tarjetas en vuelo, §6).
- **Estado de la fila 10**: capacidad de kit demostrada en frío y lista para el banco; **sigue 🟡**
  hasta que Edu la vea en Recompia y firme (guion en §8 y `GUION-BANCO.md`). No declaro ningún ✅.
- **Límite honesto de la demo**: no hay trigger runtime; el `.pkmod` es el vehículo declarativo de
  la regla, y la migración se ejecuta **antes de lanzar** el juego sobre la copia del save. Lo que
  se ve en Recompia es el resultado de esa escritura en la bolsa (§3, §5, §8).

---

## 1. Qué es `MigrateIds` y qué hace el kit (documentado y medido)

Fuente oficial (consultada el 20-dic-2026, rama `develop` de `Pathoschild/StardewMods`):

- Docs: `ContentPatcher/docs/author-guide/trigger-actions.md` — sección `MigrateIds`
  (`https://github.com/Pathoschild/StardewMods/blob/develop/ContentPatcher/docs/author-guide/trigger-actions.md`).
- Código: `ContentPatcher/Framework/TriggerActions/MigrateIdsAction.cs`
  (`https://github.com/Pathoschild/StardewMods/blob/develop/ContentPatcher/Framework/TriggerActions/MigrateIdsAction.cs`).

Lo que dice el original:

| Aspecto | Content Patcher (original) | Kit Pokopia (`pokopia/mod/migrate_ids.py`) |
|---|---|---|
| Acción | `Pathoschild.ContentPatcher_MigrateIds <tipo> [<old> <new>]+` | `[[migrate_ids]] type = "Items" pairs = [[old, new], …]` (TOML; `docs/MOD-FORMAT.md` §16) |
| Tipos | 8: `Buildings`, `CookingRecipes`, `CraftingRecipes`, `Events`, `FarmAnimals`, `Items`, `Mail`, `Songs` | **solo `Items`**; los otros 7 son error de esquema `migrate_ids.type` |
| Disparo | Solo `Data/TriggerActions`, `HostOnly: true`, `Trigger: "DayStarted"`; si no, error de log | **No hay runtime de triggers**: se ejecuta a mano con `pkp save migrate-ids` sobre una copia |
| Dónde toca | `Items`: `Utility.ForEachItem` (inventarios, cofres, neveras, envío, etc.), id preservado, y referencias indirectas (`archaeologyFound`, `fishCaught`, `giftedItems`, `mineralsFound`, `basicShipped`, `tailoredItems`, estanques) | Solo la region `inventory` del save (130 huecos × 5 B; `u32 id = raw & 0x1FFF` + `u8 count`); bits altos de variante/colocación intactos; sin cascada |
| Validación del id nuevo | `ItemRegistry.ResolveMetadata(newId)`; error si no existe | **No** lo valida contra `#1097`/`#983`; el autor elige un id existente (demo: 2036 verificado contra `#1097` y `#4919`) |
| Colecciones / catálogo | actualiza referencias de colección del jugador | `catalogue` **no** se migra (en 2.0.1a su semántica es inferida; en 3.0.0 no está localizado) |
| Multi-página | n/a | `--page` (por defecto `G00`); la copia `B00` (versión 2.0.1) queda fuera de la demo |

Lectura: la fuente del original está citada arriba; las columnas del kit salen de `migrate_ids.py`,
`save/items.py`, `save/layout.py` y `docs/MOD-FORMAT.md` §16, y de la medición de §2. Conclusión:
el kit implementa **lo que tiene anclaje medido** (`Items`/`inventory`) y declara como límite todo
lo demás, sin inventar.

---

## 2. Medición en 3.0.0 (solo lectura)

Evidencia: `evidencia/00b_original_intacto.txt` (md5 del dump y del save original, intactos),
`evidencia/06a_read_original.json`, `evidencia/06b_read_migrado.json`,
`evidencia/06c_diff_payload.txt`.

- **Save activo**: `C:/games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN`
  — 80.894 B, md5 `90d86e8bfbeb4f0c8cc5d7069772cc1f`, versión `0x02000258` (3.0.0), payload
  4.700.837 B. Inventario: 112 huecos ocupados de 130, 108 ids distintos. La página `B00` del mismo
  save es otra versión (`0x0200017d`, 2.0.1; 68.241 B, md5 `a2928017…`): no es la que se migra.
- **Dónde están los ids de objeto**: en la region `inventory` del `LAYOUT_3_0_0`:
  offset **0x479AA2** (4.692.642), 130 registros, stride **5** (u32 LE `raw` en `+0`, con
  `id = raw & 0x1FFF`; u8 `count` en `+4`), fin `0x479D2C`. La dirección se pide por **papel**
  (`ROLE = "inventory"`), nunca por offset literal (`save/items.py`).
- **Tablas de nombres 3.0.0** (leídas del dump):
  - `#1097`: `count 6000`, stride 56, `version 3` (64 + 6000×56 = 336.064 B); campo `u16 +34` =
    `nameIndex` (offset `NAME_INDEX_OFFSET = 34`).
  - `#4919` (ES): `count 4000`, stride 32, `version 2`; id de texto = `nameIndex + 3`.
  - Medido con `verificar.py --text-ids`: `2035 → 979`, `2036 → 606` (ambos `< 4000`, resuelven).
- **Hueco de la demo**: hueco **13** del `G00`, `id 2035`, `count 52`, `variant 0`; el id **2036** no
  está en ningún hueco de la bolsa (no duplica), existe en `#1097` y tiene texto distinto en `#4919`.

Comandos usados (interprete declarado del kit, ver §6):

```sh
PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
python pkp.py --json save read --save <copia-del-save> --nombres
# y la sonda de estructura: SavePage.open_save(..., "G00") + read_items()
```

---

## 3. Demo: `.pkmod` y resultado visible

**Mod demo:** `ejemplos/migrate-ids-3-0-0/mod.toml` (21 líneas, sin assets ni contenedor;
`game = ["3.0.0"]`, md5 del contenedor 3.0.0). Contenido útil:

```toml
id = "migrate-ids-3-0-0"
version = "0.1.0"
game = ["3.0.0"]
mod_format = 1

[[migrate_ids]]
type = "Items"
pairs = [[2035, 2036]]
```

**Paquete**: `build/t_f15c9f6a/migrate-ids-3-0-0-0.1.0.pkmod` (721 B, sha256
`7e9f2168920af08db4671aaf28cdf418632974f5c5867e920ddad8b1637e9c00`), ZIP determinista con solo
`mod.toml` dentro (`_zip_determinista`; ver `evidencia/00_construccion_pkmod.txt`). No lleva
`LD_C0_R.BIN`/`LI_C0_R.IDX` (D-020) y `build/` está ignorado por git: no es un asset del repo.

**Caso**: copia limpia de `G00/CMNDAT.BIN` (md5 `90d86e8b…`) en el workspace; se aplica el `.pkmod`
con `--mod <pkmod> --save <copia>`; antes el hueco 13 es 2035, después es 2036.

| Comprobación | Antes | Después | Evidencia |
|---|---|---|---|
| `md5` del `CMNDAT.BIN` de la copia | `90d86e8bfbeb4f0c8cc5d7069772cc1f` | `01c46c94e61e3810d9268f1d1102c195` | `04a_md5_antes.txt`, `05_save_migrate_yes.json` |
| Tamaño del fichero | 80.894 B | 80.894 B | `06c_diff_payload.txt` (mismo tamaño; `file_diff 24330` por recompresión zlib) |
| Payload | 4.700.837 B | 4.700.837 B | `06c_diff_payload.txt` |
| Offsets de payload distintos | — | **1** byte: `0x479AE3` (4.692.707) | `05_save_migrate_yes.json`, `06c_diff_payload.txt` |
| Bytes en el hueco 13 (`+0..+4`) | `f3 07 00 00 34` (id 2035, count 52) | `f4 07 00 00 34` (id 2036, count 52) | `06c_diff_payload.txt` |
| Hueco 13 (`id`, `count`, `variant`) | `2035`, `52`, `0` | `2036`, `52`, `0` | `06a`/`06b_read_*.json`, `verificar.py` rc 0 |
| Huecos ocupados / total | 112 / 130 | 112 / 130 | `06a`/`06b_read_*.json` |
| Texto de nombres `#4919` del id | 979 (2035) | 606 (2036) | `06a`/`06b_read_*.json` (`--text-ids`) |
| Reaplicar el mismo `.pkmod` | — | `changed_slots 0`, `wrote false`, `payload_diff 0`, `md5` igual | `07_idempotencia.json` |
| `pkp save undo <backup> --yes` | — | `restored true`, md5 vuelve a `90d86e8b…` | `08_undo.json`, `08b_md5_despues_undo.txt` |

- **Dry-run** (`04_save_migrate_dryrun.json`): `wrote false`, `changed_slots 1`, `changes` =
  `[{slot 13, old 2035, new 2036, count 52, variant 0}]`, `payload_diff 1`, `payload_offsets
  [4692707]`, `roundtrip_ok true`; el fichero no se toca (`04a` sigue `90d86e8b…`).
- **Escritura** (`05_save_migrate_yes.json`): `wrote true`, `roundtrip_ok true`, backup en
  `<workspace>/backups/…-G00-CMNDAT.BIN` con manifiesto; `md5_after 01c46c94…`.
- **Por qué el md5 cambia aunque el payload cambie 1 byte**: el escritor recompone el flujo zlib del
  fichero (nivel 1, `memLevel` 8; nota `07_idempotencia.json`: «flujo del juego reproducible con
  zlib nivel 1 memLevel 8: si»). El fichero recompuesto **mide lo mismo** (80.894 B) pero 24.330 B
  difieren a nivel de stream; la identidad de contenido se comprueba en el payload decodificado
  (`roundtrip_ok true`, 1 B de diferencia) y en la estructura del save (`verificar.py`).
  Esta recompresión es la parte que el banco valida al cargar la copia en Recompia (§8).
- **Comprobación independiente**: `informes/t_f15c9f6a/verificar.py --save <copia> --id 2036
  --count 52 --text-ids` → rc 0 (y con `--id 2035` sobre la copia original → rc 0). Evidencia
  `06a_read_original.json` / `06b_read_migrado.json`.
- **Copia de la que salen las cifras**: `save-copia-después.bin` es el `CMNDAT.BIN` tras el `--yes`
  (md5 `01c46c94…`); el original del emulador no se ha tocado (`00b_original_intacto.txt`: md5
  `90d86e8b…`, mtime 2026-12-19 22:45:49).
- **Qué se verá en Recompia** (previsto, no observado por mí): al abrir la partida de la copia
  migrada, en la **bolsa**, el **hueco 13** mostrará el objeto cuyo id es **2036** —icono y nombre
  de la fila 2036 de `#1097` → `nameIndex 34 →` texto **606** de `#4919`— en lugar del objeto 2035
  (texto 979), con la misma cantidad 52. Los demás huecos no cambian. La firma de Edu es lo que
  confirmará o rechazará esto (§8).

---

## 4. Motor: lo que faltaba y lo que he cambiado

Lo que la tarjeta pedía medir: «si hace falta más motor del que hay, implementarlo y decirlo con la
cifra».

- **Fallo real encontrado y corregido (1 fichero, 2 líneas de lógica)**: `cmd_save_migrate_ids`
  (`pokopia/cli.py:1235`) hacía `mod = load_mod(args.mod)`. Con un `.pkmod` (ZIP), `load_mod` lo
  lee como texto UTF-8 y revienta con `UnicodeDecodeError` (el help del subcomando ya decía que
  `--mod` acepta «carpeta de mod o .pkmod»). Se sustituye por `with Origen(args.mod) as origen:
  mod = origen.leer_manifest()`, el mismo lector que usa `cmd_save_edit_map`. Ahora el help, la
  documentación y el código coinciden.
- **Test nuevo (1)**: `test_cli_migra_desde_pkmod_en_save_3_0_0` en
  `tests/test_paridad_j_migrate_ids.py` (51 líneas): save sintético 3.0.0, `.pkmod` con solo
  `mod.toml`, dry-run (`changed_slots 2`, sin escribir), `--yes`, relee ids 2036 en los huecos 0
  (count 52) y 5, conserva la variante `0x1A2000` del hueco 5 y deja el hueco 3 en 7, y `undo`
  restaura el md5.
- **Doc viva tocada (1)**: `docs/MOD-FORMAT.md` §16: la region medida en los dos layouts
  (`0x46ECEA` 2.0.1a / `0x479AA2` 3.0.0), `--mod` acepta `.pkmod` y qué es un `.pkmod` solo-save,
  campos `--json` actuales, y puntero a esta demo.
- **Docstring + mensaje de error (2 líneas)** en `pokopia/mod/migrate_ids.py`: de «layout 2.0.1» a
  «layouts 2.0.1a/3.0.0»; no cambia ningún comportamiento.
- **Cifra de lo NO añadido**: **0** runtime de triggers, **0** tipos nuevos, **0** regiones nuevas,
  **0** cambios en el formato de `migrate_ids`, **0** validaciones nuevas de ids nuevos. Lo que no
  tiene anclaje medido no se ha inventado (§5).

---

## 5. Límites y lo que no se ha verificado

1. **Sin trigger runtime**: el kit no tiene `DayStarted`/`HostOnly` ni un evaluador de
   `Data/TriggerActions`. `MigrateIds` es una orden explícita de CLI sobre una copia; no se dispara
   al abrir el juego. El `.pkmod` demo **no** se instala en `mods/` de Recompia y no se ha medido
   qué haría Modtopia con un `.pkmod` que solo lleva `mod.toml` (suposición: lo ignora; no medido).
2. **Solo `Items` y solo la region `inventory`**: no se migran `catalogue`, colecciones, recetas,
   eventos, correo, canciones, edificios ni animales (los 7 tipos restantes se rechazan en
   `migrate_ids.type`; simplemente no hay anclaje medido en Pokopia). En 3.0.0 el `catalogue` está
   listado como «sin localizar» en `save/layout.py`.
3. **Solo `G00` en la demo**: el save real tiene también `B00` (2.0.1, versión `0x0200017d`, md5
   `a29280175166f6666effe9b5994b9241`), que no se toca; el comando acepta `--page B00` (layout
   2.0.1a), pero no se ha ejercitado en esta tarjeta.
4. **El id nuevo no se valida contra `#1097`**: el parser acepta `1..0x1FFF`; el autor debe elegir un
   id que exista. En la demo 2036 existe en `#1097` (6.000 filas) y su `nameIndex+3=606` resuelve en
   `#4919` (4.000 filas); verificado con `verificar.py --text-ids`, no por el esquema.
5. **Un reinicio con cascada no existe** (`pairs=[[A,B],[B,C]]` no encadena; el original de CP usa
   un diccionario id→id y tampoco cascada en la misma pasada). No hay migración de bits altos de
   variante/colocación: se conservan tal cual (test sintético, hueco 5 con `0x1A2000`).
6. **Firma del fichero recompuesto**: la copia migrada tiene el mismo tamaño que la original y
   `roundtrip_ok true`, pero el stream zlib no es idéntico byte a byte (`stream_identical false`,
   `file_diff 24330`). Falta que Recompia 3.0.0 cargue esa copia: es exactamente lo que firma el
   banco (§8).
7. **`pkp mod apply --dry-run` no menciona `migrate_ids`** en sus `notes` (dice «ningún parche
   activo tras evaluar when»). No lo he tocado porque `apply.py` está en vuelo por otra tarjeta;
   `save migrate-ids` sí es explícito y es la vía de la demo.
8. **`pkp mod try --seco`** valida e imprime «compilaria: build/pkmod/…pkmod», pero un mod
   solo-save no se compila (`compilar` no tiene payload que generar; por diseño el `.pkmod` mínimo
   se hace con ZIP determinista, ver §19 de `docs/MOD-FORMAT.md`). No he cambiado el flujo de `try`.
9. **Sin ✅**: la fila 10 queda 🟡 hasta la observación de Edu en Recompia; `docs/PRUEBAS-DE-EDU.md`
   no se ha tocado.

---

## 6. Validación en frío y suite

Todos los comandos con el intérprete declarado del kit (`C:/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe`,
`python 3.11.15`, `zlib 1.3.2`; el mismo que imprime `run-tests.py` en `09_suite_completa.txt`).
`PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`.

| Prueba | Resultado | Evidencia |
|---|---|---|
| `pkp mod validate build/t_f15c9f6a/migrate-ids-3-0-0-0.1.0.pkmod --container $PKP_ROMFS` | **0 errores, 0 avisos**, rc 0 | `01_validate_pkmod.txt` |
| `pkp mod validate ejemplos/migrate-ids-3-0-0 --container $PKP_ROMFS` | **0 errores, 0 avisos**, rc 0 | `01b_validate_carpeta.txt` |
| `pkp --json mod apply --mod ejemplos/migrate-ids-3-0-0` | rc 0, `dry_run true`, `written false`, `ok true`, `md5` iguales | `02_apply_dryrun.json` |
| `pkp mod try ejemplos/migrate-ids-3-0-0 --seco` | rc 0, valida 3.0.0, «no se escribe nada» | `03_try_seco.txt` |
| `pkp --json save migrate-ids --mod <pkmod> --save <copia>` (dry-run) | rc 0, `changed_slots 1`, `payload_diff 1`, `roundtrip_ok true` | `04_save_migrate_dryrun.json` |
| `… --yes` | rc 0, `wrote true`, `changes` 1 hueco, backup + manifiesto | `05_save_migrate_yes.json` |
| Reaplicar tras `--yes` | rc 0, `changed_slots 0`, `unchanged true`, `payload_diff 0` | `07_idempotencia.json` |
| `pkp --json save undo <backup> --yes` | rc 0, `restored true`, md5 `90d86e8b…` | `08_undo.json` |
| `verificar.py` original / migrado | rc 0 / rc 0 | `06a_read_original.json`, `06b_read_migrado.json` |
| `pytest tests/test_paridad_j_migrate_ids.py tests/test_save_layout_3_0_0.py` | **12 passed** (2,76 s) | `10_pytest_dirigido.txt` |
| `run-tests.py -q` (suite completa) | **1087 passed, 57 skipped, 6 failed** (232,27 s) | `09_suite_completa.txt` |
| `tools/check_repo.py` | rc 0 con **7 problemas**, todos en `tests/test_mixtapes_dump.py` (otra tarjeta); ninguno en mis ficheros | salida abajo |

Los **6 fallos de la suite** están en rutas de otras tarjetas en vuelo del árbol compartido y no
tocan `migrate_ids` ni `save migrate-ids`:

- `tests/test_g1t.py::test_tiled_size_con_relleno_y_sin_el` (`pokopia/g1t.py`, ajeno);
- `tests/test_paridad_k_editarea.py::test_bc6h_con_helper_se_edita_y_relee` (helper BC6H, ajeno);
- 4 en `tests/test_shinificar_regresion.py` (`tools/modelos/shinificar.py`, ajeno).

Comparación con la cifra del informe de la tarjeta 4 (`informes/t_739db6cb/INFORME.md`, mismo árbol
poco antes): 1069 pasan / 57 saltan / 8 fallan → ahora **1087 / 57 / 6**; +1 test es el mío
(`test_cli_migra_desde_pkmod_en_save_3_0_0`), los otros +17 y los 2 fallos resueltos son cambios en
vuelo de otras tarjetas entre ambas ejecuciones; no he tocado sus ficheros ni debilitado tests.
`check_repo.py` (rc 0) sigue listando 7 rutas absolutas en `tests/test_mixtapes_dump.py` de otra
tarjeta; mis ficheros no aparecen.

---

## 7. Árbol compartido y ficheros de esta tarjeta

`git status --short` del repo incluye cambios sin commitear de otras tarjetas en
`pokopia/mod/{apply,compile_payload,load,when,area_edit,overlay,manifest}.py`,
`pokopia/{fdata,g1t,textures_bc6h,rdb}.py`, `pokopia/save/mapgrid.py`, `tools/…`, `tests/…`,
`docs/MOD-FORMAT.md` (ya modificado por la tarjeta 4) y `informes/t_{308c246b,65aa4734,739db6cb,e2e9b03f,eac0e123,edf6ef56}/`.
Nada de eso se ha revertido ni tocado.

Ficheros **de esta tarjeta** (para el revisor):

| Fichero | Estado | Detalle |
|---|---|---|
| `pokopia/cli.py` | mod, 2 líneas de lógica (+comentario) en `cmd_save_migrate_ids` (:1235) | `Origen` en vez de `load_mod` para leer `.pkmod`; el resto del diff del fichero es de otras tarjetas |
| `pokopia/mod/migrate_ids.py` | mod, docstring + mensaje de error | dice 3.0.0 y los dos offsets medidos; comportamiento igual |
| `tests/test_paridad_j_migrate_ids.py` | mod, +51 líneas | 1 test nuevo `.pkmod` + 3.0.0 + variante conservada; 12 tests con `test_save_layout_3_0_0.py` |
| `docs/MOD-FORMAT.md` | mod, §16 (12 líneas) | 3.0.0, `.pkmod` aceptado, demo y límites; conviven cambios de la tarjeta 4 |
| `ejemplos/migrate-ids-3-0-0/mod.toml` | **nuevo**, 21 líneas | demo declarativa, sin assets ni contenido |
| `informes/t_f15c9f6a/INFORME.md` | **nuevo** | este informe |
| `informes/t_f15c9f6a/GUION-BANCO.md` | **nuevo** | guion breve para Edu/banco |
| `informes/t_f15c9f6a/verificar.py` | **nuevo** | comprobación independiente (ids, count, variant, md5, text ids; sin nombres) |
| `informes/t_f15c9f6a/evidencia/*` | **nuevo** | 17 salidas literales listadas en §1-§6 |
| `build/t_f15c9f6a/migrate-ids-3-0-0-0.1.0.pkmod` | **generado**, gitignored | 721 B, sha256 `7e9f2168…`; no es asset del repo |

No se ha escrito en el dump (`C:/games/switch2/Recompia-0.25.5/nup_dump/...`) ni en el save original
(md5 y mtime comprobados en `00b_original_intacto.txt`), ni en `ESTADO.md`, `PRUEBAS-DE-EDU.md`,
`LECCIONES.md`, `CANON.md`. No hay commit ni push.

---

## 8. Qué se ve, dónde y cómo firmar (resumen; guion en `GUION-BANCO.md`)

- **Dónde**: Recompia 0.25.5, base 3.0.0, con el save activo `G00` (cuenta
  `020000000000000070636552484e4341`). El fichero del save no se toca: se trabaja sobre una copia.
- **Qué hacer**: (1) copiar el save a una copia de trabajo; (2) aplicar el `.pkmod` demo a la copia
  con `pkp save migrate-ids --mod <pkmod> --save <copia> --yes` (o copiar la copia ya migrada,
  `save-copia-después.bin` del workspace, md5 `01c46c94e61e3810d9268f1d1102c195`, encima del
  `CMNDAT.BIN` de la copia); (3) **lanzar
  Recompia** (lo hace el asistente/Edu; yo no lo he lanzado) y abrir la partida; (4) mirar la
  **bolsa**: hueco **13** debe mostrar el objeto de id **2036** (su icono y su nombre de `#1097`
  fila 2036 → `#4919` texto 606), cantidad **52**, en lugar del objeto 2035 (texto 979). El resto
  de huecos, igual. (5) Captura de la bolsa + fecha en `docs/PRUEBAS-DE-EDU.md` (lo hace el
  asistente/Edu; no lo he tocado). (6) Revertir: `pkp save undo <backup> --yes` o copiar de nuevo
  el `CMNDAT.BIN` original (md5 `90d86e8bfbeb4f0c8cc5d7069772cc1f`); cerrar el juego antes de
  cambiar el fichero (no hay autoguardado fiable: gate humano).
- **Cómo firmar**: en la fila 10 de la tabla de filas / `docs/PRUEBAS-DE-EDU.md`, con fecha y la
  frase de Edu del tipo «en Recompia 3.0.0 la bolsa muestra el objeto 2036 en el hueco 13 con
  cantidad 52; el 2035 ya no está», más el log de `save read --nombres` o la captura. Mientras no
  exista esa firma, la fila sigue 🟡; este informe no declara ✅.
- **Si Recompia rechaza la copia recompuesta** (no esperado: mismo tamaño, `roundtrip_ok true`), la
  vuelta atrás es copiar el `CMNDAT.BIN` original; dímelo y se prueba con la copia escrita por
  `--level/--memlevel` del fichero original o se replantea el caso.

---

## 9. Créditos y licencias

- `MigrateIds`: semántica y validaciones de Content Patcher 2.9.0 (Pathoschild, MIT), leída en
  `Pathoschild/StardewMods` (`develop`, 20-dic-2026): `docs/author-guide/trigger-actions.md` y
  `ContentPatcher/Framework/TriggerActions/MigrateIdsAction.cs`. No se ha copiado código del
  original; se cita la fuente de la semántica.
- Lectura de `save/items.py` y `save/layout.py` del kit: `LAYOUT_3_0_0` y `#1097/#4919` medidos en
  `informes/t_739db6cb` y `docs/SPEC-NAMES.md`/`docs/ARQUITECTURA-KIT.md` del propio proyecto.
- El kit es GPL-3.0-or-later; la documentación y los informes, según `docs/NORMA-CONTENIDO-Y-PUBLICACION.md`.
