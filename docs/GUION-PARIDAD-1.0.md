# Guion del Banco de paridad 1.0 (base 3.0.0) — una apertura por fase

> **Estado:** el paquete está compuesto y verificado en frío (`validate` 0/0, `apply
> --dry-run` OK, `try --seco` OK, `doctor` sano con 1 aviso esperado, copia aplicada
> con los mismos sha que el compilado). **Ninguna fila nueva está firmada**: todas
> siguen 🟡 hasta que Edu mire en pantalla y firme. El worker no instala ni lanza
> Recompia/juego; instala y arranca el asistente.
>
> **Banco en frío:** Edu aún no ha decidido (a) fila 11 `aoc` (a/b/c), (b) tercer
> demo y (c) qué banco/composición quiere de la 1.0. Hasta que él lo diga, este
> `.pkmod` no se instala ni se presenta a Edu como listo.
>
> **Paquete principal:** `build/pkmod/banco-paridad-1-0-0.1.0.pkmod`
> (2.297.191.716 B, sha256 `1ba430f1a155f6e6a8ed4235fca67797e65df8e7872e1f3e33caca57fe210b0b`).
> Sustituye al `banco-unico-3-0-0` r3 (`4b9ef3c4…1aa8`) mientras esté instalado.
>
> **Gyarados fuera de este banco:** el overlay de repintado `0x738d2a35.fdata`
> (color de Gyarados, fila G1/G2) **no entra**. En pantalla salió roto (v5: cresta
> y cola grises, corona sin cambiar), está en la ronda 4 (`t_38d2d865`, regla
> azul→rojo) y no está APTO. El dump conserva su `0x738d2a35.fdata` original; no
> hay celda G1/G2 que firmar en esta apertura. Los iconos (`0x00011c54.fdata`, G3)
> sí se quedan.

## 0. Por qué hay fases y no un solo `.pkmod`

Medido con `tools/banco_paridad/componer.py` y la matriz de 11 fuentes
(`colisiones.txt` del workspace `t_99094237`, 36 pares con choque):

- **Cabe en el mismo `.pkmod`:** r3 + filas 1, 5, 6, 7, 8 (`paridad-lote-datos`) +
  fila 2 (`objeto-nuevo`) + fila 3 (`texturas`) + fila 14b (`compuesto-merge`).
  Las únicas colisiones reales se resolvieron componiendo: (a) `[[load]] #4910`
  con los textos `#4910` (`158/2962/2963/3998`) → se hornean en
  `assets/load_4910_es.bin`; (b) `edit_image` R1 (icono Pikachu,
  `0x00011c54.fdata`) con el overlay de iconos de Gyarados de r3 → se fusiona el
  `.fdata` con `apply_image_patch` y queda un solo `[[romfs]]`.
- **No entra:** el repintado de Gyarados `0x738d2a35.fdata` (v5 roto; ronda 4
  `t_38d2d865` no APTO). Se omite el `[[romfs]]` de r3 y su derivado; el dump
  sirve su `0x738d2a35.fdata` original.
- **No cabe:** fila 14a `update-zona` (su `Update` en partida exige `runtime.toml`
  y sus `when`/`update` sobre `#4919` chocan con el texto estático de r3 en
  hueco 0); criterio 5 y H3 (pisan `#23/#537/#1097` y textos de H0; y entre sí
  49 celdas de edit y 440 slots). Van en fases separadas.

## 1. Fase A — abrir `banco-paridad-1.0` (firma todo lo que cabe junto)

Antes de abrir: retirar el banco único r3 si está instalado (no pueden convivir
dos `.pkmod` que llevan `LD_C0_R.BIN`/`LI_C0_R.IDX` en `payload/`):
`pkp mod uninstall banco-unico-3-0-0 --recompia "<Recompia>"`, y confirmar que
`mods/` no tiene otro `.pkmod` de banco. Instalar
`banco-paridad-1-0-0.1.0.pkmod`, arrancar con la copia de save de Edu que lleva
el disco H0 en el hueco 117 (`build/h0-banco-3.0.0/save-copia`), y abrir la bolsa.

