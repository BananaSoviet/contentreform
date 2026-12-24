# t_130cbd5b — Gyarados ronda 3 (revisión 2): receta v5 por pieza anatómica

Fecha: 2026-12-20. Worker. Dump y save en solo lectura. Sin commit/push. No se ha instalado ni lanzado nada.

## 0. Qué pedía el revisor y qué se ha hecho

| hallazgo del revisor | estado | dónde se comprueba |
|---|---|---|
| 1. No existía el mapa anatómico g1t → pieza | **hecho**: `tools/modelos/piezas.py` (nuevo) rasteriza la huella UV de las componentes conexas del g1m y agrupa 11 piezas; tabla por pieza/g1t con texeles, caja 3D y RGB antes/después (§2, §4) | `piezas.py --romfs … --build build/shinydex-gyarados --json piezas_v8.json` |
| 2. Cabeza fuera de contrato (rojo brillante ≠ cuerpo) | **hecho**: la cabeza usa el mismo destino que el cuerpo `[233,52,60]` (`cabeza_igual_cuerpo` = `cuerpo_rojo_crema` en la recta rojo↔blanco); medido: cabeza `(239,53,58)`, cuerpo `(240,53,58)` | §3, §4, test `test_cabeza_igual_al_cuerpo_y_aletas_blanco` |
| 3. Corona nunca localizada sobre los cuernos | **hecho**: `corona` = SM0, 4 componentes, caja y `[208.6,290.3]` (encima de la cabeza, que acaba en 211.2), 29.882 texeles, todos `(25,97,148)` → `(148,29,33)` rojo oscuro | §2, §4 |
| 4. Aletas y punta de cola gris/rosa-blanco | **hecho**: `aletas_blanco` = `solido (252,252,252)` sobre `aleta_mejilla, aleta_dorsal, aleta_cola, espigas, frillo`; medido: aletas y espigas `(255,255,255)`, membrana de cola `(255,254,254)` | §4, render §5 |
| 5. Cuerpo con gris/blanco en naranja/rosa sin justificación UV | **hecho**: el cuerpo ya no usa rampa por V; `proyeccion` cuantizada azul↔crema → rojo↔crema y `palidos (S≤0,18) → crema`; medido: blanco/gris/lavanda del cuerpo → `(231,215,123)` crema | §3, §4 |
| 6. `medir_regiones_r3.md` imprimía RGB > 255 | **causa hallada y arreglada**: bug de numpy 2.4.6 en la media float32 con eje 0 a partir de ~1e5 filas; tablas y gates acumulan en float64 y hay test que lo guarda | §6 |

## 1. Causa raíz medida de los fallos de la r2

1. **Cabeza, corona y punta de cola «igual que r1»**: en la r2 el mapa de sombreado `0xb25fcecf` (MAT0, `type 2`, 1024², 100 % opaco) se giraba con `giro_tono` +135,74°: azul `(5,80,255)` → rojo casi puro `(255,4,9)`. Ese mapa se **multiplica** con el albedo en MAT0, que comparte UV con cabeza, cresta, aletas, cola y boca (en MAT1–MAT3 el type 2 es un 1×1 con α=0,312 y factor ~0,7, por eso el cuerpo no se oscurecía). Resultado: albedo `(238,53,58)` × sombra roja ≈ carmesí oscuro, corona blanca × sombra roja = burdeos, membrana de cola teñida.
   **Arreglo**: `solido` blanco `(255,255,255)` = identidad; la cabeza iguala al cuerpo por sí sola.
2. **Píxeles sin colorear del cuerpo**: `color_a_tono` solo cubría la recta ancla↔vecino (`tol_mezcla=18`) y la banda de tono; quedaban fuera blancos (23.673), lavanda (15.128), grises (4.974) y «otro» (3.957) del cuerpo, que se veían como blancos/grises/azulados.
   **Arreglo**: `proyeccion` de cobertura total (todo texel opaco de la pieza va a la recta destino) + `palidos → crema`.
