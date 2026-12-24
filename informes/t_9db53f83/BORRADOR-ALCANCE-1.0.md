# t_9db53f83 — Borrador del ALCANCE de la 1.0 (gate G-ALCANCE-1.0)

**Tarjeta:** `t_9db53f83` (perfil `worker`) · **Fecha:** 2026-12-24T18:35Z [P: `date -u`]
**Árbol:** `C:/Proyectos/dev/contentreform-kit`, rama `master`, HEAD `0a8f3cf` (medido antes de este informe; esta tarjeta solo añade `informes/t_9db53f83/` y `docs/ALCANCE-1.0.md`).
**Naturaleza:** solo lectura y redacción. No se ha lanzado el juego, no se ha tocado el dump, el save, Recompia, el vault ni otros docs, no se ha creado ningún banco. Cifras de dump/banco tomadas de informes ya commiteados, cada una citada.
**Marcas:** `[P]` = medido en esta tarjeta con la orden que se cita; `[R: fichero]` = leído en el repo con su cita; `[NP]` = no demostrado.

> Para Edu: decide una cosa — qué se enseña como 1.0 el domingo 27. La recomendación está en §5; lo que se pide de ti, en §6.

---

## 1. La vara y la regla de conteo

- **Vara:** `CANON.md:20-21` — «Una fila es ✅ cuando un modder la usa y se ve en Recompia». Las 14 filas: `C:/Proyectos/dev/hermes-transicion/ESPEC-PARIDAD-CP-POKOPIA-2026-12-17.md` §B15 (17-dic: 0 ✅ · 14 🟡).
- **Regla de conteo:** `docs/PRUEBAS-DE-EDU.md:478-482` — solo cuentan las firmas en Recompia desde el 23-nov; las del port nativo (A1/A2/A7/B1/B3/D1-D5/A6/H0/M4, 2.0.1a) **no** son trofeo de la 1.0.
- **Estado de las 14 filas con el kit de hoy:** `informes/t_b5319072/INFORME-14-FILAS.md` (19-dic) y la auditoría de cobertura `informes/t_3b6193d7/AUDITORIA-COBERTURA-POR-MECANISMO.md` (23-dic). Donde el primero y el segundo difieren manda el segundo (p. ej. `pokopia/mod/editmap_save.py` y `pokopia/save/mapgrid.py` ya están en el árbol).

---

## 2. Qué está firmado por Edu en 3.0.0 (hoy, 24-dic)

| Qué | Fecha | Firma literal (extracto) | Fila de la vara | Cita |
|---|---|---|---|---|
| **EditData** en Recompia 3.0.0 (nombre por `[[edits]]`+`[[text]]` en `#4919`) | 19-dic 15:41 | «el mod cargó correctamente y funcionó correctamente» | 2 | `docs/PRUEBAS-DE-EDU.md:498-504` |
| **Descripción por textpool `#4910`** (R1/R2) | 19-dic 17:2x | «la descripcion es correcta» | 2 | `docs/PRUEBAS-DE-EDU.md:508-515` |
| **Banco único r2**: T1, T2 (nombres `#4919` corregidos), T3 (`text_ops` Append `♪`), D1 (ficha de disco H0 en bolsa), D2 (canción real, 2 versiones), G3 (icono Pokodex), N1 (control), R (retirada) | 20-dic 15:00 | «T1: si T2: si T3: si D1: si D2: si … G3: si N1: en 5 min de testing no vi nada roto R Si» | 2, 9 y demo de discos; G3 = icono Pokédex | `docs/PRUEBAS-DE-EDU.md:545-549` |
| **G1 / G2** (color de Gyarados: mundo y ficha) | 20-dic | «G1: no … G2: igual que g1» (cabeza y punta de cola de otro tono, píxeles sin colorear) | — | `docs/PRUEBAS-DE-EDU.md:548` |

**Lo que NO está firmado** (última firma registrada en `docs/PRUEBAS-DE-EDU.md` = 20-dic; nada nuevo el 21–24):

