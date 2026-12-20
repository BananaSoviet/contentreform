# Guion de banco H0 (Prueba D) en 3.0.0 — disco nuevo completo (ficha + pista propia)

> **Sustituido (19-dic-2026, `t_a8976b70`):** el guion vigente es
> `docs/GUION-BANCO-UNICO-3.0.0.md` (un solo `.pkmod` con texto + H0 + Shinydex Gyarados). Este
> documento queda como referencia histórica de su capacidad.

Mod: **`guion-h0-disco@0.1.0`** (carpeta generada `build/guion-h0-disco-3.0.0`, base **3.0.0**, Recompia
`C:/games/switch2/Recompia-0.25.5`, dump `nup_dump/base/romfs`, `LD_C0_R.BIN` md5
`13b92e73cb22de116762d9a838a7e4a3`). Receta: `tools/h0/construir_guion_h0.py`.

Criterio 7 de `SPEC-MOD-DISCOS-P2.md` (disco completo: nombre, descripción, icono, modelo y pistas
propias, sin tocar los demás discos ni los estáticos). Norte: «Ser el New Music de Pokopia».

## Lo que hace el mod (medido 19-dic-2026 en el dump 3.0.0, solo lectura)

| Qué | Dónde en 3.0.0 | Valor |
|---|---|---|
| Fila del objeto nuevo | `#1097` fila **54** (plantilla vacía: `0x270F` en +16 y +32) | clon de la fila 2283 (disco donante, ordinal 59): mismo icono y modelo; `+34 u16` nameIndex **158**, `+38 u16` **19206** (=256·75+6), `+39 u8` **75** |
| Nombre (9 lenguas) | `#4914..#4922` id **161** (= nameIndex+3), slots 0/2/3/5 (jp 0; de 0..5) | `♪H0-NUEVO♪` |
| Descripción (9 lenguas) | `#4905..#4913` fila **158** (= nameIndex), textpool de 8 B/fila | `H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS` |
| Ordinal → pistas | `#537` fila **75** (24 B = `<12H`) | `(619,0,0, 619,0,0, 619,0,0, 2,0,0)` (los 3 tripletes al mismo cue; cola de 1 versión) |
| Cue | `#23` fila **619** (tabla de cues de 3.0.0: 12.080 B, count 1001, ver 2; la `#486` de 2.0.1a no es de discos) | `cue_id 0xC0FFEE01`, duración 8 s, bucle 0 s, flags `0xA00` (las de los discos del banco `0xb02fe669`) |
| Pista propia | `motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x9d464c3c.file` (.srst de 16 pistas) | pista 17 al final: KA1A 2 ch, 48 kHz, 8,375 s (402.000 muestras), modo −5, bucle desde 0; onda sintética propia (motivo de 12 notas; `h0-sintetica.wav`) |
| Stream externo | `motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata` → banco `0xb02fe669` (16 streams) | par chunk config `0xbd888c36` + sonido `0xc5cccb70` clonados del stream 1 (id en +8 y +300 → `0xC0FFEE01`); subcabecera externa `0x793a1fd7` con canales/rate/muestras/bucle y data_offset/data_size/cipher_size de la pista nueva |

Notas de mecanismo:
- La cadena de un disco en 3.0.0 es `#1097:+39` (ordinal) → `#537` fila → `#23` fila → `cue_id` →
  stream en `.fdata` (`0xb02fe669`, `0x1e474a88`, `0x38602648` o `0x3a160928`, todos externos) →
  pista en un `.srst` suelto (`data/*.file`). 58 discos en 3.0.0 (ordinales 1–43, 55–64, 70–74);
  `#537` tiene 60 filas no nulas (las 58 + filas 50 y 51 que ningún disco referencia).
- `#1097` fila 49 **no está libre** en 3.0.0 (nameIndex 3027, +42 = 11): el hueco elegido es la
  fila 54 (primera plantilla vacía > 48). nameIndex 158 no lo referencia ninguna fila de `#1097`.
- `#537` y `#23` quedaban sin geometría declarada en `registry.py` para 3.0.0; se declararon
  al medirlas (19-dic-2026: `#537` 24 B/fila × 201 filas = 4.888 B; `#23` 12 B/fila × 1.001
  filas en payload de 12.080 B) para que `mod validate` diera 0 avisos; los edits de esas dos
  tablas usan offset relativo a la fila (`row` 75 y 619, offset 0), igual que `#1097`.