3. **Aletas/membrana grises**: el blanco del atlas de la cabeza (`0x68f55f96`) era `(214,217,214)` con gris `(184,185,184)`; la r2 no lo repintaba (quedaba fuera de la máscara) o lo mandaba a rosa `(251,211,214)`. La cresta y la aleta comparten isla UV en el dump, así que clasificar por color no las separa.
   **Arreglo**: máscaras por pieza anatómica (no por color) + `solido` blanco para aletas/espigas/frillo/membrana y `solido` rojo oscuro para la corona.
4. **Por qué la r2 no lo veía**: los gates de la r2 solo contaban azules y pálidos fríos; la corona en `(25,97,148)` y las aletas en blanco-rosado pasaban el gate. Ahora hay gate `sin_clasificar` (texeles de pieza que ninguna regla reclama, con desglose por pieza) además de los de color.

## 2. Diagnóstico #1: mapa anatómico g1t → pieza

`tools/modelos/piezas.py` (nuevo en esta ronda) lee el g1m `0x709613eb` del bundle `0x738d2a35.fdata`, separa las **componentes conexas** de cada submalla por índices de triángulo, rasteriza la **huella UV** de cada componente en la rejilla 1024² del atlas y agrupa las componentes en 11 piezas declaradas en `receta.piezas.definiciones` (submalla + raíces). La misma máscara es la que usa el pintor (`shinificar.preparar_mascaras`), así que lo que mide la tabla es exactamente lo que se pinta.

| pieza | SM/mat | comp | texeles | caja 3D x / y / z | clases antes -> después (RGB medio) |
|---|---|---|---|---|---|
| **corona** | SM0 mat0 | 4 | 29882 | [-57.2, 57.2] / [208.6, 290.3] / [120.8, 175.8] | azul_oscuro 29882 (25,97,148) -> (148,29,33) |
| **cabeza** | SM2 mat0 | 1 | 76890 | [-35.1, 35.1] / [129.4, 211.2] / [94.8, 181.2] | azul_claro 76890 (52,181,233) -> (239,53,58) |
| **frillo** | SM2 mat0 | 2 | 56375 | [-35.4, 35.4] / [198.5, 255.7] / [94.3, 170.1] | azul_claro 55929 (52,180,232) -> (255,254,254)<br>azul_oscuro 12 (33,119,152) -> (255,255,255)<br>otro 434 (68,143,203) -> (255,249,251) |
| **mandibulas** | SM2 mat0 | 2 | 42542 | [-21.4, 21.4] / [132.7, 199.1] / [132.7, 176.1] | boca 42542 (129,50,55) -> (132,49,49) |
| **boca_fondo** | SM2 mat0 | 8 | 52235 | [-42.1, 42.1] / [136.1, 226.9] / [119.8, 173.5] | azul_claro 7403 (52,181,232) -> (239,53,58)<br>azul_oscuro 270 (29,91,130) -> (239,53,58)<br>lengua 42422 (225,123,118) -> (230,122,116)<br>otro 2140 (22,66,101) -> (238,53,58) |
| **espigas** | SM2 mat0 | 14 | 52304 | [-80.3, 80.3] / [186.4, 237.8] / [76.8, 181.7] | azul_claro 52250 (52,181,233) -> (255,253,254)<br>azul_oscuro 36 (28,100,129) -> (255,255,255)<br>otro 18 (41,148,188) -> (255,255,255) |
| **aleta_mejilla** | SM2 mat0 | 2 | 230271 | [-78.3, 78.3] / [165.9, 224.8] / [78.7, 123.4] | azul_oscuro 126 (25,97,148) -> (255,255,255)<br>blanco 209792 (214,217,214) -> (255,255,255)<br>gris 20351 (184,185,184) -> (255,255,255)<br>otro 2 (98,137,168) -> (255,255,255) |
| **aleta_dorsal** | SM2 mat0 | 8 | 73868 | [-5.7, 5.7] / [69.7, 307.9] / [-243.0, 90.4] | blanco 73868 (214,217,214) -> (255,255,255) |
| **aleta_cola** | SM2 mat0 | 10 | 122613 | [-58.4, 58.4] / [84.1, 106.8] / [-379.1, -293.4] | azul_claro 44226 (52,181,233) -> (255,254,254)<br>azul_oscuro 11956 (25,97,148) -> (214,167,169)<br>blanco 52947 (213,216,213) -> (255,255,255)<br>gris 13218 (184,187,185) -> (255,255,255)<br>lavanda 16 (230,225,222) -> (251,247,247)<br>otro 250 (99,161,194) -> (255,254,254) |
| **cuerpo** | SM1 mat1 | 24 | 608934 | [-55.9, 55.9] / [13.5, 251.2] / [-295.2, 96.9] | azul_claro 364074 (52,181,233) -> (240,53,58)<br>crema 241297 (228,215,126) -> (231,215,123)<br>gris 2322 (168,202,171) -> (237,192,117)<br>otro 1241 (113,192,202) -> (230,60,66) |
| **boca_dientes** | SM1 mat1 | 12 | 24740 | [-23.2, 23.2] / [129.4, 202.5] / [155.8, 183.3] | blanco 730 (206,209,218) -> (250,248,249)<br>crema 19218 (228,215,126) -> (230,215,123)<br>gris 1300 (176,180,187) -> (240,239,241)<br>lavanda 3438 (224,229,238) -> (255,254,253)<br>otro 54 (148,154,162) -> (234,233,232) |
| **bigotes** | SM5 mat1 | 2 | 10346 | [-110.8, 110.8] / [114.1, 179.0] / [111.2, 138.7] | azul_claro 10346 (52,181,233) -> (239,53,58) |