- **Color Gyarados ronda 4** (`t_38d2d865`, receta v7): implementado, construido y verificado texel a texel y en render; «pendiente: revisión (`revisor`) y firma visual de Edu (G1/G2)» (`informes/t_38d2d865/INFORME.md:1-5`). El banco único **no** está recompuesto con la v7 (`build/pkmod/banco-unico-3-0-0-0.1.0.pkmod` es la r3 con v5, 2.864.031.730 B, sha `4b9ef3c4…1aa8`; `build/pkmod/shinydex-gyarados-0.1.0.pkmod` v7 = 711.983.012 B, sha `d60a210b…`, `docs/GUION-BANCO-UNICO-3.0.0.md:3-13`).
- **Banco de paridad 1.0 Fase A** (`t_99094237`, `docs/GUION-PARIDAD-1.0.md`): `.pkmod` compuesto y verificado en frío (`validate` 0/0, `apply --dry-run` OK, `try --seco` OK, `doctor` 1 aviso esperado; 2.297.191.716 B, sha `1ba430f1…`); **ninguna fila nueva firmada**, guion parado a la espera de que Edu diga qué composición quiere (`docs/GUION-PARIDAD-1.0.md:3-11`; `informes/t_99094237/INFORME.md:70-71`).
- **Builder GBSound Mixtapes** (`t_eac0e123`, GUI tkinter `tools/mixtapes/app.py`): e2e en frío con 2 `.pkmod` (`validate` 0/0, `dry-run` OK, `doctor` sano); «arranque y firma del juego: no lanzado» (`informes/t_eac0e123/INFORME.md:1-35`).
- **Tercer demo (G-DEMO3):** Smeargle = «no se puede con datos» (`informes/t_e9df3c44/INFORME.md:12-14`); híbrido con Blocitto = viable tras arreglo BC7 (`untile/retile`) y decisión de Edu; el código de Blocitto no llega (`informes/t_73f23429/DOSSIER-G-DEMO3.md:18-24`).

---

## 3. Las 14 filas: estado medido hoy y condición para cada una

Símbolo: **✅F** firmada en pantalla · **✅U** usada en un `.pkmod` que Edu vio y firmó (se propone declararla ✅ por uso) · **🟡F** hecho en frío, sin firmar · **🔴** fuera o medido inútil.

