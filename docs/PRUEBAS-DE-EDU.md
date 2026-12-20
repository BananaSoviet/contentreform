# Pruebas de Edu — unidades atómicas, una firma cada una

**Fecha:** 2026-11-10 · **Autor:** perfil `asistente` · **Estado:** vivo
**Última actualización:** 2026-11-12 — tanda 0 (`t_d05f0975`): A4 pasa a vehículo listo (15/7).

## La regla

Las cinco frases de `PLAN-100.md` («cambiar cualquier contenido», «añadir lo que no existía»…) **no son
medibles**: cada una abarca media docena de cosas distintas y por eso el número que salía de ellas era una
impresión, no una medida. Aquí se parten en **unidades atómicas**: una capacidad concreta, un vehículo de
prueba que existe, una cosa que Edu mira y dice **sí o no**.

**El porcentaje de un frente es `firmadas / unidades`. Nada más.** Una unidad sin vehículo de prueba cuenta
como **0** y se queda en la lista de huecos, no se redondea.

Una unidad se firma cuando Edu **lo ha visto** y lo dice. Yo anoto la fecha, lo que dijo y la salida del log.

**Antes de programar una sesión de banco, se busca aquí si la unidad ya está cubierta.** Si ya tiene
firma (en la tabla o en la sección de firmas de su fecha), no se programa otra vez: se cita la firma.
Lección del 13-nov: **B3 se programó dos veces** porque nadie miró la tabla — el 12-nov ya la había
cubierto, y la segunda sesión firmó el mismo campo de nombre. Y una prueba solo vale si el canal que se
mira es el que pinta el dato: **B1** se sirvió bien (`→ fd 7`) pero la bolsa se pinta desde el save, no
desde `#983`; por eso salió «no» sin que el mecanismo fallara.

---

## A · Sustituir contenido que ya existe

| id | Qué prueba (una sola cosa) | Vehículo | Min | ¿Vehículo listo? |
|---|---|---|---|---|
| **A1** | Un **texto que se lee en pantalla** se puede cambiar por otro mío | `ejemplos/a1-texto-hueco0` — hueco **0** → `id 63` → `#983` fila 63 → `+34 = 2281` → texto **2284** de `#4650` (bloque de 46 B, `sha256 e300dd4b…`). Validado: **0 errores, 0 avisos**; `apply --dry-run` OK. Acta: `informes/t_5264ef63/ACTA.md` | 10 | **sí** |
| **A2** | Un **valor de una fila** (número/atributo que el juego usa) se puede cambiar | `ejemplos/a2-nameindex-hueco0` — `#983` fila **63**, `+34`, `u16` `2281 → 2282` (**va después de A7**). Validado: **0 errores, 0 avisos**; el ensayo cambia **1 byte**. Acta: `informes/t_5264ef63/ACTA.md` | 10 | **sí** |
| **A3** | Una **textura propia** se ve en pantalla | `pkp tex list/extract/inject` (reinyecta **mismo tamaño**); **no hay mapa icono → textura** | 20 | falta localizar la textura |
| **A4** | Un **modelo propio** se ve en el mundo | Puente **medido**: `docs/PUENTE-OBJETO-MODELO.md` (`t_2dd53849` — camino directo `objeto → g1m` refutado con 9 pruebas; la vía real es registro-modelo → `name_hash` → `.g1m`, con descriptor en 3.153 de 3.204) **y** `g1m` agrandado en el sitio con tamaño idéntico e instalado por overlay (`informes/t_60fa2ccd/INFORME.md`, `escalar_g1m.py`, 383/1908/636) | 20 | **sí** (tanda 0, 12-nov: `t_2dd53849` + `t_60fa2ccd`; falta que Edu lo vea: G1) |
| **A5** | Una **animación propia** se reproduce | `pkp anim` reescribe G2A; vehículo en construcción en `t_ffd73edd`, con **tamaño idéntico** | 20 | en construcción |
| **A6** | Un **audio propio suena** en el juego | `tools/demo_flujo_mod.py` caso C2 (onda PCM propia) | 10 | **sí** |
| **A7** | Un **valor del save** se puede cambiar y se ve | `ejemplos/a7-cantidad-hueco0` — hueco **0**, cantidad **22 → 99**, con `--dry-run` y sobre copia (no es un mod: el formato no escribe en el save). Ensayo `--yes` y `undo` medidos. Acta: `informes/t_5264ef63/ACTA.md` | 15 | **sí** |

## B · Añadir lo que no existía

| id | Qué prueba | Vehículo | Min | ¿Listo? |
|---|---|---|---|---|
| **B1** | Una **fila nueva** aparece como objeto en el inventario | `mods/regalo-dipplin` — fila 0 de `#983` + su `nameIndex`. Validado: 0 errores, **17 avisos `guess`** | 15 | **sí** |
| **B2** | Un **objeto nuevo con modelo propio** aparece y se puede colocar | no existe | — | **no** |
| **B3** | Un **texto nuevo** se muestra donde el juego lo pinta | `ejemplos/b3-texto-nuevo` — objeto del hueco **0** → `id 63` → `#983` fila 63 → `+34 = 2281` → texto **2284**, bloque **poblado** (máscara `0x2D`) y alcanzable; escribe los **4** slots con contenido. Validado: **0 errores, 0 avisos**; `apply --dry-run` OK (**+10 B**, resto idéntico); control negativo con el digest cambiado en un carácter: **exit 1**. Acta: `informes/t_a0104ec9/ACTA.md` | 10 | **sí** |
| **B4** | Una **receta nueva** (ingredientes) funciona | recetas medidas (`test_recetas.py`), sin mod montado | — | **no** |
| **B5** | Un **disco nuevo con pista propia** | bloqueado: exige código o save (`t_49eee8c4`) | — | **no** |

**Corrección medida para B3 (2026-11-10).** La tabla de textos ES **no** tiene bloques de seis slots
con contenido: la máscara de slots no vacíos es **`0x2D`** (`+0`, `+2`, `+3`, `+5`; `+1` y `+4` vacíos)
para los 2.269 ids con nombre y `0x00` para los 728 sin nombre (`docs/SPEC-NAMES.md` §6.1, remedido hoy).
El único idioma con los seis llenos es el alemán (`0x3F`), que no se pinta si el juego va en español.
Y el caso puro de «añadir lo que no existía» — dar nombre a un id **sin** nombre — no sirve hoy de
vehículo: de las 4.600 filas de `#983`, **1.015** apuntan a un bloque vacío y **ninguna** de ellas está
en la bolsa de la partida de referencia. Queda para cuando B1 meta el objeto.

**DoD del frente de objetos — frase literal de Edu (2026-11-19, sesión de coordinación):**

> «Objeto nuevo = objeto completo: nombre, descripción, tags, icono, modelo 3D y cantidad como mínimo; lo que solo demuestra que la fila entra es habilitador, no cierre.»

Fuente: mensaje de Edu en esta sesión del 19-nov, transcrito en `docs/REGISTRO-SESION-2026-11-19.md` §7. **Corrección del propio Edu:** la cláusula «y todo campo de un objeto equivalente» **no la dijo** y queda suprimida de todas las citas; «como mínimo» sí es literal suya.

Anclaje — **declaración de Edu, no parte de la frase literal**: su «hito 1» en contexto de objeto = **M3 de `docs/PLAN-1.0.md`** (*add + copy*, fila nueva con su texto), **no** el «Hito 1» del CANON §8, que es el verbo Hacer. Fuente = mensaje de confirmación de Edu del 19-nov, recogido en el registro de sesión. La numeración del CANON no se toca.