Las cifras son del primer g1t de cada material (`0x68f55f96` para mat0 y `0xfd33cf35` para mat1); el gemelo de cada uno va en `piezas_v8.json` bajo `piezas.<nombre>.g1t.<hash>` (son casi idénticos: 3,2–3,4 % de texeles distintos entre gemelos).

Solapes de huella UV (mismo material, con `dilatar=3`):

- `corona × aleta_cola`: 4.604 px (15,4 % de la corona / 3,8 % de la aleta de cola)
- `aleta_mejilla × aleta_dorsal`: 44.054 px (19,1 % / 59,6 %)
- `aleta_mejilla × aleta_cola`: 24.854 px (10,8 % / 20,3 %)

`corona × aleta_cola` es una isla del atlas que el dump comparte entre la cresta y la membrana de la cola (en el dump esos texeles son `(25,97,148)`, el azul oscuro de la cresta). En la receta la corona se pinta después de las aletas (`pisa`), así que esa isla queda rojo oscuro, igual que en el dump queda azul oscuro. Es una limitación del atlas original, no del repintado.

Fuera de piezas quedan 385.108 texeles en cada g1t de mat0 y 404.556 en cada uno de mat1 (fondo del atlas, costuras UV): los pinta `fondo_familia` (`proyeccion` con `resto: true`), que sigue la familia del atlas (azul→rojo, blanco→blanco en cabeza; azul→rojo, crema→crema en cuerpo) en vez de un color plano.

## 3. Receta v5 (`tools/modelos/recetas/gyarados.json`)

| región | regla | tipo | qué hace |
|---|---|---|---|
| cabeza (`0x68f55f96`, `0x255da9c0`) | `conservar_boca` | conservar | boca, lengua y mandíbulas quedan como en el dump (piezas `cabeza`, `mandibulas`, `boca_fondo`) |
| | `fondo_familia` | proyeccion (`resto`) | todo texel fuera de piezas: azul↔blanco → rojo↔blanco cuantizado |
| | `fondo_azul_rojo` | giro_banda (+160°, H 150..255, S≥0,12) | asegura que no queda ningún azul en el atlas |
| | `cabeza_igual_cuerpo` | proyeccion (piezas `cabeza`, `mandibulas`, `boca_fondo`) | azul(52,181,233)↔blanco(214,217,214) → **rojo(233,52,60)**↔blanco(252,252,252), `cuantizar` umbral 0,5, reserva boca/lengua radio 35 |
| | `palidos_blanco` | escala | S≤0,12 → blanco `(252,252,252)` |
| | `aletas_blanco` | solido `(252,252,252)` | `aleta_mejilla, aleta_dorsal, aleta_cola, espigas, frillo` |
| | `corona_rojo_oscuro` | solido `(150,28,32)` | `corona` (la pinta después de las aletas: `pisa`) |
| cuerpo (`0xfd33cf35`, `0xb99c195f`) | `conservar_boca_dientes` | conservar | crema de labios y dientes |
| | `cuerpo_rojo_crema` | proyeccion (pieza `cuerpo`) | azul↔crema(228,215,126) → **rojo(233,52,60)**↔crema, `cuantizar` umbral 0,5, `palidos` S≤0,18 → crema |
| | `boca_dientes_rojo` | giro_banda | azules de la boca → rojo |
| | `boca_dientes_blanco` | escala | blancos/lavanda/grises de los dientes → blanco `(252,252,252)` |
| | `bigotes_rojo` | solido `(233,52,60)` | `bigotes` |
| | `fondo_familia` | proyeccion (`resto`) | fondo del atlas: azul→rojo, crema→crema |
| sombra (`0xb25fcecf`) | `sombra_neutra` | solido `(255,255,255)` | mapa de sombreado = identidad |

