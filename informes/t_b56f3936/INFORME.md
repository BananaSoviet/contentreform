# t_b56f3936 — Método replicable de repintado shiny: de caso Gyarados a protocolo + herramienta (regresión)

**Estado:** ejecutado, pendiente de revisión. Sin commit/push (límite de tarjeta).
**Dump:** 3.0.0 en solo lectura (`C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`); no se tocó.
**Kit:** `C:/Proyectos/dev/contentreform-kit` (master `ae968ef` + árbol sucio previo; no se tocaron `ESTADO.md`, `LECCIONES.md`, `CANON.md`, `PRUEBAS-DE-EDU.md` ni `docs/`).

## 1. Qué había y qué hay ahora

Antes: `tools/modelos/shinificar.py` (705 líneas) era un piloto Gyarados-only con
los g1t, anclas y umbrales **escritos en el código**; `analizar|construir` sin
receta ni validación en frío; sin test.

Ahora, sin copiar código por especie y sin dependencias nuevas:

| fichero | qué es |
|---|---|
| `tools/modelos/recetas/gyarados.json` | receta declarativa de Gyarados (esquema 1, 138 líneas): cadena, objetivo medido + cita de fuentes, `seleccion`, `regiones[].reglas[]`, `iconos`, `validacion`, `mod`, `regresion` |
| `tools/modelos/shinificar.py` | motor genérico (1.626 líneas): receta→clasificación por color real→repintado→gates→ranura/repack→`mod.toml`→validación en frío; subcomandos `medir`, `analizar`, `construir`, `validar`; `--receta`, `--form`, `--comprobar-regresion` |
| `tools/modelos/PROTOCOLO-REPINTADO.md` | protocolo para la siguiente especie (294 líneas): materiales, cómo medir cadena/clases, cómo obtener el objetivo, esquema de receta, gates, ojo humano, especies raras, escala, checklist |
| `tests/test_shinificar_regresion.py` | 11 tests: 9 sintéticos sin dump (receta, reglas, disjunción, gates) + 2 con dump (base y regresión byte a byte) |
| `tests/conftest.py` | +1 línea: `test_shinificar_regresion.py` en `_MODULOS_CON_TOOLS` (para que la release sin `tools/` lo omita como a los demás) |

`build/shinificar-v3/` y `build/pkmod-v3/` son salidas ignoradas por git de la
construcción de verificación; no se tocó `build/shinydex-gyarados/` (artefacto
del piloto v2) ni `build/pkmod/shinydex-gyarados-0.1.0.pkmod`.

## 2. Receta declarativa: cómo se especifica una especie

El JSON es el dato; el código no conoce ninguna especie. Campos (detalle en
`PROTOCOLO-REPINTADO.md` §3):

- **Cadena medida**: `forma`, `cadena.{paquete, modelo_oid, g1m, ktid}`.
  `construir` la vuelve a resolver con `personajes.py` y **se para** si no casa
  (`la cadena del dump no coincide con la receta`), así una receta de otra
  especie/build no produce basura.
- **Selección por geometría**: `seleccion.{formato, ancho, alto}` filtra los g1t
  del ktid (Gyarados: `dxt1` 1024×1024 → 5). Cada g1t elegido debe tener región
  y regla; `_comprobar_cobertura` para si falta o sobra.
- **Objetivo**: `objetivo.tono` (H destino) + `fuente_shiny` obligatoria con la
  cita y las medidas. Para Gyarados: PokeAPI shiny 130 (`H=0,8, S=0,59`,
  20.276 px rojos de 60.163 opacos) y la referencia de Edu
  (`Shiny_Gyarados_*.webp`: `H=356,8, S=0,59, V=0,80`); control del normal de
  Edu (`H=227,8` en captura; ancla azul medida en textura `[52,181,233]`,
  `H=197,2`). `fuente_shiny` ausente → receta inválida (test).