Las dos frases de fondo que siguen («B1, A4, B3 y cantidad dejan de cerrarse por separado…» y «Content Patcher no hace medio objeto…») permanecen **sin fuente independiente verificada**: no se presentan como verbatim hasta que Edu las confirme o se marquen como paráfrasis. La frase gobierna este frente desde que la dictó; como regla 17 del CANON va por la regla 12 (`docs/PROPUESTA-CANON-17-OBJETO-ENTERO.md`, en revisión).

## C · Comportamiento

| id | Qué prueba | Vehículo | Min | ¿Listo? |
|---|---|---|---|---|
| **C1** | El **pipeline de parche** funciona: se cambia una decisión del binario y el juego arranca | `build/t_843a5416/game-h4.dll` (`sha256 3e7110a3…`, encaja con tu `game.dll`). **Ojo, medido:** el parche entra y el juego no casca, pero **en pantalla no aparece ninguna línea nueva** — las 4 capturas (antes/después, mismo sitio y misma acción) solo muestran el badge de FPS que ya estaba; diferencia por debajo de 24/255. El mecanismo es tuyo; **el «se ve» sigue a 0** | 10 | **sí** (mecanismo) / **no** (que se vea) |
| **C2** | Una **regla de juego** (nivel 1) se tuerce y se nota jugando | no existe mecanismo todavía (`t_b47fbba3`) | — | **no** |
| **C3** | Las **reglas del co-op** cambian en sesión real | mods `DM_COOP_INTERACT` / `DM_COOP_STORY` con David | 20 | sí, depende de David |

## D · Instalar y quitar

| id | Qué prueba | Vehículo | Min | ¿Listo? |
|---|---|---|---|---|
| **D1** | Se **instala** un mod y se ve el cambio | `pkp mod pack` + `pkp mod install` | 10 | **sí** |
| **D2** | Se **quita** y el cambio desaparece | `pkp mod uninstall` | 5 | **sí** |
| **D3** | Tras quitar, el `RomFS.img` queda **idéntico** (`sha256`) | `demo_flujo_mod.py` caso C4 | 2 | **sí** |
| **D4** | **Dos mods a la vez** sin pisarse | `demo_flujo_mod.py` caso C3 | 10 | **sí** |
| **D5** | El **doctor avisa** de un conflicto antes de jugar | `pkp mod doctor` (arreglado hoy: 0 failed con dump) | 5 | **sí** |

## E · Que un tercero pueda

| id | Qué prueba | Vehículo | Min | ¿Listo? |
|---|---|---|---|---|
| **E1** | **Otra persona** instala un mod con solo las dos páginas | `MAKE-A-MOD.md` + `INSTALL-AND-DIAGNOSE.md` | 20 | **bloqueado**: el PC de David está prohibido hasta nuevo aviso |
| **E2** | El doctor deja el almacén en **verde** sin que yo toque nada | `pkp mod doctor` | 5 | **sí** |

---

## Cuenta honesta de hoy

**22 unidades: 15 con vehículo listo, 7 sin vehículo.** Ninguna firmada.

Con tu vara, los frentes que yo daba por «prácticamente al 100 %» se quedan así: **sustituir 5/7 · añadir 2/5 ·
comportamiento 2/3 · instalar 5/5 · tercero 1/2** — y de esas 15 (recuento de las celdas «sí» de las tablas
de arriba, 12-nov), **0 las has visto tú**. El «~99 %» que había
en el documento era el trabajo de los agentes sobre el papel, no unidades cerradas.
(Las 15 con vehículo incluyen las que solo se comprueban con hash/doctor/acta: `A6` a nivel de fichero,
`D3`/`D4`/`D5`/`E2` y `C1` de mecanismo.)

## Primera sesión de pruebas (la más barata, ~45 min)

**Actualizado:** el guion de mañana completo está en **`docs/PASOS-MANANA.md`** (10 sesiones numeradas,
todas de doble clic; **tú abres el juego**, gate G1). Este bloque era el orden corto de antes; manda el guion.

En este orden, y cada una termina en **sí / no**:

1. **D1 → D2 → D3 (25 min).** Instalar un mod de texto, verlo, quitarlo, ver que se fue y que el `img` quedó
   igual. Es la que quita el 100 % falso de encima.
2. **A1 (10 min).** Cambiar un texto que lees en pantalla.
3. **C1 (10 min).** El panel del motor: el parche ya encaja con tu `game.dll` de hoy.

Las tres se hacen sobre **copia del save**; los pasos ya están numerados en `docs/PASOS-MANANA.md` y el
juego lo abres tú (gate G1). Tú solo miras y dices sí o no.

## Huecos que hay que tapar con trabajo, no con pruebas

`A3` textura · `A5` animación · `B2` objeto nuevo con modelo · `B4` receta · `B5` disco ·
`C2` regla de juego. Los cinco primeros piden **un mod montado** sobre una capacidad que ya está medida en
frío; el último pide el mecanismo de enganche. (`B3` tenía vehículo desde el 10-nov: `ejemplos/b3-texto-nuevo`;
`A4` lo tiene desde la tanda 0, 12-nov: `t_2dd53849` + `t_60fa2ccd`.)

---

## Decisiones de Edu (2026-11-10), para que no se re-decidan

| Pregunta | Lo que dijo | Consecuencia |
|---|---|---|
| ¿Qué objeto para A1? | **Hueco 0** | la cadena ya estaba medida: `id 63 → texto 2284`; no hay que buscar nada más |
| ¿A7 antes o después de A2? | **A7 primero**, A2 después | se toca el save con copia y `--dry-run` antes de tocar la fila del contenedor |

Y una rectificación que queda escrita: la lista del inventario **con nombres** se puede dar. Hoy el **CLI** no
lo hace (`pkp save read` se queda en `id` y `cantidad`), y el dato sí existe — se resuelve con
`tables.parse_pool` sobre `#4650`. Eso es un hueco de herramienta y está en `t_dfd60859`; no era una
limitación del juego ni una regresión.

**Tarjetas abiertas por estas decisiones:** `t_5264ef63` (los tres vehículos A1/A7/A2), `t_dfd60859`
(`save read --nombres`).

---

## Firmas — 12-nov-2026 (sesión banco t_ca09cfe2)

Unidades del gate G-FIRMAS-5, firmadas en directo por Edu con el banco del worktree. La línea de log
es la del fichero indicado, copiada literal. Nada se reescribe: si una unidad sale «no», se queda
tal cual con su evidencia.