| # | Fila | Estado 24-dic | Evidencia | Condición que falta |
|---|---|---|---|---|
| 1 | `Load` | 🟡F | Fase A: `[[load]] #4910` con `assets/load_4910_es.bin` horneado (hueco 32, solo Detalle) — `docs/GUION-PARIDAD-1.0.md:63` | Firmar en pantalla (Fase A) |
| 2 | `EditData` | **✅F** (edits+text) · `add`/`copy` 🟡F | Firma 19-dic + 20-dic (`PRUEBAS-DE-EDU.md:498-504`, `:545-549`); `add`/`copy` id 6000 en Fase A (hueco a sembrar con `Item.Set(6000,1)`) — `GUION-PARIDAD-1.0.md:68,80-81` | Para la fila completa: Fase A + siembra del hueco 6000 en la copia del save |
| 3 | `EditImage` | 🟡F | Fase A: R1 icono en `0x00011c54.fdata` fusionado, R2 `#6187` tex 43/44, R3 BC6H por relectura (`GUION-PARIDAD-1.0.md:69`). Límites: solo entradas del contenedor (70 GT1G / 1.245 tex, 52,22 % de bytes; `t_3b6193d7` §1), sin BC6H | Firmar Fase A; los `.fdata` van por `fdata`+`entry`, no por `edit_image` |
| 4 | `EditMap` | 🟡F propiedades + rejilla de **save** · 🔴 áreas de mapa en contenedor | `[[edit_map]] properties[]` en `#44,#45,#47,#48`; rejilla en `save`: `pkp save edit-map` con `ejemplos/editmap-rejilla-3-0-0` (`pokopia/cli.py:1282`, `pokopia/save/mapgrid.py`, `pokopia/mod/editmap_save.py`); `FromArea/ToArea` se rechazan: no hay geometría de mapa en el contenedor (`t_3b6193d7` §1) | Firmar Fase C (solo save, sin `.pkmod`, con `undo`) para la rejilla de save; las áreas por tiles quedan fuera |
| 5 | `Include` | 🟡F | Fase A: `include` `parches/padre.json` → `hijos/nieto.json`, hueco 33 (`GUION-PARIDAD-1.0.md:64`) | Firmar Fase A |
| 6 | `When` / tokens | 🟡F | Fase A: huecos 34 y 37 cambian; controles 35 y 36 no (`GUION-PARIDAD-1.0.md:65`) | Firmar Fase A |
| 7 | `ConfigSchema` | 🟡F | Fase A: hueco 38, `config.json` viaja en el `.pkmod` (`GUION-PARIDAD-1.0.md:66`) | Firmar Fase A (sin UI de GMCM: no existe en Pokopia) |
| 8 | `i18n` (9 idiomas) | 🟡F | Fase A: hueco 40, `i18n/default.json` + `es.json` (`GUION-PARIDAD-1.0.md:67`); las 9 tablas medidas y en registro (`registry.py:171-195`) | Firmar Fase A (guion en español; el aviso del doctor es el id 2281 solo `es`) |
| 9 | `text_ops` | **✅F** (Append `♪`) | T3 firmado 20-dic (`PRUEBAS-DE-EDU.md:545-549`); las otras 3 operaciones, en frío (`t_b5319072` §1) | Nada para Append; `Prepend/RemoveDelimited/ReplaceDelimited` sin ver en juego |
| 10 | `MigrateIds` | 🟡F solo save | `pkp save migrate-ids` + `ejemplos/migrate-ids-3-0-0` (hueco 13, 2035→2036) — `GUION-PARIDAD-1.0.md:102-104`; solo `Items`, sin motor de triggers (`t_b5319072` §1) | Firmar Fase C (solo copia del save) |
| 11 | `aoc` (custom locations) | 🔴 | Medido en `t_308c246b`: el juego 3.0.0 **nunca abre** el RomFS del add-on; 0 locaciones visibles (`t_3b6193d7` §1); G-FILA11 cerrado con opción (b): Isla Ensueño aparte (`t_54d705f5`) | Fuera de la 1.0; si vuelve, por la vía de la Isla (código de rejilla aparte) |
| 12 | Troubleshooting | **✅U** (se propone) | Usado en todo: `pkp mod validate`, `doctor`, `try` — `editdata-nombre-es` pasó validate 0/0 y `doctor` sano (`PRUEBAS-DE-EDU.md:498-504`); la auditoría pide declararlo así (`t_b5319072` §1 fila 12) | Nada: declaración de Edu al firmar este alcance. No hay validador online |
| 13 | Format version | **✅U** (se propone) | `mod_format=1` y `container_md5` 3.0.0 obligatorios en todo `.pkmod` que arrancó (`informes/t_b5319072/INFORME-14-FILAS.md:50`) | Nada: declaración de Edu |
| 14 | `Update` y composición | 14b 🟡F · 14a 🟡F con runtime | 14b: composición de 2 mods en Fase A (`pieza-nombre` + `pieza-desc`, hueco 1 idéntico a T2); 14a: `demo-update-zona` en Fase B, exige `runtime.toml` y permiso `[new code]` (`GUION-PARIDAD-1.0.md:84-93`) | 14b: Fase A. 14a: runtime + `[new code]` — no es de la 1.0 |

**Cuentas honestas (24-dic):** firmadas en pantalla **2 filas** (2 y 9; la 2 a medias en `add`/`copy`) + **2 por uso** (12, 13) si Edu las declara. Si se firma el **banco de paridad Fase A** (un arranque, ~14 celdas): +7 filas (1, 3, 5, 6, 7, 8, 14) y el `add`/`copy` de la 2 → **11 ✅ de 14**. Si además se firma la **Fase C** (solo save, sin `.pkmod`): +2 filas (4 en su parte de save, 10) → **13 ✅ de 14**; la 11 (`aoc`) sigue fuera porque se midió inútil en 3.0.0.

