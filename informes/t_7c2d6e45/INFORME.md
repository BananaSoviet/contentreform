# t_7c2d6e45 — Shinydex Gyarados: receta v2 por region/color (cabeza = cuerpo, corona por el mapa de sombreado, vientre con contraste)

Fecha: 2026-12-19/20. Workspace: `C:\Users\eduar\AppData\Local\hermes\kanban\boards\pokopia-mods\workspaces\t_7c2d6e45`
(scripts `probe_*.py`, salidas `18_*.txt`..`23_*.txt`, `analizar_v2.json`, `construir_v2.json`).
Dump 3.0.0 solo lectura: `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`.
Sin commit/push. No se toco `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md` ni docs vivos.
No se instalo ni lanzo el juego. `pyproject.toml` intacto; dependencias de decodificacion (`numpy`,
`imagecodecs`, `etcpak`, `pillow`, `scipy`) solo en `.venv` del workspace.

## 1. Diagnostico de la receta anterior (giro HSV global)

Regla anterior: todo pixel con alfa>0, S>=0.20 y H en [170,230) gira +160 grados en los 5 DXT1 1024²
del mundo (y en los 2 BC7 de iconos). Medido en el payload del mod anterior (`13_payload_pok.txt`):

| Region / color original | RGB original | Regla anterior | Resultado | Queja de Edu |
|---|---|---|---|---|
| piel azul claro (s0/s5) | (52,181,233) H197.2 | +160 → H357.2 | (239,53,58) escarlata | cuerpo OK |
| **azul oscuro** (s0: borde de labios, pliegues, sombra de escamas; **64,8 % de sus texeles en cabeza**, z>100) | (25,97,148) H204.9 | +160 → **H4.9** | (148,32,25) rojo teja/marron | **cabeza de otro tono** |
| blanco/gris de aletas y cresta (s0, S<0,10) | (214,217,214) | no entra en la banda (S<0.20) | sin tocar | — |
| **mapa de sombreado s4** (type 2 de mat0: cabeza/aletas; H221.5) | (7,81,243) | +160 → **H21.2** | (247,93,7) **naranja** | **cabeza/corona/aletas de otro tono** |
| menta del mapa de sombreado (boca, H162) | (0,255,179) | fuera de banda (H<170) | queda menta | (contraste naranja/menta) |
| crema del vientre y manchas (s5, H52) | (228,215,126) | no entra en la banda | sin tocar | — |
| **mezcla azul<->crema** del contorno ondulado y manchas (s5: 6.824 px con t en 0.15..0.85) | (150,198,180) | H 175..185 → girado a **rosa fucsia** (H 335..345) | tonos que no existen en la paleta | **"pixeles" / vientre sin definicion** |

Causa raiz del "tono distinto" en la cabeza: el material 0 (cabeza, aletas, cresta: sm0+sm2) es el
**unico** que lleva mapa de sombreado real (`(slot 4, type 2)`, `09_shader.txt`); el material 1
(cuerpo: sm1+sm5) lleva un `1x1` constante `(6.7,6.7,6.7)` como type 2. Con el giro global, el mapa
de sombreado quedaba naranja mientras el albedo del cuerpo iba a rojo: en sombra (que es donde se
ve el type 2) la cabeza/corona/aletas salian de otra familia. En el original ambos son azules
(albedo H197, sombreado H221), por eso sin mod no se nota.

**¿Shiny vanilla en el dump? `[NP]`.** Buscado: (a) censo de KOD de t_865c0001 (491.721 objetos):
un solo modelo `0x96e42e0b` -> un g1m `0x709613eb` -> un ktid `0xefb6f7f0`; (b) el ktid huerfano
`0xb81a6e13` (texstate `0xfc1bc4c9`, 6 pares) referencia **los mismos 5 g1t** (`0x68f55f96`,
`0x255da9c0`, `0xfd33cf35`, `0xb99c195f`, `0xb25fcecf`) + un BC4: no hay paleta alternativa;
(c) tabla de nombres de paquete: solo `PM00130_GYARADOSU_00_00` (sin variedad `_01`/shiny).
El shiny de Gyarados no existe como asset en 3.0.0 (es intercambio de paleta en tiempo de ejecucion).
**No se usa el zip de X/Y** (otra malla/UV): solo se cito como referencia de reparto de zonas.

## 2. Receta v2 (por region/color) — `tools/modelos/shinificar.py`

Papeles por `name_hash` (medidos con la malla y el ktid, `08_mesh/09_shader/15_uvmask/19_sm2pos`):

