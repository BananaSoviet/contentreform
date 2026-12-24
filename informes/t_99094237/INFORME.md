# t_99094237 — Banco de paridad 1.0 (base 3.0.0): composición, celdas y guion

**Estado:** compuesto y verificado en frío; **sin firma de Edu** (todas las filas
siguen 🟡). Sin commit ni push; no se ha lanzado Recompia/juego; dump/save solo
lectura (la única escritura de contenedor fue en `build/banco-paridad-copia`,
borrada al terminar). Docs vivos: 8/8 (se añade `docs/GUION-PARIDAD-1.0.md`).
**Banco en frío**: Edu aún no ha decidido (a) fila 11 `aoc` (a/b/c), (b) tercer
demo y (c) qué banco/composición quiere de la 1.0; no se instala ni se presenta
como listo hasta que él lo diga.

**Corrección de ronda 2 (orden de coordinación del hilo, 21-dic 01:23):** se
retira del banco el overlay de repintado de Gyarados `0x738d2a35.fdata` (v5,
sha `4b7d80b8466d…`): en pantalla salió roto (cresta y cola grises, corona sin
cambiar) y está en la ronda 4 (`t_38d2d865`, regla azul→rojo), no APTO. El dump
conserva su `0x738d2a35.fdata` original; queda fuera hasta que la ronda 4 sea
APTO. Los iconos (`0x00011c54.fdata`, G3 firmado) siguen dentro.

## 1. Decisión

Un solo `.pkmod` no puede llevar todas las filas a la vez. Medido con 11 fuentes
y 36 pares con choque (`colisiones.txt`, `colisiones.json`), todos los `.pkmod`
compilados comparten `LD_C0_R.BIN`/`LI_C0_R.IDX` en `payload/`, así que dos
paquetes no conviven como overlays. Además:

| Choque medido | Pares | Qué impide |
|---|---|---|
| `edit_image` R1 `0x00011c54.fdata` vs overlay de iconos de r3 | texturas ↔ banco-unico-r3 | mismo `.fdata`; se fusiona (parche R1 horneado sobre r3) |
| `[[load]] #4910` vs textos `#4910` | lote ↔ objeto-nuevo/r3/comp-desc | `load.conflict` del kit; se hornean las 5 filas (158,1851,2962,2963,3998) en `load_4910_es.bin` |
| `#1097/#537/#23` y 440 slots de texto | criterio5 ↔ h3-pack12 | 49 celdas de edit y 440 slots; no se combinan |
| `#4919` 2965/2966 y `#4910` 2962/2963 | r3 ↔ update-zona/compuesto | `update-zona` pide `when` de partida y `runtime.toml`; va en fase B; `compuesto` es idéntico a r3 y se omite duplicado |
| `0x00011c54.fdata` y textos H0 | texturas ↔ r3 | resuelto por fusión |

`colisiones.*` no cambia al retirar Gyarados: mide las 11 fuentes y ninguna
cambia (`banco-unico-r3` conserva su overlay v5 porque es lo que r3 trae); el
banco compuesto no está en la matriz. Comprobado: `colisiones.json` sha
`be80aea3…`, `colisiones.txt` sha `d78ef5fd…`, idénticos antes y después.

Por eso: **Fase A** = un `.pkmod` compuesto en origen (`banco-paridad-1.0`) con
r3 + filas 1,5,6,7,8 + 2 + 3 + 14b, **sin** el repintado de Gyarados; **Fase B**
= `update-zona`; **Fase C** = filas 4 y 10 (solo save, copia); **Fase D** =
criterio 5; **Fase E** = H3 (no firmables en esta apertura). Guion completo en
`docs/GUION-PARIDAD-1.0.md`.

## 2. Paquete y celda

- Fuente compuesta: `build/banco-paridad-1.0/` (generada por
  `tools/banco_paridad/componer.py`); `mod.toml` 26.367 B, sha256
  `542eb28ecfda3fe114e7c8cfbb89b1bbb0d04d1e6f28331d5a7149c0c4bcf5e6`.