**Cobertura del contenido (para que no se venda de más):** techo v2 de escritura de forma sobre 10.507 entradas no vacías / 602.619.398 B = **98,51 %** (8.032 entradas / 593.645.698 B: 8.031 por round-trip de 21 lectores + `#1706`… ver `informes/t_92a62ef6/INFORME.md:5-17`); **edición de campo con conocimiento = 0,06 %** (1 entrada, `#1097.nameIndex` `verified`, 336.064 B). Fuera de forma: 1,49 % (records64 1,00 %, sin lector 0,35 %, solo lectura 0,14 %). Actualización de hoy: el `registry` tiene **5.166 specs** y **80 campos con nombre en 9 tablas: 44 `verified`, 29 `inference`, 7 `unknown`** (`#23` 5/7, `#44` 1/12, `#45` 3/4, `#46` 2/4, `#48` 1/2, `#69` 1/7, `#537` 9/9, `#1097` 8/21, `#1227` 14/14) [P: `python -c` sobre `pokopia.tables.registry` con `activate('3.0.0')`, 24-dic]. El «campo 0,06 %» **no se ha re-medido** tras las semánticas del 23–24-dic: los 44 campos `verified` son el techo que falta por traducir a cifra en una tarjeta de techo v3; no se presenta como % nuevo.

**Ronda 2 (revisión, 24-dic):** `docs/ALCANCE-1.0.md` §«How far the data coverage goes» ya no publica el 0,06 % del techo v2; ahora cuenta por campo con la medida de hoy del `registry`: 80 campos con nombre en 9 tablas, 44 `verified`, 29 `inference`, 7 sin significado confirmado [P: `.venv/Scripts/python.exe - <<'PY'` sobre `pokopia.tables.registry` con `activate("3.0.0")`, 24-dic → `5166 80 {'verified': 44, 'unknown': 7, 'inference': 29}`]. El 98,51 % de forma y el 1,49 % fuera de forma no cambian.
**Textos:** 283 bloques de 9 = 2.547 tablas / 40.188.912 B = 98,51 % de las 2.684 `textpool`, con nombre de tabla por contenido (catálogo comunitario coincide 283/283); 174 bloques / 26.084.176 B sin referente (`informes/t_ffcf9966/INFORME.md:13-14`).

---

## 4. Las demos de la 1.0: qué entra y qué queda fuera

La 1.0 = **tres demos** (`ESTADO.md:20`; `informes/t_73f23429/DOSSIER-G-DEMO3.md:5`).

| Demo | Qué se enseña | Estado | Condición / coste |
|---|---|---|---|
| **D1 · EditData** | Nombre y Detalle de objetos de la bolsa + texto añadido por `text_ops` | **Firmada** (19-dic 15:41 y 17:2x; 20-dic T1–T3) | Nada. Es la fila 2 (y 9) |
| **D2 · GBSound Mixtapes (disco H0)** | Disco propio en bolsa (nombre + Detalle, 9 idiomas) con la canción real de Edu en 2 versiones | **Firmada** (20-dic: D1, D2) | Nada. Extra opcional: el builder GUI (`t_eac0e123`) — hecho en frío, **sin ver en juego**; se firmaría en una sesión abriendo la GUI, no es requisito |
| **D3 · Tercer demo (G-DEMO3)** | Smeargle = abrir el menú de pintar sin Smeargle; híbrido Blocitto sabor A = etiqueta + icono propios en la celda del menú Start | **Abierta** | Smeargle: **no se puede con datos** (`t_e9df3c44`, ruta agotada) → fuera. Híbrido A: etiqueta hoy por `[[edits]]`; icono depende del arreglo `untile/retile` BC7 del kit y de un banco; el código del Cuaderno de Blocitto (C1–C13) **no llega** (`t_73f23429`) |
| *(anexo)* **Gyarados Shinydex color** | Repintado del modelo en mundo y Pokédex (G1/G2) + iconos (G3) | **G3 firmado**; G1/G2 **NO** en r2 y r3; r4 (v7) hecha, sin revisión declarada ni firma | Recomponer el banco con `0x738d2a35.fdata` v7 (sha `1ef6f12f…`) conservando iconos `352787a4…`, arrancar y firmar G1/G2 = **G-FIRMA-G1G2** |

**Queda fuera de la 1.0 (y por qué):**

