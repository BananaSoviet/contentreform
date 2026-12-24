# t_38d2d865 — Gyarados ronda 4: receta v7 «cabeza entera y cola al rojo del cuerpo» (por color, sin piezas)

Estado: **implementada, construida y verificada texel a texel y en render**. Pendiente:
revisión (`revisor`) y firma visual de Edu (G1/G2). El paquete r4 lo instala el asistente;
esta tarjeta no instala ni lanza el juego.

## Qué cambia respecto a la ronda anterior (v6) y por qué el revisor tenía razón

El veredicto `changes_requested` de la ronda 4 v6 señaló una contradicción: la tabla de
textura decía que frillo, corona, espigas y aleta de cola eran rojos, pero
`render_v6_frente.png` / `render_v6_lado.png` mostraban blancas la corona, los frillos y las
aletas de la cola. **La contradicción era real y la causa está medida**: la v6 pasaba todos
los *azules* a rojo, pero en el atlas del normal **las aletas de la cabeza y de la cola son
blanco/gris** (`aleta_mejilla` 218.094 texeles visibles, `aleta_dorsal` 60.616 y la mitad de
`aleta_cola`, 56.705), y la v6 las dejaba en blanco 252. En pantalla se leen gris-perla =
«zona sin pintar». Edu ya lo dijo en la ronda 3 («la cabeza está la mitad gris… la cola
ahora es gris») y el encargo de esta ronda lo pide explícito: **cabeza entera y cola al mismo
tono rojo del cuerpo, cero zonas grises**.

La v6 se validó mirando la tabla por pieza, donde esas piezas aparecían como `blanco 255`
pero el informe las resumió como «cabeza… rojos». Esta ronda **corrige el método de
verificación**: render del g1m con UV por píxel, los 4 materiales y auditoría de píxeles
*visibles* por pieza (`render_fiel.py`), además de la textura.

## Decisión de color (explícita)

- **Región `cabeza`** (g1t `0x68f55f96`, `0x255da9c0`; material 0): **todo el atlas opaco →
  rojo `(233,52,58)`** (en textura sale `(239,53,58)`, el mismo del cuerpo), salvo boca y
  lengua conservadas. Es lo que pide el encargo: cabeza entera (cráneo, corona/cresta,
  cuernos, frillo, aletas de mejilla), aletas dorsales y aleta caudal. La regla sigue siendo
  **por color del normal** (`proyeccion` cuantizada `[azul ↔ blanco] → [rojo ↔ rojo]`,
  extremos del destino iguales), sin `piezas` ni mapas anatómicos: la misma plantilla que
  Lapras.
- **Región `cuerpo`** (g1t `0xfd33cf35`, `0xb99c195f`; material 1): igual que la v6 — azul →
  rojo `(233,52,58)`, **crema del vientre intacta**, dientes blancos, bigotes al rojo.
- **Región `sombra`** (`0xb25fcecf`): `solido` blanco = identidad (no tiñe). Igual que la v6.
- La «corona en rojo más oscuro» que mencionaba el cuerpo de la tarjeta quedó descartada por
  la simplificación posterior de Edu (comentario 01:06): «lo que era azul en el normal a
  rojo… nada de corona oscura». Ahora corona y cuerpo comparten el mismo rojo.
- Se conserva la regla `conservar` de boca y lengua (filtro de tono rojo `h 330..25`,
  `s ≥ 0,25`, `pisa: true`): sin ella la proyección las pinta.
- Ojos (materiales 2 y 3, g1t DXT1 256² `0xe49f318e`/`0x5e4ffa24`): **fuera de la selección**
  de la receta, el render los muestra blancos/apagados como el dump (`SM3_root11`,
  `SM4_root9` idénticos en dump/v5/v6/v7). No se tocan.

## Receta v7 (`tools/modelos/recetas/gyarados.json`)