- Paquete: `build/pkmod/banco-paridad-1-0-0.1.0.pkmod` — 2.297.191.716 B,
  sha256 `1ba430f1a155f6e6a8ed4235fca67797e65df8e7872e1f3e33caca57fe210b0b`.
  16 entradas; ninguna con `0x738d2a35`.
- Contenido efectivo (`celdas_final.json`, generado por
  `tools/banco_paridad/celdas.py`): 6 edits; 62 textos + 2 textos de alto
  nivel; 4 `text_ops`; 1 `add`; 1 `copy`; 3 `edit_image`; 1 `load`; **4 `romfs`**;
  2 `includes`; 2 `tokens`; `ConfigSchema`; `config.json`, `i18n` (es + default),
  `parches/`, `assets/`. 7 ficheros de overlay (validate) / 7 ficheros servidos
  con los 2 del contenedor (compile).
- Edits (los 6 de r3, incluido el de `compuesto`): `#1097` 63 `+34` 2281→2963,
  `#1097` 64 `+34` 2282→2962, `#1097` 54, `#537` 75, `#23` 619, `#23` 620.
- Textos: r3 51 (sin los 3 `#4910`) + lote 6 (4 normales + 2 alto nivel) +
  objeto 6 (sin el `#4910` 3998) = 62. `#4910` lleva horneadas 158, 1851, 2962,
  2963 y 3998 (payload 193.386 B; 4000 filas).
- Overlays `romfs` (4): audio H0 (3) + `0x00011c54.fdata` fusionado
  (`bfff856adf79…`: iconos de Gyarados + parche R1 Pikachu). `0x738d2a35.fdata`
  **no** está: el dump sirve su original. `edit_image` (3): `#6187` tex 43/44 y
  `0xc884bce7.fdata` (`8a2d0b09ee1c…`).
- `LD_C0_R.BIN` servido `94712fd7140869e9d1ae1dc8c9f04e3e71242d089d0a5f129c71c91ecead5164`,
  `LI_C0_R.IDX` `7ba0159a34f9223e3779daa0b05fc1ff72a88d1f7c01304271882192e3054c06`,
  idénticos por compilación y por `apply --yes` en copia.
- Pendientes de decisión de Edu: (a) fila 11 `aoc` a/b/c, (b) tercer demo,
  (c) qué banco/composición 1.0. El banco queda en frío hasta entonces.

## 3. Evidencia fría (comandos literales abreviados)

| Prueba | Resultado | Fichero |
|---|---|---|
| `pkp mod validate build/pkmod/banco-paridad-1-0-0.1.0.pkmod --container <romfs> --romfs <romfs>` | `OK (0 errores, 0 avisos)`; 6 ediciones de bytes, 62 de texto, 7 ficheros de overlay | `evidencia/01-validate.txt` |
| `pkp mod apply build/banco-paridad-1.0 --container <romfs> --romfs <romfs> --dry-run` | `resultado: OK`; `#4910 193248 → 193386`; `when` 1568/1661/2351 aplican, 2382/1100 no | `evidencia/02-apply-dry-run.txt` |
| `pkp mod try build/pkmod/…pkmod --container <romfs> --romfs <romfs> --recompia <Recompia> --seco` | OK; `instalaria: …\mods\banco-paridad-1-0-0.1.0.pkmod` | `evidencia/03-try-seco.txt` |
| `pkp mod doctor <pkmod> --container <romfs> --dump <romfs>` | `sano con avisos (0 fallo(s), 1 aviso(s))`; aviso esperado: `#4919` id 2281 deja idiomas sin rellenar (solo es) | `evidencia/04-doctor.txt` |
| `pkp mod apply build/banco-paridad-1.0 --container <copia> --romfs <romfs> --yes --no-backup` | `resultado: OK`; sha LD/LI `94712fd7…`/`7ba0159a…` (idénticos al compilado); `0xc884bce7.fdata` `8a2d0b09ee1c…`; contenedor 281.419.520 B (dump 281.570.304) | `evidencia/05-apply-yes-copy.txt` |
| `pkp mod compile …` | 80 ediciones, 21 tablas, 7 ficheros servidos (2 contenedor + 4 romfs + `0xc884bce7.fdata`); sin `0x738d2a35.fdata` | `compile_1.log` |
| `tools/banco_paridad/componer.py` | salida OK; `text: 62`, `edits: 6`, `romfs: 4`, `load_4910` 193.386 B, icono fusionado `bfff856adf79…`; línea `romfs …/0x738d2a35.fdata OMITIDO` | `componer_4.out` |
| `tools/banco_paridad/celdas.py build/banco-paridad-1.0 informes/t_99094237/celdas_final.json` | `romfs: 4`; sin `0x738d2a35` | `celdas_final.json` |

