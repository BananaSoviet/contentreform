# H0 completo en 3.0.0 — los 6 atributos corregidos y listas A/B/C — t_f44e3fe5

Tarjeta: `t_f44e3fe5` (board `pokopia-mods`). Fecha: 20-dic-2026.
Todo **solo lectura** sobre el dump 3.0.0; no se instala ni se lanza el juego.
Marcas: **[P]** medido con sonda y salida (en `evidencia/`), **[I]** inferencia,
**[NP]** no probado (con la prueba que falta).

## 0. Resumen

Se arreglan en `tools/h0/construir_guion_h0.py` y en el builder
(`tools/mixtapes/construir.py`, `inventario.py`) los 6 atributos que el censo
`informes/t_edf6ef56/INFORME.md` §3 marcaba como NO CUMPLIDOS o PARCIALES, y se
miden las semánticas de §8 en frío. Reglas comunes en **`pokopia/discos.py`**
(fuente única para H0 y builder) y `pokopia/rdb.py` (root.rdb derivado).

- H0 regenerado en `build/guion-h0-disco-3.0.0/` (mod.toml 22.710 B; audio
  derivado srst 967.433.368 B + fdata 918.225.824 B + root.rdb 6.156.592 B) y
  compilado a `build/compilados/guion-h0-disco-0.1.0.pkmod`
  (**2.026.624.450 B**, sha256 `8eaaea741e49b0df63a04c43abd5912e3f283b603b3bec08152609d8422db553`).
- Builder regenerado en `build/mixtapes-r3/pack/` (`gbsound-mixtapes-r3@0.1.0`,
  disco «♪Mixtape del canutito♪», 2 versiones, fila `#1097` 1, ordinal 0,
  nameIndex 158, icono propio cabeza 3684) y compilado a
  `build/compilados/gbsound-mixtapes-r3-0.1.0.pkmod`
  (**2.026.621.964 B**, sha256 `2a7c402abf4173ce799586109bba505e032d328753765503ceaabf3782ed2743`).
  Ojo: al regenerarlo a las 17:28 el builder ya incluía cambios concurrentes de
  otra tarjeta (`retirar`/`reparto #69`: 8 filas de `#69`, 16 ediciones de bytes
  en vez de 8); `validate` 0/0 igual. Este informe solo responde de los campos
  de esta tarjeta.
- `mod validate` **0 errores / 0 avisos**, `mod apply --dry-run` **OK**,
  `mod try --seco` exit 0 e invariantes de layout **0 fallos** en los dos.
- **No** se compila ni compone el banco único r3+: lo hace la coordinación.
- Firmas pendientes de Edu en juego: forma `CD `, icono propio, A/B/C separadas,
  modo +5, cola k y valores propios de +16/+32 (ver §5).

## 1. Tabla antes / después por atributo

Valores del H0 vigente anterior (`build/pkmod/banco-unico-3-0-0-0.1.0.pkmod`,
censado en `t_edf6ef56`) y del regenerado (`evidencia/02_apply_dryrun.txt`,
`03_try_seco.txt`, `08_invariantes_h0.txt`). Lo mismo aplica al builder
(`evidencia/05_builder_apply_dryrun.txt`, `06_builder_try_seco.txt`,
`09_invariantes_builder.txt`).