| región | g1t (slots) | regla | antes (normal) | después (v7) |
|---|---|---|---|---|
| `cabeza` | `0x68f55f96` (0), `0x255da9c0` (1) | `proyeccion` cuantizada, umbral 0,5, `extremos [[52,181,233],[214,217,214]]` → `destino [[233,52,58],[233,52,58]]` | azul claro, azul oscuro (corona), blanco, gris | rojo `(233,52,58)` en textura `(239,53,58)` |
| `cabeza` | idem | `conservar` `boca_lengua_original` `{h_min 330, h_max 25, s_min 0.25}`, `pisa: true` | boca `(129,50,55)`, lengua `(225,123,118)` | intactas |
| `cuerpo` | `0xfd33cf35` (5), `0xb99c195f` (6) | `proyeccion` cuantizada `[[52,181,233],[228,215,126]]` → `[[233,52,58],[228,215,126]]` | azul ↔ crema | rojo ↔ crema |
| `cuerpo` | idem | `escala` `par [[252,252,252],[252,252,252]]`, `v_min 0.5, v_max 0.95`, filtro `{s_max: 0.12}`, `pisa: true` | blancos fríos (dientes/labios) | blanco neutro 252 |
| `sombra` | `0xb25fcecf` (4) | `solido` `[255,255,255]` | mapa de sombreado azul | blanco (identidad) |

`objetivo.tono = 357.24` (H del ancla azul 197.24 + 160, sin cambios). Sin `piezas` y sin
`iconos` en la receta. Copia en `informes/t_38d2d865/evidencia/receta_gyarados_v7.json`.

## Verificación en la textura (texel a texel, huella UV por pieza)

`audit_atlas.py` sobre el build `build/shinydex-gyarados` contra el dump (huella de cada
pieza de la v5, **solo como diagnóstico de dónde caen los texeles**); salida en
`evidencia/audit_v7.json`. `mat0` `0x68f55f96` (huella 582.913 texeles):

| pieza | texeles | dump (normal) | v5 | v6 | **v7** |
|---|---|---|---|---|---|
| `cabeza` | 70.856 | azul claro | rojo | rojo | **rojo `(239,53,58)` 100 %** |
| `frillo` | 49.448 | azul claro | blanco 255 | rojo | **rojo 100 %** |
| `espigas` | 38.106 | azul claro | blanco 255 | rojo | **rojo 100 %** |
| `corona` | 20.462 | azul oscuro `(25,97,148)` | `(148,29,33)` | rojo | **rojo 100 %** |
| `aleta_mejilla` | 218.094 | blanco 202.509 + gris 15.536 + 48 azul | blanco 255 | **blanco 255** | **rojo 100 %** |
| `aleta_dorsal` | 60.616 | blanco 60.616 | blanco 255 | **blanco 255** | **rojo 100 %** |
| `aleta_cola` | 99.556 | azul 42.658 + blanco 47.709 + gris 8.996 | blanco 255 | 32.706 rojo + 47.709 blanco | **rojo 100 %** |
| `boca_fondo` | 43.319 | lengua 36.782 + azul 5.105 | lengua + azul→rojo | igual | **lengua 36.782 + rojo 6.537** |
| `mandibulas` | 38.522 | boca `(129,50,55)` | boca `(132,49,49)` | igual | **boca `(132,49,49)`** |

- Total huella `mat0`: **507.609 rojo + 38.522 boca + 36.782 lengua = 582.913** = 100 % de la
  huella. **Cero** texeles blancos, grises o azules en la huella; `uniformidad_rojo` de las
  7 piezas repintadas: `pct_rojo_pm2 = 100.0`, `max_dev = 0.0` (todas exactamente
  `(239,53,58)`).
- De esos 507.609, **335.366 texeles que en el normal son blanco/gris pasan a rojo**
  (`aleta_mejilla` 218.045 + `aleta_dorsal` 60.616 + `aleta_cola` 56.705).
- `mat1` `0xfd33cf35` (huella 581.894): `cuerpo` 555.616 → 331.159 rojo + 224.455 crema;
  `bigotes` 7.646 azul → rojo; `boca_dientes` 18.632 → 15.162 crema + 3.470 blancos.
- Gates de `analizar` (v7): 5/5 g1t 100 % repintados, `restante=0`, `fuera_vis_max=0.0`,
  `fuera_medio=0.000`, `validacion de pixeles: OK (0 fallos)` (`evidencia/analizar_v7.out`).