| g1t | slot | papel | regla |
|---|---|---|---|
| `0x68f55f96`, `0x255da9c0` | 0, 1 | `cabeza` — COLOR mat0 + type 19 gemela | albedo con vecino BLANCO |
| `0xfd33cf35`, `0xb99c195f` | 5, 6 | `cuerpo` — COLOR mat1 + type 19 gemela | albedo con vecino CREMA |
| `0xb25fcecf` | 4 | `sombra` — type 2 (SHADING) de mat0 | giro continuo de tono |
| `0x1969d79c`, `0x41a54d0b` | iconos BC7 | `icono` | regla anterior, sin cambios (G3 correcto) |
| BC5/BC4/DXT1 256²/1×1 | 3,8,9,11,12,14,17,18,20, 1×1 | — | intactos |

Anclas medidas (RGB 0..255): `AZUL=(52,181,233)`, `BLANCO_ALETA=(214,216,214)`,
`CREMA_VIENTRE=(228,215,126)`. Destino: `TONO_ROJO=357.24` (= 197.24+160, el rojo del cuerpo que
Edu dio por bueno), conservando S y V de cada pixel. Banda de la familia azul: H∈[180,235),
S>=0.25. Tolerancia de mezcla: residuo <=18 sobre la recta vecino↔AZUL (los grises de s5 caen a
~33 y no entran).

- **Mezcla/antialias**: para cada pixel sobre la recta vecino↔AZUL, su fraccion `alpha` de azul se
  estima proyectando y se le suma `alpha*(ROJO-AZUL)`. Una mezcla al 50 % sale exactamente a medio
  camino entre vecino y ROJO: no aparecen rosas/verdes que no esten en la paleta.
- **Familia azul restante** (azul oscuro, sombras azuladas, grises azulados con S>=0.25): H fijo
  `TONO_ROJO`, S y V propios. Ya no se dispersa en H 350..30.
- **`sombra` (s4)**: giro continuo `GIRO_SOMBRA=+135.74°` (TONO_ROJO-221.5) de todo pixel opaco,
  S y V intactos. El degradado menta (boca, H162) gira con el (→H298, violeta) para no dejar cortes.
- **Iconos**: ruta `_regla_icono` sin tocar (misma de antes).

## 3. Tabla de color region a region (textura decodificada, mip0)

Texto plano (regla aplicada a las texturas originales decodificadas, `20_receta_v2.txt`) y
comprobado en el payload ya construido (`21_verifica_payload.txt`).

### `s0` / `s1` — cabeza (mat0 COLOR + gemela)

| Region | px | Antes | Receta v1 | **Receta v2** |
|---|---|---|---|---|
| piel azul claro | 446.217 | (52,181,233) H197 | (238.8,53,58) H357 | **(233,52,60) H357** |
| azul oscuro (labios/pliegues) | 74.450 | (25,97,148) H205 | (148,32,25) H5 | **(148,25,31) H357** ← mismo tono que el cuerpo |
| blanco aletas/cresta | 365.576 | (214,217,214) | igual | (214,217,214) sin tocar (4.946 px de borde azul↔blanco pasan a rosa palido, cambio max 29) |
| gris | 25.323 | (184,185,184) | igual | igual, 0 tocados |
| boca | 64.350 | (129,50,55) | igual | igual, 0 tocados |
| lengua | 68.170 | (225,123,118) | igual | igual, 0 tocados |
| azul residual | 166 | — | — | gris-azulado palido S<0.25 (0 con H en banda y S>=0.25) |

Payload: `cabeza 0x68f55f96 azul_familia=0 azul_restante=0 rojo=584.206 medio (216,49,54) H357.9`.

### `s5` / `s6` — cuerpo (mat1 COLOR + gemela)

| Region | px | Antes | Receta v1 | **Receta v2** |
|---|---|---|---|---|
| piel azul claro | 634.679 | (52,181,233) | (238.8,53,58) | **(233,52,60)** (payload: (239,53,58) H355.3) |
| crema vientre/manchas | 365.950 | (228,215,126) | igual | **igual**, 0 tocados (3.738 px de borde azul↔crema pasan a crema-rojo, cambio max 30) |
| mezcla azul↔crema (t 0.15..0.85) | 6.824 | medio (150,198,180) | rosas/fucsias H335..345 | **(233,139,101)** = medio entre crema (228,215,126) y rojo (233,52,60) |
| lavanda (dientes) | 23.984 | (214,217,215) | igual | igual, 0 tocados |
| gris | 1.163 | (172,176,183) | igual | igual, 0 tocados |
| azul residual | 220 | — | — | gris-azulado palido S<0.25 (0 con H en banda y S>=0.25) |

### `s4` — mapa de sombreado (type 2 de mat0)

| Region | px | Antes | Receta v1 | **Receta v2** |
|---|---|---|---|---|
| azul electrico | 908.921 | (7,81,243) H221.2 | (247,93,7) H21 naranja | **(243,7,19) H356.9 rojo** |
| menta (boca) | 86.265–101.369 | H162 | H162 (sin girar; corte seco con el naranja) | **H297.9** (237,0,246) giro continuo |