| Fila | Qué se ve / qué hueco | Celdas (tabla fila/id/slot) | Firmar |
|---|---|---|---|
| **T1** texto R1 | Bolsa hueco 0: «Baya de prueba», Detalle «Descripción de prueba» | `#1097` 63 `+34` 2281→2963; `#4919` 2966 slots 0/2/3/5; `#4910` 2962/2963 | |
| **T2** texto R2 | Hueco 1: «Baya de prueba 2» / «Bayas de prueba 2», Detalle «Descripción de prueba 2» | `#1097` 64 `+34` 2282→2962; `#4919` 2965 slots 0/2/3/5 | |
| **T3** texto R3 | Hueco 2: nombre con « ♪» al final, sin cambiar la descripción | `text_ops` `#4919` 2282 slot 0/2/3/5 Append `'♪'` | |
| **D1** disco H0 | Bolsa pág. 4 fila 3 pos. 8 (hueco 117): «♪H0-NUEVO♪», Detalle «H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS» | `#1097` 54; `#537` 75; `#23` 619/620; `#4919` 161 y `#4905..#4913` 158 | |
| **D2** canción H0 | Reproductor de CD / DJ Rotom: suena la canción real de Edu (v1 ~213 s o v2 ~218 s) | `romfs` 3 de audio (`0x272c6efb.file`, `0x05d525ae.fdata`, `root.rdb`) | |
| **G3** icono | Lista y ficha Pokodex: icono de Gyarados rojo (ya firmado en r2; control) | `romfs` `0x00011c54.fdata` (iconos Gyarados + parche R1 Pikachu) | |
| **N1** control | Resto de la bolsa, discos, Pokémon y UI sin cambios; Gyarados se ve con su color original del dump | — | |
| **R** retirada | Al quitar el `.pkmod` todo vuelve a los md5 del dump | — | |
| **1 Load** | Bolsa hueco **32** (id 1320): el **nombre no cambia**, su **Detalle** pasa a «Descripción Load: entrada #4910 sustituida entera (hueco 32)» | `[[load]] #4910` desde `assets/load_4910_es.bin` (fila 1851 sustituida; 4000 filas) | |
| **5 Include** | Hueco **33**: nombre «Include anidado: hueco 33» | `include` `parches/padre.json` → `hijos/nieto.json`; `#4919` 2351 slot 0; `when version=3` | |
| **6 When** | Hueco **34** → «When A: fichas=6000 y version=3 (hueco 34)»; hueco **37** → «When B2: rama si no de una condicion falsa (hueco 37)»; **controles** huecos **35** y **36** NO cambian | `#4919` 1568 (fichas/version), 1661, y controles 2382/1100; `tokens` `fichas`+`version` | |
| **7 ConfigSchema** | Hueco **38** (id 1324): nombre «Objeto config: DEMO-ENCENDIDO (hueco 38)» | `ConfigSchema`, `config.json`, `#4919` id 2281 `langs=["es"]` | |
| **8 i18n** | Con idioma es, hueco **40**: «Texto i18n en español (ES; hueco 40)»; en los otros 8 idiomas: «Texto i18n por defecto (8 idiomas; hueco 40)» | `i18n/default.json` + `es.json`; `#4919` id 1892 (9 idiomas) | |
| **2 add/copy** | Objeto nuevo id **6000** «Césped de Prueba» / «Céspedes de Prueba», Detalle «Un césped inventado para el banco: no existe en el juego.» (**hay que sembrarlo en un hueco libre** de la copia con `Item.Set(6000,1)`; el save de H0 no lo trae) | `[[add]] #1097` fila 6000 (copia de 4001); `[[copy]]` 6000 → texto 4001; `#4919` 4001 slots 3/5; `#4910` 3998 horneado en el Load; `#4915` 4001 slots 3/5 | |
| **3 EditImage** | **R1**: icono Pikachu (especie 0025) a tablero; **R2**: en el campo, césped a cuadros cian/magenta (`#6187` tex 43/44); **R3**: BC6H sin pantalla trazada (se firma por relectura) | `edit_image` `#6187` tex 43/44 (R2a/R2b); `0xc884bce7.fdata` (R3, `0x593712c0`); R1 dentro de `0x00011c54.fdata` fusionado | |
| **14b composición** | Hueco 1: mismas celdas y mismo texto que T2; no añade celda nueva (comprobado idéntico a r3) | `pieza-nombre` `#1097` 64→2962; `#4919` 2965; `pieza-desc` `#4910` 2962 | |