- El gemelo `0x255da9c0` da los mismos números (± decenas de texeles por el bloque BC1).

## Verificación en el render (manda la pantalla)

`render_fiel.py`: muestreo de textura **UV por píxel** (interpolación baricéntrica), z-buffer,
lambert suave, **los 4 materiales** (0 cabeza, 1 cuerpo, 2/3 ojos) y auditoría por pieza de
los píxeles **visibles** (clase del albedo muestreado, no del pixel iluminado). Vistas
`frente`, `lado`, `trescuartos` (giro 35° en Y); variantes `dump`, `v5`, `v6`, `v7`; salidas
en `evidencia/render_*.out` y `evidencia/render_*_audit.json`.

Píxeles visibles en vista `lado` (albedo):

| pieza | dump (normal) | v5 | v6 | **v7** |
|---|---|---|---|---|
| `cabeza` | azul 5.280 | rojo | rojo | **rojo `(239,53,58)`** |
| `frillo` | azul 3.819 | **blanco 255** | rojo | **rojo** |
| `espigas` | azul 2.095 | **blanco 255** | rojo | **rojo** |
| `corona` | azul oscuro 2.486 | **`(148,28,33)`** | rojo | **rojo** |
| `aleta_mejilla` | gris+blanco 2.970 | **blanco 255** | **blanco 255** | **rojo** |
| `aleta_dorsal` | blanco 15.021 | **blanco 255** | **blanco 255** | **rojo** |
| `aleta_cola` | azul 1.532 | **blanco 255** | rojo | **rojo** |
| `boca_fondo` | azul 549 + lengua | rojo + lengua | rojo + lengua | **rojo + lengua** |
| `bigotes` | azul 945 | rojo | rojo | **rojo** |
| `cuerpo` | azul 40.549 + crema 28.121 | rojo 40.768 + crema 28.492 | igual | **igual** |
| `boca_dientes` | crema 1.009 + blanco 86 | igual | igual | **igual** |
| `SM3_root11` (ojo, mat2) | blanco/boca | igual | igual | **igual** |

En vista `frente`, la v6 tenía `aleta_cola` **mitad roja y mitad blanca**
(1.115 + 1.114 px) y `aleta_mejilla` 15.243 px blancos; la v7 los tiene **rojo completo**
(2.229 y 15.243 px). En `trescuartos`, la v6 tenía `aleta_cola` 2.322 rojo + 1.853 blanco;
la v7, 4.175 rojo.

**Lectura con visión de los PNG v7** (`render_v7_frente.png`, `render_v7_lado.png`,
`render_v7_trescuartos.png`, adjuntos a la tarjeta): cabeza, cresta/corona, cuernos, bigote,
frillos, aletas dorsales, punta y membrana de la cola **rojo del cuerpo**; vientre y manchas
laterales **crema**; ojos y dientes **blancos**; interior de la boca **granate** y lengua
**salmón**; sin ninguna masa gris o blanca en cabeza ni cola. Los mismos tres PNG de la **v5**
y de la **v6** (adjuntos también) reproducen lo que vio Edu: v5 con cráneo y frillos
blancos, espigas y dorsales blancas, punta de cola blanca y cuerno granate oscuro; v6 con
`aleta_mejilla`, `aleta_dorsal` y media cola blancas.

**Contraste con la captura en juego de Edu** (`dashboard_20261221_010257_15e13b79_Captura_e450d0.jpg`,
leída con visión): corona y frillos gris-perla, cuernos marrón-negro, barbilla rojo-magenta,
cuerpo rojo con banda crema, aleta caudal gris. Corresponde a la **v5** (los cuernos
`(148,29,33)` son exclusivos de la v5; la v6 no tiene ninguna pieza granate). El paquete r4
no está instalado aún en la Recompia de Edu.

## Construcción, validaciones y tests

