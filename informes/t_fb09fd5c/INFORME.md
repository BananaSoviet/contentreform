# t_fb09fd5c — H0 con la canción real de Edu (2 versiones) + copia de guardado con el disco

19-dic-2026, worker. Todo lo que sigue: `[PROBADO]` con el orden y la salida en
`informes/t_fb09fd5c/evidencia/` o en `build/guion-h0-disco-3.0.0/build.log`, o
`[NO PROBADO]` con lo que falta. No se ha lanzado el juego ni tocado el save real; sin
commit.

## 1. Resumen

- **H0 3.0.0 rehecho con las dos versiones reales** de «Pasa el canutito»: nada de audio
  sintético. `build/guion-h0-disco-3.0.0` regenerado con `tools/h0/construir_guion_h0.py`
  (125,1 s) y validado en frío (validate OK 0/0, `apply --dry-run` OK, `try --seco` OK).
- **La copia de guardado se rehízo** desde el save real de las 22:45 (save 3.0.0) y se
  inyectó el disco (hueco 117 = id 54, cantidad 1) sobre copia: el kit no conocía la
  versión de save 3.0.0 (`0x02000258`) y se añadió su layout (solo la bolsa, medida).
- **Lanzador** `build/h0-banco-3.0.0/Jugar-con-copia.bat` + `README.md` con los pasos.

## 2. Las dos versiones reales [PROBADO]

| | v1 | v2 |
|---|---|---|
| Título | Pasa el canutito (completa) | telemist - EL TURBOCANUTO (completo) |
| Fichero fuente | `pasa-canutito-completa.wav` (copia ya decodificada de pokopia-tools, stream 78 de 2.0.1a) | MP3 `D:\Musica\Frutitas aerodinamicas 2000\52 - NA - telemist - EL TURBOCANUTO.mp3` → ffmpeg `-vn -ac 2 -ar 48000 -c:a pcm_s16le -map_metadata -1 -fflags +bitexact` → `entrada/turbocanuto-canal2.wav` |
| Bytes / sha256 | 40.875.340 B / `0d33dbba890cf646…` | 41.779.244 B / `eb23e3f6d7d27f85…` (MP3 6.855.789 B `612066d2b924…`) |
| Formato | PCM s16le 48.000 Hz 2 ch, 10.218.824 muestras = 212,892167 s | idem, 10.444.800 muestras = 217,600000 s |
| cue_id / fila #23 | `0xC0FFEE01` / 619, dur 213 s, bucle 0, flags 0x100 | `0xC0FFEE02` / 620, dur 218 s, bucle 0, flags 0x100 |

Son las mismas dos que firmó Edu en la Prueba C de 2.0.1a (`docs/PRUEBAS-DE-EDU.md`):
v1 = «Pasa el canutito original completa», v2 = «Turbocanuto». No se ha usado
`turbocanuto-completa.wav` (mono, 20.889.678 B, `34ae3e186ae1…`): v2 va estéreo desde
el MP3.

## 3. Guion H0 de 3.0.0 rehecho

`tools/h0/construir_guion_h0.py` reescrito (mecanismo idéntico al H0 anterior; cambian
las pistas y el destino de banco/srst). Commits del contenedor sin tocar:

- `#1097` fila 54 = clon de la 2283 con nameIndex 158, +38 = 19206, +39 = 75.
- `#537` fila 75 = `(619,620,0  619,620,0  619,620,0  2,0,0)` (dos versiones en las 3
  listas; cola (2,0,0) como el H0 de 1 versión; listas A y C siguen siendo inferencia).
- `#23` filas 619 y 620 = `(cue, 213/218, 0, 0x100)` — flags 0x100 = las de las filas
  de `#23` cuyo cue vive en el banco 0x3a160928 (medido: 23 de 26; las otras 3 0x10100).