**Notas de la Fase A:**
- El hueco 32 no cambia de nombre: solo el Detalle (el `[[load]]` sustituye todo
  el payload `#4910`; su fila 1851 es la descripción del objeto 1320).
- **G1/G2 Gyarados no está en la tabla de firma**: su overlay `0x738d2a35.fdata`
  no va en el banco (v5 roto, ronda 4 `t_38d2d865`). La fila G1/G2 queda fuera
  hasta que la ronda 4 sea APTO y se vea en pantalla.
- `doctor` da 1 aviso esperado: `#4919` id 2281 solo declara `langs=["es"]`; el
  guion de firma se hace en español.
- La fila 2 necesita un hueco libre con el item 6000; la fila **no** se puede
  firmar sin esa siembra (el save de H0 no lo lleva). Anotar el hueco elegido.
- Al terminar, retirar `banco-paridad-1-0` (vuelve el dump) antes de la Fase B.

## 2. Fase B — fila 14a `update-zona` (paquete aparte)

Con el dump limpio, instalar
`build/t_c8258cdd/demo-update-zona-0.1.0.pkmod` (sha256 `5d4034c8…`; aviso
esperado `[new code]` por `mod.dll`) y arrancar. En la bolsa, hueco **0**: en
zona 4 se lee «Baya de prueba»; al cambiar a zona 12, «Baya de noche» (y su
plural). Celdas: `#1097` 63 `+34` 2281→2963; `#4919` 2966 slots 0/2/3/5 con
`when zona=4|12`, `update=OnLocationChange`; `runtime.toml [source] zona="area"`.
Requiere el permiso de `[new code]` en Mods. Si no cambia, parar y anotar; no
seguir con otra fase encima. Desinstalar al terminar.

## 3. Fase C — filas 4 (EditMap) y 10 (MigrateIds), solo save

Sin `.pkmod` instalado. Usar **copias** del save activo (nunca el live):
- **Fila 4:** `pkp save edit-map --save <copia> --mod ejemplos/editmap-rejilla-3-0-0 --yes`
  (19 celdas de rejilla sobre `STGDAT02`: 4×4 de tierra sobre agua + 3 celdas
  agua→tierra; `grid_md5 86ad0271… → 42c66812…`). Se ve al entrar al mapa: esas
  19 celdas cambian; el resto igual. `undo` restaura.
- **Fila 10:** `pkp save migrate-ids --save <copia> --mod ejemplos/migrate-ids-3-0-0 --yes`
  (hueco **13** del save: id 2035 → 2036, 52 unidades; `inventory` payload
  `0x479AE3` cambia 1 byte). Se ve en la bolsa, hueco 13, el objeto 2036.
- Detalle exacto de comandos y evidencia: `informes/t_739db6cb/INFORME.md` y
  `informes/t_f15c9f6a/GUION-BANCO.md`. Dejar la copia como estaba con `undo`.

## 4. Fase D — criterio 5 (GBSound sin tope), paquete aparte

Con el dump limpio, instalar
`build/t_15db2ada-demo/gbsound-grow-demo-0.1.0.pkmod` (2.006.366.695 B, sha256
`d2dde907…`) y arrancar. El demo añade 10 discos nuevos (3 versiones cada uno,
30 pistas) y 2 bancos ampliados por `route="grow"` (`0x05d525ae.fdata`
`0x3a160928` 19.180 B comprimido, `root.rdb`, `0x272c6efb.file`). **Los 10
discos no vienen en el save**: el asistente debe sembrar sus ids de #1097
(filas 0,1,2,3,4,5,9,10,11,12) en huecos libres de una copia de save antes de
abrir; anotar cuáles. Sin siembra no hay disco en la bolsa y la fila no se puede
firmar. Se firma que al menos un disco nuevo suena, que sus 3 versiones se
ofrecen y que el banco `0x3a160928` sirve la entrada ampliada (el detalle de
celdas y la evidencia están en `informes/t_15db2ada/INFORME.md`). No declarar
✅ sin oír una pista en pantalla.