- El kit no escribía streams nuevos en un banco (`snd.py` no tiene add): la receta clona un par
  config+sonido del mismo banco (el banco es un KTSR de chunks con offsets relativos; sustituir
  o añadir un chunk no mueve nada) y reinyecta con `fdata.inject(route="slot")`: el banco
  nuevo (8.400 B) comprime a 1.151 B en la ranura original de 1.163 B (12 B de relleno), así
  que el layout del `.fdata` **no cambia** (mismos 21.930 `offset`/`entry_size`) y `root.rdb`
  sigue valiendo. Como el banco crece (7.904 → 8.400 B) y el `.srst` crece al añadir la pista 17,
  el mod sustituye también `root.rdb` con los 2 `file_size` al día (8 B distintos; ver
  `construccion.json` → `root_rdb`). Los 16 streams originales del banco y las 16 pistas del
  srst quedan byte a byte iguales.
- `pkp srst add` (23-nov) añade el cue_id y el chunk nuevo al `.srst`; no toca el banco: eso lo
  hace el builder H0 aquí descrito.
- Nada del juego en el repo (D-020): el `.srst`, el `.fdata` y `root.rdb` derivados se generan en `build/`
  desde el dump del usuario; en el repo solo está la receta (`tools/h0/construir_guion_h0.py`).
- Síntesis propia: `h0-sintetica.wav` (1 canal, 48 kHz, 16 bits, 402.000 muestras). Sin audio del juego.
- Los ficheros del banco de pruebas van **fuera** de la carpeta del mod
  (`build/h0-banco-3.0.0/`): `mod validate` rechaza (F19-C1) cualquier fichero no declarado dentro
  de la carpeta del mod, y el contenedor no se empaqueta nunca en un mod declarativo.

Procedencia de las medidas (scripts y salidas en `evidencia/` del workspace de la tarjeta; dump 3.0.0):
`01_medir_discos_3.0.0.py` → `#1097 count=6000 ver=3 len=336064 stride=56`, 58 filas con `♪` en su nombre;
`02_buscar_enlace.py` → `#537 stride=24 filas con datos=58`; `03_medir_537_cues.py` →
`#537 len=4888 count=201 stride=24` y `#23 len=12080 count=1001` (428 filas con `cid != 0`);
`04_audio_3.0.0.py` → 6 `.srst` sueltos y el banco `0xb02fe669` en `0x05d525ae.fdata`;
`05_tripletes_audio.py` → tripletes de `#537` → filas de `#23` y reparto por `.srst`;
`06_banco_0xb02fe669.py` → `chunks=32 streams=16`, todos externos;
`07_huecos.py` → `fila 54` plantilla (`0x270F` en +16 y +32), `#537[75]` ceros, `#23[619]` libre,
`nameIndex 158` libre en las 9 tablas de nombre y en las 9 de descripción.

## Antes de empezar (lo hace el asistente, no Edu)

1. **Genera la carpeta del mod desde el dump** (idempotente):
   `python tools/h0/construir_guion_h0.py --romfs C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs --out build/guion-h0-disco-3.0.0`
   → `build/guion-h0-disco-3.0.0/{mod.toml, audio/0x9d464c3c.file (~51 MB), audio/0x05d525ae.fdata (~918 MB), h0-sintetica.wav, construccion.json}`.