| # | Atributo | Antes (H0 r2) | Después (H0 r3 y builder) | Marca |
|---|---|---|---|---|
| 1 | `#1097` `+16` | 2284 (= fila 2283, donante) **colisión** | **2600** (primer hueco ≥2600; ninguna de las 6.000 filas lo usa) | [P] |
| 1 | `#1097` `+32` | 7694 (= fila 2283) **colisión** | **7779** (primer hueco ≥7705; ninguna fila lo usa) | [P] |
| 1 | efecto de la colisión | D1/D2 sonaron y salieron en bolsa (firma anterior); no se vio efecto | ya no hay valor compartido con otra fila | [P]/[NP] |
| 2 | `#537[75]` cola | `(2,0,0,0,0,0)` = forma de 1 versión con 2 versiones (`COLA_ORD=(2,0,0)` a HEAD) | **`(1,1,0,0,0,0)`** = `(k,k,0,0,0,0)` con k=1 (moda de 16 discos de 2 versiones: k=1 en 8) | [P] forma / [NP] k |
| 2 | builder: cola `#537[0]` | heredada del donante (`donor_tail` del commit anterior, no medida aquí) | **`(1,1,0,0,0,0)`** (misma regla `K_POR_NVER`, 2 versiones) | [P] forma |
| 3 | `#23` flags A / B / C | A `0x100`, B `0x100`, C `0x100` | **A `0xB00`, B `0x100`, C `0xB00`** (vanilla: A y C 0xB00 en 106/106; B 0x100 en los 83 cues del grupo (1,1,0)) | [P] forma / [NP] admite 0x100 en A/C |
| 4 | Nombre slots 3 y 5 (y DE 3..5) | `♪H0-NUEVO♪` sin prefijo | **`CD ♪H0-NUEVO♪`** (ES/FR), `CD con ♪…♪` (IT), `copy of/copies of <ininameicon>“♪…♪”` (EN), `CD mit/CDs mit <ininameicon>♪…♪` (DE 3/4/5) | [P] forma / [NP] pantalla |
| 5 | Modo de bitrate KA1A | **−5** | **+5** (como las 145 pistas del srst 0x272c6efb y las 3 listas vanilla) | [P] |
| 6 | Icono (`+26`) | 14916 → cabeza 3678 heredada (5 discos) | **14922 → cabeza 3684**, sin discos, sprite `item_3684` (atlas BC7 g1t 0xa0ce9914, tabla 0xb4b1fe49 idx 374 pág. 1) | [P] forma / [NP] que se pinte en pantalla |
| 6 | Modelo (g1m) | no localizado | **no localizado [NP]**: no hay cadena por fila ni en `#45`/`#47`; ver §3.6 | [NP] |
| 7 | `#537` listas A/B/C | las 3 = `(619,620,0)` (duplicadas) | **A=[619,622] B=[620,623] C=[621,624]**: 6 filas `#23` propias (2 versiones × 3 listas), mismo `cue_id` por versión. Builder: A=[0,6] B=[2,8] C=[4,10] (6 filas propias) | [P] forma / [NP] contexto |
| 8 | Grupo `+42/+45/+48` | `(10,3,1)` (heredado del donante 2283) | **`(1,1,0)`** (el de los 43 discos con lista B 0x100, srst externo; casa con el banco 0x3a160928) | [P] correlación / [NP] semántica |
| 8 | Ordinales `[50,51]` sin disco | no medido | medido: son cues de 1 versión (`dur=0`), no discos (§3.8) | [P] |
| — | Fila `#1097` 54 | plantilla con campos del donante 2283 | clon de la fila **3751** (grupo (1,1,0)) + campos propios: `+34=158`, `+38=19206`, `+39=75` | [P] |

Audio: las 2 pistas nuevas (v1 212,892 s; v2 217,600 s) están al final del srst
0x272c6efb (145 → 147 pistas, prefijo vanilla byte a byte intacto), modo **+5**,
2 canales, 48.000 Hz, bucle 0; banco 0x3a160928 121.520 → 122.288 B (145 → 147
streams, +2 chunks config/sonido), mismas dos pistas que antes (mismo sha256 de
audio fuente). El builder añadió sus 2 streams con nombres `GBS_MIX_*` en el
mismo banco (mismo hueco: 56 B libres).

## 2. Evidencia de validación en frío

| comprobación | H0 | builder r3 | salida |
|---|---|---|---|
| `pkp mod validate --container <copia>` | OK **0 errores, 0 avisos** | OK 0/0 | `01_validate.txt`, `04_builder_validate.txt` |
| `pkp mod apply --dry-run` | OK, no escribe | OK, no escribe | `02_apply_dryrun.txt`, `05_builder_apply_dryrun.txt` |
| `pkp mod try --seco` | exit 0, valida contra romfs | exit 0 | `03_try_seco.txt`, `06_builder_try_seco.txt` |
| invariantes de layout | **0 fallos** | 0 fallos | `08_invariantes_h0.txt`, `09_invariantes_builder.txt` |
| `pkp mod compile` → `.pkmod` | exit 0, 2.026.624.450 B, sha `8eaaea74…db553`; validate del pkmod OK (1 aviso normal sin contenedor), doctor sano | exit 0, 2.026.621.964 B, sha `2a7c402a…2743`; validate del pkmod OK | `10_compile_h0.txt`, `11_compile_builder.txt`, `13_validate_pkmod_h0.txt`, `14_doctor_pkmod_h0.txt`, `15_validate_pkmod_builder.txt` |
| tests del kit (`test_mixtapes_dump`, `test_fdata_grow`, `test_rdb_derivar`) | 27 passed (ronda propia) / 29 passed al cierre (con tests añadidos por otro worker) | — | — |