Claves nuevas del motor en esta ronda:

- **`piezas` / `resto` / `pisa`** (en cualquier regla): la regla se aplica sobre la unión de las máscaras de pieza nombradas (`piezas`) o sobre su complemento (`resto`). Si dos reglas reclaman el mismo texel y la segunda no declara `pisa: true`, `aplicar_reglas` se para con `regiones solapadas`.
- **`piezas` en la receta**: `{g1m, definiciones: {pieza: {submalla, raices}}, dilatar}`. `dilatar` (texeles, aquí 3) engorda cada máscara en 8 vecinos: el atlas del dump no trae margen UV y el texel de fondo a 1–2 px de la pieza entra en el mismo bloque BC1 4×4 y lo muestra el filtrado bilineal/mips. Sin el margen se veían motas rojas dentro de las aletas blancas y blancas dentro de la cresta (visto en el render v7; con `dilatar=3` desaparecen).
- **`cuantizar` / `umbral` en `proyeccion`**: lleva el parámetro t a 0 o 1. Decisión forzada por la ranura del dump: `pokopia.fdata.slot_entry` exige que el payload comprimido quepa en `entry.compressed_size` y no se puede mover el offset. Medido con el gradiente continuo: `0x255da9c0` 55.576 B contra hueco de 47.673 B, `0x68f55f96` 55.459/47.488, `0xb99c195f` 59.585/48.402, `0xfd33cf35` 59.583/48.947. Con `cuantizar` (dos tonos, sin antialias): 36.194/47.673, 36.149/47.488, 22.375/48.402, 22.457/48.947.
- **`palidos.rampa` / `v_min` / `v_max`** en `proyeccion`: los pálidos van a una rampa de dos colores por V (aquí colores iguales = color plano).
- **`escala`** con `par` y `filtro` (`s_min/s_max`, `v_min/v_max`, `h_min/h_max`) y **`conservar`**: reglas de pieza de un solo tono.
- **Gate `sin_clasificar`** (defecto 0, `_VALIDACION_DEFECTO`): texeles opacos dentro de la unión de máscaras de pieza que ninguna regla reclama; el fallo imprime `[pieza=n, …]` para saber cuál. En esta receta da 0 en los 5 g1t (`sin_clasificar_piezas: {}`).

## 4. Tabla de color antes/después por región y texel

Dos lecturas complementarias, ambas medidas sobre la textura decodificada real:

(a) **por pieza anatómica** (§2): es la tabla de arriba, con texeles y RGB medio antes/después de cada clase de color dentro de cada pieza.

(b) **por g1t completo** (mip 0, 1.048.576 texeles): los 5 g1t salen **100 % repintados** (`repintados = 1048576`, `fuera_vis_max = 0.0`, `fuera_medio = 0.000`, `familia_restante = 0`), los gates de color a 0:

