# Auditoría de cobertura por mecanismo — el kit contra el contenido real 3.0.0 (las 14 filas)

**Tarjeta:** `t_3b6193d7` (worker) · **Fecha:** 2026-12-23T13:12Z [P: `date -u`] · **Dump (solo lectura):** `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
**Árbol:** `C:/Proyectos/dev/contentreform-kit`, `master`, HEAD `cc0b8a7` + 114 ficheros modificados de trabajo anterior (no tocados ni commiteados). Solo se añade `informes/t_3b6193d7/`.
**Scripts propios:** `audit.py` (clasifica con los lectores del kit) y `mecanismos.py` (cruza con `registry`/`bases`); salidas literales en `out/`. Nada de esto lee texto del juego ni escribe en el dump.

## 0. Denominadores (medidos en esta tarjeta)

- Contenedor: 12.897 entradas, 2.390 vacías (`raw_size=0`), 10.507 no vacías = **602.619.398 B** raw. md5 `LD_C0_R.BIN` `13b92e73…`, `LI_C0_R.IDX` `4b20a316…` = `bases.py` 3.0.0.
- `registry` del árbol declara **32 specs** (14 records `inference` + 18 texto `verified`), no 28: el censo §0 se midió con 28 y el árbol vivo ya tiene `#23` (12.080 B), `#537` (4.888), `#69` (6.208), `#1227` (154.064) de tarjetas posteriores. **31/32** pasan `check_header`; `#46` falla (count 255≠256; su edición sí valida, ver sonda).
- Corpus no identificado actual: **10.475 entradas / 596.419.214 B** = §6.3 (10.479 / 596.596.454) menos esos 4 ids (177.240 B). Buckets medidos, iguales a §6.3: g1t **70 / 314.713.120** (52,77 % corpus), pares_01000000 **17 / 161.186.392** (27,03 %), textpool **2.684 / 40.795.192** (6,84 %), records64 **2.450 / 5.836.640** (0,98 %; §6.3 2.454 / 6.013.880 con los 4 ya con spec), otro **5.254 / 73.887.870** (12,39 %) = g1s 6 / 3.831.492 + g1m 3 / 9.204 + resto 5.245 / 70.047.174.
- % de la tabla = bytes / **602.619.398 B**. Campos con nombre en registry: 32 en 6 tablas (`#23,#44,#45,#69,#1097,#1227`); **1 verified** (`#1097.nameIndex`), 31 `inference`.

## 1. Las 14 filas: base, alcance medido, verificado / inferido / NO