```
shinificar analizar  → 5/5 g1t 100 %, validacion de pixeles: OK (0 fallos)
shinificar construir --comprobar-regresion → regresion: OK (1 bundles y 5 g1t con sha256 identicos a la receta)
shinificar validar   → 0x738d2a35.fdata: OK  entradas 7711  cambiados 5  bytes fuera de ranuras 0
                       validacion en frio: OK (0 errores)
pkp mod validate     → mod: shinydex-gyarados@0.1.0 (0 ediciones de bytes, 0 de texto, 1 fichero(s) de overlay)
                       resultado: OK (0 errores, 0 avisos)
pkp mod apply --dry-run → resultado: OK  (este mod es overlay puro: `apply` no tiene parches de
                       contenedor que aplicar; la comprobación útil es validate + try --seco)
pkp mod try --seco   → [seco] validado: shinydex-gyarados@0.1.0 base 3.0.0 contra …/nup_dump/base/romfs
                       [seco] instalaria: C:\games\switch2\Recompia-0.25.5\mods\shinydex-gyarados-0.1.0.pkmod
PKP_ROMFS=$ROMFS pytest tests/test_shinificar_regresion.py -q → 15 passed in 39.16s
```

Salidas literales en `evidencia/validaciones_v7.txt`, `evidencia/construir_v7.out`,
`evidencia/analizar_v7.out`.

Artefactos (deterministas, reconstruidos dos veces con el mismo sha):

| artefacto | tamaño | sha256 |
|---|---|---|
| `build/shinydex-gyarados/payload/…/0x738d2a35.fdata` | 719.767.549 B | `1ef6f12f0d4943536491541685e03958d1f78e64e62bb9aae81ded44aaf66234` |
| `build/pkmod/shinydex-gyarados-0.1.0.pkmod` | 711.983.012 B | `d60a210bf2e0afd2e8ae4c07c15283d0a388c5d8dda6cf753ad86a09c2e19b4a` |
| dump original `0x738d2a35.fdata` | 719.767.549 B | `d7103a512d173309ffd9af157741398b3ecffb284c498f38caca851e9d452cba` |

g1t (sha256 antes → después):

| g1t | región | antes | después |
|---|---|---|---|
| `0x68f55f96` | cabeza | `82b94fad…` | `cbbaad6864984e0b30af551bb710b68c06250e28b3895d0d86849af866f80400` |
| `0x255da9c0` | cabeza | `7065a905…` | `093249da4b75547cfc9f2741158e50f3c113d9a2171506e5e81df6f3b73d2e5b` |
| `0xfd33cf35` | cuerpo | `d0ec3b41…` | `253f37252cd4368346093400f66b1cfa289aa12e020bb099c7f7a9dba9da7835` |
| `0xb99c195f` | cuerpo | `ea638a4e…` | `ba428f81d7b12dc2f87bada9e00564da2b987c42fad83449a33464684ef07927` |
| `0xb25fcecf` | sombra | `26bd7feb…` | `d590b4a73b18e3ba1df3743d22ac1bf291a5706bd0a93d52ef7b460d1048c16f` |

La regresión de la receta se actualizó a estos sha (v7). Tests tocados:
`tests/test_shinificar_regresion.py` (cabeza blanco/gris → rojo; proyección cuantizada manda
toda la mezcla al rojo; nombre del test de regresión v7). Los 15 tests pasan con el dump.

## Método de serie en 5 pasos (H0 = Gyarados; queda escrito en `tools/modelos/PROTOCOLO-REPINTADO.md`)

1. **Medir el normal**: `shinificar.py medir --romfs $ROMFS --form <N> --informe build/medir-<N>.json`
   → g1t albedo (DXT1) y clases dominantes de cada uno; qué g1t no se tocan.
2. **Medir el shiny de referencia**: artwork oficial de PokeAPI (`official-artwork/shiny/<n>.png`)
   y/o captura de Edu; media RGB de la familia → H, S, V; anotar URL y fecha en
   `objetivo.fuente_shiny`.
3. **Escribir la receta por color** (`recetas/<id>.json`, sin piezas): `proyeccion` cuantizada
   de extremos (azul→rojo; crema/blanco que se conserve va con su mismo RGB), `conservar`
   para boca/lengua, `escala` para blancos fríos de la región que sí se conserva (dientes),
   `solido` blanco para el mapa de sombreado.
