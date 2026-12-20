# t_377ee5d4 — Censo de la base 3.0.0 (evidencias y reproducción)

**Fecha:** 19-dic-2026 · **Perfil:** worker · **Tarjeta:** t_377ee5d4

## Dónde está todo

- **Dump (solo lectura, no se escribió nada):** `C:\games\switch2\Recompia-0.25.5\nup_dump\base\romfs`
  - `LD_C0_R.BIN` 281.570.304 B, md5 `13b92e73cb22de116762d9a838a7e4a3`
  - `LI_C0_R.IDX` 412.704 B, md5 `4b20a3165d10e7eb672d527754a5e328`
- **Kit:** `C:\Proyectos\dev\contentreform-kit`, rama `master`, HEAD `ae968ef134e032ae1ef0ecc53443b0119aea2764`; no se tocaron `ESTADO.md` ni `docs/PRUEBAS-DE-EDU.md` (ya estaban modificados).
- **Documento:** `docs/CENSO-3.0.0.md` (copia elaborada en el workspace de la tarjeta y copiada al kit; es el único fichero nuevo en `docs/`).
- **Este directorio:** `informes/t_377ee5d4/` (salidas, CSV, JSON y scripts propios).

## Entorno

- Python 3.14.9 (venv de Hermes), `zlib` 1.3.1.zlib-ng.
- Sin dependencias nuevas; los probes usan solo la librería estándar y módulos del kit.
- No se ejecutó la suite de pruebas del kit; no se hizo commit, push ni release.

## Órdenes ejecutadas

```
export PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs
cd C:/Proyectos/dev/contentreform-kit
python pkp.py info
python pkp.py fdata stat "$PKP_ROMFS"
python pkp.py tex stat "$PKP_ROMFS"
python probe_container.py
python probe_fdata.py
python probe_g1t.py
python probe_text2.py
python probe_misc.py
python probe_container_g1t.py
python probe_unknown_g1t.py
python build_doc.py   (en el workspace; genera CENSO-3.0.0.md; se copió a docs/CENSO-3.0.0.md)
```

`probe_container.py`, `probe_text.py` y `probe_text_geom.py` se ejecutaron desde el workspace de la tarjeta (los scripts tienen las rutas del dump/kit dentro; copiados aquí como evidencia; `probe_text_geom.py` fue la sonda exploratoria que detectó la geometría de 8 B de las descripciones y su salida no se guarda). `build_doc.py` lee los JSON/CSV/salidas de este directorio, reconstruye `CENSO-3.0.0.md` en el workspace y después se copió ese markdown a `docs/CENSO-3.0.0.md`.

## Ficheros de datos

### `fdata-entradas-3.0.0.csv` — 85.189 filas + cabecera

Una fila por entrada de los 31 `.fdata`, en el orden de `fdata.find_fdata` y de `fdata.iter_entries`:

| columna | significado |
|---|---|
| `fichero` | nombre del `.fdata` |
| `indice` | índice de la entrada dentro del `.fdata` (0…) |
| `hash` | `name_hash` en hex (`0x%08x`) |
| `type_ktid` | type ktid en hex (`0x%08x`) |
| `tipo` | nombre de `fdata.type_name()` |
| `offset` | offset de la entrada en el `.fdata` |
| `tamano` | `entry_size` (cabecera 0x30 + metadata + cola comprimida) |
| `comprimido` | `compressed_size` |
| `sin_comprimir` | `uncompressed_size` |
| `flags` | flags de la entrada (todos 4194304 en 3.0.0) |
| `es_comprimido` | 1 si `compressed_size != uncompressed_size`, 0 si crudo |

### `indice-completo-tablas-3.0.0.csv` — 12.897 filas + cabecera

Una fila por entrada del contenedor `LI_C0_R.IDX` / `LD_C0_R.BIN`:

| columna | significado |
|---|---|
| `id` | índice del contenedor (0…12896) |
| `bytes` | `raw_size` (payload sin comprimir) |
| `packed_size` | bytes empaquetados en el `BIN` |
| `flag` | flag de la entrada (0 / 1) |
| `geometria` | geometría declarada por `registry` o `?` si no hay spec |
| `registry` | `si` si `registry.known('3.0.0')` la conoce; `no` si no |
| `kind`, `confidence`, `check` | los del registro cuando hay spec; vacío si no |
| `count_hdr`, `version_hdr` | u32 de +0 y +4 del payload (cabecera de la tabla) |
| `magic` | primeros bytes imprimibles (8) o `hex:` de los primeros 8 B |

> Ojo: la columna `geometria` es la **declarada por el kit** (para #4905–#4913 es incorrecta; la medición real es 64+4000×8+pool@32064, ver `docs/CENSO-3.0.0.md` §4.4). El CSV se genera desde `probe_container.py` con el registro tal cual.

### `no-identificadas-3.0.0.txt` / `no-identificadas-top-bytes-3.0.0.txt`

Listado completo de las 12.869 entradas sin spec del registro (id, bytes raw, bytes packed, flag, magic) y top 100 por bytes.

## Salidas literales

- `pkp-info-out.txt` — `pkp.py info` (salida literal; contiene la geometría declarada de las 18 tablas de texto).
- `fdata-stat-out.txt` — `pkp.py fdata stat`.
- `tex-stat-out.txt` — `pkp.py tex stat`.
- `container-out.txt` — `probe_container.py` completo (incluye las 12.869 no identificadas; 10.580 líneas).
- `fdata-out.txt` — `probe_fdata.py` completo.
- `g1t-out.txt` — `probe_g1t.py`.
- `text-out.txt` — `probe_text.py` con la geometría declarada (se conserva para mostrar el error; sus cifras de descripciones no se usan).
- `text2-out.txt` — `probe_text2.py` con la geometría medida (fuente de §4).
- `misc-out.txt` — `probe_misc.py` (pool 8B global, blobs ≥604 B, grupos de magic).
- `unknown-g1t-out.txt`, `container-g1t-out.txt` — parseo de las 70 entradas GT1G del contenedor y sus formatos/dimensiones.
- `registry-ids-out.txt` — `registry.get(4905..4922, '3.0.0')`: idioma, `pool_start`, `stride`, `count`.

## Resúmenes JSON

`container-summary.json`, `fdata-summary.json`, `g1t-summary.json`, `text2-summary.json`, `misc-summary.json`, `container-g1t-summary.json` (y `text-summary.json` de la primera pasada con geometría declarada). Son los datos que consume `build_doc.py`.

## Trazabilidad de las cifras del documento

Cada tabla de `docs/CENSO-3.0.0.md` lleva una columna `Sello` con `[P: <orden>, 2026-12-19]`; cada cifra de texto lleva su `[P: …]`. Las órdenes son las de la sección anterior y las salidas literales están en este directorio. La ruta local del dump se sustituye por `<romfs>` dentro de los bloques de `docs/` para que `tools/check_repo.py` no vea rutas absolutas en documentación publicable.

## Límites

- No se modificó el dump, ni el save, ni `C:\games\switch2\Recompia-0.25.5\mods\`, ni el estado del juego; no se lanzó el juego.
- No se modificó código de producto del kit: los defectos de medición observados (`registry`/`bases.py` para descripciones y count 255 de #46) se documentan en el informe, no se arreglan. Los únicos ficheros nuevos en el kit son `docs/CENSO-3.0.0.md` y `informes/t_377ee5d4/`.
- No se copiaron textos del juego ni assets: solo cifras, hashes, offsets y magics de 4–8 bytes.
