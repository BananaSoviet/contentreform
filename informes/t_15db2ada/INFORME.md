# t_15db2ada — Criterio 5 «sin límite y sin partir»: capacidad real del banco `0x3a160928` y vía sin tope

Fecha: 20-dic-2026 · Perfil: worker · Workspace: `C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_15db2ada`
Dump (solo lectura): `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs` · Copia de trabajo de los derivados: `C:/Proyectos/dev/contentreform-kit/build/t_15db2ada-demo/` (ignorado por git; nada del juego en el repo).

Sello: `[P]` probado con salida de comando (fichero de evidencia que se cita), `[I]` inferencia, `[NP]` no probado.

## Resumen para Edu

1. **El hueco del banco no era «56 B = 2 pistas»** [P]. Con el tamaño real que mide `fdata.chunked_size`: a nivel 6 el payload actual (121.520 B, 145 streams) ocupa **19.180 B = la ranura entera → hueco 0**; a nivel 9 ocupa 18.648 → **532 B**, y con los streams del donante `0x0EF35FB0` caben **17 pistas nuevas** (la 18 ya no). No hay ningún otro banco que resuelva el problema: de 430 srsa del `.fdata`, sólo 6 casan al 100% con un srst y su hueco a nivel 9 suma **1.762 B** [P].
2. **La vía sin tope está abierta e implementada**: `fdata.inject(route="grow")` amplía la ranura del banco y desplaza en bloque las **29 entradas (77 MB)** que tiene detrás en el `.fdata`; `pokopia.rdb.derivar_root_rdb` apunta en `root.rdb` la entrada ampliada (`entry_off`), el srst que crece y el `fdata_offset` de cada una de las 29 movidas [P].
3. **Demo en frío con 30 pistas** (10 discos × 3 versiones; antes el techo era 25 y en la práctica 17): pack + `.pkmod` de 2.006.366.695 B; **40/40 invariantes**, `validate` **OK (0 errores, 0 avisos)**, `apply --dry-run` **OK**, `try --seco` **OK**, `doctor` **sano** [P].
4. **Tope real ahora**: las filas libres de `#23` (558, una por pista) y los ordinales libres de `#537` (141 discos) → **141 discos × 3 = 423 pistas** por pack; duración u16 de `#23` = 65.535 s por pista; el srst tiene cupo para 51 h de música nueva a ritmo del builder (límite u32 de 4 GiB, hoy 3,35 GB libres) [P].
5. **Criterio 5**: la limitación era del hueco de una ranura, no de ContentReForm: el kit ahora escribe la estructura que el juego ya usa (un `.fdata` más grande y un `root.rdb` con los desplazamientos apuntados). **No queda deuda abierta de ContentReForm por esta causa**; lo que queda es la prueba en pantalla de Edu (`[NP]`: no se ha lanzado el juego, D-021).

## 1. Encargo

Criterio 5 de `SPEC-MOD-DISCOS-P2.md`: «sin limite y sin partir». El censo H0 (`informes/t_edf6ef56`) decía «banco `0x3a160928` con 56 B libres = 2 pistas más». Había que medir la capacidad real y abrir la vía para que el builder GBSound Mixtapes no recorte canciones ni discos.

## 2. Mediciones (dump 3.0.0, en solo lectura)

### 2.1 El banco y su ranura — `evidencia/00_capacidad.txt`, `01_curva_banco.txt`

| Dato | Valor | Sello |
|---|---|---|
| Entradas del `.fdata` `0x05d525ae.fdata` (918.225.824 B) | 21.930 | [P] |
| Banco `0x3a160928` | índice 21.900, offset `0x32217790` (841.054.096), srsa | [P] |
| Payload / streams / chunks / audio_id | 121.520 B / 145 / 312 / `0x3CDC3E84` | [P] |
| Ranura `compressed_size` / `entry_size` | **19.180 B** / 19.236 B | [P] |
| Payload comprimido nivel 6 / nivel 9 | 19.180 (hueco **0**) / 18.648 (hueco **+532**) | [P] |
| Entradas detrás del banco | **29** (77.152.480 B); el fichero acaba en la última, cola 0 | [P] |
| Relleno de alineación entre el banco y la siguiente entrada | 12 B (se consumen en el grow; quedan 3) | [P] |
| 430 srsa en el `.fdata`: con hueco nivel 6 / nivel 9 | 0 / 427 (suma 73.160 B) | [P] |
| Bancos que casan 100% con un srst (6 de los 430) | `0x38602648` 1057 B · `0x3a160928` 532 B · `0x0a00e0e7` 65 B · `0x1e474a88` 31 B · `0xb02fe669` 75 B · `0x3350c568` 2 B → **1.762 B en total** | [P] |
| Otros `.fdata` con srsa en `KIDS_PLATFORM_OUNCE` | ninguno (el audio vive sólo en `0x05d525ae.fdata`) | [P] |

