# Informe t_eac0e123 — GBSound Mixtapes 1.0: builder de discos propios (base 3.0.0)

Fecha: 20-dic-2026. Encargo: `ENCARGOS__ENC-BUILDER-DISCO-CANUTITO.md` y notas
del operador (interfaz user-friendly tipo New Music Builder de Project Zomboid)
más el marco firmado que manda: `pokopia-mods/P1-NORTE-MOD-DISCOS.md`,
`SPEC-MOD-DISCOS-P2.md`, `PLAN-GBSOUND-MIXTAPES-P3.md` (H2).

Etiquetas: `[P]` probado con salida de comando (ruta en el informe),
`[I]` inferencia a partir de medición, `[NP]` no probado (con la prueba que lo
cerraría).

## 0. Resumen

- **Inventario medido** `[P]`: 58 discos vanilla en 3.0.0 (fila `#1097`, ordinal
  `#537`, cues `#23`, nombre/Detalle en `#4914..#4922`/`#4905..#4913`), con
  **11 apariencias (icono/modelo heredado)** usadas: cabezas de familia
  `3674..3683` (atlas `0xb4b1fe49` idx 374 pág 1, dentro de
  `0x00011c54.fdata`, g1t `0xa0ce9914`, 2048×2048 BC7) y `3748` (atlas
  `0x51087a18` idx 18 pág 0 en `MountPoint_2/0x0017d6e2.fdata`, g1t
  `0x26a15463`, 2048×1024 BC7).
- **Listado legible** `[P]`: la ventana y el catálogo enseñan las 11 apariencias
  con sprite, tabla/índice/página, UV, `.fdata`, atlas y los discos vanilla que
  la usan; el icono/modelo se hereda clonando la fila del donante (1.0 no crea
  modelos nuevos).
- **Builder** `[P]`: GUI tkinter `tools/mixtapes/app.py` + núcleo
  `tools/mixtapes/{inventario,construir}.py`; elegir ruta de Recompia, ver el
  listado, poner nombre/descripción, apariencia, añadir 1–3 canciones por disco
  (conversión automática con ffmpeg y dedupe por sha256), guardar/cargar
  proyecto y «Construir .pkmod».
- **Prueba real** `[P]`: `.pkmod` de ejemplo de 1 disco × 2 versiones
  (`build/pkmod/gbsound-mixtapes-pack-0.1.0.pkmod`, 2.013.781.479 B) y prueba
  e2e de la GUI con 2 discos × 3 pistas (`build/gui-e2e/out/gbsound-e2e-gui-0.1.0.pkmod`,
  2.006.194.782 B); ambos con `validate` 0/0, `apply --dry-run` OK,
  `try --seco` OK y `doctor` sano.
- **Arranque y firma del juego**: no lanzado (D-021). Guion para Edu en
  `docs/GUION-BUILDER-MIXTAPES-1.0.md`; captura de la ventana en
  `informes/t_eac0e123/captura-builder.png`.

## 1. Inventario de discos de 3.0.0 (solo lectura)

Fuente: `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs` (LD md5
`13b92e73cb22de116762d9a838a7e4a3`, LI md5 `4b20a3165d10e7eb672d527754a5e328`).
Evidencia: `evidencia/01_discos.txt`, `discos.json`, `02_campos.txt`,
`03_texinfo.txt`, `04_atlas.txt`, `atlas_items.json`, `09_catalogo_apariencias.txt`.

- 58 filas disco `[P]`: `#1097` 6000 filas × 56 B con `+39` = ordinal presente
  en `#537` (201 filas × 24 B, 60 no nulas); ordinales 1–43, 55–64, 70–74.
- Cadena: fila `#1097` → `+39` ord → `#537` fila ord (3 listas de 3 u16 de
  filas `#23`) → `#23` fila (cue_id, dur u16, loop u16, flags 0x100) → canción.
- Nombres y Detalle: `+34` nameIndex (2850..2978); nombre en `#4914..+#4922`
  (9 idiomas, bloque de 6 slots por id `nameIndex+3`), Detalle en
  `#4905..#4913` fila = nameIndex `[P]`.
- Nota: `probe_campos.py` (evidencia `02_campos.txt`) imprimió las firmas de los 58
  discos y abortó al final en la rama de campos 44..55 con un `AttributeError` de
  formateo; los bytes 42–55 ya están leídos en `discos.json`, no afecta a nada.