Invariantes medidas (`verificar_salida.py`, `08`/`09`):

- `root.rdb`: 6.156.592 B, **65.017/65.017 entradas**; solo difieren
  `0x272c6efb` (srst) y `0x3a160928` (banco).
- `0x05d525ae.fdata`: 918.225.824 B **igual que el dump**; los bytes distintos
  (841.054.121..841.073.329) caen **dentro** de la entrada del banco
  `[0x32217790..0x3221c2b4)`; banco 121.520 B/145 streams → 122.288 B/147
  streams, los 2 nuevos externos con su nombre descifrado correcto y el resto
  (`snd.parse`) intacto.
- `srst 0x272c6efb`: 946.606.936 → 967.433.368 B; 145 → 147 pistas; prefijo
  vanilla intacto; nuevas: idx 146 `0xC0FFEE01` (10.218.824 muestras, 212,892 s)
  e idx 147 `0xC0FFEE02` (10.444.800, 217,600 s), `mode=+5`, 2 ch, 48 kHz,
  `loop_start=0`.
- `02_apply_dryrun.txt` muestra las 8 celdas de bytes exactas: `#23` 10
  tramos/34 B (6 filas), `#537` 4/14 B, `#1097` 9/17 B (solo fila 54), y los
  textos con `CD ` en slots 3/5 (ES/FR), DE 6 slots y JP solo slot 0.

## 3. Semántica medida en frío (`evidencia/07_semantica.txt`)

Sonda `sondas/sonda_semantica.py` (solo lectura, 3.0.0):

### 3.1 `+16` y `+32`
- 58 discos (`#1097` con `+20==48`): `+16` 58 valores únicos 1303..2599; `+32`
  58 únicos 7647..7704. Primeros huecos reales en la tabla: `+16` → 2600, 2601,
  2625…; `+32` → 7779, 7780… (`7705..7778` los usan filas 3900..3930).
- Relación medida por grupo: `(1,1,0)` **+16 − ord = 1302** (constante, ord
  1..43); `(10,3,1)` **+16 = fila+1** (ord 55..64); `(11,4,2)` **+16 = fila**
  (ord 70..74). `+32` es **monótono en el ordinal** en los 3 grupos (7647..7704
  siguiendo el orden de catálogo) → **[I]** `+32` es el id/posición de catálogo;
  `+16` es otro id único con fórmulas distintas por grupo, uso interno **[NP]**.
- Colisión anterior: `+16==2284` y `+32==7694` los usaba solo la fila 2283 del
  donante (el H0 los repetía). La firma previa (D1 sale en bolsa, D2 suena) no
  mostró efecto; aun así se asignan valores libres 2600 y 7779. Si `+16`/`+32`
  fueran clave única, ya no colisionan [NP su lectura en el juego].

### 3.2 Cola de `#537` (`k`)
Distribución en 58 discos (+ ord 51): nver=1 k∈{1:9, 2:8, 3:6, 4:4} (y k=0 en
ord 51); nver=2 k∈{1:8, 2:3, 3:2, 4:3}; nver=3 k∈{1:3, 2:10, 3:3}. La moda por
nº de versiones es **1→1, 2→1, 3→2** (antes el H0 ponía forma de 1 versión con
2 versiones). `k` no correlaciona con el grupo ni con la duración; semántica
**[NP]**; se elige la moda de vanilla.