Leído en `02_bancos_srst.txt`: los 6 srst de `data/` y sus bancos (145/145, 220/220, 83/83, 22/22, 16/16, 3/3 ids en común).

### 2.2 La curva sin ampliar: por qué «25» no era «17» — `01_curva_banco.txt`, `04_curva_grow_srst.txt`

Clonando el par cfg+sound del donante externo `0x0EF35FB0` al final del payload del banco y midiendo `fdata.chunked_size` (el formato real: chunks de `0x4000` comprimidos con zlib y alineados a 128 B):

| N | crudo | nivel 9 | exceso vs ranura 19.180 |
|---|---|---|---|
| 0 | 121.520 | 18.648 | +532 |
| 17 | 128.048 | 19.180 | 0 (justo cabe) |
| 18 | 128.432 | 19.204 | −24 |
| 25 | 131.120 | 19.398 | −218 |
| 30 | 133.040 | 19.709 | −529 |
| 120 | 167.600 | 22.159 | −2.979 |
| 240 | 213.680 | 25.452 | −6.272 |
| 423 | 283.952 | 30.454 | −11.274 |
| 800 | 428.720 | 40.835 | −21.655 |

- El «25 pistas» del builder (`t_eac0e123`, «cset 19.061») no se reproduce con el formato real: a nivel 9 el andamiaje de chunks suma ~90 B y la suma de zlib desnudo por chunk da 19.306, no 19.061 [P]. Con lo que mide el formato, **el tope sin ampliar es 17** (y 0 a nivel 6). El código ya no usa el número para limitar: lo declara sólo como referencia (`inventario.MAX_VERSIONES`) [P].
- Con `route="grow"` el banco no tiene tope estructural: cada stream añade ~180 B de payload (`raw` crece 384 B/stream, el comprimido ~15–27 B/stream; ver tabla). Para 423 streams la ranura pasa a 30.510 B y el `.fdata` crece 11.276 B [P].

### 2.3 El srst `0x272c6efb`: cupo — `04_curva_grow_srst.txt`, `05_invariantes.txt`

| Dato | Valor | Sello |
|---|---|---|
| Fichero / payload / pistas | 946.606.936 B / 946.606.880 B / 145 | [P] |
| Duración total / ritmo del vanilla | 11.229,7 s (3,12 h) / 84.294 B/s (674 kbps) | [P] |
| Tope duro: `size_in_container` es u32 → 4.294.967.295 B | libre **3.348.360.359 B (3,35 GB)** | [P] |
| Ritmo de las pistas del builder (demo: 30 pistas de 2 s) | **18.184 B/s (145,5 kbps)** | [P] |
| Cupo al ritmo del builder | **51,1 h de audio** (3,35 GB); con 423 pistas → media ≤ 7,2 min | [P] |
| Nº de pistas en el srst | no hay campo de cuenta (cadena de chunks; `payload_size` es u64) | [I] |

### 2.4 Topes reales de un pack (medido con `inventario.capacidad()`)

| Recurso | Libres en 3.0.0 | Sello |
|---|---|---|
| Filas de `#1097` (una por disco) | 1.822 | [P] |
| Ordinales de `#537` (uno por disco) | **141** (de 201) | [P] |
| Filas de `#23` (una por pista) | 558 (de 1.001) | [P] |
| `nameIndex` (nombre+Detalle en 9 idiomas) | 1.417 | [P] |
| `cue_id` usados en `#23` | 372 | [P] |
| **Tope de pistas por pack** | **423** = 141 discos × 3 versiones | [P] |
| Duración por pista (`dur_s` u16 de `#23`) | 65.535 s | [P] |
| Tope del srst | 51,1 h de música nueva | [P] |
| Banco `0x3a160928` | **sin tope** (`route="grow"`) | [P] demo |

Nota de alcance: subir de 423 pistas exigiría más ordinales de `#537` (tabla con 201 filas; no es trabajo de esta tarjeta).

