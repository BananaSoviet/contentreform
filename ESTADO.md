# ESTADO — ContentReForm

Se reescribe entero al cerrar cada sesión. Máximo 60 líneas. Un briefing es historia, no estado.
Cada cifra lleva su sello: [P: orden, fecha] medida · [NP: qué falta] no medida.

## Qué hay

- Repo `contentreform` (GitHub `BananaSoviet/contentreform`, `master`): port del kit de
  `pokopia-tools` `47f4144` + registro multi-base (2.0.1a y 3.0.0) con re-baseline a 3.0.0
  [P: `git log --oneline`, 18-dic]. HEAD tras t_d263c153.
- Base principal: **3.0.0** — dump `nup_dump/base/romfs` de Recompia (`LD_C0_R.BIN` 281.570.304 B,
  12.897 entradas) [P: 18-dic]. Base de compatibilidad: **2.0.1a** (`updates/655360/romfs`,
  12.298 entradas, `LD_C0_R.BIN` 247.317.504 B) [P: 18-dic].
- `pokopia/bases.py`: `BaseSpec` (huella + geometría) y selector `detect_romfs`/`detect_env`/
  `identify`/`match`; `DEFAULT = 3.0.0`. `tables.activate(nombre)` reconstruye `TABLES` y
  sincroniza `nombres`/`estructuras`; `tables.get()` solo lee la base activa.

## Qué funciona hoy

- Suite contra 3.0.0: **999 pasan / 54 saltan / 0 fallan** [P: 18-dic, `build/suite_300_final.txt`].
  Contra 2.0.1a: **995 / 58 / 0** [P: 18-dic, `build/suite_201a_final.txt`]. Los saltos de 3.0.0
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
- Fallos del port cerrados: enlaces de `docs/QUICKSTART.md`/`README.md`, `pkp.py` portado,
  `test_estado::test_tsv_real_del_repo` y `test_parche` saltan declarado (sus ficheros no viajan),
  `test_mod_doctor` usa el `pkp.py` portado [P: 18-dic].
- Nada demostrado aún de punta a punta en el juego con base 3.0.0. [NP: demo `EditData` y `pkp mod try`]

## Siguiente paso único

1. Ejemplo `EditData` (mod que edita una fila de `#1097` con `expect`) y ensayarlo con
   `pkp mod try`; después, release 3.0.0 con la firma del autor.

## Gates abiertos

- Publicar release: la primera release de la base 3.0.0 espera firma del autor.
- Repo viejo `pokopia-tools` (local): archivo en solo lectura.