## 5. Fase E — H3 (`prueba-h3-reparto`), no entra en esta apertura

Lo que **sí** está en frío (informe `t_3226fea5`): fuente `mod.toml` de 210.074 B
(160 `[[edits]]` en `#23/#69/#537/#1097` + 528 `[[text]]`), `validate` 0/0,
`apply --dry-run` OK, 40/40 invariantes de reparto (`#69` fila/celda, 12 discos
nuevos, retirada de `[2279,2595]` sin tocar los 10 estáticos, `saltar_audio=True`
→ **sin audio/romfs**, el disco no suena). **Lo que exige partida:** ver los
discos nuevos y la retirada en juego exige tesoros/save con discos (plan A/B de
`t_c4abc095`); no se firma en pantalla en esta sesión. No se ha compilado un
`.pkmod` H3 en este tramo: la fuente está en el adjunto de `t_3226fea5` y el
paquete H3 deberá construirse en su fase. Todas las filas siguen 🟡.

## 6. Evidencia fría de la Fase A (workspace `t_99094237/evidencia/banco`)

- `01-validate.txt` — `pkp mod validate` del `.pkmod`: `OK (0 errores, 0 avisos)`;
  6 ediciones de bytes, 62 de texto, 7 ficheros de overlay.
- `02-apply-dry-run.txt` — `apply --dry-run` de la fuente compuesta: OK; `#4910
  193.248 → 193.386 B`; `when` 1568/1661/2351 aplican y 2382/1100 no; `dry-run:
  no se ha escrito nada`.
- `03-try-seco.txt` — `try --seco` del `.pkmod`: OK; instalaria en
  `mods/banco-paridad-1-0-0.1.0.pkmod`.
- `04-doctor.txt` — `sano con avisos (0 fallos, 1 aviso)` (idiomas sin rellenar
  de id 2281; esperado).
- `05-apply-yes-copy.txt` — `apply --yes` sobre copia limpia: `resultado: OK`;
  `LD_C0_R.BIN` sha `94712fd7…` y `LI_C0_R.IDX` `7ba0159a…`, idénticos a los del
  compilado; `0xc884bce7.fdata` `8a2d0b09ee1c…`; copia borrada después.
- `compile_1.log` — compilación: 80 ediciones, 21 tablas, 7 ficheros (2 contenedor
  + 4 `romfs` + `0xc884bce7.fdata`); sin `0x738d2a35.fdata`.
- `componer_4.out` — salida del compositor (celdas, fuentes y hashes; línea
  `romfs …/0x738d2a35.fdata OMITIDO`).
- Matriz de colisiones: `colisiones.txt` / `colisiones.json` en el workspace
  `t_99094237` (36 pares con choque; sin cambios: mide las 11 fuentes y ninguna
  cambió; `celdas_final.json` confirma `romfs: 4`).

## 7. Hashes de referencia (dump 3.0.0 → paquete, base `nup_dump/base/romfs`)

Dump intacto (solo lectura): `LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`,
`LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`, `0x00011c54.fdata` sha
`7f2dc33958b0…`, `0x738d2a35.fdata` sha `d7103a512d17…` (no se sustituye),
`0x05d525ae.fdata` sha `60dca3389427…`. Overlay servido: `LD_C0_R.BIN`
`94712fd7…`, `LI_C0_R.IDX` `7ba0159a…`, `0x00011c54.fdata` `bfff856adf79…`,
`0x05d525ae.fdata` `60dca3389427…`, `0xc884bce7.fdata` `8a2d0b09ee1c…`,
`0x272c6efb.file` `74719646cebf…`, `root.rdb` `8431a50a8507…`.
Un `RomFS:` del log debe decir **7** reemplazos (2 contenedor + 5 ficheros de
overlay). No debe aparecer `0x738d2a35.fdata` entre los reemplazos.