## 3. La vía implementada (kit)

- **`pokopia/fdata.py`**
  - `blob_minimo(payload)` → `(nivel, blob, estrategia)` mínimo sobre niveles 6 y 9 (lo mismo que elige `slot_blob`/`grow_slot`). Decide si cabe en la ranura.
  - `GrowResult` + `grow_slot(...)` + `inject(..., route="grow")`: la entrada **no se mueve**; su `entry_size`/`compressed_size` crecen hasta el blob mínimo; las entradas de detrás se copian tal cual a `+desplazamiento` (múltiplo de 16); `desplazadas` devuelve `(name_hash, offset_antes, offset_despues)`; crc32 de metadatos al día; escribe `.tmp` + `os.replace`; relee y comprueba count, offsets, forma y payloads.
  - `cli.py`: `pkp fdata inject --route grow`.
- **`pokopia/rdb.py`** (nuevo): lector de `root.rdb` (`Entrada`, `leer`) y **`derivar_root_rdb(origen, destino, bancos=, srsts=, desplazamientos=, fdata_index=)`**: comprueba cada `(antes, después)` contra el fichero, escribe sólo los campos pedidos, garantiza que no cambia ningún otro byte (comparación byte a byte) ni el tamaño, y relee.
  - Para un `route="grow"`: `bancos={BANCO: {"file_size": (…), "entry_off": (19236, 19709)}}` + `desplazamientos={hash: (off, off+delta)}` (29) + `srsts={SRST: {"file_size": …, "size_in_container": …}}`.
- **`tools/h0/construir_guion_h0.py`**: inyecta con la ruta automática (`slot` si cabe, `grow` si no) y su `root_rdb_derivado` pasa a ser un envoltorio de `pokopia.rdb.derivar_root_rdb` (menos código duplicado, soporta `entry_off` y `desplazamientos`).
- **`tools/mixtapes/construir.py`**: cae el tope `total_versiones > MAX_VERSIONES` (queda un aviso informativo); la inyección elige `slot`/`grow` midiendo el blob mínimo; `root.rdb` con `entry_off` y los 29 `fdata_offset`; guarda del tope u32 del srst (4 GiB) antes de escribir el rdb; el `why` del overlay dice la ruta usada.
- **`tools/mixtapes/inventario.py`**: `MAX_VERSIONES` documentado como «ranura sin ampliar»; `capacidad()` da `pistas_max_por_filas_23: 558` y `pistas_ranura_sin_ampliar: 25`.
- **`tools/mixtapes/app.py`**: fuera `MAX_TOTAL`; el tope que enseña/valida sale de `capacidad()["filas_libres_23"]`.
- **`tools/mixtapes/README.md`** y **`docs/GUION-BUILDER-MIXTAPES-1.0.md`**: texto de límites al día.
- Tests nuevos: `tests/test_fdata_grow.py` (6) y `tests/test_rdb_derivar.py` (7); todos sintéticos.

## 4. Demo en frío 30 pistas — `03_demo_construir.txt`, `construccion-demo.json`

Proyecto: 10 discos «♪Disco NN sin tope♪» × 3 versiones de 2 s (tonos WAV PCM16 48 kHz estéreo) = **30 pistas**; apariencias `3674..3683`; `mod_id=gbsound-grow-demo`. Construcción: **70,9 s** [P].

| Salida | Valor | Sello |
|---|---|---|
| `inject` del banco | **route grow**; `entry_size` 19.236 → 19.709; `compressed_size` 19.180 → **19.653** (+473); **desplazamiento 464 B**; 29 entradas desplazadas | [P] |
| `.fdata` derivado | 918.225.824 → **918.226.288 B** (+464) | [P] |
| Banco derivado | 121.520 → 133.040 B; streams 145 → **175**; chunks 312 → **372** | [P] |
| srst derivado | 946.606.936 → 947.697.976 B; pistas 145 → **175**; +1.091.040 B / 60 s = 18.184 B/s | [P] |
| `root.rdb` derivado | 6.156.592 B (igual); **33 campos** en 33 entradas (2 banco + 2 srst + 29 `fdata_offset`); **68 bytes** distintos | [P] |
| `mod.toml` | 133.761 B, sha256 `c8e2ce04…` | [P] |
| `.pkmod` | **2.006.366.695 B**, sha256 `d2dde907973976138bdc53911a7cb401c3fdc3f5276f87845cc81633ea011d4b` | [P] |