| g1t | región | repintados | `azules_restantes` | `palidos_frios_restantes` | `sin_clasificar` | sha256 después |
|---|---|---:|---:|---:|---:|---|
| `0x68f55f96` | cabeza (slot 0) | 1.048.576 | 0 | 0 | 0 | `092ae68c36281041a2a7a245c2054262e074af82788e1cf5763bc711c50bd770` |
| `0x255da9c0` | cabeza (slot 1) | 1.048.576 | 0 | 0 | 0 | `fd90b4f86fe5f178dff16cfd077e70ac723460931a06c559cda1be31efc7cc8b` |
| `0xfd33cf35` | cuerpo (slot 5) | 1.048.576 | 0 | 0 | 0 | `b921c820cbe94c9996d95e07d2ece5aa5df7f115777ee971eb02928db9792a49` |
| `0xb99c195f` | cuerpo (slot 6) | 1.048.576 | 0 | 0 | 0 | `b96f82bd31b6f7322bde3dec5326249976f495f4219b81f63b72cdc011e5a896` |
| `0xb25fcecf` | sombra (slot 4) | 1.048.576 | 0 | 0 | 0 | `d590b4a73b18e3ba1df3743d22ac1bf291a5706bd0a93d52ef7b460d1048c16f` |
| `0x1969d79c` | icono `icon_poke_0130_00_00_00` | 3.026 / 65.536 | — | — | — | `a7794a427e2ae66b2fbbc728deeaaed26c9459a0eb62516e027e1480922568c9` |
| `0x41a54d0b` | icono `icon_poke_uni_0130_00_00_00` | 520 / 4.096 | — | — | — | `d3c5e2337b22020576a5dfb3636415785b876268c83722c3375a28a6b6eab3e2` |

Alfa de los iconos (se informa, sin umbral): 352 px movidos (máx 90) y 225 px (máx 104), igual que antes: los iconos no se han tocado en esta ronda (misma regla HSV, mismos sha256).

## 5. Construcción y validaciones

- `shinificar.py analizar --romfs <dump 3.0.0> --receta tools/modelos/recetas/gyarados.json` → `validacion de pixeles: OK (0 fallos)`.
- `shinificar.py construir … --salida build/shinydex-gyarados --paquete-dir build/pkmod --comprobar-regresion` → `validacion en frio: OK (0 errores)` y `regresion: OK (2 bundles y 7 g1t con sha256 identicos a la receta)`.
- `payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata`: 719.767.549 → 719.767.549 B, sha256 `d7103a512d173309…` → `4b7d80b8466dbec5fac9ce2a521512dd7071df6246ba184f0ee07ccbd9ecd8d8`; **7.711/7.711 cabeceras idénticas**, 0 bytes distintos fuera de las ranuras.
- `payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x00011c54.fdata`: 142.246.378 → 142.246.378 B, sha256 `7f2dc33958b035eb…` → `352787a43c34a6f0926b0af0215cd7ffb4aa163132d7fe0c4056f5c918652b3d`; **7.872/7.872 cabeceras idénticas**, 0 bytes fuera de ranuras.
- `build/pkmod/shinydex-gyarados-0.1.0.pkmod`: 850.252.283 B, sha256 `9b6486fe5b1f7f3cae9b41d7269cf81d6760e4bf53a263d5180d761c5d5311ee`.
- `python -m pokopia.cli mod validate build/shinydex-gyarados --container build/banco-unico-3.0.0-copia-contenedor --no-expect` → `resultado: OK (0 errores, 0 avisos)`.
- `python -m pokopia.cli mod apply build/shinydex-gyarados --container … --dry-run` → `resultado: OK` (overlay `romfs`: «ningun parche activo tras evaluar when: no se escribe nada»).
- `python -m pokopia.cli mod try build/pkmod/shinydex-gyarados-0.1.0.pkmod --recompia C:/games/switch2/Recompia-0.25.5 --seco` → `[seco] validaria/instalaria mods/shinydex-gyarados-0.1.0.pkmod` (no escribe).
- `pytest tests/test_shinificar_regresion.py` con `PKP_ROMFS=<dump 3.0.0>`: **16 passed** (incluye la regresión byte a byte del piloto v5 y el test de la tabla anatómica). Con `tests/test_modelos_g1m.py tests/test_recetas.py`: **60 passed, 2 skipped**.
- Render propio del kit (PNG en el workspace, sin assets en el repo) y visión sobre el mismo:
  - dump vs v5 frontal: cara y mejillas rojo vivo `(239,53,58)`, cresta granate `(148,29,33)` con borde blanco, aletas y espigas blanco puro, dientes blancos, lengua salmón y boca granate intactas, bigotes rojos, **sin azul, gris, rosa ni naranja**.
  - lateral: hocico/mejilla/mandíbula rojos, corona blanca (frillo) y cresta granate, espigas dorsales blancas, vientre crema sin motas, punta de cola blanca y membrana blanca; sin residuos fríos.
  - cola (dump vs v5): cuerpo rojo, vientre y manchas crema conservados, espigas y punta blanca; sin parches rosa/oscuros visibles.
  - comparación con el render v7 (sin `dilatar`): en v7 había motas rojas en las aletas blancas y blancas en la cresta; con `dilatar=3` no aparecen (`cmp_head_front_v8.png`, `cmp_head_side_v8.png`, `cmp_tail_v9.png`).