- **Regiones de color medidas**: `regiones[]` con `nombre`, `g1t[]` (único por
  receta) y `reglas[]` de tres tipos:
  - `color_a_tono`: clasificación por **color real**, no por hue fijo: `ancla`
    RGB medida, `vecinos` RGB de los colores que antialiasan con ella, mezcla
    sobre la recta `vecino↔ancla` en RGB (`t>0,04`, residuo ≤ `tol_mezcla`)
    recoloreada `p' = p + t·(destino−ancla)`, y familia residual por
    `banda_h` + `sat_min` llevada a un único `destino.tono` conservando S y V.
  - `giro_tono`: giro continuo de todo opaco para mapas de sombreado
    (`ancla_h=221,5 → 357,24`, `giro=+135,74°`).
  - `giro_banda`: regla de iconos (banda de tono + saturación mínima + alfa>0,
    `shift=+160°`).
  - Validación de cobertura de la receta: ancla/vecino/banda/sat/tol numéricos
    y en rango; g1t repetido en dos regiones → inválida; si dos piezas de máscara
    reclaman el mismo píxel → `aplicar_reglas` se para (`solapes`).
- **Iconos**: se descubren sin nombres en inglés ni tabla UI: `texinfo`
  `0xF20DE437` cuyo registro 104 B casa con `numeros`/`nombres` y cuyo `g1t`
  `0xAFBEC60C` es la entrada inmediatamente anterior en el mismo `.fdata`
  (hecho de `t_865c0001`); se buscan en los 4 bundles declarados. El recorte UV
  se lee de la tabla.
- **Mod**: `mod.{id,version,nombre,descripcion,cabecera,comentario,why_mundo,why_iconos}`
  alimenta `mod.toml` (textos por especie, estructura por código).
- **Regresión**: `regresion.{fdata_original_sha256, fdata_sha256, g1t{…}}` solo
  en la receta que es caso de referencia.

## 3. Pipeline con comprobaciones automáticas

`analizar` (no escribe) y `construir` (gate antes de empaquetar) miden por g1t y
por mip:

1. decodifica mip → clasifica contra las anclas de la receta → repinta;
2. recompila **solo los bloques 4×4 que toca la máscara** (el resto conserva
   sus bytes; `tile_map`/`retile` del kit);
3. relee el mip recompilado y calcula: repintados, mezcla/familia, histogramas
   de tono antes/después, RGB medio antes/después, `diff` dentro y fuera de la
   máscara, **píxeles fuera de los bloques tocados = 0 exacto** (RGB y alfa),
   transparentes pintados = 0, píxeles que siguen en la familia de origen = 0
   (medido sobre la relectura), cambios de alfa informados;
4. gate (§4): si algo falla, `construir` **no escribe payload**;
5. `fdata.slot_entry` + `fdata.repack` por bundle (misma ranura: mismo offset y
   `entry_size`, forma de `inject(route="slot")`), escribe `mod.toml` y opcional
   `.pkmod` con `overlay.empaquetar`;
6. validación **en frío** del mod en disco: `mod.toml` ↔ informe ↔ payload
   (tamaños/sha256), sha256 del original del dump, cabeceras de **todas** las
   entradas idénticas al dump (offsets/tamaños = base de `root.rdb`), sha256
   releído de cada g1t, y comparación mmap de todo el `.fdata` exigiendo **0
   bytes distintos fuera de las ranuras declaradas**.

Umbrales en `recetas/gyarados.json` `validacion`: mip0 `diff_fuera_visible_max
96` (guarda; medido máx 91 en `0xfd33cf35`), `diff_fuera_medio_max 1.0` (medido
máx 0.308), `familia_restante_max 0`, `alfa_transparentes_pintados_max 0`,
`solapes_max 0`. En mips <0 solo se exige invariancia estructural (0 fuera de
bloques tocados) porque un bloque tocado recompone también a sus vecinos (los
umbrales de fidelidad son de mip0; documentado en el código y en el protocolo).

## 4. Evidencia (comandos y salidas)

Entorno: venv de tarjeta 3.11.15, zlib runtime 1.3.2 (declarada), numpy 2.4.6,
imagecodecs 2026.3.6, etcpak 0.9.15, pytest 9.2.0. Dump 3.0.0.