- Nombres `#4914..#4922` id 161 y descripciones `#4905..#4913` fila 158: igual que
  antes (`♪H0-NUEVO♪`, «H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS»).

**Por qué cambia el banco (medido):** el banco del H0 anterior, `0xb02fe669`, no admite
otra pista: con payload de 8.400 B comprime a 1.166 B (zlib nivel 9) contra una ranura
de 1.163 B (faltan 3 B); las otras estrategias empeoran (FILTERED 1.232, FIXED 1.182,
HUFFMAN_ONLY 4.164, RLE 4.163). Con la onda sintética daba 1.159 B y cabía. De los 5
bancos de `0x05d525ae.fdata`, solo `0x3a160928` tiene hueco (532 B a nivel 9). Su
`.srst` es `0x272c6efb` (145 pistas).

**Audio derivado [PROBADO]** (`evidencia/00_construccion.log`):

- `audio/0x272c6efb.file`: 954.356.408 B, sha256 `74719646cebf…`, 145 → **147 pistas**;
  v1 idx 146 `doff=0x386c1330 dsize=3832360 cipher=3832360`; v2 idx 147
  `doff=0x38a68d80 dsize=3917032 cipher=3917032`; 2 ch 48000 Hz, bucle 0; las 145
  pistas previas intactas (assert byte a byte).
- `audio/0x05d525ae.fdata`: 918.225.824 B; banco `0x3a160928` 121.520 → 122.288 B
  (sha12 antes `a0447a9557ae`), streams 145 → 147, chunks 312 → 316; streams nuevos
  `0xC0FFEE01` (`BGM_H0_H0NUEVO_000_000`) y `0xC0FFEE02` (`BGM_H0_CANUTITO_000_00`),
  clonados del donante externo `0x0EF35FB0 BGM123_Event_Epilogue` (hoff_rel 56, chunk
  144, cfg 240 B) con `fdata.inject(route="slot")` (mismo offset y entry_size).
- `audio/root.rdb`: 6.156.592 B, sha256 `8431a50a8507…`, 2 entradas al día (file_size
  del banco; file_size+size_in_container del srst), el resto byte a byte.
- `mod.toml` 16.868 B (4 ediciones de bytes, 44 de texto, 3 overlays); `construccion.json`.

**Validación en frío [PROBADO]:**

- `pkp.py mod validate build/guion-h0-disco-3.0.0 --container <romfs>` →
  `resultado: OK (0 errores, 0 avisos)` (`evidencia/01_validate.txt`).
- `pkp.py mod apply … --dry-run` → `resultado: OK`, `dry-run: no se ha escrito nada`
  (`evidencia/02_apply_dryrun.txt`).
- `pkp.py mod try … --seco` → OK; celdas: `#537` fila 75 `6b02 6c02 0000 ×3 + 0200 0000 0000`,
  `#23` 619 `01eeffc0 d500 0000 00010000`, 620 `02eeffc0 da00 0000 00010000`
  (`evidencia/03_try_seco.txt`).

## 4. Copia de guardado con el disco

**Hallazgo que cambia el diagnóstico:** el save activo de Edu se migró al formato 3.0.0
cuando jugó a las 22:45. El G00 real (`save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN`,
md5 `90d86e8bfbeb4f0c8cc5d7069772cc1f`, 80.894 B) es ahora versión **`0x02000258`**, cuerpo
crudo 4.700.837 B; la copia del 18:34 (y `save/G00/CMNDAT.BIN`, el de la raíz, 26-nov)
eran `0x0200017D` (cuerpo 4.656.365 B). Ni el kit ni PokoHex conocían `0x02000258`.