## 4. Límites y pendientes

- **Nada firmado**: el worker no instala ni arranca. La prueba de arranque y la
  firma son del asistente/Edu. El banco queda en frío.
- **Gyarados (G1/G2) fuera**: no se empaqueta una pieza rota; el repintado v5
  pertenece a la ronda 4 (`t_38d2d865`) y no está APTO. El guion no pide firmar
  G1/G2 y §7 ya no lista `4b7d80b8466d…` como overlay servido. El dump conserva
  su `0x738d2a35.fdata` original.
- **Fila 2**: el objeto nuevo id 6000 no está en la bolsa de H0; el guion pide
  sembrarlo en un hueco libre (`Item.Set(6000,1)`); sin eso no se ve en pantalla.
- **Criterio 5**: el paquete aceptado es `build/t_15db2ada-demo/gbsound-grow-demo-0.1.0.pkmod`
  (sha `d2dde907…`); sus 10 discos tampoco vienen sembrados en el save.
- **H3**: no se ha compilado `.pkmod` en este tramo (fuente en adjunto
  `t_3226fea5`, `saltar_audio=True`, sin audio/romfs); lo firmable en frío es su
  evidencia de reparto; la firma en pantalla exige tesoros/partida y un pack con
  audio — plan A/B de `t_c4abc095`, fuera de esta apertura.
- **Aviso doctor**: id 2281 solo es; guion en español.
- No se ha ejecutado la suite completa; las comprobaciones son las del kit sobre
  el paquete y la copia.
- Fuentes de imagen: `edit_image` R2/R3 usan `imagecodecs` del cache uv y
  `etcpak` (BC) del cache uv; se ejecutó con Python 3.12 y
  `PYTHONPATH` a `etcpak` (`imagecodecs` en site-packages de 3.12).

## 5. Ficheros nuevos/modificados

Nuevos (sin commit): `tools/banco_paridad/componer.py`,
`tools/banco_paridad/celdas.py`, `docs/GUION-PARIDAD-1.0.md`,
`informes/t_99094237/` (este informe, `celdas_final.json`, `colisiones.txt`,
`colisiones.json`, `componer_4.out`, `compile_1.log`, `evidencia/`).
Derivados gitignorados: `build/banco-paridad-1.0/`,
`build/pkmod/banco-paridad-1-0-0.1.0.pkmod`.
No se tocaron `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md` ni `CANON.md`, ni
ficheros del dump/save; `build/banco-paridad-copia` se creó para `apply --yes` y
se borró.

## 6. Para el revisor

Comprobar: (1) que `componer.py` reproduce la fuente y el `.pkmod` con el mismo
sha y sin `0x738d2a35.fdata` (4 `romfs`); (2) los cinco txt de evidencia y que
`validate`/compile cuentan 7 ficheros (sin Gyarados); (3) que el guion no declara
✅, separa correctamente fases y no pide firmar G1/G2; (4) que la tabla de celdas
coincide con `celdas_final.json` y los sha.
