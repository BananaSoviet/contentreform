# ESTADO — ContentReForm

Se reescribe entero al cerrar cada sesión. Máximo 60 líneas. Un briefing es historia, no estado.
Cada cifra lleva su sello: [P: orden, fecha] medida · [NP: qué falta] no medida.

## Qué hay

- Repo `contentreform` (GitHub `BananaSoviet/contentreform`, `master`): port del kit de
  `pokopia-tools` `47f4144` + registro multi-base (2.0.1a y 3.0.0) con re-baseline a 3.0.0
  [P: `git log --oneline`, 18-dic]. HEAD tras t_89109161.
- Base principal: **3.0.0** — dump `nup_dump/base/romfs` de Recompia (`LD_C0_R.BIN` 281.570.304 B,
  12.897 entradas) [P: 18-dic]. Base de compatibilidad: **2.0.1a** (`updates/655360/romfs`,
  12.298 entradas, `LD_C0_R.BIN` 247.317.504 B) [P: 18-dic].
- `pokopia/bases.py`: `BaseSpec` (huella + geometría) y selector `detect_romfs`/`detect_env`/
  `identify`/`match`; `DEFAULT = 3.0.0`. `tables.activate(nombre)` reconstruye `TABLES` y
  sincroniza `nombres`/`estructuras`; `tables.get()` solo lee la base activa.
- `pkp mod try <carpeta|.pkmod> [--recompia <ruta>] [--seco]`: valida (`pkp mod validate`),
  compila (`pkp mod compile`; el paquete declara `game = ["3.0.0"]` si la base es 3.0.0), pasa
  `doctor` y deja el `.pkmod` en `<recompia>/mods/` + `mods/modtopia.toml` (`order`, `disabled`).
  Recompia no lee `DM_ROMFS_OVERLAY` (0 coincidencias en sus binarios de 0.25.5): su overlay es
  `mods/` [P: 18-dic, `pokopia/mod/recompia.py`]. `pkp mod uninstall <id> --recompia <ruta>`
  lo retira a `mods/_retirados/`.

## Qué funciona hoy

- Suite contra 3.0.0: **1004 pasan / 54 saltan / 0 fallan** [P: 18-dic, `build/suite_300_try.txt`].
  Contra 2.0.1a: **999 / 59 / 0** [P: 18-dic, `build/suite_201a_try.txt`]. Los saltos de 3.0.0
  son el catálogo de objetos (no identificado) y los de 2.0.1a los ejemplos re-baselinizados a 3.0.0.
- Geometría 3.0.0: items `#1097` 6.000×56 (2.0.1a `#983` 4.600×68, = 3.0.0 + 12 B en +44..+55);
  textos `#4905–#4922` 4.000×32, pools 128.064/128.070; piezas `#44` 4.096×84 (+5 B nuevos en
  +38..+42, semántica desconocida); `#45–#48` equivalentes a `#41–#44`; nuevas `#40–#43`
  (256×4, 32×16, 256×4, 64×4; semántica desconocida) [P: 18-dic].
- Catálogo de objetos 3.0.0: **no identificado** (el IDOK de `0x2943e4da.fdata` trae 63 nombres PC
  sin hashes; barrido de `.fdata`/`.file` 10 kB–3 MB sin tramos) → `catalog.load()` falla claro y
  los tests del catálogo real se saltan declarado [P: 18-dic]. [NP: dónde vive el diccionario]
- Campos demostrados: solo `nameIndex` u16 en +34 de la fila de items; detalle y escritura en
  `docs/SPEC-ITEM-ROW.md`. Lo demás de la fila es desconocido y no se nombra.
- Ejemplo `EditData`: `ejemplos/editdata-nombre-es/mod.toml` — `#1097` fila 63 `+34` u16
  `2281 -> 2963` (id de texto 2966) + `#4919` id 2966 slots 0/2/3/5 `"Baya de prueba"` /
  `"Bayas de prueba"`, sobre bloque vacío `e3b0c442…` [P: 18-dic]. Validado 0 errores, 0 avisos;
  `mod apply --dry-run` OK (2 bytes + 4 slots, `#4919` 356.232 -> 356.290 B).
- Instalado en Recompia 0.25.5: `mods/editdata-nombre-es-0.1.0.pkmod` (150.271.465 B, sha256
  `f672e473d84e…`, `game = ["3.0.0"]`, `compiled_payload = true`) + `mods/modtopia.toml`
  (`order = ["editdata-nombre-es"]`); `pkp.ini` intacto (sha256 `2f3a7853…`; copia en
  `build/backups-recompia/20261218/pkp.ini`) [P: 18-dic]. Segunda ejecución: `(ya estaba)`.
- Nada demostrado aún de punta a punta en el juego con base 3.0.0. [NP: abrir Recompia 0.25.5 y ver
  «Baya de prueba» en la bolsa, hueco 0; la instalación no tiene `pkp.exe` ni `shader_cache` aún]

## Siguiente paso único

1. Edu: `Set up` en Recompia 0.25.5 y mirar la bolsa (guion `docs/GUION-BANCO-EDITDATA-3.0.0.md`);
   después, release 3.0.0 con la firma del autor.

## Gates abiertos

- Publicar release: la primera release de la base 3.0.0 espera firma del autor.
- Repo viejo `pokopia-tools` (local): archivo en solo lectura.