- **Layout 3.0.0 añadido al kit** (`pokopia/save/layout.py`, `LAYOUT_3_0_0`): solo la
  bolsa, 130 registros de 5 B en el cuerpo crudo en **0x479AA2** (4.692.642), medido
  porque los 130 registros del save viejo (base 0x46ECEA) reaparecen idénticos byte a
  byte en `0x46ECEA + 44472`, exactamente lo que crece el cuerpo (`evidencia/08_layout_3_0_0_medido.txt`);
  aldeanos/casas/catálogo se declaran sin mapear en `discarded` (no se copian offsets de
  2.0.1). `tests/save_fixture.py`: `make_payload` tolera layouts sin esas regiones.
  Nuevo `tests/test_save_layout_3_0_0.py`; `pytest tests/test_save.py
  tests/test_save_layout_3_0_0.py tests/test_save_nombres.py tests/test_mod_when_save.py`:
  **51 passed, 4 skipped**.
- **Copia nueva**: `build/h0-banco-3.0.0/save-copia/` = copia íntegra del save real de
  las 22:45 (130 ficheros, 485 MB, `cp -a`, `diff -r -q` vacío antes de inyectar). La
  copia vieja se conserva renombrada `save-copia-2.0.1-20261219-1834/`.
- **Inyección [PROBADO]** (`save write --save …/save-copia/account/<uid> --slot 117 --id 54
  --count 1 --nombres --container …/copia-contenedor --modificado`): dry-run con
  `payload_offsets [4693227, 4693231]` (`evidencia/04_save_write_dryrun.json`) y
  escritura con `--yes` (`evidencia/05_save_write_yes.json`): copia md5
  `6131104cf881174b323f2966f2d9ab9b`, 80.900 B, backup
  `build/backups/20261219-233055-G00-CMNDAT.BIN` (md5 `90d86e8b…`). `cambio`: hueco 117
  id 0→54, cantidad 0→1, nombre `♪H0-NUEVO♪`; ocupados 112→113.
- **Contraste con el editor de guardado (PokoHex)** (`evidencia/06_verificar_copia.txt`,
  script `verificar_copia.py`): el registro del hueco 117 en el cuerpo crudo de la copia
  es `36 00 00 00 01` = lo que escribe `PokoHex.Core/Structures/Item.cs` `Item.Set(54, 1)`
  (registro de 5 B: u32 con id en 13 bits bajos y variante encima, cantidad u8 en +4; su
  `Set` limpia la variante). Diferencias del cuerpo crudo copia vs backup: solo
  `[4693227, 4693231]`. Cabecera magic/version/+8 intactos; longitud declarada 80.794,
  fichero 80.900 B, cola de 106 B idéntica a la del backup. `save read --all` de la copia:
  `version 0x02000258 game 3.0.0`, hueco 117 `{id 54, count 1, variant 0, raw 3600000001,
  nombre ♪H0-NUEVO♪}`, ocupados 113 (`evidencia/07_save_read_copia.json`). PokoHex no
  abre `0x02000258` (solo `0x02000046` y `0x0200017D`): por eso el offset 3.0.0 se midió aquí.
- **Save real sin tocar**: md5 `90d86e8b…`, mtime 2026-12-19 22:45:49, comprobado antes y
  después.
- **Lanzador y pasos**: `build/h0-banco-3.0.0/Jugar-con-copia.bat` +
  `build/h0-banco-3.0.0/README.md`. `Play.bat` solo pone `NXRT_FS_SAVE_DIR` si no está
  definida; el `.bat` la define a `save-copia` y llama a `Play.bat`. Evidencia de que el
  juego obedece la variable: `Recompia-0.25.5/pkp-h0-2016.log:8` → `save data in
  'C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/save-copia'`; la sesión de
  Edu de las 22:45 (`pkp.log:8`) → `save data in 'save'` (save real) y `3 found, 1 on`
  (solo community_achievements: el banco único estaba desactivado). `[NO PROBADO]` el
  `.bat` en sí: no se lanza el juego en esta tarjeta.