### 3.3 Grupo ↔ flags de lista B
En 58 discos (318 filas `#23`): lista **A**: 0xB00 en 106/106; **C**: 0xB00 en
106/106; **B**: `(1,1,0)`→0x100 (83), `(10,3,1)`→0xA00 (15), `(11,4,2)`→0xB00
(8). El grupo `+42/+45/+48` decide la lista B 1:1 (dónde vive el audio B). H0 y
builder usan **`(1,1,0)`** con B `0x100`, que es la forma de los 43 discos con
srst externo (nuestro stream B está en el banco fdata). A y C usan `0xB00`
como los 58 discos. Que el juego admita `0x100` en A/C (en vanilla no aparece
salvo en el ord 50 no-disco) queda **[NP]** en juego; no queda alternativa
vanilla mejor.

### 3.4 Icono / modelo
- Cabezas `cd_visual` (`+8=1`, `+16=9900`, `+20=0`, `+32=9900`, `+26=11238+h`,
  `+42=1`, `+46=18`): 23 con forma, de ellas 11 usadas por discos (3674..3683,
  3748), **12 con sprite `item_<cabeza>` y sin discos** (3684..3694, 3700). El
  builder usa la primera libre por defecto; el H0 usa **3684** (refs por `+26`
  = 0 en el dump). El sprite existe en la tabla texinfo `0xb4b1fe49` (g1t
  `0xa0ce9914`, 8.388.684 B, atlas 2048×2048 BC7 ×2; UV `[0.334,0.7051,…]`).
  **[NP]** que el juego pinte ese sprite en la ficha/bolsa.
- **Modelo (g1m)**: sigue sin cadena localizada. Negativas previas
  (`t_edf6ef56` §2.5): `#45`/`#47`/`#48` no llevan cadena por fila; barrido de
  las 12.897 entradas del contenedor no encuentra los `+32` ni los `cue_id` en
  otra tabla; los iconos van por `+26`→cabeza→sprite; el modelo probablemente
  se resuelve por nombre de entidad (`R_…`) como en 2.0.1a y falta el catálogo
  de nombres de 3.0.0. Queda **`[NP]`** (prueba que falta: catálogo de
  entidades/nombres de 3.0.0 y/o volcado en runtime del handle del disco).

### 3.5 Listas A/B/C (§7)
`#537` tiene 3 listas de 3 u16 (`A`, `B`, `C`) + cola. Vanilla: nunca comparten
fila (0/58); por versión hay 3 filas `#23` con flags A=0xB00, C=0xB00 y B según
grupo; la lista B es la de las filas de `#23` usadas por discos (`300..618`).
En el H0 anterior las 3 apuntaban a las mismas 2 filas (619,620) con flags
0x100. Ahora **cada lista tiene sus propias filas** (A 619/622, B 620/623,
C 621/624) con los flags de vanilla, y las 3 comparten `cue_id` por versión
(una pista en el srst y un stream en el banco, límite de hueco: 25 streams).
Vanilla usa además 3 audios distintos por versión (probe 3: PCM sha distintos
A/B/C en el disco 2279); replicar 3 audios por versión multiplicaría el srst
×3 (36 MB por disco de 2 versiones). **[NP]**: cuál de las 3 listas lee el juego
en cada contexto (bolsa, reproducción, detalle) — requiere banco en juego; si
pidiera cue_id distinto por lista, bastaría dar otro `cue_id` y 2 pistas más.

### 3.6 Textos (prefijo `CD `)
Plantillas medidas en los 58 discos y aplicadas por `pokopia/discos.py`:
ES/FR `CD {n}` en 3 y 5; IT `CD con {n}`; EN `copy of <ininameicon>“{n}”` (3) y
`copies of <ininameicon>“{n}”` (5); DE 6 slots (`CD mit …{n}` en 3/4 y `CDs mit
…{n}` en 5); JP solo slot 0; zh-TW/kr/zh-CN sin prefijo en 3/5. H0 escribe
`♪H0-NUEVO♪` y el builder `♪Mixtape del canutito♪` con esas formas
(`02_apply_dryrun.txt`, `05_builder_apply_dryrun.txt`).