- **Icono**: `+26 = 11238 + fila_cabeza`; el sprite pertenece a la cabeza de
  familia, `item_<cabeza>` en tablas texinfo (u32 count + count × 104: nombre
  ASCII 64 + u32 página + 8f UV + u32) [P]. 11 cabezas usadas por discos:
  3674(17 discos), 3675(4), 3676(5), 3677(6), 3678(5), 3679(4), 3680(4),
  3681(5), 3682(5), 3683(1), 3748(2) [P]. Solo el disco 3751 tiene además
  sprite propio `item_3751` `[P]`.
- Hay 12 cabezas más con sprite `item_` sin disco que las use (3684–3693, 3694,
  3700; 3695 sin sprite): no se ofrecen en el builder (no hay prueba de que un
  disco las pinte) `[I]`.
- **Modelo 3D**: los 3 g1m del contenedor (`#6204–#6206`, 32–56 triángulos) no
  tienen vínculo medido con filas disco; no se ha encontrado en 3.0.0 tabla
  modelo→disco. El builder trata «modelo e icono» como la **apariencia
  heredada** (familia + sprite medido) y lo declara: modelo 3D `[NP]`, cerrar
  con la cadena registro A→B de `PUENTE-OBJETO-MODELO.md` sobre 3.0.0 y prueba
  de arranque. No inventa modelos nuevos (criterio explícito de Edu).
- Capacidad libre medida `[P]`: 1822 filas plantilla en `#1097` (16 B + `0x270f`
  + 14 B + `0x270f` + 22 B), 141 ordinales libres en `#537`, 558 filas libres
  en `#23` (0,0,0,256), 1417 nameIndex libres; banco `0x3a160928` admite 25
  streams nuevos (26 no comprime).

## 2. Listado legible y cómo lo ve Edu

- Combobox «Icono y modelo (apariencia existente)»: `item_3674 · 17 discos ·
  2048x2048 BC7 · 0x00011c54.fdata (0xb4b1fe49 idx 374 pág 1)` etc.
- Pestaña «Catálogo: modelos e iconos de disco existentes»: tabla con fila
  cabeza, sprite, nº de discos, atlas, `.fdata`, ejemplo de discos vanilla y
  detalle (g1t, UV, dimensiones, nombres completos de los discos que la usan);
  botón «Usar esta apariencia en el disco seleccionado». Notas del catálogo:
  excepciones (3751, cabezas sin uso, 3695 sin sprite), BC7 no se decodifica
  sin imagecodecs (no se añade dependencia) y modelo 3D `[I]`.
- El listado de 11 apariencias y todos los discos por familia está en
  `evidencia/09_catalogo_apariencias.txt`.

## 3. Builder entregado

Ficheros nuevos: `tools/mixtapes/{__init__.py, inventario.py, construir.py,
app.py, README.md}`, `docs/GUION-BUILDER-MIXTAPES-1.0.md`, pruebas/evidencia en
`informes/t_eac0e123/`. No se ha tocado `ESTADO.md`, `PRUEBAS-DE-EDU.md`,
`LECCIONES.md`, `CANON.md`, ni el dump, ni el save, ni dependencias.

Flujo de la ventana (`app.py`, captura `captura-builder.png`):
1. Ruta de Recompia → `Cargar dump` (solo lectura, 1,2–1,9 s) → estado verde
   `3.0.0 OK · 58 discos · LD 13b92e73…` y registro con capacidades libres.
2. Datos del pack (id, nombre, versión, autores, descripción).
3. Discos: `+ Nuevo disco`, nombre, descripción, apariencia (combobox o
   catálogo), `Añadir canciones…` (1–3), `Renombrar versión…`, `Quitar canción`.
4. `Guardar proyecto…` / `Cargar proyecto…` (JSON con `format:
   gbsound-mixtapes-proyecto-1`).
5. `5) Construir .pkmod` → carpeta de salida → `<id>-<version>.pack/` y
   `<id>-<version>.pkmod`; diálogo final con ruta, tamaño y sha256.

Núcleo (`construir.py`):
- Audio: WAV PCM16 48 kHz estéreo se reutiliza tal cual; el resto se convierte
  con `ffmpeg -ac 2 -ar 48000 -c:a pcm_s16le` a caché de trabajo; `dur_s =
  ceil(segundos)` para la columna u16 de `#23`; dedupe por sha256 del archivo
  de entrada (global entre discos); rechaza >65.535 s y repetidos.
- Fila `#1097` plantilla libre ← clon de la fila del disco donante (primer
  vanilla de esa apariencia) con `+34=nameIndex`, `+38=256*ord+6`, `+39=ord`.
- Fila `#537` libre ← 3 listas `(cue_row_v1, …, 0)` + cola (2,0,0) del donante.
- Fila `#23` libre por versión ← `(cue_id, dur_s, 0, 0x100)`; cue_id propios
  desde `0xC0FFEE00+1` saltando los usados en `#23` y el srst.
