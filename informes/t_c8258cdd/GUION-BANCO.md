# Guion de banco — t_c8258cdd (fila 14: `Update` y composicion)

Dos demos, dos arranques. Nada se instala ni se lanza desde esta tarjeta; los
`.pkmod` estan compilados en `build/t_c8258cdd/` (no en el repo):

| demo | `.pkmod` | id Modtopia | lleva codigo |
|---|---|---|---|
| A · `Update` en partida | `build/t_c8258cdd/demo-update-zona-0.1.0.pkmod` (sha256 `5d4034c8…f67fe`) | `demo-update-zona` | **si** (`bin/windows-x64/mod.dll`) |
| B · composicion con `merge` | `build/t_c8258cdd/pkmod/compuesto-merge-3-0-0-0.1.0.pkmod` (sha256 `efdebdf0…69ca8f`) | `compuesto-merge-3-0-0` | no (solo datos) |

No instalar a la vez con `banco-lote-3.0.0` ni `editdata-nombre-es`: la demo A
toca el hueco 0 (fila 63) y la B el hueco 1 (fila 64), las mismas celdas.

## A · `Update`: el efecto cambia al cambiar la condicion (zona)

1. Copia `demo-update-zona-0.1.0.pkmod` a `C:/games/switch2/Recompia-0.25.5/mods/`.
2. Abre el lanzador, pagina de Mods: el mod sale con `[new code]`. Activarlo y
   aceptar el permiso de codigo (el lanzador escribe el checksum en
   `mods/.modtopia/known-code.toml`). Si no se acepta, Recompia retiene ese
   arranque **todos** los mods de codigo y el HUD no aparece.
3. Arranca y carga la partida. **Se ve**:
   - HUD arriba a la izquierda:
     `Update  zona=4  hora=HH:MM  dia=1  2966.0@zona=4, 2966.2@zona=4, 2966.3@zona=4, 2966.5@zona=4`
   - el objeto del **hueco 0** de la bolsa se llama **«Baya de prueba»**
     (singular) / «Bayas de prueba» (plural).
4. Viaja a una zona de **id 12** (el HUD tiene que marcar `zona=12`; los niveles
   del save incluyen los stages 1..5 y 12). **Se ve**: el nombre pasa a
   **«Baya de noche»** / «Bayas de noche», el HUD pasa a las reglas
   `…@zona=12`, y sale un `notify` al cambiar el conjunto activo.
5. Vuelve a la zona 4: **vuelve** a «Baya de prueba» / «Bayas de prueba».
   Sin cambiar de zona, las `evaluaciones` no suben (no se reevalua de mas).
6. **Firma** en `docs/PRUEBAS-DE-EDU.md`: fecha/hora, hueco 0 «Baya de prueba»
   en `zona=4`, «Baya de noche» en `zona=12` y vuelta. Si algo no cambia, copia
   las lineas `Update:` del log de Recompia (`pkp.log`).

Prediccion esperada (medida en frio, C = Python,
`informes/t_c8258cdd/evidencia/prediccion-update.txt`):
`paso 1 zona 4 → Baya de prueba`; `paso 2 zona 12 → Baya de noche`
(evaluaciones 1→2); `paso 3 sin cambio → mismas evaluaciones`; `paso 4 zona 4
→ Baya de prueba` (evaluaciones 2→3).

## B · composicion: dos piezas → un `.pkmod` que conserva todo

1. Copia `compuesto-merge-3-0-0-0.1.0.pkmod` a `mods/` (sin codigo: no pide
   permiso). Quita antes la demo A si la dejaste.
2. Arranca y carga la partida. **Se ve**: el objeto del **hueco 1** (segundo)
   se llama **«Baya de prueba 2»** / «Bayas de prueba 2» y su Detalle es
   **«Descripción de prueba 2»**; el resto de la bolsa sigue igual.
3. **Firma** en `docs/PRUEBAS-DE-EDU.md`: fecha/hora + hueco 1 nombre y detalle.
   La gracia: el nombre y sus slots vienen de `pieza-nombre-hueco1` y la
   descripcion de `pieza-desc-hueco1`; `pkp mod merge` fundio en un `mod.toml`
   la `[[edits]]` de la primera y los 5 `[[text]]` de las dos (`merged_from`
   con las dos piezas). Si solo saliera el nombre o solo la descripcion, la
   composicion habria perdido una seccion: se firma NO.

## Tiempo y vuelta atras

- Unos 5 minutos en total (2 arranques, 1 viaje de zona por arranque).
- Revertir: quitar el `.pkmod` de `mods/` (o `pkp mod uninstall`). Nada de esto
  toca el dump ni los saves.