### 4.1 `analizar` (no escribe)

```
$ .venv/Scripts/python.exe tools/modelos/shinificar.py analizar \
    --romfs C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
    --receta tools/modelos/recetas/gyarados.json --informe .../analizar_final.json
0x255da9c0 slots 1  region=cabeza  529146 repintados de 1048576 (50.46%)  fuera_vis_max=64.0 fuera_medio=0.182 restante=0
0x68f55f96 slots 0  region=cabeza  529031 repintados de 1048576 (50.45%)  fuera_vis_max=80.0 fuera_medio=0.176 restante=0
0xb25fcecf slots 4  region=sombra  1048576 repintados de 1048576 (100.00%) fuera_vis_max=0.0 fuera_medio=0.000 restante=0
0xb99c195f slots 6  region=cuerpo  645416 repintados de 1048576 (61.55%)  fuera_vis_max=63.0 fuera_medio=0.254 restante=0
0xfd33cf35 slots 5  region=cuerpo  645734 repintados de 1048576 (61.58%)  fuera_vis_max=91.0 fuera_medio=0.308 restante=0
0x1969d79c icon_poke_0130_00_00_00      3026 repintados de 65536 (4.62%) transparentes 57613 fuera_vis_max=82.0 alfa cambiada 352 px (max 90)
0x41a54d0b icon_poke_uni_0130_00_00_00   520 repintados de 4096 (12.70%) transparentes 2822  fuera_vis_max=86.0 alfa cambiada 225 px (max 104)
validacion de pixeles: OK (0 fallos)
total: 5 g1t dxt1 1024x1024 + 2 iconos (sin escribir nada)
```

### 4.2 `construir --comprobar-regresion` y validación en frío

```
$ ... shinificar.py construir --romfs ... --receta tools/modelos/recetas/gyarados.json \
    --salida build/shinificar-v3 --paquete-dir build/pkmod-v3 \
    --informe .../construir_v3.json --comprobar-regresion
mod: C:\Proyectos\dev\contentreform-kit\build\shinificar-v3  fdata 719767549 -> 719767549 B  sha256 5f0a8d08e8a76f79
fdata iconos motor_asset_re/KIDS_PLATFORM_OUNCE/0x00011c54.fdata: 142246378 -> 142246378 B  sha256 352787a43c34a6f0
paquete: ...\build\pkmod-v3\shinydex-gyarados-0.1.0.pkmod  850472223 B  sha256 6442e5af29a06068
validacion en frio: OK (0 errores)
regresion base OK: 0x738d2a35.fdata d7103a512d173309
regresion base OK: 0x00011c54.fdata 7f2dc33958b035eb
regresion fdata OK: 0x738d2a35.fdata 5f0a8d08e8a76f79
regresion fdata OK: 0x00011c54.fdata 352787a43c34a6f0
regresion: OK (2 bundles y 7 g1t con sha256 identicos a la receta)
```

### 4.3 Regresión byte a byte contra el piloto v2 (artefactos en disco)

Los dos `.fdata` generados, el `mod.toml` y el `.pkmod` son **idénticos** a los
del piloto `t_7c2d6e45` (`build/shinydex-gyarados/` y `build/pkmod/`):

```
6442e5af29a06068003b407b75334c43d057f9357cf459b91ac433b1fa9096e7 *build/pkmod/shinydex-gyarados-0.1.0.pkmod
6442e5af29a06068003b407b75334c43d057f9357cf459b91ac433b1fa9096e7 *build/pkmod-v3/shinydex-gyarados-0.1.0.pkmod
e0476a2f620c3a5ab1b3104661a3225b7b56e1c097422892aa8ef6b020f72954 *build/shinydex-gyarados/mod.toml
e0476a2f620c3a5ab1b3104661a3225b7b56e1c097422892aa8ef6b020f72954 *build/shinificar-v3/mod.toml
5f0a8d08… *…/0x738d2a35.fdata   (ambas carpetas)
352787a4… *…/0x00011c54.fdata   (ambas carpetas)
diff -u build/shinydex-gyarados/mod.toml build/shinificar-v3/mod.toml  -> sin diferencias
```