1. **Fila 4 en su parte de áreas de mapa** (`FromArea`/`ToArea` por tiles): la geometría de mapa no está en el contenedor; `area_edit` los rechaza al cargar; la rejilla vive en el save (`STGDAT`). Portar la rejilla al contenedor no existe en el kit.
2. **Fila 11 `aoc`**: medido inútil en 3.0.0 (`t_308c246b`); la localización custom va por la Isla Ensueño aparte (decisión G-FILA11 (b)).
3. **Fila 14a `Update` en juego**: exige runtime (`build/runtime/update_runtime.dll`), `runtime.toml` y permiso `[new code]` de Modtopia.
4. **Fila 10 con triggers**: no hay motor de triggers; solo `Items` del inventario y a mano sobre copia.
5. **BC6H**: 23 texturas en `.fdata`, 0 en contenedor; sin helper compilable (falta `vendor/bc6h_enc/`), `encodable()` = no y `area_edit` lo rechaza (`t_b5319072` §2.2).
6. **`edit_image` sobre `.fdata`** (16.332 g1t / 16.660 tex): `edit_image` solo direcciona entradas del contenedor; la vía `.fdata` es otra (`fdata`+`entry`), sin demo ni contrato.
7. **Criterio 5 (GBSound sin tope)** y **H3 (reparto)**: exigen sembrar 10 discos en huecos de una copia del save / tesoros; `t_15db2ada` y `t_3226fea5`; Fase D y E.
8. **`Update` de texto / `when` de partida**: sin runtime que reevalúe.
9. **Publicar un `.pkmod` con contenido del juego**: D-020 lo prohíbe (`docs/MOD-FORMAT.md`); lo que se publica en la 1.0 es el kit, los ejemplos y los docs; los `.pkmod` de demostración se construyen en local con el dump de cada uno.
10. **Los `.fdata` como overlay público**: misma regla D-020. El híbrido de Blocitto y el repintado de Gyarados serían banco local, no release.

---

## 5. Recomendación de composición para el domingo 27

**Fecha de hoy: jueves 24-dic. Quedan 25, 26 y 27.** Los gates que vencen el 27: G-DEMO3, G-ALCANCE-1.0, G-FIRMA-G1G2, G-BANCO-PARIDAD; y por detrás G-RELEASE-1.0 (sin vencimiento, bloqueado por la demo).

**Composición que recomiendo — «la 1.0 es lo firmado más lo que se firme el 26–27, y nada más»:**

1. **Base garantizada (hoy ya firmada, no depende de nada):** D1 EditData + D2 GBSound H0. Filas 2 y 9 firmadas; 12 y 13 por uso. Kit 3.0.0 (base principal; 2.0.1a compat), cuatro verbos del `CANON.md:13-18`, docs vivos y ejemplos. Con la página pública `docs/ALCANCE-1.0.md`.
2. **Lo que sí se puede firmar el 26–27, por orden de rentabilidad:**
   - **(a) Banco de paridad 1.0 · Fase A (G-BANCO-PARIDAD)** — **el mayor salto**: un `.pkmod` ya compuesto y verificado en frío, un arranque, ~14 celdas en español; convierte 7 filas 🟡 en ✅ y cierra el `add`/`copy` de la 2 (hueco libre con `Item.Set(6000,1)` en la copia, lo siembra el asistente antes de abrir). Riesgo: muchas celdas en un arranque; la evidencia fría está completa.
   - **(b) Color Gyarados r4 (G-FIRMA-G1G2)** — recomponer el banco único con la v7 + 1 arranque + mirar G1/G2. El artefacto está hecho y verificado en render; si sale NO otra vez, el color queda fuera de la 1.0 y G3 sigue firmado (no se pierde nada más). Cierra el Shinydex entero.
   - **(c) Fase C (filas 4 save y 10)** — sin `.pkmod`, sobre copia del save, con `undo`; barata; puede ir en la misma sesión o no. Añade 2 filas (13 de 14).
   - **(d) G-DEMO3** — la tercera demo: la recomendación técnica (dossier `t_73f23429`) es **híbrido Blocitto sabor A** (etiqueta + icono en la celda del menú Start), **no** Smeargle. Pero sólo llega al domingo si Edu (1) elige hoy/mañana, (2) autoriza el arreglo `untile/retile` BC7 en el kit con su test, y (3) abre el juego el 26–27. **No se promete el Cuaderno de Blocitto**: su código no está construido.