| unidad | sí/no | hora | línea de log | fichero de log |
|---|---|---|---|---|
| D1 · se instala y se ve | **sí** | 23:39 | `[    2.481] fs open [2.48s] rom:/LD_C0_R.BIN mode=1 → fd 6` + `[    0.808] fs mount rom: → …\extract\RomFS.img (read-only) (overlay first)` · Edu: «primera posición de mi bolsa, objeto MOD-PRUEBA» | `build/banco-manana/work/logs/nxrt-20261112-233537-16200.log` |
| D2 · se quita y el cambio desaparece | **sí** | 23:43 | `resultado: OK` / `restaurados: 2` en `01b-quitar-a1` · `[    1.998] fs open [2.00s] rom:/LD_C0_R.BIN mode=1 → image entry 2` (7.163 apariciones, 0 `→ fd`) y montaje `… RomFS.img (read-only)` sin `(overlay first)` · Edu: «es el original» | `build/banco-manana/work/logs/nxrt-20261112-234056-6688.log` + salida de `01b-quitar-a1.bat` |
| D3 · tras quitar, el `RomFS.img` queda idéntico | **sí** | 23:47 | `[OK ] RomFS.img      86bbf8b43602738d99da2012458b3a5d2d051c2e2d7bfd9433c694961d96b1c3` · `[OK ] copia ref 14/14` · `[OK ] game.dll 60a4cdc4…d7fe5` · `[ --] almacén mods instalados: ninguno` · `[FALLO] save real 10/14` (idéntica al pre-vuelo) | salida de `verificar-todo.bat` (23:43:59) |
| A1 · texto del hueco 0 cambiado por MOD-PRUEBA | **sí** | 23:46 | `mod: a1-texto-hueco0@0.1.0` + `servido: LD_C0_R.BIN -> overlay a1-texto-hueco0` en `02a-instalar-a1` · `[    1.251] fs mount rom: → …RomFS.img (read-only) (overlay first)` · `[    2.977] fs open [2.98s] rom:/LD_C0_R.BIN mode=1 → fd 5` (7.136 apariciones `→ fd`, 0 `image entry 2`) · Edu: «dice MOD-PRUEBA» | `build/banco-manana/work/logs/nxrt-20261112-234442-16912.log` + salida de `02a-instalar-a1.bat` |
| C1 · el juego arranca con el binario parcheado (`game-h4.dll`) | **sí** | 23:49 | `[    1.086] game DLL C:\Proyectos\dev\pokopia-tools\.worktrees\t_ca09cfe2\build\banco-manana\game-h4.dll: base 00007FFC86590000, 387.5 MB, 200414 functions (main 76a489f3bd3642fa), table filled in 358.8 ms` (1 aparición, 0 de `windows\game.dll`) · montaje sin `(overlay first)` · Edu: «arranca y se juega con normalidad, nada nuevo en pantalla» | `build/banco-manana/work/logs/nxrt-20261112-234747-14132.log` |

---

## Firmas — 13-nov-2026 (segunda tanda del banco `t_ca09cfe2`, 17:21-17:52)

Traída aquí desde `.worktrees/t_ca09cfe2/docs/PRUEBAS-DE-EDU.md` para que el recetario del árbol
principal no se quede en el 12-nov. Siete unidades, mismas reglas: la línea de log se copia literal y lo
que sale «no» se queda «no». Lo que cambia respecto al 12-nov: **dos de las cinco sesiones del guion no
medían lo que decían medir**, y eso se escribe igual que un fallo. Las rutas de log son relativas al
worktree `t_ca09cfe2`; el guion completo está en su `docs/PASOS-NOCHE-13NOV.md`.

| unidad | sí/no | hora | línea de log / evidencia | fichero |
|---|---|---|---|---|
| B1 · una fila nueva aparece como objeto | **no — prueba mal diseñada** | 17:36 | el mod se sirvió (`fs mount … (overlay first)`, `rom:/LD_C0_R.BIN … → fd 7`) pero **no podía verse**: la bolsa se pinta desde el save (`G00`, ids de 13 bits = índice de fila de `#983`; `docs/CATALOGO-Y-SAVE.md`) y la fila 0 apunta al texto 1017, que ya mostraba la fila 2237 | `work/logs/nxrt-20261113-172154-1476.log` |
| B3 · un texto nuevo lo pinta el juego | **no — repetida** | 17:40 | escribe el texto **2284** = campo de **nombre** del objeto del hueco 0 (`hueco 0 → id 63 → fila 63 → +34 = 2281 → 2284`), el mismo campo probado el 12-nov; no toca el texto descriptivo | `work/logs/nxrt-20261113-173717-5684.log` |
| A7 · una cantidad del save cambia y se ve | **sí** | 17:43 | `hueco 0 id 63 cant 99` en `pkp save read --page G00`; `md5 4895b10dac9e826ea2023d5b3d97617b`; `payload : 1 byte(s) distinto(s) en 0x46ECEE` · Edu: «la cantidad del hueco 0 decía 99» | `build/banco-manana/logs/save-a7.log` + `work/logs/nxrt-20261113-174138-14804.log` |
| A2 · cambia un valor de una fila del contenedor | **sí** | 17:46 | `fila 63: +34 = 2281 → 2282` (texto 2285 = `baya safre`), predicho antes de abrir · Edu: «Decia Baya safre, tenia la cantidad correcta e incluso la descripcion cambio» · **icono y modelo 3D siguen siendo los de atania** (colocable, colocado) | `work/logs/nxrt-20261113-174357-*.log` |
| D4 · dos mods conviven sin romper nada | **sí** | 17:51 | `aviso: conflicto: LD_C0_R.BIN ya lo instala a1-texto-hueco0; gana el que este antes en DM_ROMFS_OVERLAY` (aviso, no error) · `doctor`: `resultado: sano con avisos (0 fallo(s), 2 aviso(s))` | `logs/doctor-almacen.log` |
| D5 · vaciar deja el almacén en verde | **sí** | 17:52 | `restaurados: 0 sombreados por otro mod: 2` · `restaurados: 2` · después `doctor`: `resultado: sano (0 fallo(s), 0 aviso(s))` | `logs/doctor-almacen.log` |
| E2 · almacén en verde tras la tanda | **sí** | 17:52 | `[OK ] RomFS.img 86bbf8b4…6b1c3` · `[OK ] copia ref 14/14` · `[OK ] game.dll 60a4cdc4…d7fe5` · `[ --] almacén mods instalados: ninguno` · `save real 10/14` con fechas del 12-nov | salida de `verificar-todo.bat` |

**Lo que esta tanda deja sabido** (y no se sabía ayer):

1. El contenedor se sirve por overlay y el juego lo lee: **confirmado tres veces** (`→ fd` 7, 6 y 5).
2. **`+34` gobierna los textos** (nombre y descripción juntos) y **no** la identidad visual: el icono y el
   modelo 3D siguen siendo los de la fila original. Dato directo para `docs/SPEC-ITEM-ROW.md`.
3. **La bolsa se pinta desde el save**, no desde la tabla: toda prueba que consista en «añadir una fila y
   verla en la bolsa» está muerta hasta que se escriba el save. B1 no se repite sin eso.
4. El almacén aguanta dos mods que pisan la misma ruta sin romper nada, y vuelve a verde al vaciar.

Recuento del recetario tras esta tanda: **10 de 22 unidades firmadas** (5 del 12-nov + 5 del 13-nov);
las dos que salieron «no» (B1, B3) siguen sin firmar y **no se reprograman** tal como estaban.
El estado por unidad vive en `docs/ESTADO-VEHICULOS.tsv`.

**Nota de re-apertura de B1 (14-nov, hallazgo de Edu jugando co-op).** El «no» de B1 se queda «no», pero
el motivo se afina: **la bolsa no era el único canal de recepción**. Edu ha visto en el menú del PC una
sección **«recibir objeto»** con un submenú de 3 opciones, una de ellas **«recibir regalos»**. Si eso es un
canal de entrega, la fila 0 que escribe `regalo-dipplin` (`nameIndex 1014` → texto **1017**, «regalo de
Dipplin», un **huérfano** con datos en `#1172`/`#44` y **0 filas** en `#983`) puede aparecer ahí aunque
nunca aparezca en la bolsa. Se prueba como **B1'** con guion propio (`docs/PASOS-B1-PRIMA-14NOV.md`); si
sale positiva se firma B1' y B1 se cierra citando ese log. Mientras no se vea con log, B1 sigue sin firmar.
Contexto completo: nota del 14-nov en `INFORME-NO-USADO.md`.