2. **Copia del save y del contenedor en `build/h0-banco-3.0.0/`**:
   - `mkdir -p build/h0-banco-3.0.0/save-copia/account/020000000000000070636552484e4341`
     `build/h0-banco-3.0.0/copia-contenedor` y copia ahí `G00` (y `B00` si se quiere) del save real
     y `LD_C0_R.BIN`/`LI_C0_R.IDX` del dump.
   - `python pkp.py mod apply build/guion-h0-disco-3.0.0 --yes --no-backup --container build/h0-banco-3.0.0/copia-contenedor`
     (solo para que `save write --nombres` lea el nombre nuevo; no se usa para jugar).
   - **El disco tiene que estar en la bolsa**: la fila 54 de `#1097` no existe en ninguna partida.
     Se inyecta en la **copia** del save (nunca en el real), como en H0 r2/r5:
     `python pkp.py save write --save build/h0-banco-3.0.0/save-copia/account/020000000000000070636552484e4341 --page G00 --slot 117 --id 54 --count 1 --nombres --idioma es --container build/h0-banco-3.0.0/copia-contenedor --dry-run`
     → debe decir `cambio    : hueco 117   id 0 -> 54   cant 0 -> 1` y
     `objeto    : <sin nombre> -> ♪H0-NUEVO♪` (con el dump prístino el destino sale `<sin nombre>`
     porque el nombre vive en el mod; el hueco 117 está vacío en el save real leído el 19-dic:
     `md5 antes : c746b80d4bbb45cffcb08c89beb2e611`).
     Repetir sin `--dry-run` y con `--yes` (escribe **solo** la copia, con su backup).
   - **Arrancar el juego apuntando a la copia**: `NXRT_FS_SAVE_DIR` es la variable que usa
     `Play.bat` (`set "NXRT_FS_SAVE_DIR=%~dp0save"`, medido en `Recompia-0.25.5/Play.bat`); setearla
     a `C:\Proyectos\dev\contentreform-kit\build\h0-banco-3.0.0\save-copia` y lanzar
     `pkp.exe --log pkp.log` desde `C:/games/switch2/Recompia-0.25.5` (o `Recompia.exe` lanzado
     desde una consola con esa variable puesta; que el lanzador la herede no se ha probado aquí).
     Verificar que `save/…/G00/CMNDAT.BIN` real no cambia: md5 antes/después.
3. **Instala el mod** (desde `C:/Proyectos/dev/contentreform-kit`):
   `python pkp.py mod try build/guion-h0-disco-3.0.0 --container C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs --recompia C:/games/switch2/Recompia-0.25.5`
   (compila el `.pkmod` con el contenedor aplicado + los tres ficheros derivados de `audio/` y lo instala;
   para solo mirar qué haría: añade `--seco`). Tarda varios minutos (~1,2 GB de paquete).
4. **Abre el juego** (lo enciende y lo apaga **Edu**): `C:/games/switch2/Recompia-0.25.5/Recompia.exe` →
   **Play** → partida de un jugador (la de la copia del save). En el log debe salir la línea
   `mods: mods: on    guion-h0-disco 0.1.0 [data]` y, en el bloque de su payload,
   `fs: RomFS: 5 of the 49 files come from the mods' folder …\payload, 5 of them replace a game file`
   (los 5: `LD_C0_R.BIN`, `LI_C0_R.IDX`, `data/0x9d464c3c.file`, `0x05d525ae.fdata`, `root.rdb`). El recuento
   global `mods: N found, M on` depende de los demás mods instalados (19-dic: `3 found, 2 on` sin
   H0; con H0 sería `4 found, 3 on` si no cambia otra tarjeta).
5. **Retirar**: `python pkp.py mod uninstall guion-h0-disco --recompia C:/games/switch2/Recompia-0.25.5`
   (el `.pkmod` pasa a `mods/_retirados/` y sale de `mods/modtopia.toml`); reiniciar y todo vuelve.
   El save real nunca se tocó; la copia se borra o se guarda en `build/`.

## Canal de observación (acordado antes de montar)

- **Canal**: **Bolsa**, **página 4, fila 3, posición 8** — hueco 117, con
  `(página−1)×30 + (fila−1)×10 + (posición−1)` y posiciones desde 1 (traducción a jugador de H0 r2;
  el índice 117 no se le dice a Edu).
- La mención de la tarjeta a «el menú de Rotom con dos altavoces» **no tiene fuente medida**: P1 solo
  documenta DJ Rotom (hasta 5 discos, `CMNDAT 0x4708A6`, área de audio con atenuación) y el
  reproductor de CD (mueble: se le inserta el disco, se enciende y apaga). No se usa como canal.
- Una sola observación por arranque.

### Arranque 1 — ficha (bolsa)

Pregunta a Edu, sin índices internos: **«¿Qué ves en la bolsa, página 4, fila 3, posición 8, y qué
pone en su Detalle? ¿Los demás nombres de la bolsa están como siempre?»**

| Fila | Predicción LITERAL | Dónde se mira | Qué significa si falla |
|---|---|---|---|
| **R1** | En la bolsa, página 4, fila 3, posición 8: un disco (icono de disco) con el nombre **«♪H0-NUEVO♪»** y, en el Detalle, **«H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS»**. | Bolsa, ese hueco y su panel de Detalle. | No aparece: el save de la copia no lleva el id 54 en el hueco 117, o el mod no cargó (mirar `mods:`/`RomFS:` del log y que el juego lea la copia). Nombre en blanco o Detalle vacío: el juego no lee `#4919` id 161 / `#4910` fila 158. |
| **R2** | El resto de nombres de la bolsa sigue como antes del mod: los 58 discos del juego y los demás objetos conservan su nombre (ninguno sale con texto sin sentido). | Bolsa, mismos huecos que antes. | Sale texto raro en otros objetos: el pool de `#4919` se desplazó (el arreglo de registros de `t_c64d2584` no llegó); retirar el mod y anotar. |