3. **Si G-DEMO3 no cuaja:** la 1.0 sale con **dos demos firmadas** (EditData y GBSound) + la 3ª «en trabajo» con nota escrita, y con las filas que se hayan firmado de (a)-(c). No se inventa una tercera demo ni se firma nada sin verlo. El tercer demo pasa a 1.1.
4. **Lo que NO se enseña como 1.0:** las áreas de mapa de `EditMap` (4), `aoc` (11), `Update` en juego (14a), triggers de `MigrateIds` (10), BC6H, `edit_image` sobre `.fdata`, criterio 5 y H3; ni un `.pkmod` con payload (D-020). Smeargle: descartado como dato.

**Por qué así y no de otra forma:** el valor de la 1.0 no es su número de filas sino que cada cosa que se enseña está firmada por Edu en pantalla. Hoy hay 2 demos firmadas y 2 filas firmadas; el banco de paridad Fase A ya está pagado (compuesto y en frío) y da 7 filas por un arranque: es lo más barato de la mesa. Gyarados r4 es la única demo que hoy está a un arranque de estar completa; el híbrido es la que pide la decisión de Edu y un arreglo pequeño de kit. Se recomienda: **hoy, cerrar este alcance y G-DEMO3; 26, arreglo BC7 (si híbrido) y recomponer Gyarados r4; 27, una sesión de banco con (a) + (b) y, si da tiempo, (c)**.

---

## 6. Lo que se pide de Edu (gates)

| Gate | Qué se le pide | Cuándo |
|---|---|---|
| **G-ALCANCE-1.0** | Sí / cambios a este borrador (qué entra, qué no, la composición de §5) | 24–25-dic |
| **G-DEMO3** | Smeargle fuera; ¿híbrido Blocitto sabor A o se queda la 1.0 con dos demos? Si A: autorizar `untile/retile` BC7 | 25-dic |
| **G-BANCO-PARIDAD** | Abrir y firmar el banco de paridad Fase A (`docs/GUION-PARIDAD-1.0.md`) | 26–27-dic |
| **G-FIRMA-G1G2** | Mirar Gyarados r4 (banco recompuesto) y firmar G1/G2 | 26–27-dic |
| **G-RELEASE-1.0** | Firma de la release pública de la 3.0.0 (sin releases en `BananaSoviet/contentreform`) | tras la demo |

**Nota para el revisor / quien corte la release:** `docs/ALCANCE-1.0.md` **no está** en la `WHITELIST` de `tools/build_release.py:57-83`, así que no viajará en la release hasta que se añada esa línea (fuera del alcance de esta tarjeta: no se toca `build_release.py`). `git ls-remote origin refs/heads/master` = `14c1487…` (medido 24-dic 18:57Z): en origin no están `0a8f3cf` (dossier G-DEMO3) ni los commits de esta tarjeta (`eaf61fb`, `292e7d4`, sin push; la tarjeta `t_cb90d351` es la del push).

---

## 7. Cómo se comprueba (para el revisor)

```bash
cd C:/Proyectos/dev/contentreform-kit
git log -1 --format='%H'                       # HEAD donde se midió (0a8f3cf antes de este informe)
grep -n "Firma — EditData 3.0.0" docs/PRUEBAS-DE-EDU.md        # 498
grep -n "Banco único 3.0.0 ronda 2" docs/PRUEBAS-DE-EDU.md     # 545
grep -n "## Firma por fila" docs/GUION-BANCO-UNICO-3.0.0.md    # tabla vacía (sin firmas)
grep -n "T1\*\*\|Fase A\|Fase C" docs/GUION-PARIDAD-1.0.md     # 44, 95
python - <<'PY'   # registry 3.0.0: 5.166 specs; 80 campos con nombre, 44 verified
from pokopia.tables import registry as r
r.activate("3.0.0")
from collections import Counter
c = Counter(); n = 0
for tid, s in sorted(r.TABLES.items()):
    fs = getattr(s, "fields", None) or ()
    if fs:
        n += len(fs); c.update(getattr(f, "confidence", "?") for f in fs)
print(len(r.TABLES), n, dict(c))
PY
python run-tests.py -q                         # suite (4 fallos previos ajenos)
python tools/check_repo.py --quiet             # guardián de publicación
```

**Cómo se deshace:** borrar `informes/t_9db53f83/` y `docs/ALCANCE-1.0.md` (`git rm` si ya está commiteado) y devolver el commit con `git revert`; no se ha tocado ningún otro fichero, dump, save, banco ni vault.