## 5. Invariantes comprobadas — `05_invariantes.txt` (40/40 PASS)

- `.fdata`: mismas 21.930 entradas; todo lo anterior al banco (índice 21.900) **byte a byte igual**; el banco **no se mueve** (`0x32217790`); la siguiente entrada empieza en `align16(fin)`; las 29 de detrás, mismo `name_hash`/`entry_size` a **+464 B**; los bytes desde el fin del banco hasta EOF idénticos desplazados; el bloque de audio del `.fdata` que va detrás (77 MB) se copia sin recomprimir.
- `root.rdb`: **las 21.930 entradas del bundle 6** tienen `fdata_offset` = offset real en el `.fdata` derivado, `entry_off` = `entry_size` y `file_size` = `uncompressed_size`; la del banco, `file_size` 121.520 → 133.040 y `entry_off` 19.236 → 19.709; la del srst, `file_size` 946.606.880 → 947.697.920 y `size_in_container` 946.606.936 → 947.697.976; cambian `fdata_offset` **exactamente** las 29 movidas; 64.986 de 65.017 entradas idénticas campo a campo.
- srst: 175 pistas, las 145 vanilla con sus `sound_id` y sus datos concatenados **byte a byte** iguales; los `sound_id` nuevos = los `cue_id` de `#23`.

## 6. Validación fría — `06_validate_apply_try.txt`, `07_compile_pkmod.txt`, `08_doctor_pkmod.txt`

| Comando | Resultado | Sello |
|---|---|---|
| `pkp.py mod validate <pack> --container romfs` | `resultado: OK (0 errores, 0 avisos)` (50 ediciones de bytes, 440 de texto, 3 ficheros de overlay) | [P] |
| `pkp.py mod apply <pack> --dry-run --container romfs` | `resultado: OK` · `dry-run: no se ha escrito nada` | [P] |
| `pkp.py mod try <pack> --seco --container romfs --recompia <inst>`. | `[seco] validado: gbsound-grow-demo@0.1.0 base 3.0.0…` | [P] |
| `pkp.py mod compile <pack> …` | `.pkmod` 2.006.366.695 B, sha256 `d2dde907…` | [P] |
| `pkp.py mod validate <pkmod> --container romfs` | `OK (0 errores, 0 avisos)` (5 ficheros de overlay) | [P] |
| `pkp.py mod doctor <pkmod> --dump romfs` | `resultado: sano (0 fallo(s), 0 aviso(s))` | [P] |
| `pytest -q tests/test_fdata_grow.py tests/test_rdb_derivar.py tests/test_fdata_write.py tests/test_fdata.py` | 48 pasan, 2 saltan | [P] |
| `pytest -q tests/test_h0_no_dano.py tests/test_h0_nombres_descripciones.py tests/test_banco_lote_3_0_0_no_dano.py` | 11 pasan, 29 saltan | [P] |
| `pytest -q tests` (suite entera del kit) | 1022 pasan, 122 saltan, **6 fallan en tests ajenos a esta tarjeta** (`test_g1t.py`, `test_paridad_k_editarea.py` (bc6h) y 4 de `test_shinificar_regresion.py`: ficheros con cambios sin commitear de otras tarjetas; ninguno toca `fdata`/`rdb`/`h0`/`mixtapes`) | [P] |

## 7. Límites [NP] y lo que tiene que mirar Edu

