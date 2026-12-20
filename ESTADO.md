# ESTADO — ContentReForm

Se reescribe entero al cerrar cada sesión; máx. 60 líneas. Sello por cifra: [P: orden, fecha] · [NP: qué falta].

## Qué hay (20-dic-2026 15:45)

- Repo `contentreform` (GitHub `BananaSoviet/contentreform`, `master`): HEAD `ae968ef` + **55 ficheros sin commitear** (todo el 19–20-dic; el commit de checkpoint espera OK de Edu). 0 releases. Base principal 3.0.0; compat 2.0.1a. Recompia 0.25.5 = 0.25.7 ya con 3.0.0.
- **Banco único 3.0.0** (un `.pkmod`: texto de bolsa + disco GBSound + Gyarados Shinydex con iconos), r2 2.864.251.727 B sha `60a4994b…cd08` instalado. Firmado por Edu en pantalla: **T1, T2, T3 (♪), D1, D2 (las 2 versiones reales de «Pasa el canutito»), G3, N1, R = SÍ**; **G1/G2 (color Gyarados) = NO** (cabeza/corona/punta de cola otro tono, píxeles sin colorear, aletas grises). → color r3 `t_130cbd5b` → banco r3 `t_a8f6fa17`.
- **Shinydex**: piloto Gyarados (layout `route="slot"`, `root.rdb` 7.711/7.711) + iconos Pokodex (`0x00011c54.fdata`, 7.872/7.872) APTOS; método replicable APTO (`tools/modelos/shinificar.py` receta JSON + motor + PROTOCOLO-REPINTADO).
- **GBSound Mixtapes**: norte/6 criterios/plan en `C:/Proyectos/dev/pokopia-mods` (`P1-NORTE-MOD-DISCOS.md`, `SPEC-MOD-DISCOS-P2.md`, `PLAN-GBSOUND-MIXTAPES-P3.md`). H0 v2 APTO (disco nuevo, 2 pistas). En marcha: builder 1.0 (H2, GUI user-friendly tipo New Music Builder) `t_eac0e123`; H3 obtención (tesoros, wiki) `t_c4abc095`; H0 cierre (censo de atributos + bordes) `t_edf6ef56`.
- **Tercer demo (híbrido CR como apoyo de mod de código)**: medición `t_fb033b88` — nombre+icono del movimiento Camuflaje (Smeargle) y del menú Start (Blocitto).
- Kit: `shift_text_records` (nombres `#4919`), `doctor` con `bytes`, `compile_payload` con `data="payload"` y multi-root, `merge` que para en vez de perder secciones, **ZIP clásico de 32 bits** (Modtopia `mt_zip.c` no lee ZIP64; hasta 4 GiB), censo profundo 3.0.0 §6 (60,23 % de bytes con lector), estado de las 14 filas (`informes/t_b5319072/`).
- Docs vivos en `docs/` (6 tras retirar los 3 guiones sustituidos a `informes/guiones-sustituidos-19dic/`): `CENSO-3.0.0.md`, `GUION-BANCO-UNICO-3.0.0.md`, `MOD-FORMAT.md`, `PRUEBAS-DE-EDU.md`, `QUICKSTART.md`, `SPEC-ITEM-ROW.md`.

## Gates abiertos y en marcha

- **Edu**: OK al commit checkpoint (55 ficheros); OK al texto del protocolo automático de esqueletos del vault (`t_14fef9af`, bibliotecario espera); firma de G1/G2 cuando salga la ronda 3; elegir tercer demo tras `t_fb033b88`.
- En `worker`: `t_130cbd5b` (color Gyarados r3), `t_eac0e123` (builder), `t_fb033b88` (híbrido), `t_c4abc095` (H3), `t_edf6ef56` (H0 cierre). `t_a8f6fa17` (banco r3) en `todo` hasta el color.
- Vault: barrido y 5 esqueletos (baya-atania, camuflaje, cesped-de-prado, juego-en-conexion, menu-de-pintura) + isla-ensueno, APTOS sin commitear; 3 tarjetas old GBSound huérfanas siguen `blocked` (sin spec_id; no recrear).
- Deadline de Edu para publicar 1.0 con 3 demos: **domingo 27-dic** (hoy domingo 20).