### Arranque 2 — pista propia (solo si R1 y R2 = sí)

Con el disco ya en la bolsa: colocarlo en el **reproductor de CD** (mueble: se le inserta el disco y
se enciende) o llevarlo al **DJ Rotom** (como se hace en la partida).

| Fila | Predicción LITERAL | Dónde se mira | Qué significa si falla |
|---|---|---|---|
| **R3** | Suena una melodía sintética propia (12 notas que suben y bajan, ~8,4 s) que se repite; no es ninguna música del juego. Cerca del reproductor/DJ Rotom la BGM de la zona se sustituye por ella. | Reproductor de CD encendido o área de DJ Rotom. | Silencio, sonido metálico o la pista de otro disco: el banco `0xb02fe669` o el stream externo nuevo no se resolvió (la línea `fs: RomFS:` del payload de H0 debe decir `4 of them replace a game file`, incluidos el `.fdata` y `data/0x9d464c3c.file`). |

## Qué NO debe cambiar

- Los **58 discos** de 3.0.0 (53 de la base 2.0.1a + 5 nuevos): sus nombres (`#4919` y las otras 8
  tablas), sus descripciones (`#4910` y las otras 8) y su audio (pistas de los 6 `.srst` y los 16
  streams originales del banco `0xb02fe669`) siguen igual. En pantalla: cualquier disco vanilla
  conserva nombre, Detalle y música.
- Los **discos estáticos** (objetos colocados en la balda para CD) y los objetos que ya estaban en
  la bolsa: copia del save intacta, ningún hueco previo cambia de id/nombre. Las filas 50 y 51 de
  `#537` (no son de ningún disco) no se tocan.
- El **save real** (`save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN`): md5 igual antes
  y después (base 19-dic: `c746b80d4bbb45cffcb08c89beb2e611`); la inyección del hueco 117 se hace
  solo sobre la copia.

## Evidencia de validación (19-dic-2026)

- **Builder** (`evidencia/08_construir.txt`; `construir_guion_h0.py` exit 0):
  `precondiciones OK: fila 54 plantilla, #537[75] vacia, #23[619] libre, nameIndex 158 libre en 9 nombres y 9 desc`;
  `srst: 0x9d464c3c.file -> 17 pistas, pista nueva idx 17 doff=0x306ddf0 dsize=151144 cipher=151144 canal=2 48000 Hz 402000 muestras 8.375 s bucle=0`;
  `banco: 0xb02fe669 7904 B (sha12 6eeefe4d3c0e) -> 8400 B, streams 16 -> 17, chunks 32 -> 34; stream nuevo sid=0xC0FFEE01 doff=0x306ddf0 size=151144 name=BGM_H0_H0NUEVO_000_000`;
  `fdata: inyectado 0xb02fe669 (route slot) en 1.8 s; salida 918225824 B (la del dump)`;
  `root.rdb: 6156592 B (sha256 279259b2bce9); 2 entradas al dia: banco file_size -> 8400, srst -> 50932848/50932904`;
  `mod.toml: 16064 B ; construccion.json escrito`. SHA-256 de los derivados en
  `build/guion-h0-disco-3.0.0/construccion.json` (srst `eb58ddec…`, fdata `19818435…`, root.rdb
  `279259b2…`, wav `1f2d2e06…`; la versión `route="raw"` de 20:18, que crecía 7.232 B y dejaba
  27 offsets y 1 tamaño de `root.rdb` incoherentes, quedó sustituida).
- **Revisión 21:00** (`evidencia_slot.txt` en el workspace `t_32e3f49c`): `.fdata` 21.930/21.930
  entradas con el mismo `offset`/`entry_size`/`flags`/`type_ktid`; solo cambia
  `uncompressed_size` del banco (7.904 → 8.400) y 1.149 bytes dentro de su ranura (0 fuera);
  `root.rdb` 8 bytes distintos en 3 rangos; 21.931/21.931 registros internos + el srst cuadran
  con el payload; 5 srst externos ajenos intactos.