- Textos: nombre en las 9 tablas de nombre (slots 0/2/3/5; es: todos los 6
  slots) con id `nameIndex+3`; Detalle en las 9 tablas con fila `nameIndex`,
  slot 0, `expect_sha256` vacío.
- Audio: `srst.add_track` al final del srst `0x272c6efb` (pistas vanilla
  intactas, comprobado byte a byte; 145 → 145+n pistas), banco `0x3a160928`
  con un par cfg+sound clonado del stream externo donante `0x0EF35FB0`
  (nombre de 22 caracteres cifrado, id, tamaño, loop, etc.) y
  `fdata.inject(..., route="slot")`; `root.rdb` con `file_size` del banco y
  `file_size`/`size_in_container` del srst (`rdb_names`).
- `mod.toml` (edits de bytes y de texto + `[[romfs]]` de los 3 derivados) y
  compilación con `pokopia.mod.compile_payload.compilar` (ZIP clásico).

## 4. Límites medidos de la 1.0

- **Pistas nuevas por pack: máx. 25** `[P]` (simulación de la ranura del banco
  0x3a160928: k=25 → 131.120 B, cset 19.061 B, hueco 119; k=26 → 131.504 B,
  19.233 B, no cabe). Hasta 3 versiones por disco (columna de `#537`); la 3.ª
  versión no está probada en partida `[NP]`.
- **Duración por canción: ≤65.535 s** (`dur` u16 de `#23`) `[P]` código /
  `[I]` límite del juego; el builder lo comprueba y avisa.
- **Formatos**: WAV PCM16 48 kHz estéreo directo; cualquier otro legible por
  ffmpeg se convierte (probado mp3 44,1 kHz mono → 48 kHz estéreo `[P]`).
- **Tamaño/tiempo**: `.pkmod` de ejemplo 2.013.781.479 B (2,01 GB), compilar
  95,5 s, construir 2 pistas de 213/218 s 14,5 s (sólo banco/rdb) — el grueso
  del tiempo es el ZIP. La prueba GUI: 140,7 s para 2 discos/3 pistas de 2 s.
  Techo ZIP clásico <4 GiB: con ~918 MB fdata + ~954 MB srst + 281 MB
  contenedor, el margen lo marca el srst (máx. 25 pistas; 25 × 65.535 s de
  audio no caben en 4 GiB: no se puede afirmar un máximo teórico realista;
  límite práctico a medir con canciones largas) `[I]`/`[NP]`.
- **Textos**: nombre ≤120 y descripción ≤600 caracteres; nombre de disco
  único en el pack (evita duplicados).
- **No implementado en 1.0** (deuda, P3 H3/H4): ofrecer quitar discos vanilla
  con >10 discos (y excluir estáticos), tope de discos, reparto de tesoros /
  drop de discos nuevos, retirada/instalación desde la app, co-op A/B. Hoy el
  builder sólo AÑADE discos (al poner >10 muestra un aviso en el registro).
- **Un solo pack GBSound instalado a la vez** `[I]` (todos reescriben banco
  `0x3a160928` y srst `0x272c6efb`; si se instalan dos, chocan).
- **Tensión documental abierta** (para el coordinador, no la resuelvo yo):
  `docs/MOD-FORMAT.md:769` D-020 dice que un `.pkmod` distribuible no lleva
  `LD_C0_R.BIN`/`LI_C0_R.IDX` ni `.fdata`, mientras `SPEC-MOD-DISCOS-P2.md`
  criterio 4 (firmado) pide «.pkmod con mod.toml + carpeta data con los
  .fdata». Medido `[P]` (evidencia `08_listado_pkmod.txt`): el compilador del
  kit, sin cambios por mi parte, emite en ambos paquetes `mod.toml`,
  `payload/LD_C0_R.BIN` (281.570.816 / 281.571.072 B), `payload/LI_C0_R.IDX`
  (412.704 B) y los derivados en `payload/...` (`0x05d525ae.fdata` 918.225.824
  B, `srst` 954.356.408 o 946.716.040 B, `root.rdb` 6.156.592 B) — igual que
  el `.pkmod` del H0. El builder usa el compilador tal cual y cumple P2 §4;
  si D-020 debe aplicarse igualmente, hay que cambiarlo en el compilador
  (fuera de este encargo).
- **Ganancias de seguridad**: `compile` sin `--img` deja el aviso «uninstall no
  podra demostrar que vuelve» (igual que H0); no hay `RomFS.img` en el dump
  de Recompia.