- **Estado de los mods el 19-dic 23:30**: `mods/banco-unico-3-0-0-0.1.0.pkmod` (22:05) es
  el banco único con el H0 VIEJO (payload con `data/0x9d464c3c.file`, la pista
  sintética) y `modtopia.toml` lo lista en `disabled`. Para oír la canción real, la
  coordinación tiene que recomponer el banco único con `build/guion-h0-disco-3.0.0`
  (tarjeta hija) e instalarlo/activarlo.

## 5. Ficheros tocados (sin commit)

- `tools/h0/construir_guion_h0.py` — reescrito (2 versiones reales; mismo mecanismo).
- `pokopia/save/layout.py` — `VERSION_3_0_0`, `_INVENTORY_3_0_0`, `LAYOUT_3_0_0`.
- `tests/save_fixture.py` — `make_payload` usa `region_opt` (layouts parciales).
- `tests/test_save_layout_3_0_0.py` — nuevo.
- `build/guion-h0-disco-3.0.0/` — regenerado (`mod.toml`, `construccion.json`, `audio/`,
  `entrada/*.wav`, `build.log`).
- `build/h0-banco-3.0.0/` — `README.md`, `Jugar-con-copia.bat`, `save-copia/`,
  `save-copia-2.0.1-20261219-1834/`.
- `build/backups/20261219-233055-G00-CMNDAT.BIN` (+ `.json`).
- `informes/t_fb09fd5c/` — este informe, `verificar_copia.py`, `probe_layout3b.py`,
  `evidencia/00..08`.
- No tocados: `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md`, docs vivos,
  dump, saves.

## 6. [NO PROBADO] / límites

- El arranque con el guion nuevo: que el motor acepte **dos** streams externos nuevos en
  `0x3a160928` y dos pistas nuevas al final de `0x272c6efb`, y que suene la canción real
  en las dos versiones. (La hipótesis de que el banco tiene que ser el emparejado con el
  srst no está demostrada ni refutada; aquí srst y banco son un par medido en 145
  streams: 140 ids comunes + 5 huérfanos.)
- El lanzador `.bat` en sí (mecanismo de la variable sí probado, ver arriba).
- El banco único con este guion (tarjeta hija).
- Regiones aldeanos/casas/catálogo y regiones de progreso del save 3.0.0: sin mapear.
- `save read --save <raíz del save>` abre `save/G00/CMNDAT.BIN` (el de la raíz, 26-nov,
  2.0.1), no la página activa `save/account/<uid>/G00/CMNDAT.BIN`: hay que pasar
  `--save save/account/<uid>`. Aviso para quien lea el save.

## 7. Nota para el arranque (asistente)

1. Espera a que la coordinación recomponga el banco único con `build/guion-h0-disco-3.0.0`
   e instale/active su `.pkmod` en Recompia (el actual tiene el H0 viejo y está en
   `disabled`).
2. Con Recompia/pkp cerrados, doble clic en
   `C:\Proyectos\dev\contentreform-kit\build\h0-banco-3.0.0\Jugar-con-copia.bat`.
3. Comprueba en el log que arrancó con la copia: línea `fs: fsp-srv: … save data in
   'C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/save-copia'`.
4. Pídele a Edu: bolsa página 4, fila 3, posición 8 → `♪H0-NUEVO♪`; que la reproduzca y
   diga si suena «Pasa el canutito» y el «Turbocanuto» (dos versiones) y si loopea.
5. Al terminar, el save real sigue intacto (la copia es la que cambia).

## 8. Reproducir

```
PY=/c/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe
$PY tools/h0/construir_guion_h0.py --romfs "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs" \
    --out build/guion-h0-disco-3.0.0
$PY pkp.py mod validate build/guion-h0-disco-3.0.0 --container "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
$PY pkp.py save write --save "C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/save-copia/account/020000000000000070636552484e4341" \
    --slot 117 --id 54 --count 1 --nombres --container "C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/copia-contenedor" --modificado --dry-run
$PY informes/t_fb09fd5c/verificar_copia.py
```