4. **Comprobar sin escribir**: `shinificar.py analizar …` → 100 % repintado, 0 fallos de gate.
5. **Comprobar la imagen (manda el PNG, no la máscara)**: PNG de cada albedo, render del g1m
   con UV por píxel y auditoría de visibles (`render_fiel.py`), mirarlo con visión/por Edu y
   confirmar en juego; después `construir --comprobar-regresion`, `validar`, `pkp mod validate`
   y `try --seco`.

Regla de serie de Edu: *color del normal → color del shiny, texel a texel*. Corolario
aprendido en esta ronda: un blanco/gris del normal que cae dentro de una parte que se quiere
«del color del cuerpo» se pinta; lo que se conserva es el color propio de otra parte (vientre
crema, ojos, dientes, boca/lengua).

**Prueba de generalización (sin cambios, sin firmar)**: `tools/modelos/recetas/lapras.json`
(forma 28) con la misma plantilla: azul `(93,181,230)` → violeta `(172.5,126.3,211.6)`,
crema intacta, boca/lengua conservadas; `analizar` 3/3 g1t 100 %, 0 fallos
(`evidencia/analizar_lapras.*`).

## Ficheros tocados en el repo

- `tools/modelos/recetas/gyarados.json` — receta v7 (reglas, textos, regresión).
- `tests/test_shinificar_regresion.py` — expectativas de la región cabeza y test de mezcla.
- `tools/modelos/PROTOCOLO-REPINTADO.md` — método en 5 pasos, lección v5→v6→v7, render
  `render_fiel.py` como evidencia y regresión v7.
- `docs/GUION-BANCO-UNICO-3.0.0.md` — cabecera, tabla de capacidades, sección de la receta
  v7, filas G1/G2 y nota de evidencia.
- `informes/t_38d2d865/INFORME.md` + `informes/t_38d2d865/evidencia/*` (v6 archivada en
  `evidencia/v6/`).
- `build/shinydex-gyarados/` y `build/pkmod/shinydex-gyarados-0.1.0.pkmod` (en `build/`,
  fuera de git).
- No se tocan: `0x00011c54.fdata` (iconos, G3), textos, `ESTADO.md`, `PRUEBAS-DE-EDU.md`,
  `LECCIONES.md`, `CANON.md`, dump, save. Sin commit ni push.

## Cómo lo arranca el asistente / qué mira Edu

- Instalar solo este mod: `pkp mod try build/pkmod/shinydex-gyarados-0.1.0.pkmod --recompia C:/games/switch2/Recompia-0.25.5`
  (o copiar el `.pkmod` a `mods/` y activarlo en `modtopia.toml`).
- O recomponer el banco único con este `0x738d2a35.fdata` (sha `1ef6f12f…`) conservando
  `0x00011c54.fdata` (iconos, `352787a4…`) y lo demás de la ronda 2 firmada.
- **G1**: Gyarados en el mundo **entero rojo del cuerpo** (cabeza, corona, cuernos, frillo,
  espigas, bigotes, aletas dorsales y aleta caudal), vientre crema, ojos/dientes blancos,
  boca y lengua conservadas; **ninguna zona gris o blanca** en cabeza ni cola.
- **G2**: la Pokodex, si muestra el modelo en vivo, igual que G1; UI y textos sin cambios.
- **G3**: iconos fuera de esta ronda (firmados en la ronda 3).

## Límites y pendientes

- G1/G2 **pendientes de firma visual de Edu**; no se ha instalado ni lanzado el juego aquí.
- El render es propio (rasterización software con UV por píxel y lambert suave): sirve para
  atribuir color a pieza y comparar variantes con el mismo método; la confirmación de
  pantalla es la captura en juego.
- No se ha recomponido el banco único (lo hace el asistente): `build/banco-unico-3.0.0`
  sigue con el `0x738d2a35.fdata` de la ronda 3.
- La clase pálida azulada `[224.3,228.2,238.3]` de `0xfd33cf35` (S≈0,06) cae en la `escala` y
  queda blanco 252; en el render se lee como dientes/labios, no como mancha.
- Los 59 texeles de borde BC1 que en la v6 quedaban blancos en `aleta_cola` ya no existen:
  en la huella de la pieza, 99.556/99.556 son rojo exacto.