## Firmas — 14-nov-2026 (media sesión B1', banco `t_ca09cfe2`, 03:04–03:17)

**Sesión con el canon v1.2**: la flota lanzó los `.bat`, Edu jugó, cerró, observó y firmó.

| unidad | veredicto | verbatim de Edu | hora |
|---|---|---|---|
| **B1'** | **no** — *negativa por canal bloqueado* | «No cambio nada, el menu de regalo pokemon sigue sin ser seleccionable, el mod no activo ningun regalo pokemon.» | 03:17 |

**Lo medido, en orden:**

- **SIN mod** (`01c`, `nxrt` PID 6248): el canal del paquete 1017 — «Recibir objeto» → **«Regalo de pokemon»** —
  **no es seleccionable** en la partida de Edu. Control del otro menú: «Regalo misterioso» → «Comprobar
  regalos» abre una **vista con lista titulada «Historial de regalos»**, vacía con partida limpia («No has
  recibido ningún regalo», **con tilde confirmada**).
- **CON mod** (`03a` → `regalo-dipplin@0.1.0` servido sobre `LD_C0_R.BIN` + `LI_C0_R.IDX`; `03b` → `nxrt` PID
  12684): **«Regalo de pokemon» sigue igual de no seleccionable**; la lista de «Historial de regalos» **no
  cambia** — y eso es lo esperado, porque **no es el mismo sistema**.
- **No observado y por eso no se firma nada sobre ello:** la bolsa (c) y el hábitat (d) en el tramo CON mod.

**Error del guion, cazado por Edu en vivo.** El guion y el folio mandaban a buscar «regalo de Dipplin» en
«Regalo misterioso → Comprobar regalos». **Está mal**: regalo de pokemon y regalo misterioso son **dos sistemas
con menús separados**, y el paquete 1017 es del primero. Corregido en `docs/PASOS-B1-PRIMA-14NOV.md` y en
`docs/FOLIO-FASE-B-IMPRIMIBLE.md` (paso 1-bis y criterio de veredicto), con la corrección escrita, no borrada.

**Lo que enseña la sesión, ya como hallazgo y no como hipótesis:** el mod **no habilita el canal**. La fila de
catálogo que escribe `regalo-dipplin` no basta para que «Regalo de pokemon» se deje seleccionar → el
desbloqueo **no es de catálogo**: es un estado del juego (co-op / paquete pendiente / bandera). Eso empuja la
hipótesis fuerte a `B1'-save`, que ya está cerrado APTO (run 367) con el mapa de colas.

**Incidente de rendimiento:** tirones de FPS con congelaciones de segundos durante la sesión; la **IA local
estaba arriba** y Edu la cerró a mitad. Causa **probable, no probada**. Regla operativa nueva: **antes de
lanzar cualquier instancia, la flota comprueba `:8321` y cierra el bonsai si está vivo.**


---

## Banco 15-nov (madrugada 16-nov) — DISCO

**Cita literal de Edu (verbatim, clarify de las 02:16:53):**

> «El disco tenia el nombre correcto y se escuchaba la cancion. el que injectaste no tenia el nombre
> puesto, estaba en blanco y como no es lo que pedi ni lo toque.»

Eso es todo su veredicto. **No nombró ningún disco ni habló de duración**: cualquier nombre o cifra
que aparezca aquí sin esta cita es medición de la flota, no palabra de Edu.

Hechos medidos por la flota (sin atribución a Edu):

- Lanzamiento `BANCO-3-disco.cmd` el 15-nov a las 23:40:52, `nxrt` PID **6776**.
- Log `banco-15nov/work/logs/nxrt-20261115-234052-6776.log`: `fs mount rom: … (overlay first)`,
  63.000 frames, `validation errors 0 warnings 0`, WASAPI 0 underruns.
- Copia del save commiteada `1bb522c8… → b2b145cd…`; **save real intacto** en `1bb522c8…`.
- Disco insertado según Edu: «el del hueco 109» (pregunta de las 02:4x, respondida en esos términos).

**Nombre leído por Edu (verbatim, clarify 03:4x):**

> «Pasa el canutito, con los simbolos musicales que pone el juego al comienzo y final del nombre de las
> canciones. El que pedi que modificara el mod correctamente modificado. La cancion loopeaba
> correctamente, aunque se notaba el recorte para el loop, me habria gustado escucharla entera para eso
> esta Disco-prueba-B.»

Es decir: `♪Pasa el canutito♪`, nombre **escrito por el mod** en las nueve tablas `#4645–#4653`; loop
correcto, con el corte de 69,281 s audible al empalmar. Lo que falta —oírla entera— es la prueba B.

**Hallazgo colateral (importante para el kit):** el disco inyectado con `pkp save write`
(`♪Villa Jubileo♪`, id 3789, hueco 117) aparece **con el nombre en blanco** — dicho por Edu en la
misma cita. Causa medida por la flota: el comando escribe la ranura del inventario pero **no enciende
el byte del `catalogue`** (`G00 0x402ED9`, 4.600 filas, 1 byte/fila). Inyectar un disco son dos
escrituras, no una.

### Cierre del banco — madrugada 16-nov

| Unidad | Arranque | Resultado |
|---|---|---|
| 3 · disco (el del hueco 109) | PID 6776, 23:40:52 | **veredicto de Edu**: nombre correcto y se escuchaba la canción (cita arriba) |
| 1 · damero H3 | PID 14800, 02:22:13 → cerrado 585,3 s | **SUSPENDIDA**: mod inventado, sin sitio conocido (`t_5fd066f9`) |
| 2 · cubo H2 | no se lanzó | **SUSPENDIDA**: mod inventado, sin objeto conocido (`t_46d1b55e`) |
| 4 · audio control | no se lanzó | **SUSPENDIDA**: banco sin identificar (`t_e17f8d5c`) |

**Regla nueva de Edu (16-nov):** prohibido probar mods inventados por el agente. Lo que no esté
basado en algo pedido por Edu va a revisión humana, corrección e iteración antes de tocar el banco.

**Regla 3 verificada al cierre:** save real `G00/CMNDAT.BIN` md5 `1bb522c8…` = línea base. Intacto.
Ningún commit a disco. El banco no guardó nada en la partida real.

Pendiente: prueba B (`t_45d1b6b5`, disco con dos versiones) y C (ambas completas);
nombre en blanco del disco inyectado (`t_c1c3e1c5`).

---

## Prueba B del disco (16-nov) — dos versiones en el mismo disco · FIRMADA

**Cita literal de Edu, verbatim:**

> «El disco seleccionado se modifico al nombre correcto: Pasa el canutito, ademas contiene las dos canciones
> que pedi turbocanuto recortada en version 1 y pasa el canutito completa en version 2, cambiando el orden que
> pedi(Original primero, dnb despues) por como estaban distribuidas originalmente en el disco modificado. Ambas
> canciones se escuchan bien y loopean bien de principio a fin, segun lo esperado.»

Acreditado, y nada más: nombre correcto · dos canciones en el mismo disco · ambas suenan y loopean bien de
principio a fin · el orden invertido no es defecto (ratificado por Edu: la prueba C lo cubre).