- **`mod validate`** (`evidencia/09_validacion.txt`):
  `python pkp.py mod validate build/guion-h0-disco-3.0.0 --container <romfs 3.0.0>` →
  `mod: guion-h0-disco@0.1.0  (3 ediciones de bytes, 44 de texto, 5 fichero(s) de overlay)` …
  `resultado: OK (0 errores, 0 avisos)`, exit 0.
- **`mod apply --dry-run` sobre la copia** (`evidencia/09_validacion.txt`): solo difieren
  `#23`, `#537`, `#1097`, `#4905..#4913` (slot 158) y `#4914..#4922` (slots 942..947), con
  `reempaquetado: ok` en todas; `resultado: OK` y `dry-run: no se ha escrito nada`.
- **`mod try --seco`** (`evidencia/09_validacion.txt`): `[seco] validado: guion-h0-disco@0.1.0 base 3.0.0 contra …\nup_dump\base\romfs`;
  `[seco] compilaria: …\build\pkmod\guion-h0-disco-0.1.0.pkmod`;
  `[seco] instalaria: …\Recompia-0.25.5\mods\guion-h0-disco-0.1.0.pkmod  (copiar; mods/ existe)`;
  `[seco] modtopia.toml: order += "guion-h0-disco"; disabled -= "guion-h0-disco"  (no se escribe nada)`.
  No se compiló el `.pkmod` real ni se instaló (límite de la tarjeta: Recompia no se toca).
- **Copia aplicada de verdad** (`evidencia/10_copia.txt`, script `evidencia/10_verificar_copia.py`):
  `apply --yes --no-backup --container build/copia-h0-3.0.0` →
  `resultado: OK`, `md5 despues: BIN c7aa7bad3bd7a597e064d154e07fd8e4  IDX 272f1c730de5fcd782a95d6c96a2daf4`.
  Verificación byte a byte: `tablas totales: 12897 ; cambiadas: 21 [23, 537, 1097, 4905..4913, 4914..4922]`;
  `#1097: solo fila 54 [3088..3144)` (clon de fila 2283 con nameIndex=158, +38=19206, +39=75);
  `#537: solo fila 75`; `#23: solo fila 619`; `desc #4905..#4913: 4000 slots, solo slot 158`;
  `nombres #4914..#4922: 942..947 por idioma`; las demás 12.876 tablas idénticas byte a byte.
  `.srst`: `50781720 -> 50932904 B ; 16 pistas identicas; pista 17 sid=0xC0FFEE01 2ch 48k 402000
  muestras (8.375 s) loop=0 modo=-5 dsize=151144`; `.fdata`: banco `7904 -> 8400 B ; 16 streams
  originales intactos; stream 17 sid=0xC0FFEE01 name=BGM_H0_H0NUEVO_000_000 doff=0x306ddf0
  size=151144`. `VERIFICACION COPIA: OK`.
- **Predicción de la inyección del save** (leída sobre el save real en dry-run con
  `--container build/copia-h0-3.0.0` y repetida sobre la copia
  `build/h0-banco-3.0.0/save-copia`, `evidencia/11_save_copia.txt`):
  `cambio    : hueco 117   id 0 -> 54   cant 0 -> 1`,
  `objeto    : <sin nombre> -> ♪H0-NUEVO♪`, `md5 antes : c746b80d4bbb45cffcb08c89beb2e611`.
  `save write --yes` sobre la copia → `md5 nuevo : eb6091193ea971264c1d6cbce90084da`,
  backup `build/backups/20261219-183417-G00-CMNDAT.BIN`, y `save read` de la copia:
  `hueco 117  id    54  cant   1`. El save real sigue con md5
  `c746b80d4bbb45cffcb08c89beb2e611`. Con el dump prístino, `objeto` sale
  `<sin nombre> -> <sin nombre>`.
- **Límites**: el juego no se ha abierto ni el paquete `.pkmod` compilado (solo `--seco`); las
  filas R1–R3 las firma Edu tras jugar.

## Firma por fila (Edu: sí / no)

| Fila | ¿Se ve lo predicho? | Nota de Edu |
|---|---|---|
| R1 · ficha en bolsa (`♪H0-NUEVO♪` + Detalle) |  |  |
| R2 · no-daño de los demás nombres de la bolsa |  |  |
| R3 · pista propia en reproductor de CD / DJ Rotom |  |  |
