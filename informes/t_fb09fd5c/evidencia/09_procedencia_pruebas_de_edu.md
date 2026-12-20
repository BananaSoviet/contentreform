# Procedencia de las +47 líneas en `docs/PRUEBAS-DE-EDU.md` (ronda 1 → ronda 2)

Motivo: el revisor (ronda 1, 23:44) pidió al worker revertir `docs/PRUEBAS-DE-EDU.md`
por figurar modificada en la ventana de la tarjeta sin estar en `changed_files`.
El cambio **no es del worker**: lo hizo el perfil `asistente` (dueño del libro de
firmas) a las **22:54:43**, 3 s después de crear esta tarjeta (22:53:40) y 12 s
después de arrancar esta run (22:54:31). El worker no ha escrito en ese fichero
(y el límite de la tarjeta se lo prohíbe); revertirlo destruiría la firma del
asistente y sería una escritura del worker en un doc vivo. **No se revierte.**

## 1. Estado en disco

```
$ stat -c '%y %n' /c/Proyectos/dev/contentreform-kit/docs/PRUEBAS-DE-EDU.md
2026-12-19 22:54:45.666496700 +0100 docs/PRUEBAS-DE-EDU.md

$ git -C /c/Proyectos/dev/contentreform-kit diff --stat HEAD -- docs/PRUEBAS-DE-EDU.md
 docs/PRUEBAS-DE-EDU.md | 47 +++++++++++++++++++++++++++++++++++++++++++++++

$ git -C /c/Proyectos/dev/contentreform-kit diff HEAD -- docs/PRUEBAS-DE-EDU.md | grep '^+## '
+## Firma — EditData 3.0.0 en el juego (Recompia 0.25.7) — 19-dic-2026 15:41
+## Banco en lote 3.0.0 — 19-dic-2026 17:2x — descripción SÍ; nombres NO (daño colateral, como H0 ronda 3)
+## Banco Shinydex Gyarados 3.0.0 — 19-dic-2026 19:32-19:35 — NO: el juego no arranca con el `.pkmod`
+## Banco único 3.0.0 — 19-dic-2026 22:45 — NO: T2, G3, N1 y R sí; T1, T3, G1, G2 no; D1/D2 sin probar
```

La cabecera del hunk (`@@ -525,3 +525,17 @@`) corresponde solo a la última
sección («Banco único 3.0.0»); las tres anteriores ya estaban en el árbol de
trabajo antes de esta tarjeta (ver §2).

## 2. Autores de las ediciones de hoy (sesiones `state.db`, solo lectura)

Perfil `asistente` (`C:/Users/eduar/AppData/Local/hermes/profiles/asistente/state.db`),
llamadas `patch`/`write_file` sobre `docs/PRUEBAS-DE-EDU.md`:

```
73718 2026-12-19 17:24:25 patch docs/PRUEBAS-DE-EDU.md  new_string 1603 chars
74208 2026-12-19 19:45:11 patch docs/PRUEBAS-DE-EDU.md  new_string 818
74212 2026-12-19 19:45:22 patch docs/PRUEBAS-DE-EDU.md  new_string 1775
74698 2026-12-19 21:10:09 patch docs/PRUEBAS-DE-EDU.md  new_string 818
74702 2026-12-19 21:10:09 patch docs/PRUEBAS-DE-EDU.md  new_string 1775
75274 2026-12-19 22:54:43 patch docs/PRUEBAS-DE-EDU.md  new_string 1863  <- bloque «Banco único 3.0.0 — 22:45»
```

Detalle de la última (leída de `messages.tool_calls` y del resultado):

```
asistente msg 75274  time 22:54:43  tool: patch
  path: C:\Proyectos\dev\contentreform-kit\docs\PRUEBAS-DE-EDU.md
  new_string contiene '## Banco único 3.0.0'
msg 75275  time 22:54:46  tool result: {"success": true, "diff": "--- a/...PRUEBAS-DE-EDU.md | +++ b/... | @@ -525,3 +525,17 @@ ..."}
```

Perfil `worker` (sesión de la run 1, `local-08433dd43e55891eeec0ce0e75f1b10f6e06591f9f9d84a1ea4e030c8b34070e`),
todas las llamadas `write_file`/`patch` de la sesión:

```
23:16:05 write_file  C:/Proyectos/dev/contentreform-kit/tools/h0/construir_guion_h0.py
23:16:11 patch       C:/Proyectos/dev/contentreform-kit/tools/h0/construir_guion_h0.py
23:21:00 write_file  C:/Proyectos/dev/contentreform-kit/tools/h0/construir_guion_h0.py
23:21:07 patch       C:/Proyectos/dev/contentreform-kit/tools/h0/construir_guion_h0.py
23:21:07 patch       C:/Proyectos/dev/contentreform-kit/tools/h0/construir_guion_h0.py
23:21:19 patch       C:/Proyectos/dev/contentreform-kit/tools/h0/construir_guion_h0.py
23:29:23 patch       C:/Proyectos/dev/contentreform-kit/pokopia/save/layout.py
23:29:37 patch       C:/Proyectos/dev/contentreform-kit/pokopia/save/layout.py
23:29:37 write_file  C:/Proyectos/dev/contentreform-kit/tests/test_save_layout_3_0_0.py
23:29:42 patch       C:/Proyectos/dev/contentreform-kit/tests/test_save_layout_3_0_0.py
23:29:47 patch       C:/Proyectos/dev/contentreform-kit/tests/test_save_layout_3_0_0.py
23:30:00 patch       C:/Proyectos/dev/contentreform-kit/tests/save_fixture.py
23:31:13 write_file  C:/Proyectos/dev/contentreform-kit/informes/t_fb09fd5c/verificar_copia.py
23:31:19 patch       C:/Proyectos/dev/contentreform-kit/informes/t_fb09fd5c/verificar_copia.py
23:32:57 write_file  C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/README.md
23:33:57 write_file  C:/Proyectos/dev/contentreform-kit/informes/t_fb09fd5c/INFORME.md
(21 llamadas, duplicadas por el volcado de la sesión; ninguna sobre docs/PRUEBAS-DE-EDU.md)
```

Búsqueda en la sesión del worker: 17 mensajes mencionan `PRUEBAS-DE-EDU`, todos
son lecturas (`sed -n`) del fichero o del contexto de la tarjeta; ninguno es
`write_file`, `patch`, redirección ni `sed -i`.

## 3. Otros docs vivos tocados hoy (no por esta tarjeta)

```
2026-12-19 21:39:09  ESTADO.md
2026-12-19 19:45:13  LECCIONES.md
2026-12-19 21:25:21  docs/GUION-BANCO-EDITDATA-3.0.0.md
2026-12-19 21:45:49  docs/MOD-FORMAT.md
```

Todos con mtime anterior a la creación de la tarjeta (22:53:40) y coincidentes
con los `patch`/`write_file` del `asistente` de las 17:24, 19:45 y 21:10. No se
tocan en esta ronda.

## 4. Acción tomada

- `docs/PRUEBAS-DE-EDU.md`: **sin cambios** (no revertido; es del asistente).
- Entregable H0 y copia de guardado: **sin cambios** en esta ronda (el revisor
  ya los verificó y los dio por correctos).
- Este fichero es la única adición: `informes/t_fb09fd5c/evidencia/09_procedencia_pruebas_de_edu.md`.