Gyarados v2 sha256 por g1t (antes → después, repintados) que exige la receta y
verifica la regresión y el test:

| g1t | antes | después | px |
|---|---|---|---:|
| `0x68f55f96` | `82b94fad169d0dca…` | `856d36151a66b038…` | 529.031 |
| `0x255da9c0` | `7065a905e9551506…` | `da24e4375449d020…` | 529.146 |
| `0xb25fcecf` | `26bd7feb00502f4a…` | `97ff3b17d75d3396…` | 1.048.576 |
| `0xfd33cf35` | `d0ec3b41f9873a4d…` | `1ef2437e873d17b1…` | 645.734 |
| `0xb99c195f` | `ea638a4ed09b75b0…` | `67a6b46f2857929d…` | 645.416 |
| `0x1969d79c` (icono 256²) | `d6a01befc260b2fc…` | `a7794a427e2ae66b…` | 3.026 |
| `0x41a54d0b` (icono `uni`) | `4f25b8f74321f816…` | `d3c5e2337b220205…` | 520 |

`.fdata`: `0x738d2a35` `d7103a51…` → `5f0a8d08…` (719.767.549 B);
`0x00011c54` `7f2dc339…` → `352787a4…` (142.246.378 B). Los sha completos están
en `recetas/gyarados.json` (`regresion`).

### 4.4 Tests

```
$ PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
  .venv/Scripts/python.exe run-tests.py tests/test_shinificar_regresion.py -q
11 passed in 133.74s (0:02:13)

$ unset PKP_ROMFS
$ ... run-tests.py tests/test_modelos_g1m.py tests/test_g1t.py tests/test_shinificar_regresion.py -q
63 passed, 3 skipped in 1.88s
```

(Con dump: 9 sintéticos + `test_dump_base_coincide_con_la_regresion_declarada` +
`test_regresion_gyarados_v2_byte_a_byte`; sin dump, los 2 de regresión se saltan
con motivo, no mienten. Suite completa del kit no re-ejecutada en esta tarjeta;
solo se tocó `conftest.py` con una entrada en la lista existente.)

### 4.5 `medir` (nuevo, para arrancar una especie)

```
$ ... shinificar.py medir --romfs ... --form 121 --informe .../medir_121.json
forma 121: pkg 126 -> PM00130_GYARADOSU_00_00 ; modelo 0x96e42e0b ; g1m 0x709613eb ; ktid 0xefb6f7f0
g1t distintos: 15
 0x68f55f96 slots 0 dxt1 1024x1024 mips=9 ...   (clases: 42.26% azul [52.0,180.8,232.1] H197.2 S.78 V.91; 34.42% blanco ...)
 0xb25fcecf slots 4 dxt1 1024x1024 mips=9 ...   (74.79% [7.2,80.2,250.3] H221.8 S.97 V.98; ...)
 0xfd33cf35 slots 5 dxt1 1024x1024 mips=9 ...   (60.48% azul; 34.62% crema [227.3,215.7,126.6] H52.3 S.45 V.89)
 ...15 g1t (los otros 10: BC5 normal, BC4, 1x1, DXT1 256x256) y salida JSON
```

## 5. Límites del automatismo

- **Ojo humano obligatorio:** (a) validar visualmente la textura repintada y
  decidir si el tono es el del shiny (los números no juzgan estética; se cambia
  `objetivo.tono`/`destino.tono` en el JSON y se reconstruye sin tocar código);
  (b) confirmación en juego del modelo/icono (no se lanzó el juego; Gyarados
  sigue pendiente de esa confirmación en la tarjeta de `t_7c2d6e45`).
- **Defecto conocido del kit, fuera de alcance** (`t_865c0001` §258):
  `pokopia.textures.decode_rgba` / `g1t.tile_map` no reproducen el orden de
  tiles del juego (PokoHex sí). El repintado por color es invariante a la
  permutación (clasifica píxeles reales y reescribe con el mismo `retile`), por
  eso el piloto v2 y esta regresión no se rompen; pero una inspección visual
  del PNG decodificado con el kit sale como mosaico. Sigue recomendada tarjeta
  aparte con test contra `villager_0087.png`.