## 5. Pruebas ejecutadas (evidencia literal en `informes/t_eac0e123/evidencia/`)

| Prueba | Comando | Resultado |
|---|---|---|
| Ejemplo 1 disco × 2 versiones reales | `construir` + `pkp.py mod compile` (núcleo) | `build/pkmod/gbsound-mixtapes-pack-0.1.0.pkmod` 2.013.781.479 B sha256 `8925f942…e76a` [P] |
| Ejemplo validate/apply/try | `pkp.py mod validate <carpeta> --container romfs`; `apply --dry-run`; `try --seco` | `OK (0 errores, 0 avisos)`; `dry-run… resultado: OK`; `[seco] validado…` [P] (`evidencia/…`, volcado en la sesión) |
| Ejemplo doctor | `pkp.py mod doctor build/pkmod/gbsound-mixtapes-pack-0.1.0.pkmod --dump romfs` | `resultado: sano (0 fallo(s), 0 aviso(s))` (`06_doctor_ejemplo.txt`) [P] |
| GUI e2e (`prueba_gui.py`) | dump + 2 discos (`item_3680`, `item_3748`) + WAV/MP3 + dedupe + validaciones + guardar/cargar + botón construir | `P1…P7`, `PRUEBA GUI OK`; pkmod 2.006.194.782 B sha256 `68a09515…b01e` en 140,7 s (`prueba_gui.log`, `prueba_gui.json`) [P] |
| GUI e2e validate/apply/try/doctor | idem sobre `build/gui-e2e/out/gbsound-e2e-gui-0.1.0.pack` / `.pkmod` | `OK (0 errores, 0 avisos)`, dry-run OK, try seco OK, doctor sano (`05_validacion_e2e.txt`, `07_doctor_e2e.txt`) [P] |
| Captura de la ventana | `python tools/mixtapes/app.py --proyecto informes/t_eac0e123/proyecto-gui-ejemplo.json --captura …png` | `captura-builder.png` 1180×820 [P] |

Detalles GUI e2e `[P]` (`evidencia/prueba_gui.log`): `P2 disco1 apariencia=3680
versiones=2` (el WAV repetido se dedupeó); `P2b mp3 convertido: 48000 Hz 2 ch
96000 frames (2.00 s)`; `P3 disco2 apariencia=3748 versiones=1` (dedupe entre
discos); `P4 validaciones visibles: OK`; `P5 proyecto guardado/cargado: 2
discos, 3 pistas`; `P6 construir desde la GUI: 140.7 s`.

## 6. [NP] / [I] y qué prueba los cerraría

- Que el disco nuevo se vea y suene en partida, con el icono heredado y el
  nombre/Detalle: `[NP]` → instalar el `.pkmod` de ejemplo con Modtopia y
  arrancar (Edu; guion). Esta es la firma de la 1.0.
- Que la 3.ª versión de un disco se comporte como las 2 del H0: `[NP]` → disco
  con 3 canciones y probar selección/orden en partida.
- Modelo 3D del disco (qué `g1m`/`g1t` pinta el runtime): `[NP]` → medir la
  cadena registro A→B de `PUENTE-OBJETO-MODELO.md` en 3.0.0.
- Que un disco nuevo caiga como tesoro/drop y el criterio de retirar discos
  >10: `[NP]` (H3; no implementado).
- Co-op con el mismo pack en A y B: `[NP]` (H4).
- Límite práctico de tamaño con canciones largas: `[NP]` → construir con 25
  pistas largas y medir ZIP/hueco.

## 7. Reproducir

```bash
cd C:/Proyectos/dev/contentreform-kit
PY=/c/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe
$PY tools/mixtapes/app.py                       # ventana
$PY informes/t_eac0e123/prueba_gui.py           # prueba GUI e2e (~3 min, escribe build/gui-e2e)
$PY pkp.py mod validate build/mixtapes-ejemplo-3.0.0 --container "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
```

Ficheros de esta tarjeta:
`tools/mixtapes/{__init__,inventario,construir,app}.py`, `tools/mixtapes/README.md`,
`docs/GUION-BUILDER-MIXTAPES-1.0.md`, `informes/t_eac0e123/{INFORME.md,
proyecto-ejemplo.json, proyecto-gui-ejemplo.json, prueba_gui.py, prueba_discos.py,
probe_campos.py, probe_texinfo.py, probe_atlas.py, captura-builder.png}` y
`informes/t_eac0e123/evidencia/*`. Productos de build: `build/mixtapes-ejemplo-3.0.0/`,
`build/pkmod/gbsound-mixtapes-pack-0.1.0.pkmod`, `build/gui-e2e/`.