**Hechos medidos por la flota (sin atribución):** `nxrt` PID 19580, 04:20:59, `overlay first`, 601 frames a
59,98 fps, 0 dropped · `#486` fila 37 = `(376, 377, 0)` · `#19` 376 `dur` 69 s, 377 `dur` 213 s.

**Fuera de la firma:** el disco inyectado en la prueba A seguía en el save. Era residuo de la inyección, no
del mod. Retirado con `pkp save undo` (backup `20261115-210435`): hueco 117 vacío, hueco 109 intacto, save real
en `aba7b38d…`.

---

## Prueba C del disco (16-nov) — las DOS canciones completas · FIRMADA

**Cita literal de Edu, verbatim** (clarify, 16-nov-2026 16:56; registro a las 16:58:35):

> «El disco se renombro correctamente, se llama Pasa el canutito, con dos versiones correctas: Version 1
> Pasa el canutito original completa, loopea bien. Version 2 Turbocanuto correcta, loopea bien. Todo
> correcto.»

Acreditado, y nada más: nombre del disco correcto · dos versiones · la 1 es el original entera y loopea bien ·
la 2 es el Turbocanuto y loopea bien. **No nombró duraciones (200 s / 210 s) ni los discos colaterales**: lo
que sigue sin esa cita es medición de la flota.

**Hechos medidos por la flota (sin atribución):** arranque 16:33:16 (`nxrt` PID 15140), cerrado por Edu a los
917 s (`window closed by the user`) · `fs mount rom: … (overlay first)` · `DM_PAD_ONLY=USB id 045e:028e: this
window plays with controller #1 'XInput Controller'; ignored: none` · audio wasapi 48 kHz estéreo, 42.000
callbacks del dispositivo con **0 underruns y 0 ms rellenados** · 0 errores o avisos en el log.

**Colaterales: declarados antes de construir, NO observados en esta sesión.** El banco `0x0b5db05b.file` solo
tiene dos ranuras donde cabe una canción completa de ~10 MB: la **75** (10.628.608 B) y la **78**
(13.269.496 B). Son las pistas de `#486` fila 35 = `♪Área Silvestre - Norte♪` (hueco 3785) y `#486` fila 39 =
`♪Villa Jubileo♪` (hueco 3789). Consecuencia: en este mod esos dos discos suenan el Turbocanuto completo y el
Pasa el canutito entero. Preguntado Edu si los había mirado (verbatim, 16-nov 16:57):

> «No los he mirado, porque los mencionas? Se hizo algo a esos discos?»

Respuesta dada: sí, es el precio de meter dos canciones completas, declarado en `t_2410ee02` y en
`06-disco-c/LEEME.md` antes de construir. **Ningún mod lo evita sin renunciar a una canción completa.**

**Fuera de la firma:** el lanzador de esta sesión no fue `BANCO-6-disco-c.cmd` (filtra PS4 e ignora el Xbox):
se lanzó el mismo arranque con el filtro invertido (`045e:028e`, PS4 ignorado) porque Edu pidió mando Xbox.
Overlay, save y work idénticos. La partida real no se tocó: todo fue sobre `banco-15nov\save`.

**Precisión sobre «disco custom» (corrección de Edu, 16-nov 17:1x).** El disco de esta prueba **no es un
disco nuevo**: es `♪Torre Rose♪` (ítem **3787**, el que ocupa el hueco **109** de la bolsa del save),
**renombrado** a `♪Pasa el canutito♪` y con sus dos versiones reescritas. Medido en el overlay con `pkp`:
`#983` tiene **4.600 filas en el dump y 4.600 en el overlay** (0 filas nuevas); el mod son **5 `edits`**
(`#486` fila 37 ×3, `#19` 377 y 374) + **35 textos** en las 9 tablas, todos contra el bloque de nombres
**id 2889**. Un disco nuevo de verdad exige fila nueva en `#983` (soportado: `docs/AÑADIR-FILAS.md`,
`t_8032f11a`, pendiente solo de prueba en motor), fila en `#486` (tabla sin geometría declarada), filas en
`#19`, y el byte del `catalogue` en el save (`t_c1c3e1c5`).

---

## Banco M4 en Recompia — 22-nov-2026 (hueco 0, `MOD-PRUEBA`)

**Firma de Edu — cita literal:** «Dice MOD-PRUEBA» · 22-nov-2026 ~18:02 · canal: `clarify` de esta sesión,
pregunta «¿Qué dice el nombre del objeto en el hueco 0 de tu bolsa?». No se le atribuye ninguna otra
palabra; la opción «Dice otra cosa — lo escribo literalmente» no se eligió.

**Hechos medidos por la flota, sin atribuir a Edu:**
- Arranque ejecutado por el asistente con orden de Edu: `cd C:/Proyectos/dev/banco-recompia/PokopiaRecomp-B &&
  NXRT_FS_SAVE_DIR=... ./pkp.exe --log pkp.log`; `tasklist | grep -i pkp.exe` → `pkp.exe 22840` (7.556.936 KB).
- `mods: mods: 3 found, 3 on, 2 code; hooks built: 0`; `mods: [modtopia] guion-m4-texto-a1: 2 files over
  the game's, 0 new`; `fs: RomFS: 2 of the 44 files … 2 of them replace a game file`.
- `uncommitted work folder of process 2324 discarded`, sin `save data created` → montó el contenedor
  existente. No aparece `pokemon census` en este log: **no se mide** qué save residente se cargó.
- Log copiado a `build/guion-banco-1.0/logs/m4-pkp.log`, sha256
  `da171fe68045bc340b4f71c2f517f528b3d3b5753fcdcdd021a2f0d3ce64cd08`.
- Save: 112 ficheros; único cambio `play_time.ini` (mtime 17:59 → 18:01, mismo tamaño 99 B). Los md5 de
  `community_achievements`, `discord_status` y `modtopia.toml` siguen idénticos a la línea base.
- Los 8 idiomas restantes y las 9 descripciones del id 2284: `diff` vacío entre `m4-idiomas-2284-base.txt`
  y `m4-idiomas-2284-final.txt` (hash `56bc8656…`, medido en frío antes del arranque).
- Cierre: `tasklist | grep -iE 'pkp.exe|Recompia'` → vacío; log `play: ending the process (pass): window
  closed`. El paquete se **movió** a `build/guion-banco-1.0/desinstalados/`, no se borró.

**Casillas:** M4-es = **SÍ** (una sola observación binaria, contestada con la cita de arriba). M4-otros-8 =
**SÍ en frío**, `[NO PROBADO]` en partida: faltó la mirada al mismo objeto en inglés; la cerraría una sola
observación en el próximo banco con el juego en `en`. M4-nameIndex-2282 = **NO EJECUTABLE**, no es un NO.
**Continúa abierto:** M4 de alto nivel `[[text]]` con `langs/singular/plural` (el banco usó la forma
explícita `table/id/slot` del manifiesto que el kit escribe hoy).

---

## Intento de banco H0 — 22-nov-2026 18:12-18:16 — **BANCO MAL CONSTRUIDO, SIN VEREDICTO**

**No hay firma.** Edu se negó a responder: «Esto no sigue el protocolo de banco, me niego a responder»
(22-nov ~18:15, `clarify`), y al cerrar: «Ya lo cerré yo, penoso que hayas creado un banco mal». **Faltas
de ortografía corregidas por orden expresa de Edu («Corrige siempre mis faltas para las firmas»); palabras
y sentido intactos.** No se registra ningún SÍ ni ningún NO del juego.