- **Especies raras** (protocolo §7): sin artwork PokeAPI (25/383 códigos dan
  404) → fuente pública alternativa citada o parar a pedir foto; cambio de
  patrón que no sea recta ancla↔vecino → más reglas disjuntas o `[NP]` de
  segmentación espacial; BC6H (8 formas) no se toca (no hay codificador en el
  kit y suele ser HDR/iluminación); 2 formas con g1t sin DXT1 y 32 con modelo sin
  g1t → `[NP]` por esta vía.
- El gate de `diff` fuera de la máscara es sensible a la calibración de BC1:
  «máx 96» y «media ≤1.0» están calibrados con Gyarados y documentados como
  guarda + media; el invariante duro es 0 exacto fuera de bloques tocados.
- `construir` genérico no se ha probado con una segunda especie (no hay receta
  más que Gyarados): las rutas de `color_a_tono` con `destino.sat/val`,
  `giro_tono`, iconos de 512×256/256×128 y `fdata_mundo` distinto están
  implementadas y validadas por esquema/reglas sintéticas, no por un segundo
  caso real.

## 6. Cuánto escala (censo 3.0.0 medido en `t_b56f3936`)

`probe_censo.py` sobre los 31 `.fdata` (1000 formas escaneadas de la tabla 1.001
filas; `censo_probe.json` en el workspace):

- 593 no resuelven (`pkg_fuera_de_rango` 588, `sin_objeto_d40b3c8f` 5).
- **407 con objeto modelo**; 375 con ≥1 g1t; **344 con albedo DXT1 1024×1024**
  → bloque directo por lotes (`shinificar` + receta JSON por especie; sin código
  nuevo).
- 29 con DXT1 de otro tamaño (512²/256²/…): mismo motor con `seleccion` ajustada.
- 2 con g1t sin DXT1; 32 con modelo pero sin g1t: `[NP]` por esta vía; 8 formas
  tienen BC6H en algún slot (no se toca).
- Iconos: 848 sprites `icon_poke*` en 4 bundles (`0x00011c54` 678,
  `MountPoint_2` 122, `MountPoint_3` 46, `MountPoint_1` 2), 848/848 con `g1t`
  previo; 383 códigos numéricos distintos (390 normales + 390 `uni`; 68
  restantes son tipos/categorías/hatena/blank/`_nh`, ajenos a especie).
- Fuente del objetivo: HEAD a `PokeAPI/sprites …/official-artwork/shiny/<n>.png`
  para los 383 códigos → **358 HTTP 200 y 25 HTTP 404** (`0000` y códigos ≥
  1032). Esos 25 quedan `[NP]` de referencia automática.

Evidencia: `censo_resumen.json`, `cobertura_shiny_pokeapi.json`,
`censo_probe.json` en el workspace de la tarjeta.

## 7. Ficheros y evidencia

Cambiados en el kit (sin commit):
- `tools/modelos/shinificar.py` (sha256 `c2256c85357c1773…`)
- `tools/modelos/recetas/gyarados.json` (`4a09fff1e73e0f84…`)
- `tools/modelos/PROTOCOLO-REPINTADO.md` (`fb70286e3d0eff8c…`)
- `tests/test_shinificar_regresion.py` (`1f0bae60c0c56d58…`)
- `tests/conftest.py` (+1 línea)

Workspace de la tarjeta (`…/workspaces/t_b56f3936/`): `probe_censo.py`,
`censo_probe.json`, `censo_resumen.json`, `cobertura_shiny_pokeapi.json`,
`probe_refs_color.py`, `probe_shiny_130.png`, `probe_home_130.png`,
`medir_121.json/.log`, `analizar_v3.json/.log`, `analizar_final.json/.log`,
`construir_v3.json/.log`, `tests_shinificar.log`, `evidencia_regresion.txt`.

Salidas de verificación (ignoradas por git): `build/shinificar-v3/` y
`build/pkmod-v3/`.
