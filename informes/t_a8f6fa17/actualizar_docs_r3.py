# -*- coding: utf-8 -*-
"""Anota el arranque r3 (PASA) en el guion y el informe de t_a8f6fa17. Idempotente."""
import io, sys, os

REPO = r"C:/Proyectos/dev/contentreform-kit"
DOC = os.path.join(REPO, "docs", "GUION-BANCO-UNICO-3.0.0.md")
INF = os.path.join(REPO, "informes", "t_a8f6fa17", "INFORME.md")


def rd(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()


def wr(p, t):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(t)


def rep(t, old, new, label):
    if new in t:
        print("ya:", label)
        return t
    n = t.count(old)
    if n != 1:
        print("FALLO", label, "ocurrencias:", n)
        sys.exit(1)
    print("ok:", label)
    return t.replace(old, new)


doc = rd(DOC)

old_doc_estado = """`j.travel: solo past the title` a 64,09 s. **La ronda 3 necesita su
> propia prueba de arranque** (§ «Prueba de arranque», pendiente al entregar). Falta la firma
> visual de Edu (tabla del final)."""
new_doc_estado = """`j.travel: solo past the title` a 64,09 s.
>
> **Estado del paquete vigente r3 (`4b9ef3c4…1aa8`): probado en arranque — PASA** (asistente,
> 21-dic 00:41; log `Recompia-0.25.5/pkp-r3.log`): `mods: on banco-unico-3-0-0 0.1.0`,
> `RomFS: 7 of the 61 files … 7 of them replace a game file` desde
> `mods\\.modtopia\\banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5\\payload`, `a save loaded` a 54,36 s y
> `j.travel: solo past the title` desde 75,18 s, sin errores ni watchdog tras la carga. Falta la
> firma visual de Edu de G1–G3 (tabla del final)."""
doc = rep(doc, old_doc_estado, new_doc_estado, "cabecera estado r3")

old_doc_prueba = """- **Ronda 3 (paquete `4b9ef3c4…1aa8`)**: **PENDIENTE** al entregar esta tarjeta; la hace el
  asistente con `mod try` del paquete nuevo y `Jugar-con-copia.bat`. Para que PASE se espera:
  `mods: on banco-unico-3-0-0 0.1.0`, cero `mods: error`/`cannot unpack`/`damaged`,
  `fs: RomFS: 7 of the 53 files come from …\\mods\\.modtopia\\banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5\\payload,
  7 of them replace a game file` (sufijo `4b9ef3c4c1c5`), `a save loaded` y `j.travel: solo past
  the title`. El worker anotará aquí el resultado y entonces pedirá revisión."""
new_doc_prueba = """- **Ronda 3 (paquete `4b9ef3c4…1aa8`): PASA** (asistente, 21-dic 00:41; re-verificado por el
  worker en solo lectura sobre el log y el disco, `evidencia/18_arranque_r3.txt`). Instalado con
  `mod try` en `Recompia-0.25.5/mods/banco-unico-3-0-0-0.1.0.pkmod` (sha `4b9ef3c4…1aa8`,
  2.864.031.730 B; `mods/modtopia.toml`: `order = ["community_achievements", "fs-retirados",
  "banco-unico-3-0-0"]`, `disabled = []`). Arranque con la copia (`build/h0-banco-3.0.0/save-copia`;
  `fs: fsp-srv: … save data in 'C:/Proyectos/dev/contentreform-kit/build/h0-banco-3.0.0/save-copia'`):
  `mods: on banco-unico-3-0-0 0.1.0` a 49,93 s; `fs: RomFS: 7 of the 61 files come from
  …\\mods\\.modtopia\\banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5\\payload, 7 of them replace a game file`
  a 50,86 s (sufijo `4b9ef3c4c1c5`; 16 de `mods\\_retirados`, 0 reemplazos); `a save loaded` a
  54,36 s; `j.travel: solo past the title` desde 75,18 s (601 líneas hasta 85,18 s). Cero
  `mods: error`/`damaged`/`cannot unpack`. El único `watchdog: FREEZE` es el de 10,1 s de todos
  los logs (`frame count 0`, antes de cargar; también en 2b `pkp.log` y en los arranques buenos).
  Payload desplegado = los 7 ficheros del compile (`LD_C0_R.BIN 8b794ae5…`, `LI_C0_R.IDX
  554ca277…`, `0x00011c54 352787a4…`, `0x05d525ae 60dca338…`, `0x738d2a35 4b7d80b8…`,
  `data/0x272c6efb 74719646…`, `root.rdb 8431a50a…`). Tras el arranque el dump sigue intacto (srst
  `75ebdc87…`, banco `dc57a189…`, `root.rdb` `5001a50d…`, `0x738d2a35` `d7103a51…`, `0x00011c54`
  `7f2dc339…`) y el save real G00 `md5 90d86e8bfbeb4f0c8cc5d7069772cc1f`. Nota del asistente:
  `mods\\_retirados` lo lee Modtopia (0 reemplazos); conviene vaciarlo. Queda la firma visual de
  Edu de G1–G3."""
doc = rep(doc, old_doc_prueba, new_doc_prueba, "seccion prueba de arranque r3")

old_doc_estado_mods = """**Estado al 20-dic 17:40 (medido, `15_shas_finales.txt`):**
`Recompia-0.25.5/mods/` no tiene el banco (tiene `paridad-lote-datos-3-0-0-0.1.0.pkmod` y
`sh2hits-0.1.pkmod` de otras tarjetas), así que el asistente debe instalar el paquete de esta
ronda con `mod try`: queda en `mods/banco-unico-3-0-0-0.1.0.pkmod` (sha `4b9ef3c4…1aa8`,
2.864.031.730 B), activo en `modtopia.toml`, con el payload en
`mods/.modtopia/banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5/`."""
new_doc_estado_mods = """**Estado al 20-dic 17:40 (medido, `15_shas_finales.txt`):**
`Recompia-0.25.5/mods/` no tiene el banco (tiene `paridad-lote-datos-3-0-0-0.1.0.pkmod` y
`sh2hits-0.1.pkmod` de otras tarjetas), así que el asistente debe instalar el paquete de esta
ronda con `mod try`: queda en `mods/banco-unico-3-0-0-0.1.0.pkmod` (sha `4b9ef3c4…1aa8`,
2.864.031.730 B), activo en `modtopia.toml`, con el payload en
`mods/.modtopia/banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5/`. **Estado ya instalado (21-dic 00:44,
medido, `18_arranque_r3.txt`):** el banco está en `mods/` con ese sha, `modtopia.toml`
`order = ["community_achievements", "fs-retirados", "banco-unico-3-0-0"]`, `disabled = []`,
payload desplegado con los 7 sha del compile, y probado en arranque (PASA)."""
doc = rep(doc, old_doc_estado_mods, new_doc_estado_mods, "estado mods instalado")

wr(DOC, doc)

inf = rd(INF)
old_inf0 = """Fecha: 2026-12-20. Worker. Dump, save y Recompia en solo lectura. Sin instalar ni lanzar juego, sin
commit/push. Paquete recompuesto y validado en frío; **falta la prueba de arranque del asistente**
para poder pedir revisión (tabla de entrega en `docs/GUION-BANCO-UNICO-3.0.0.md`)."""
new_inf0 = """Fecha: 2026-12-20 (arranque anotado 2026-12-21 00:44). Worker. Dump, save y Recompia en solo lectura.
Sin instalar ni lanzar juego, sin commit/push. Paquete recompuesto y validado en frío; **prueba de
arranque del asistente: PASA** (21-dic 00:41, `pkp-r3.log`), re-verificada por el worker en solo
lectura (`evidencia/18_arranque_r3.txt`). Listo para revisión y para la firma visual de Edu (G1–G3)."""
inf = rep(inf, old_inf0, new_inf0, "informe cabecera")

old_inf4 = """## 4. Qué falta (lo hace el asistente)

1. `python pkp.py mod try build/pkmod/banco-unico-3-0-0-0.1.0.pkmod --recompia C:/games/switch2/Recompia-0.25.5`
   (retirar antes `guion-h0-disco` / `shinydex-gyarados` si estuvieran, y comprobar que no hay otro
   mod activo que pise `0x738d2a35`/`0x00011c54`/`root.rdb`/srst).
2. Arrancar con la copia: `build/h0-banco-3.0.0/Jugar-con-copia.bat`.
3. Anotar PASA/NO PASA y, en el log, `mods: on banco-unico-3-0-0 0.1.0`, cero `mods: error`, y
   `fs: RomFS: 7 of the 53 files come from …\\mods\\.modtopia\\banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5\\payload`.
4. Con ese comentario, el worker anota el arranque en el guion y hace `kanban_request_review`."""
new_inf4 = """## 4. Prueba de arranque (asistente, 21-dic 00:41): PASA

Comentario del asistente en la tarjeta (21-dic 00:41) y log `C:/games/switch2/Recompia-0.25.5/pkp-r3.log`,
re-verificado por el worker en solo lectura (`evidencia/18_arranque_r3.txt`):

- Instalado `mods/banco-unico-3-0-0-0.1.0.pkmod` 2.864.031.730 B sha256 `4b9ef3c4…1aa8` (retirado
  antes `paridad-lote-datos-3-0-0`); `mods/modtopia.toml` `order = ["community_achievements",
  "fs-retirados", "banco-unico-3-0-0"]`, `disabled = []`.
- Arranque con la copia (`build/h0-banco-3.0.0/save-copia`): `mods: on banco-unico-3-0-0 0.1.0`
  (49,93 s); `fs: RomFS: 7 of the 61 files come from …\\mods\\.modtopia\\banco-unico-3-0-0-0.1.0-4b9ef3c4c1c5\\payload,
  7 of them replace a game file` (50,86 s; 16 de `mods\\_retirados`, 0 reemplazos); `a save loaded`
  (54,36 s); `j.travel: solo past the title` desde 75,18 s (601 líneas hasta 85,18 s). Cero
  `mods: error`/`damaged`/`cannot unpack`. Único `watchdog: FREEZE`: el de 10,1 s presente en todos
  los logs (`frame count 0`, antes de cargar).
- Payload desplegado = los 7 sha del compile; tras el arranque, dump y save real intactos (sha/md5
  iguales a `15_shas_finales.txt`).
- Nota del asistente: `mods\\_retirados` lo lee Modtopia (0 reemplazos); conviene no dejar restos.
- Queda la firma visual de Edu de G1–G3 (tabla en `docs/GUION-BANCO-UNICO-3.0.0.md`)."""
inf = rep(inf, old_inf4, new_inf4, "informe seccion 4")

inf = rep(inf, """`docs/GUION-BANCO-UNICO-3.0.0.md` (29.068 B sha `c8bdc17c…`; shas finales en
`evidencia/17_shas_docs.txt`):""", """`docs/GUION-BANCO-UNICO-3.0.0.md` (29.068 B sha `c8bdc17c…` antes de anotar el arranque; shas
finales en `evidencia/19_shas_cierre.txt`):""", "informe shas docs")
inf = rep(inf, """3; **prueba de arranque de la r3 marcada PENDIENTE**; firma por fila con «receta v5». T1–T3, D1,
D2, N1 y R quedan igual que en la ronda 2.""", """3; prueba de arranque de la r3 **PASA** (21-dic 00:41) anotada en cabecera, § «Instalar y arrancar»
y § «Prueba de arranque»; firma por fila con «receta v5». T1–T3, D1, D2, N1 y R quedan igual que en
la ronda 2.""", "informe guion arranque")
wr(INF, inf)
print("hecho")