Payload `sombra 0xb25fcecf`: H medio 350.6, S 0.975, V 0.963; 908.632 px en H 330..10.

### Iconos (`0x00011c54.fdata`, BC7, sin cambios de receta)

| g1t | px repintados | transparencia |
|---|---|---|
| `0x1969d79c` 256² (156 recorte) | 3.026 / 65.536 (4,62 %) | alfa cambiada 352 px (max 90), igual que antes |
| `0x41a54d0b` 64² (48 recorte) | 520 / 4.096 (12,70 %) | alfa cambiada 225 px (max 104) |

## 4. Artefactos y validacion

- `build/shinydex-gyarados/payload/.../0x738d2a35.fdata` 719.767.549 B
  sha256 `5f0a8d08e8a76f794577b690ac941b46a68a5dd3f1d5059b5d6956f0225e8838`
  (original dump `d7103a512d173309ffd9af157741398b3ecffb284c498f38caca851e9d452cba`), mismo tamano.
- `.../0x00011c54.fdata` 142.246.378 B sha256
  `352787a43c34a6f0926b0af0215cd7ffb4aa163132d7fe0c4056f5c918652b3d`
  (original `7f2dc33958b035eb975fc1bd7028fa1a38086a36ed38e9aa80b0ad4788bfd223`), mismo tamano.
- `build/pkmod/shinydex-gyarados-0.1.0.pkmod` 850.472.223 B sha256
  `6442e5af29a06068003b407b75334c43d057f9357cf459b91ac433b1fa9096e7`.
- Escritura `fdata.slot_entry` en las 5+2 ranuras (mismo offset/entry_size); `root.rdb`
  7.711/7.711 y 7.872/7.872. `mod.toml` regenerado con la receta v2 en `why`/comentarios.
  Mismo layout: 1 `[[romfs]]` mundo (`route=slot`) + 1 `[[romfs]]` iconos.
- `pkp mod validate build/shinydex-gyarados --container <dump>`: OK (0 errores, 0 avisos).
- `pkp mod validate build/pkmod/...pkmod --container <dump>`: OK (0 errores, 0 avisos).
- `pkp mod apply build/shinydex-gyarados --container <dump> --dry-run`: OK.
- `pkp mod try build/shinydex-gyarados --container <dump> --recompia ... --seco`: validado 3.0.0;
  instalaria en `mods/`, `order += "shinydex-gyarados"`; no escribe nada.
- `pkp mod doctor ...pkmod --dump <dump>`: sano (0 fallo(s), 0 aviso(s)).

## 5. Limites y lo que queda [NP] / sin verificar

- **Confirmacion en juego pendiente** (Edu/asistente; no se lanza el juego). Lo medido es la
  textura decodificada y el payload; el render software propio (`render_v2_lado.png`) no emula el
  cel-shading con mapa de sombreado, asi que **no** distingue v2 de v1 (mismo conteo de rojo/crema).
- **Corona de tres puntas**: su geometria (vertice sm2 con y>255, `19_sm2pos.txt`: 98 verts en
  x[-6,6], y[256,308], z[20,124]) mapea sobre la **misma hoja blanca de s0** que las aletas
  dorsales (`x[222,801] y[124,248]`; 15.814 texeles, zmin 20..86). No se puede pintar la cresta sin
  pintar las dorsales: el "rojo mas oscuro" de la corona se espera del **mapa de sombreado ya en
  rojo** (en sombra el type 2 muestra un rojo H356.9 (243,7,19), oscurecido por la luz); antes
  mostraba naranja H21 = marron casi negro. Si Edu quiere la cresta mas oscura que las dorsales,
  hace falta trabajo de malla/UV aparte (fuera de esta tarjeta).
- El menta de la boca (s4) pasa a violeta H298 por el giro continuo (antes quedaba menta con un
  corte seco junto al naranja). Si se prefiere conservar el menta, es un parametro
  (`_regla_sombra`) a decidir tras verlo en juego.
- Quedan 166 px (s0) y 220 px (s5) de gris-azulado muy palido (S<0.25) sin repintar: 0,02 % del
  mapa; son bordes con alpha/dilucion, no pigmento.
- El payload de iconos se ha recompilado con el mismo codigo pero zlib 1.3.1 / Python 3.12 (la
  tarjeta anterior uso 1.3.2 / 3.11): el contenido BC7 decodificado es el mismo (misma regla, mismos
  conteos), el sha256 del fdata puede diferir del paquete anterior solo por la compresion.
- No se ha ejecutado la suite completa del kit (el cambio solo afecta a `shinificar.py`, sin tests
  que lo referencien: `grep -rln shinificar tests/` vacio).