- **[NP] Arranque en el juego**: no se ha lanzado Recompia/juego (D-021 y «no lanzar juego» en esta tarjeta). Todos los demás usos de esta vía (banco en su sitio + `root.rdb` con los dos tamaños) estaban probados en la ruta `slot`; **el caso nuevo es un `.fdata` con el banco crecido y las 29 entradas de detrás a +464 B** y un srst con 30 pistas más, todo apuntado en `root.rdb`. Qué mirar: (1) abre un disco nuevo y reproduce una de sus versiones; (2) que los 58 discos vanilla suenan (dos de ellos usan los bancos de detrás que se han desplazado: `0x1e474a88` y `0xb02fe669`/`0x38602648` — sí, `0x38602648` es uno de los bancos vanilla de más de 200 streams); (3) que no cuelga la música de menús/eventos (bancos con stream en `0x05d525ae.fdata` que van detrás del 21.900).
- **[NP] Campo opaco de la cola `External` (0x0C01) de los 6 srst en `root.rdb`**: el valor a `-11` (`0x3460B648` para `0x272c6efb`) no es offset de ninguna entrada del `.fdata` ni está alineado a 16; se deja igual que en el dump (H0 tampoco lo tocaba). Si en el arranque hubiera un fallo de audio, es lo primero a revisar.
- `[I]` El juego lee el `.fdata` por su índice interno y los `fdata_offset` de `root.rdb` (formato PDRK sin tabla índice aparte: las entradas se encadenan), así que un fichero más grande por el final de una entrada debería ser inocuo fuera de esos dos sitios; no probado en vivo.
- `[I]` Nada de esto cambia la semántica de `#23`/`#537`/`#1097` de H0/H3; el criterio 1 (>10 discos, lista de retirables) y el 2 (estáticos) siguen siendo H3 (`t_c4abc095`) y no se han tocado aquí.
- Si Edu instala este demo: **un solo pack GBSound a la vez** (todos reescriben el mismo banco y srst).

## 8. Decisión sobre el criterio 5

El techo de pistas lo ponía la ranura de 19.180 B de una entrada del `.fdata`; el kit ya sabía rehacer el `.fdata` (`pokopia.fdata.repack`) y ahora sabe **ampliar una ranura y apuntar los desplazamientos** (`route="grow"` + `pokopia.rdb.derivar_root_rdb`). Lo que se creía limitación de ContentReForm era la falta de esa función en el kit; queda cubierta. La deuda que sí queda registrada, medida: **toPar en 423 pistas por los 141 ordinales de `#537`** y 65.535 s/pista (u16 de `#23`), y el cupo de 51 h del srst (u32). Las tres son del formato del juego, no del kit.

## 9. Cómo reproducir

```bash
cd C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_15db2ada
python3.11 sondas/sonda_capacidad.py       > evidencia/00_capacidad.txt      # 430 srsa, banco, rdb
python3.11 sondas/sonda_curva_banco.py     > evidencia/01_curva_banco.txt    # curva N=0..40 sin ampliar
python3.11 sondas/sonda_bancos_srst.py     > evidencia/02_bancos_srst.txt    # 6 srst y su banco
python3.11 sondas/sonda_curva_grow_srst.py > evidencia/04_curva_grow_srst.txt# cupo srst + curva hasta 800
python3.11 sondas/demo_sin_tope.py         > evidencia/03_demo_construir.txt # demo 10x3 = 30 pistas
python3.11 sondas/invariantes_grow.py      > evidencia/05_invariantes.txt    # 40 invariantes
# validación (en el repo del kit)
python3.11 pkp.py mod validate build/t_15db2ada-demo/gbsound-grow-demo-0.1.0.pack --container "<romfs>"
python3.11 pkp.py mod apply    build/t_15db2ada-demo/gbsound-grow-demo-0.1.0.pack --container "<romfs>" --dry-run
python3.11 pkp.py mod try      build/t_15db2ada-demo/gbsound-grow-demo-0.1.0.pack --container "<romfs>" --recompia "<inst>" --seco
python3.11 pkp.py mod compile  build/t_15db2ada-demo/gbsound-grow-demo-0.1.0.pack --container "<romfs>" -o build/t_15db2ada-demo
python3.11 pkp.py mod doctor   build/t_15db2ada-demo/gbsound-grow-demo-0.1.0.pkmod --dump "<romfs>"
```

## 10. Ficheros tocados en el kit (sin commit; el commit espera OK de Edu)

- `pokopia/fdata.py` (blob_minimo, GrowResult, grow_slot, inject route=grow, __all__)
- `pokopia/rdb.py` (nuevo)
- `pokopia/cli.py` (`--route grow` en `fdata inject`)
- `tools/h0/construir_guion_h0.py` (route automático + derivador común)
- `tools/mixtapes/construir.py`, `tools/mixtapes/inventario.py`, `tools/mixtapes/app.py`
- `tools/mixtapes/README.md`, `docs/GUION-BUILDER-MIXTAPES-1.0.md`
- `tests/test_fdata_grow.py`, `tests/test_rdb_derivar.py` (nuevos)
- `informes/t_15db2ada/` (este informe, `sondas/`, `evidencia/`)

Derivados de la demo (no van al repo, ignorados por git): `build/t_15db2ada-demo/` (pack 918+948 MB + `.pkmod` 2 GB + WAV de entrada).