| Mecanismo | Base que necesita (código/spec) | Entradas / bytes (% del total) | Verificado hoy | Inferido (falta declarar) | NO puede (hueco) |
|---|---|---|---|---|---|
| **Load** | índice KTGL + `mod/load.py:131,263`; `mod/apply.py:336-365`; `manifest.py:496,1213` | **12.897 / 602.619.398 (100,00 %)** | sustituye la entrada **entera** por índice, sin leer payload; `Target` 0..12896 (`validate` OK, dry-run OK en #12878: 14.484.512→4 B) | — | `TargetLocale` solo en las 18 tablas de texto; no content-aware (no valida semántica); choca con otra edición de la misma entrada; el `.pkmod` resultante lleva el contenedor (D-020) |
| **EditData / edits** | spec por id (`tables/registry.py:76-247`); `manifest.py:584-645,1223`; `apply.py:367-386`; `fields.py:40` para `field=` | **31 / 6.199.096 (1,03 %)** = 13 records 1.368.600 + 18 texto 4.830.496 | `[[edits]]`/`[[set]]` por (tabla,fila,offset,tipo) contra spec; texto por `[[text]]` (slot) y `[[add]]/[[copy]]` | records64 **2.450 / 5.836.640** + textpool **2.684 / 40.795.192** si se declaran specs (geometría ya medida); 31 campos `inference` sin nombre demostrado | pares **17 / 161.186.392**; otro resto **5.245 / 70.047.174**; g1s 6 / 3.831.492 (solo nombre); g1m 3 / 9.204 (solo clasifica); g1t 70 / 314.713.120 (solo offset absoluto **ciego**, aviso `mod.unknown_table`) |
| **EditImage** | `g1t.parse` (`g1t.py:489`), `area_edit.py:228,554`; `textures.py:105` (`encodable`); `apply.py:572-598` | **70 / 314.713.120 (52,22 %)** · 1.245 texturas | GT1G del contenedor: 1.245/1.245 decodificables; 819 (65,78 %) por `ENCODABLE_BC`, 426 (34,22 %) crudas (`0x0b` 283, `0x0d` 123, `0x0a` 20); demo R2 `#6187`; `.fdata` por `fdata`+`entry` (`area_edit.py:478`) | fuera del contenedor, `.fdata`: 16.332 g1t / 16.660 tex, 16.637 escribibles (99,86 %) medido con `pkp tex stat` | 23 BC6H `0x65` de `.fdata` (0,14 %): `encodable()`=no y `area_edit` rechaza; 0 BC6H en contenedor; pares/resto/records64 no son textura |
| **EditMap** | `lote_tables` = `(44,45,47,48)` (`bases.py:93`); `area_edit.py:288,698`; `editmap_save.py:186` (save) | **4 / 852.224 (0,14 %)** | `properties[]` por (fila,offset,tipo) en las 4 tablas del lote (31/32 specs ok) | records64 2.450 / 5.836.640 como mapas si se declaran | `FromArea/ToArea/PatchMode` de mapa: rechazados, no hay geometría de mapa en el contenedor; la rejilla `STGDATnn` vive en el **save** (0 B de contenedor) |
| **Include** | `mod/include.py:212`; `manifest.py:457` | 0 / 0 propios | portador verificado: expande `Changes` (edits/set/text/tokens/add/copy/include), anidado, con `When`/`LocalTokens` heredados | techo = el del mecanismo que incluya | 0 B propios; no toca contenido por sí solo |
| **When / tokens** | `when.py:177,191,289,1122`; `manifest.py:461` | **31 / 6.199.096 (1,03 %)** | token de celda sobre 31 ids con spec (offset absoluto validado contra fila); demo When A/B con controles | + records64 2.450 / 5.836.640 con specs | tabla sin spec: error literal «no tiene geometria declarada: no se puede leer un token sin stride» (sonda #12878); `token_context` es del autor, no contenido |
| **ConfigSchema** | `config_i18n.py:164,354,408`; `manifest.py:504`; `apply.py:106-120` | **18 / 4.830.496 (0,80 %)** | valores declarados → parches; demo hueco 38 | + textpool 2.684 / 40.795.192 con specs | 0 B propios; solo alimenta texto (o cualquier parche vía token) |
| **i18n** | `config_i18n.py:56,100-145`; `manifest.py:745-795` (alto nivel → 9 tablas de nombres) | **18 / 4.830.496 (0,80 %)** | 9 idiomas medidos: nombres `#4914–#4922` (bloque de 6 slots) + descripciones `#4905–#4913` (1 slot/fila textpool); demo hueco 40 | + textpool 2.684 / 40.795.192 con specs (idioma por declarar) | los 10.475 no identificados restantes |
| **text_ops** | `textops.py:118,191,290`; `apply.py:249,309` | **18 / 4.830.496 (0,80 %)** | 4 operaciones idempotentes sobre slots de las 18 tablas (nombres 6 slots; desc textpool slot 0); demo T3 | + textpool 2.684 / 40.795.192 con specs | cualquier otra entrada |
| **MigrateIds** | `migrate_ids.py:67,140`; `save/layout.py:170` (`0x479AA2`, 130×5 B) | 0 / 0 del contenedor | 650 B del inventario del save; solo `Items`; demo hueco 13 (2035→2036) | — | 100 % del contenedor: no opera sobre él; sin recetas/eventos/correo |
| **aoc** | `aoc.py:168`; runtime `aoc_dir`; `informes/t_308c246b` | 0 / 0 del contenedor | declara e instala el add-on (índice ≥2) | — | **medido en t_308c246b: el juego 3.0.0 nunca abre el RomFS del add-on**; 0 locaciones visibles; 0 B de contenido |
| **doctor / validate** | `manifest.py:1111-1220`; `f21_validate.py:497,593` | **31 / 6.199.096 comprobados (1,03 %)** | 31/32 specs cuadran `expect`/geometría; `#46` falla `check_header` pero su edición valida; identidad por md5 (2 ficheros) | records64/textpool si se declaran | 10.475 entradas / 596.419.214 B (99,0 %) sin spec: no hay nada que comprobar; solo sha de fichero entero |
| **mod_format / huella** | `bases.py:81-97`; `manifest.py:1111`; `compile_payload.py:84` | **12.897 / 602.619.398 (100,00 %)** | huella 3.0.0 = (12.897 / 412.704 / 281.570.304 + md5 IDX/BIN) identifica el contenedor entero; empaqueta/valida cualquier fichero | — | 0 semántica: el payload viaja opaco; no interpreta ni una tabla |
| **Update** | `when.py:382,1077`; `update_runtime.py:114,198` (`build/runtime/update_runtime.dll`); `runtime.toml` | **18 / 4.830.496 (0,80 %)** | `when`+`update` en celdas de las 18 tablas de texto; demo Fase B compilado (`build/t_c8258cdd/demo-update-zona-0.1.0.pkmod`) | + textpool 2.684 / 40.795.192 con specs | exige permiso `[new code]` de Modtopia y el runtime; sin él el kit estático no reevalúa; no llega a las demás familias |

## 2. Veredicto: cuánto es «el 100 % de verdad hoy»

- **100 % solo como bytes opacos**: `Load` y `mod_format` alcanzan las 12.897 entradas / 602.619.398 B, pero sin leer ni comprobar el contenido (el `.pkmod` que sirve Recompia como payload lleva el contenedor entero, D-020).
- **Con lector y escritor medidos sobre el contenido: 320.912.216 B = 53,25 %** del payload total: `EditImage` 314.713.120 B (70 GT1G, 1.245 texturas) + 31 tablas del registry 6.199.096 B (13 records + 18 de texto). De esos campos, **solo 1** (`#1097.nameIndex`) está `verified`; 31 son `inference`.
- **Lectores sin escritor de producción**: g1s 3.831.492 B (solo renombrar shader), g1m 9.204 B (solo clasificar), textpool 40.795.192 B (lectura/validación sin spec por id).
- **Sin lector: 237.070.206 B = 39,34 %** (pares_01000000 161.186.392 + otro resto 70.047.174 + records64 5.836.640). **Solo lectura, sin escritor: 44.635.888 B = 7,41 %** (textpool 40.795.192 = 6,77 %, g1s 3.831.492, g1m 9.204). #46 1.088 B. Suma 53,25 + 39,34 + 7,41 = 100,00 %.
- **Con escritor verificado si se declaran las specs cuya geometría ya está medida** (textpool + records64, sin RE nueva): 367.544.048 B = **60,99 %**. Ese es el techo barato de hoy.
- El censo §6.3 («60,23 % con lector de contenido») cuenta **lectura**, no edición; en escritura verificada hoy el kit está en 53,25 %. Las dos cifras conviven.

## 3. Cola ordenada para llegar al 100 % (qué depende de qué)

1. **Sin RE, solo declarar specs** — textpool 2.684 / 40.795.192 (depende de `textpool.es_tabla`, ya medido; falta id→idioma y semántica de destino) y records64 2.450 / 5.836.640 (geometría exacta por tamaño). Sube el techo 53,25 % → **60,99 %** y desbloquea `[[text]]`/`text_ops`/`i18n`/`ConfigSchema`/`When`/`doctor` sobre ese bloque.
2. **pares_01000000: 17 / 161.186.392 B (26,75 %)** — sin lector. Estructura ya descrita (`8+8·N`, `a` creciente, 4 formas); semantic se de `a`/`b` **[NP]**. Desbloquea `EditData`/`When`/`doctor` sobre el mayor hueco restante. Depende solo de RE + specs.
3. **otro resto: 5.245 / 70.047.174 B (11,62 %)** en 916 familias — RE por familia; los mayores: `hex:06000000` 479 / 23.436.588 (3,89 %), `hex:80800100` 12 / 4.915.224, `hex:00000000` 1.132 / 3.044.326. Sin lector. Es el trabajo más ancho y el último por bytes.
4. **Escritores de lo ya leído**: g1s (3.831.492 B; hoy solo nombre de shader) y g1m (9.204 B; hoy solo clasificar). Independiente de 2–3.
5. **Fuera del contenedor, no suman a este %**: BC6H (23 tex de `.fdata`, requiere compilar `vendor/bc6h_enc`); `edit_image` sobre `.fdata` (16.332 g1t, 16.660 tex: la vía `fdata`+`entry` ya existe, falta demo/contrato por formato); `Update` (runtime + `[new code]`); `MigrateIds` (solo inventario); `aoc` (medido inútil en 3.0.0).

## 4. Qué demo/banco real es posible hoy — y qué sería ilusorio

- **Real hoy**: `Load` sobre cualquier entrada (100 %, opaco); `EditImage` sobre las 70 GT1G (52,22 %); `EditData`/texto sobre las 31+18 tablas (1,03 %); `EditMap` sobre `STGDAT` del save (0 B de contenedor); `MigrateIds` sobre inventario del save; `Include`/`When`/`ConfigSchema`/`i18n`/`text_ops`/`Update` solo sobre las 18 tablas de texto (0,80 %). Los demos de GUION-PARIDAD §1-2 existen y **ninguna fila nueva está firmada**.
- **Ilusorio**: llamar «100 %» a `Load` (sustituye bytes, no edita contenido); contar `[[edits]]` por offset absoluto sobre las 10.475 (funciona pero es ciego y avisa `mod.unknown_table`, sonda); decir que `EditImage` cubre las 17.905 texturas del dump (en contenedor solo 1.245 de 70 ficheros; las demás son `.fdata` y 23 BC6H quedan fuera); dar `text_ops`/`i18n` por las 2.693 tablas de texto (solo 18 tienen spec); atribuir a `EditMap` mapas por área (solo `properties[]` en 4 tablas).

## 5. Reproducir

```bash
cd C:/Proyectos/dev/contentreform-kit
python informes/t_3b6193d7/audit.py          # -> out/audit-out.txt, out/clasificacion.json
python informes/t_3b6193d7/mecanismos.py     # -> out/mecanismos-out.txt, out/mecanismos.json
python pkp.py tex stat "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs" > out/tex-stat-3.0.0.txt
# sondas en $TMPDIR/audit_probe (mods minimos, sin contenido del juego); salidas en out/probes-out.txt
```

**Reconciliación con §6.3** (comprobada por `audit.py`): g1t 70/314.713.120 y textpool 2.684/40.795.192 y pares 17/161.186.392 y otro 5.254/73.887.870 coinciden al byte; records64 difiere exactamente en `#23,#537,#69,#1227` (2.454→2.450; 6.013.880→5.836.640) porque ya tienen spec en el árbol. Nada del dump ni del save se ha tocado; sin commit de este informe hasta revisión.
