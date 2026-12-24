# Dossier G-DEMO3 — Smeargle vs híbrido con Blocitto (tercer demo de la 1.0)

**24-dic-2026 · perfil `worker` · solo lectura.** Kit `C:/Proyectos/dev/contentreform-kit` HEAD `14c1487`; dump 3.0.0 (md5 `13b92e73…` / `4b20a316…`); no se toca dump, kit, Blocitto, Recompia ni board. **El informe del híbrido no está** en `contentreform-kit/informes/` ni en `pokopia-mods/`: está solo en el adjunto de la tarjeta, `C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/attachments/t_fb033b88/INFORME.md` (20-dic) [P: listado]; el de Smeargle es `informes/t_e9df3c44/INFORME.md` (19-dic, ronda 2).

**Punto de partida (1.0 = tres demos).** Ya firmadas en 3.0.0: `EditData` 19-dic 15:41 («el mod cargó correctamente y funcionó correctamente», `docs/PRUEBAS-DE-EDU.md:498-504`; descripción `#4910` SÍ en `:514`) y banco único r2 20-dic 15:00 (T1, T2, T3, D1, D2, G3, N1, R SÍ; G1/G2 NO, `:545-549`). La tercera es **G-DEMO3**, vence el domingo 27-dic; hoy es 24-dic.

## Tabla comparativa

| | **A · Smeargle's apprentice** | **B · Híbrido con Blocitto** |
|---|---|---|
| Qué ve el jugador | Que pulsar Camuflaje o el diálogo del Maestro Smeargle abre la pantalla de pintar (`0200_prt_itemcolor_base`) sin necesitar Smeargle | (A) Menú Start 3×3, celda de tienda (fila 3, col 3): etiqueta «Cuaderno» e icono propios; al pulsarla se abre el Cuaderno (tareas/notas, código de Blocitto). (B) Camuflaje: nombre e icono nuevos, comportamiento igual |
| Qué es | No hay mod con datos: el enlace botón/diálogo → pantalla es **código/runtime** | Código de Blocitto (C1–C13, `SPEC-BLOCITTO-P2`) + datos de CR (etiqueta + icono) |
| Mecanismo CR (fila de la vara) | Ninguno alcanza el comportamiento. Como dato solo es fila 2 `EditData` (`[[edits]]`/`[[text]]` en `#5220–#5237`): renombrar Camuflaje no cambia lo que hace | Fila 2 `EditData`: `[[edits]]` bytes en `#4955[16]` (offset 338, «Contenido descargable»→«Cuaderno», ≤21 B) y `[[text]]` ya admitido hoy; icono por overlay `[[romfs]]` de `MountPoint_1/0x00176283.fdata` (2,69 MB). `[[edit_image]]` NO sirve: solo direcciona entradas del contenedor KTGL |
| Qué hay que construir | Hook de runtime sobre la activación de Camuflaje (parche de `exefs/main` o del recomp) que llame a la pantalla `kscl` `0x63fbda46`/`0xbaa3f21b`; `main` no lleva el hash ni el nombre `itemcolor` | En CR: arreglar `untile`/`retile` BC7 de `pokopia/g1t.py` + `textures.py` (roto en las dos mediciones; sin arreglo en el log). En Blocitto: C1–C13 del Cuaderno; el repo solo tiene el commit de procedencia `62525596` (19-dic) — **nada construido**, F1 (estudio C11 + spikes) pendiente. Medir la celda/nodo DLC en partida `[NP]` |
| Coste y riesgo | Ruta dato↔código **agotada**: 374 `kscl` son layout (0 con bytecode), los 36 scripts `mud` no mencionan UI/skill/menú, 0 hashes de pantalla en 12.897 entradas del contenedor, 0 en `main`; función exacta `[NP]`; fuera de CR | Dato barato (etiqueta ya válida; overlay 2,69 MB). Código caro y sin empezar: D1–D9 de Blocitto sin verificar (C2 pide D6) → no llega al domingo. Icono bloqueado por el `untile` (el kit decodifica como mosaico; `t_865c0001`, `t_fb033b88`). D-020 prohíbe publicar `.pkmod` con `.fdata` o contenedor (`docs/MOD-FORMAT.md` §11) |
| Estado actual | Medido 19-dic: **no se puede con datos**. Sin `.pkmod`, sin firma | Medido 20-dic en frío: híbrido **viable** tras (1) untile, (2) declarar `#5220–#5237` y `#4950–#4958`, (3) medir DLC. Hoy (2) ya está: `tables.get(5225)` y `(4955)` devuelven `textpool` y `pkp mod validate --no-container` acepta `[[text]]` [P: 24-dic] |

## Recomendación

**El híbrido, sabor (A) menú Start, y no Smeargle.** Smeargle no es un demo que CR pueda firmar: el comportamiento no vive en datos y exigiría un parche de `main` o del recomp con la función `[NP]`, fuera del kit. El híbrido es el único con algo visible que CR puede entregar el domingo: la etiqueta sale hoy por `[[edits]]` (y por `[[text]]` desde el cambio de registro del 24-dic) y el icono es un overlay de 2,69 MB que depende de un solo arreglo acotado (`untile`/`retile` BC7 + test contra PokoHex).

**Lo que no llega al domingo es el código de Blocitto** que abre el Cuaderno: C1–C13 no están construidos y su F1–F5 está sin empezar. Si el tercer demo exige que la celda abra el Cuaderno, no se puede firmar el domingo; si vale la celda del menú con nombre e icono (CR como apoyo, que es lo que el híbrido pide a CR), sí es firmable en un banco local.

**No recomiendo el sabor (B) Camuflaje**: 142 MB de overlay y el comportamiento es justo el que se descartó; aporta lo mismo que el sabor A a más coste.

## Qué haría falta de Edu

- **Híbrido (A):** (1) elegir A y descartar Camuflaje; (2) decir si el tercer demo exige abrir el Cuaderno (depende de Blocitto, no llega) o basta nombre+icono en la celda (CR, sí llega); (3) elegir icono: reutilizar vanilla del mismo atlas (`icon_craft_info_coloring` 64×64 o `icon_specialtywork_017` 60×60) o arte nuevo 128×128; (4) autorizar el arreglo de `untile/retile` en el kit con su test (único código de kit que falta); (5) dar OK y abrir el juego para el banco de firma; (6) decidir lo publicado: D-020 deja el demo como banco local, no como `.pkmod` público con `.fdata`/contenedor.
- **Smeargle:** solo tendría sentido si Edu acepta que es un mod de código (hook/parche de `main` o Recompia) con la función sin localizar (`[NP]`), sin fecha y fuera de CR; o si acepta reducir-lo a renombrar Camuflaje (dato puro, sin cambio de comportamiento), que no cumple el objetivo ni es un tercer demo distinto de la fila 2 ya firmada.

## Límites

No se ha lanzado el juego ni re-medido en partida: todo lo de Blocitto y el `untile` es lectura de informes (19–20-dic) y del plan P3; el estado del kit (tablas en el registro, `[[text]]` aceptado) sí se verificó hoy con `tables.get` y `pkp mod validate --no-container` (mod de prueba en el temporal, no en el repo). El informe de `t_fb033b88` tiene 4 días: el bloqueo de declarar tablas ya no aplica; el `untile` y Blocitto siguen como se midió.
