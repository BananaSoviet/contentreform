# Puente Camuflaje → pantalla de pintar en el código

**Veredicto:** el puente no se localiza en `main` 3.0.0 (md5 `daa7f2ed…`, sha256 `2e56e2bd…`): no hay referencia literal ni por hash a los kscl de itemcolor, a sus ids de escena ni a los FNV-1a de sus panes. Queda localizada la pila de pantallas del juego y una advertencia: `itemcolor` es una interfaz de teñido/patrón con lista de habilidades, no un diálogo de Smeargle.

## Medido (solo lectura del dump 3.0.0)
- `main` descomprimido con `tools/nso_dump.py` (md5, sha256, 42530304/11550660/2852128 OK).
- 568.034 refs ADRP+ADD/LDR resueltas sobre las 151.454 funciones (`nxrecomp.funcs`).
- kUiOwner (main+0x36e3ca8): 1.000 refs; de las 17 funciones que lo tocan y tienen 0x10f8, 16 hacen `ldr xN,[xN,#0x10f8]` (pila por jugador).
- **Gestor de pila `main+0xf4c8c0`** (x0=owner, x1=objeto; jugador por 0xb52398): si el objeto está en la pila lo quita y compacta (memmove 0x288c120), si no lo empuja al final (`f4ca64..f4ca74`), filtra clases 0xa9/0xde y despacha virtual +0x30/+0x38 por 0xf69a68. 100 llamadas directas (BL/B).
- **Itemcolor en main = 0** (literal LE en rodata/data y movz+movk en text): kscl 0x63fbda46/0xbaa3f21b/0xd0dd82e1, registros 0x3b6a4a42/0x8e97a64d/0xe38e17c7, `itemcolor`, y FNV-1a de `0200_prt_itemcolor_base` 0x38e86e51, `Win_…` 0xc658ddf8, `0200_prt_editing_pattern` 0xb43be9a0, `0300_base_skilllist` 0x45492abe, `0300_base_title_skilllist` 0x89a27def, `CL_0400_parts_btn_dyeing_0000` 0x3b4dae69, `CL_0000_parts_tab_caption` 0xe3d53353, `itemcolor_base` 0x49499bff.
- FNV-1a 32 = hash de panes del runtime (4/4 contra `pkp_layout.h`: Null_All→kNameFrame 32807288, Null_btn→kNameButton 155426747, CL_0000_parts_btn_common_triggerL/R→kNameHeaderL 2914723992 / R 3149610658).

## Descartes
- 0x208be13a (374 registros tipo 0x63336873, 11 pares): sólo varían el kscl (0x15be61ad) y un booleano (0xf3d15462); no lleva clase u16.
- 0x6d011726@34660 = 374 ids de escena, no indexado por clase: índice 0x65 (kClassTitle) da kscl 0x1c8c77f0, primer pane `0200_btn_inventory`.
- Blocitto/Recompia: 0 ficheros con `itemcolor`/pintura, sin hooks.

## Trampa a avisar
`0x63fbda46` (0x00184b41.fdata): `0200_prt_itemcolor_base`, `Win_…`, `0200_prt_editing_pattern`, `0300_base_skilllist`, `0300_base_title_skilllist`, `0000_key_1_*`; `0xbaa3f21b`: `CL_0400_parts_btn_dyeing_0000..4`; `0xd0dd82e1` (0x00176283.fdata): `item_1..item_8`, celdas `CL_0000_parts_list_item_cell_*`. Es teñido/patrón; no consta que sea la pantalla de Smeargle ni la de Camuflaje.

## Viabilidad del parche
- Abrirla exige su objeto (singleton de arranque, patrón `pkp_craft.cpp:10`) o su clase u16 (sólo visible en vivo en `*(screen+0x38)`).
- **Con el punto de enganche confirmado** (traza en partida sobre `main+0xf4c8c0` que registre caller, clase u16 y layout), el parche en Blocitto es un Feature/HookSet como craft search: ~1 h de hook y función puente (una llamada `BL` a la pantalla existente, sin registrar pantalla nueva si su objeto ya vive en arranque), ~0,5 h de build y prueba con save copiado, **total ~2 h**.
- **Si hay que registrar la pantalla o su clase** (tabla de clases u16 no barrida, más entrada de registro y prueba), sube a **~4–6 h**.
- Riesgo **alto** sin traza: abrirla con el objeto equivocado o fuera de su flujo (sin contexto de patrón) puede colgarla o cerrar el diálogo; con la traza baja a medio (llamada única, reversible apagando el hook). La traza cuesta ~1 h de partida y la decide Edu; no se lanza aquí.
- CR aporta ES `#5225`/`#5234`; icono sólo con overlay; `pkmod` sin `.fdata` (D-020).

## Reproducir
`PY=C:/Users/eduar/AppData/Local/Programs/Python/Python312/python.exe`; aquí: `p04_refs.py ~3 min`, `p09_query_refs.py 0x36e3ca8`, `p12_callers.py 0xf4c8c0`, `p13_ver_fn.py 0xf4c8c0`, `p15_hash_panes.py`, `p16_consts_main.py`, `p17_consts_ids.py`, `p14_kscl_itemcolor.py`. `sdk`/`subsdk0`/`rtld` no barridos; sin traza en vivo.