**Causa, identificada antes de repetir nada:** el `.pkmod` `guion-h0-disco` contenía solo
`LD_C0_R.BIN`, `LI_C0_R.IDX` y `motor_asset_re/.../0x0b5db05b.file`. La fila **49** de `#983` existe en el
contenedor derivado, pero **ningún hueco de bolsa, catálogo ni menú la referencia**: preguntar «¿aparece el
disco?» era mandar a Edu a buscar a ciegas. El guion §5.2 no fijaba dónde mirar y el agente no acordó el sitio
**antes** de montar, contra el protocolo. Además la observación SÍ/NO se dio sin las dos ramas y sus
consecuencias escritas de antemano. Los tres puntos son fallos del montaje, no del mod ni del juego.

**Hechos medidos por la flota, sin atribuir a Edu:** arranque `pkp.exe` PID 11036; `3 found, 3 on`,
`guion-h0-disco [data] [gameplay]`, `3 of them replace a game file`, sin `save data created`; cierre por
Edu con log `play: ending the process (pass): window closed`; `tasklist` vacío; `diff` del save **vacío**
(0 ficheros cambiados, ni `play_time.ini`); md5 de los tres ficheros base intactos; paquete movido a
`build/guion-banco-1.0/desinstalados/`. Log `build/guion-banco-1.0/logs/h0-pkp.log`, sha256
`ce1865861db5923f65c84425e21f16a5923cd5311c95c21c3ae066732597b4a2`.

**Para rehacerlo, en este orden y sin repetir el error:** (1) decidir el canal por escrito con Edu **antes**
de montar — el hueco de bolsa libre y su id, o el catálogo; (2) construir la copia del save con ese hueco
apuntando a la fila 49, sobre copia, nunca sobre el save real; (3) escribir las dos ramas de la observación
y sus consecuencias antes de arrancar; (4) entonces sí, arrancar. Hasta entonces: **`NO EJECUTABLE`**.

---

## Banco H0, ronda 2 — 22-nov-2026 18:22-18:30 — ficha visible, **NO cierra H0**

**Montaje corregido** según `docs/GUION-BANCO-H0-R2.md`: canal acordado antes de arrancar (bolsa, página 4,
fila 3, posición 8, que es el hueco interno 117), copia de save con `id 49` en ese hueco, dry-run y
escritura solo en la copia, backup `build/backups/20261122-182120-G00-CMNDAT.BIN*`, reinstalación del
paquete y arranque por la flota con `NXRT_FS_SAVE_DIR` apuntando a la copia. Save real md5
`98530f98c9ab2bbf224b792e8b8f413c`, intacto.

**Firma de Edu — respuesta literal con faltas corregidas por su orden expresa:** «Nombre igual que tu
respuesta A, o sea: le falta la corchea al final, solo la tiene al principio. Con la prueba C de Pasa el
canutito si lo hiciste bien y ahora fallaste en eso. Descripción en blanco, sin texto.» Palabras y sentido
intactos; se corrigió «osea»→«o sea» y «falltaste»→«fallaste».

**Veredicto por medición:** el objeto **sí aparece** y el nombre escrito por el mod se lee, pero **le falta
la corchea de cierre** y **la descripción sale en blanco**. Con la rama escrita en el guion, esto **no es
un SÍ limpio**: H0-ficha queda **NO** para el criterio tal como estaba redactado («nombre y descripción
propios»). El fallo es del artefacto generado por el kit, no del montaje ni del juego: en la prueba C la
firma de A6 era `♪Pasa el canutito♪` con ambas corcheas. Log `build/guion-banco-1.0/logs/h0-r2-pkp.log`,
sha256 `199c2aabd162171583fdd182ddebab27526762a13b334c1cc326d7f1aac93a8b`; `3 found, 3 on`,
`3 of them replace a game file`, sin `save data created`.

**Deuda abierta con spec, no con otro arranque:** el generador de H0 debe escribir la corchea de cierre y
las descripciones en las nueve tablas de texto, como en A6. Mientras tanto H2 (builder) no empieza.

---

## Banco H0, ronda 3 — 22-nov-2026 20:39 — **NO: daño colateral en todos los nombres**

**Firma de Edu — respuesta literal, faltas corregidas por su orden:** «EL NOMBRE ES CORRECTO, LA DESCRIPCIÓN VACÍA Y LO PEOR: EL RESTO DE NOMBRES DEL RESTO DE OBJETOS SE HAN ROTO EN TEXTO SIN SENTIDO. EL MISMO ERROR QUE TUVIMOS EN PRUEBAS DE DISCO EN EL PORT ANTIGUO HAS APRENDIDO 0». Correcciones ortográficas: «DESCRIPCIÓN» y «VACÍA» llevan tilde. Palabras, orden y sentido intactos. **Esta firma sustituye a la que se registró antes en esta misma ronda** («Nombre correcto, descripción (el juego lo llama Detalle en español) sigue vacío»): Edu la corrigió al ver el daño colateral con la partida abierta.

**Veredicto: H0-ficha = NO, con daño colateral.** El nombre `♪H0-NUEVO♪` es correcto, pero (a) el Detalle sigue vacío y (b) **el resto de nombres de objetos se rompieron en texto sin sentido**. Es el mismo fallo de las pruebas de disco del port antiguo: escribir un bloque de texto sin preservar la geometría del pool desplaza los slots de los ids vecinos. La tarjeta `t_e39f4506` fue aprobada por el revisor midiendo solo el id 131 y olvidó la invariante de no-daño a los otros ids: **APTO incompleto, se revierte el criterio**. No se reintenta ningún banco con este artefacto.

**Causa a corregir, con evidencia:** los slots se direccionan por posición (`slot 6*(r-4)`, `SPEC-NAMES.md` §6 y §6.1): cambiar la longitud de los slots de un id desplaza todos los posteriores. El generador insertionó cadenas más largas sin reescribir los offsets de los registros ni compensar el pool. Además el Detalle vive en `#4636`–`#4644`, cuyo mapeo id→texto sigue sin medir (`SPEC-NAMES.md` §10).

**Estado del entorno tras la sesión:** juego cerrado por el asistente con `process.kill` del PID 19336; log final `build/guion-banco-1.0/logs/h0-r3-pkp.log`, sha256 `b55107c4ae68f6ec79f92d7f01698c058a41ca8a7ae27ec8f09fefab77ba593a` (corte por kill: el log termina a media línea); save real md5 `98530f98c9ab2bbf224b792e8b8f413c`, intacto. Paquete roto retirado de `mods/`.

---

## Banco H0, ronda 4 — 22-nov-2026 22:16 — nombre y no-daño SÍ, Detalle NO

**Firma de Edu — frase literal con faltas corregidas por su orden:** «Nombre correcto, descripción vacía y el resto de nombres de la bolsa correctos». Correcciones: «descripcion»→«descripción», «vacia»→«vacía»; palabras y sentido intactos.

**Veredicto:** H0-ficha = **NO** por el Detalle; **regla 18 CUMPLIDA en pantalla** por primera vez: el id 131 se ve bien y los demás nombres de la bolsa siguen correctos. El daño colateral de la ronda 3 no se repitió con el artefacto regenerado por `t_5bd1cab3` (invariante de 3.001 ids comprobada en frío, 20 tests). Juego arrancado por el asistente con PID 18724, sha256 del paquete `b1fd911fc6aac7f055b747551541651ae9d93dfd69df950eebcc50aa6c8b892f`, `3 found, 3 on`, `3 of them replace a game file`. Guardado copia con `♪H0-NUEVO♪` en bolsa página 4 fila 3 posición 8.