## 6. Hallazgo: RGB imposibles (>255) en `medir_regiones_r3.md`

El revisor vio RGB > 255 en la tabla anterior. No era un color: era la media. En este PC, numpy 2.4.6 da mal `mean(axis=0)` en float32 a partir de ~1e5 filas:

```
>>> a = np.full((512000, 3), 255, np.float32); a.mean(0)                    -> [255.87149 255.87149 255.87149]   (mal)
>>> a.mean(0, dtype=np.float64)                                             -> [255. 255. 255.]                  (bien)
>>> np.full((10000, 3), 255, np.float32).mean(0)                            -> [255. 255. 255.]                  (bien, N pequeño)
```

Afectaba a `tools/modelos/piezas.py` y a las medias de `tools/modelos/shinificar.py` (incluidos `diff_fuera` y las medias por regla). Arreglado pasando `dtype=np.float64` en todas las medias sobre eje 0/1; `tests/test_shinificar_regresion.py::test_tabla_anatomica_rgb_en_rango_y_solapes_del_mismo_material` falla si alguna media sale de 0..255. El mismo test comprueba que los solapes solo se informan entre piezas del mismo material (antes se mezclaban mat0 y mat1 en una misma rejilla).

## 7. Límites

- No se ha instalado el mod ni lanzado el juego: el arranque, la prueba en pantalla y la firma son de Edu/asistencia.
- El render propio puede no reproducir el orden de tiles del juego (nota del `PROTOCOLO`); el gate y la tabla se miden sobre la textura decodificada real, invariante a la permutación de tiles. La comprobación en juego es la definitiva.
- La isla UV `corona × aleta_cola` (4.604 texeles, 3,8 % de la aleta de cola) es compartida en el dump: queda rojo oscuro por la corona. Medido en la textura: los 11.956 texeles de `aleta_cola` que en el dump eran `azul_oscuro` (la isla de la cresta) promedian `(214,167,169)` tras la recompresión BC1 (bloques 4×4 que mezclan blanco con rojo oscuro). En el render no se aprecian manchas; en juego puede verse un matiz rosado en esa zona de la membrana. Es heredado del atlas original (el dump pinta ahí azul oscuro).
- Los 24.854 texeles del solape `aleta_mejilla × aleta_cola` y 44.054 del `aleta_mejilla × aleta_dorsal` son del mismo color blanco en las tres piezas, así que no tienen efecto de color.
- `boca_dientes` conserva la crema de los labios (19.218 texeles, `(230,215,123)`); los blancos/lavanda de los dientes pasan a `(252,252,252)`.
- Solo se ha tocado `tools/modelos/shinificar.py`, `tools/modelos/piezas.py`, `tools/modelos/recetas/gyarados.json`, `tools/modelos/PROTOCOLO-REPINTADO.md`, `tests/test_shinificar_regresion.py`, `informes/t_130cbd5b/INFORME.md` y los artefactos de `build/`; sin commit/push. `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md` intactos.
- La tarjeta hija `t_a8f6fa17` (recomponer/validar el banco único 3.0.0) queda pendiente de este parent.