### 3.7 Ordinales `[50,51]` sin fila de disco (§8)
- **ord 50**: `#537[50]` A=B=C=[126], cola `(2,0,0,0,0,0)`; `#23[126]` cue_id
  `0xBAB0F706`, `dur_s=0`, `loop_s=0`, flags `0x100`; ese cue_id **sí está**
  en el srst 0x272c6efb (145 pistas). Ninguna fila `#1097` lleva `+39==50` ni
  `+38==256*50+6`.
- **ord 51**: `#537[51]` A=B=C=[594], cola `(0,0,0,0,0,0)`; `#23[594]` cue_id
  `0xEE2E261B`, `dur_s=0`, `loop_s=0`, flags `0xA00`; ese cue_id **no está**
  en el srst. Tampoco hay fila `#1097`.
→ Son filas de ordinal/cue **sin disco** (cues de sistema/menú o restos), con
1 sola fila y sin cola (o cola 2,0,..); no son discos retirados con fila
borrada. Su semántica exacta queda **[NP]**; no se tocan.

## 4. Cambios en código

- **Nuevo `pokopia/discos.py`**: constantes y reglas medidas compartidas por H0
  y builder (forma de fila, `FAMILIA_BASE`, grupo `(1,1,0)`, flags A/B/C,
  `K_POR_NVER`, plantillas de nombre por idioma, `fila_disco_nueva`,
  `fila_ord_nueva`, `huecos_campo`, `cabezas_sin_discos`).
- **Nuevo `pokopia/rdb.py`**: derivación de `root.rdb` (`derivar_root_rdb`)
  reutilizada por H0 y builder (antes duplicada).
- **`tools/h0/construir_guion_h0.py`**: fila 54 clon de la 3751 + `+16=2600`,
  `+32=7779`, cabeza 3684 (icono propio), grupo `(1,1,0)`, 6 filas `#23`
  propias, cola `(1,1,0,0,0,0)`, flags A/B/C `0xB00/0x100/0xB00`, nombres con
  formas medidas, bitrate `+5`, nombre de banco ASCII verificado.
- **`tools/mixtapes/construir.py` + `inventario.py`**: mismas reglas para N
  discos × 1..3 versiones; icono propio por defecto (cabezas sin discos),
  `+16/+32` en huecos, grupo/flags/cola/listas iguales al H0; soporta
  `route=grow` del banco. `app.py`: nota de catálogo actualizada (12 cabezas
  propias + 11 usadas; `+16/+32` propios; sin icono/modelo pintado).
- **`docs/GUION-BUILDER-MIXTAPES-1.0.md`**: paso de icono/modelo actualizado.

## 5. Qué queda para la firma de Edu / coordinación

1. **Componer** el banco único r3+ y **arrancar** (Edu; no hecho aquí).
2. Firmar en juego: nombre con forma `CD ` en slots 3/5, icono `item_3684`
   propio, 3 listas A/B/C separadas, pistas con modo +5 (calidad/frame),
   valores propios `+16=2600`/`+32=7779` y cola k=1.
3. `[NP]` abiertos: semántica de `+16`, `+32`, `k`, grupo y ord 50/51; modelo
   3D (catálogo de entidades 3.0.0); si A/C admiten `0x100` o si el juego exige
   `cue_id` distinto por lista.

## 6. Reproducir

```bash
PY=<python 3.11 con numpy>
cd C:/Proyectos/dev/contentreform-kit
$PY informes/t_f44e3fe5/sondas/sonda_semantica.py > informes/t_f44e3fe5/evidencia/07_semantica.txt
$PY informes/t_f44e3fe5/verificar_salida.py build/guion-h0-disco-3.0.0
$PY informes/t_f44e3fe5/verificar_salida.py build/mixtapes-r3/pack
$PY pkp.py mod validate build/guion-h0-disco-3.0.0 --container build/banco-unico-3.0.0-copia-contenedor
$PY pkp.py mod apply build/guion-h0-disco-3.0.0 --dry-run --container build/banco-unico-3.0.0-copia-contenedor
$PY pkp.py mod try build/guion-h0-disco-3.0.0 --seco
```

Ficheros: `evidencia/01..09_*.txt`, `evidencia/10_compile_h0.txt`,
`evidencia/11_compile_builder.txt` (si el compile terminó OK),
`sondas/sonda_semantica.py`, `verificar_salida.py`.