**Siguiente deuda, con pista nueva de Edu:** el Detalle se mide con un objeto canónico del juego, no con un marcador: «Baya atania» / «Una baya de pulpa dura y sabor seco. Cómetela para recuperar PP.» / cantidad 2 / etiqueta «Comida», con capturas de inventario y de la vista 3D. Esa es la referencia para localizar el mapeo id→descripción que `SPEC-NAMES.md` §10 declara sin medir.

---

## Banco H0, ronda 5 — 23-nov-2026 00:20 — **SÍ: ficha completa y regla 18 en pantalla** (firma retirada y **recuperada** el 23-nov)

> **Retirada literal de Edu, 23-nov:** «Retiro la firma de las 00:02. Si una firma no es reproducible, se retira.» Se marcó como retirada y se volvió a bancar. **Recuperada el 23-nov 17:1x** [PROBADO: `clarify`, frase literal de Edu «Veo «♪H0-NUEVO♪» con detalle; cierro yo»]. Causa de la no-reproducción intermedia: el objeto se inyectó en `G00/CMNDAT.BIN` de la raíz, cuando el juego lo lee en `account/020000…/G00/CMNDAT.BIN`. Con ese fichero copiado de la sesión que funcionaba (md5 `6f4f37eb9648b6e9ce43dbb93e2675e5`), log `pkp-coexistencia-final.log` → `mods: 3 found, 3 on`, `on guion-h0-disco 0.1.0`, 3 ficheros de H0 reemplazando ficheros del juego, y save real B (`98530f98…`) intacto, Edu volvió a ver la ficha. La frase original de las 00:20 vuelve a contar como firma vigente.

**Firma de Edu — frase literal:** «Nombre ♪H0-NUEVO♪, Detalle H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS, otros nombres bien». Sin faltas que corregir.

**Veredicto: H0-ficha = SÍ.** Cierra la ficha nueva: nombre con corcheas, Detalle custom no vacío en los 9 idiomas medido en frío y visto en español, y el resto de nombres de la bolsa intactos. **H0-pista-nueva sigue NO** (deuda del kit, sin `pkp srst add`) y la verificación en partida de duración/colaterales sigue `[NO PROBADO]`: una sola observación por arranque.

**Artefacto:** `.pkmod` sha256 `daf3e71ac3f614bbf1c9370f4beacb46bf6f155158262830eaa83ff1cdf86f52`, instalado en B; log `build/guion-banco-1.0/logs/h0-r5-pkp.log`, sha256 `f39006a8b1bceec253bff1c3da0e1f2aa1068ea270a925de9dd2a69f2ba09107`; `3 found, 3 on`, `3 of them replace a game file`. Save real md5 `98530f98c9ab2bbf224b792e8b8f413c`, intacto; diff del save contra la línea base sin cambios de contenido.

**Fallos del asistente en esta ronda, registrados para no repetirlos:** (1) dio a Edu un Detalle falso leyendo la rejilla de nombres sobre la tabla de descripciones; (2) cerró el juego sin permiso; (3) al reabrir no reinstaló el paquete y el log mostró `2 found, 2 on`. Corregidos los tres antes de la firma: se usó el medidor del revisor, se reabrió con orden de Edu y se verificó `3 found, 3 on` antes de pedir la observación.

**Estado del proceso:** `tasklist | grep -i pkp.exe` → vacío al cerrar el acta; **no se atribuye el cierre a Edu ni al asistente**: solo se mide que no hay proceso vivo.

---

## Criterio de conteo — Edu, 23-nov-2026 00:28

> «Trofeos a 0 en recompia y solo marcamos los que hayan salido de esta firma.»

**Regla:** las firmas antiguas del port nativo (11 de 22 en `ESTADO-VEHICULOS.tsv`) **no cuentan** para Recompia. A partir de esta firma, solo se marca como trofeo de Recompia lo que Edu firme mirando ese motor. El contador de Recompia arranca en **0** y se lleva por separado del TSV histórico. Las firmas de M4-es y H0-ficha de esta noche quedan como evidencia de las rondas, **no como trofeos contabilizados**.

**Siguiente prueba, orden de Edu:** el asistente hará de builder, le preguntará **como usuario** cómo quiere el disco y lo construirá además de instalarlo. Pregunta de criterio de diseño de contenido: es suya, y va en su turno con dos niveles y opciones.

---

## Prueba visual de los dos canales del disco H0 — 23-nov-2026 00:24

Edu entregó dos capturas. **Canal 1, icono en inventario** [PROBADO: leída con visión]: tooltip con título `♪H0-NUEVO♪` (corcheas simple al principio y al final, `H0` con cero) y detalle `H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS`; icono circular amarillo con disco iridiscente de anillos concéntricos; paginación con cuatro puntos, el cuarto activo. Coincide con la firma literal de la ronda 5.

**Canal 2, modelo en mano / en el suelo** [FUENTE: descripción de la captura adjunta por Edu; el análisis con visión falló por límite de cuota de OpenCode, 429, sin reintento]: personaje verde con casco blanco, etiqueta de nombre `♪H0-NUEVO♪` sobre él y disco azul-violeta en el suelo delante. No se afirma más de lo que la captura muestra.

Consecuencia: el criterio 13 de `SPEC-MOD-DISCOS-P2.md` (modelo comprobado en **icono de inventario y modelo 3D en mano/suelo**) queda cubierto para H0 **con modelos e iconos del juego**, no nuevos. No se registra como trofeo de Recompia: el contador sigue a 0 por la regla anterior. Las rutas de las capturas son `native-inputs/8bc2c9c4…/dashboard_20261123_002418_06dc774a_Captura_3a9981.jpg` y `native-inputs/d7fa5a10…/dashboard_20261123_002418_e94e2470_Captura_be90af.jpg`.

---

## Firma — EditData 3.0.0 en el juego (Recompia 0.25.7) — 19-dic-2026 15:41

Edu, con el `.pkmod` `editdata-nombre-es-0.1.0.pkmod` instalado en `C:/games/switch2/Recompia-0.25.5/` (ya 0.25.7, base 3.0.0, `game = ["3.0.0"]`), firma: **«el mod cargó correctamente y funcionó correctamente»**. Captura adjunta (`native-inputs/4f068e63…/dashboard_20261219_154111_4dd125a4_prueba_0167dc.jpg`): la bolsa con el resto de nombres intactos (hueco resaltado «Baya safre», 10 u.).

**Condiciones medidas antes:** 18-dic `pkp mod try` dejó el `.pkmod` (150.271.465 B, sha256 `f672e473d84e…`) y `modtopia.toml` `order = ["editdata-nombre-es", "community_achievements"]`, `disabled = []`; dump `LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`, `LI_C0_R.IDX` `4b20a3165d10e7eb672d527754a5e328` = `container_md5` del mod [P: `md5sum`, 19-dic]. La copia de `save/` y `profiles*` para el launcher de la 0.25.7 se hizo el 19-dic (485 MB, 129 archivos, 0 errores) [P: robocopy].

**Veredicto: EditData en 3.0.0 = ✅, primera fila demostrada de punta a punta en el juego.** Cerrada: no se pide esta firma otra vez.

---

## Banco en lote 3.0.0 — 19-dic-2026 17:2x — descripción SÍ; nombres NO (daño colateral, como H0 ronda 3)

Mod `banco-lote-3-0-0@0.1.0` (`.pkmod` sha256 `6f2c55640c23…`), Recompia 0.25.7, base 3.0.0, partida `save/account/020000000000000070636552484e4341/G00`.

**Firma de Edu — frase literal:** «R1 Nombre incorrecto(Se rompieron todos los nombres de los demas objetos) y la descripcion es correcta. R2 igual, nombre incorrecto y descripcion correcta R3: No hay ✓ en el nombre. La descripcion es correcta.»

- **Descripción por textpool (`#4910`, fila = `nameIndex`) = SÍ en 3.0.0**: R1 «Descripción de prueba» y R2 «Descripción de prueba 2» correctas en pantalla; R3 conserva su descripción. Primera vez que se ve en el juego con 3.0.0.
- **Nombres (`#4919`) = NO, con daño colateral en todos los demás objetos**: mismo síntoma que H0 ronda 3 (22-nov: «el resto de nombres... se han roto en texto sin sentido»), causa medida entonces: desplazamiento del pool; arreglo en `4cf77b1` + `aa2c161` (t_0fee3fe3): «nombre en el id libre 2966 y descripción en la celda 2963, sin crear id» y «recalcular los seis int32 de los registros de nombres». R2 (id 2965) y R3 (`text_ops` Append « ✓» en `#4919` id 2282) también NO.
- **APTO del revisor (`t_c4ec96ba`, 17:05) incompleto**: comprobó `textpool.validar=0`, `mod validate` 0/0, dry-run y relectura, pero no la invariante de no-daño a los demás ids (el mismo APTO incompleto de `t_e39f4506` el 22-nov, que se revirtió).
- **Arreglo y re-banco**: `t_c64d2584` APTO (ronda 2: la ronda 1 auditó por error `pokopia-tools`): `tables.shift_text_records` recalcula los seis int32 de cada registro con el delta del pool, en `[[text]]`, `text_ops`, `_apply_high_texts` y `copy`; test nuevo `tests/test_banco_lote_3_0_0_no_dano.py` (rojo con el artefacto viejo: 10.308 registros malos → 0 con el arreglo). Banco recompilado e instalado (150.271.971 B, sha256 `a0938a7a33c5…`); arranque hasta el título probado por el asistente con solo ese banco (`past the title` a 25,85 s). **Re-firma pendiente**.

---

## Banco Shinydex Gyarados 3.0.0 — 19-dic-2026 19:32-19:35 — NO: el juego no arranca con el `.pkmod`

Edu abrió Recompia con `shinydex-gyarados-0.1.0.pkmod` (712.286.077 B, sha256 `eb8014ef0d12…`) y `banco-lote-3-0-0` (arreglado) instalados: «se queda todo el rato en el loop de la pantalla en negro de carga con el ditto antes del menú principal. No tarda ni 5 seg de normal en pasar esto.»

**Evidencia** [P: `pkp-loop-shinydex-1935.log`]: 189 s de ejecución, `j.travel: solo past the title` = **0** ocurrencias; ~50 fps sostenidos con hilos guest al 300 %; sin errores. Control del asistente (19:39-19:41) con **solo** `banco-lote-3-0-0` arreglado: `past the title` a 25,85 s, título estable; `save/account/0200…/G00/CMNDAT.BIN` md5 `c746b80d…` igual antes y después.

**Veredicto: Shinydex piloto (Gyarados) = NO — cuelga el arranque antes del título.** Causa: el `.fdata` `0x738d2a35` sustituido con 5 `g1t` en crudo (`route raw`) y +3.046.784 B; el propio guion lo tenía como `[NP]` («el loader no acepta entradas crudas o el `.fdata` reempaquetado»). Los tres perfiles (worker, revisor, asistente) validaron en frío (validate/dry-run/diff) y ninguno arrancó el juego. Arreglo en `t_f6fb45e7`.

---

## Banco único 3.0.0 — 19-dic-2026 22:45 — NO: T2, G3, N1 y R sí; T1, T3, G1, G2 no; D1/D2 sin probar

Edu jugó el banco único (1.967.159.046 B, `f1c6cf19a44e…`, 7 overlays) **con su guardado real** (no con la copia): capturas T1, T2, G1, G2, G3. Texto literal:
- **T1 (hueco 0)**: nombre **«E prueba 2»** (NO; descripción «Descripción de prueba» correcta).
- **T2 (hueco 1)**: «Baya de prueba 2» / «Descripción de prueba 2» **SÍ** (nota de Edu: el juego no pone el plural en el nombre aunque tengas varios).
- **T3 (hueco 2, `text_ops` Append)**: el «✓» sigue sin aparecer (duda de Edu: ¿puede el juego mostrar ese glifo?; pide probar uno vanilla como las corcheas ♪ de los discos).
- **D1/D2**: no vio el disco en el inventario → no probados. Causa medida: jugó con su guardado real (`G00/CMNDAT.BIN` mtime 22:45, md5 `90d86e8b…`), la copia con el hueco 117 (`save-copia`, md5 `eb609119…`) intacta. Además Edu pide para la pista la **canción real «Pasa el canutito» (2 versiones de su PC ya usadas)**, no una melodía sintética.
- **G1 (mundo)**: cabeza de otro tono que el cuerpo (la corona de tres puntas, más oscura, se filtró a la cabeza entera y luego se oscureció más la corona) y vientre/escamas sin definición (píxeles) = **NO**.
- **G2 (Pokodex ficha)**: el mismo fallo = **NO**. **G3 (icono Pokodex)**: correcto = **SÍ** (la cabeza tiene el color del cuerpo; la falta de definición no se nota a tamaño icono).
- **N1**: nada parecía roto el rato que jugó = **SÍ**. **R**: desactivó (no desinstaló) y todo volvió a lo normal = **SÍ**.
- Correcciones abiertas: `t_7c2d6e45` (color/receta), `t_f07c376f` (texto hueco 0 + glifo), `t_fb09fd5c` (disco real + copia de guardado), ronda 2 del banco `t_0c419417`.

---

## Banco único 3.0.0 ronda 2 — 20-dic-2026 15:00 — casi: T1, T2, T3, D1, D2, G3, N1 y R SÍ; G1 y G2 NO (color)

Abierto por el asistente con la copia (`save-copia`, hueco 117) y el único r2b instalado (2.864.251.727 B, sha256 `60a4994bb4ac…cd08`; ZIP clásico 32 bits, `RomFS 7 of 53 replace`, `past the title` 64,09 s). Texto literal de Edu:
- «T1: si T2: si T3: si D1: si D2: si G1: no, el cuerpo se ve mejor pero sigue teniendo pixeles sin colorear correctamente. Es lo unico que mejoro, la cabeza y punta de la cola siguen en exactamente igual que antes, adjunto captura. G2: igual que g1 G3: si N1: en 5 min de testing no vi nada roto R Si».
- Captura `C:/Users/eduar/Pictures/g1b.JPG`: cabeza carmesí oscura (corona burdeos casi negra) de otro tono que el cuerpo; punta de cola carmesí oscura con membrana gris pizarra; aletas dorsales grises; cuerpo rojo escarlata con manchas crema. (Cruzado: `T3` con «♪»; `D2` = las dos versiones reales de «Pasa el canutito», v1 ~213 s y v2 ~218 s.)
- Arreglo: `t_130cbd5b` (color ronda 3: clasificación por g1t/texel, cabeza=cuerpo, corona por sombreado, punta/aletas blancas, píxeles sin colorear a cero, gate que falle si quedan azules) → ronda 3 del banco `t_a8f6fa17`.
