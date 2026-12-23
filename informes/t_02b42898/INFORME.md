# t_02b42898 — Semántica de la fila de objetos `#1097` (II)

Dump 3.0.0 en solo lectura (`C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`,
`#1097` = 6.000 × 56 B). Sondas en `sondas/`, salidas en `evidencia/`. `build/romfs201a.txt`
apuntaba a un dump movido: `sondas/base.py` resuelve R2 probando candidatos
(`C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs`).
## Cerrado con nombre (4 campos nuevos `verified`)

1. **`+8` `tradeValue`** — escalera 0,1,10,20,25,30,50,100,200,300,400,500,1000,2000;
   contra `Trade Value Standard` de 142 fichas de Serebii: **124/136 iguales (91,2 %)**
   (`evidencia/trade_value_muestra.tsv`); 12 discrepancias (7 muros, 2 ensaladas, 1 reliquia).
2. **`+32` `bagSortOrder`** — orden de la bolsa: lista de Bulbapedia («as they are ordered
   when the player holds to sort their bag»); ordenando por `+32` los 1.590 objetos con
   `+32 != 9.999` → **98,31 % pares concordantes** (1.263.255 pares, 58 inversiones
   consecutivas; azar 50 %; con `+16` da 57,60 %). 9.999 = sin orden (310 vivas). Único
   campo que cambia en masa entre bases (2.353/3.675), como una renumeración.
3. **`+38` `bagPocket`** — bolsillo: 4 Furniture, 5 Buildings, 7 Accessories, 8 Blocks,
   10 Nature, 11 Misc./Other, 13 Utilities, 14 Kits, 15 Food, 16 Materials, 17 Key Items,
   19 Outdoor (91,3–100 % con la sección de Serebii; 7 de 11 al 100 %); 6/11 mezclan
   Other/Misc./Lost Relics; 12 = 1 fila; 18 = fila secundaria (1.007, casi todas `+32 = 9.999`);
   0 = 1.822 vacías + 101 vivas.
4. **`+18` `nameGroupHead`** — cabeza (menor `+16`) del grupo de filas con el **mismo
   `nameIndex`**: 145 filas / 30 grupos (28×5, 1×3, 1×2); 145/145 en rango, 30/30 `nameIndex`
   idéntico, 30/30 autocabeza, 0/30 comparte `familyHead` (`+26` = semilla↔planta, `+18` =
   filas homónimas: particiones distintas).
## Negativos medidos (sigue `desconocido`)

- `+16`: 2.162 valores, no único, **estable entre bases (3.675/3.675)** con el mismo
  `nameIndex`, consecutivo por grupo de nombre. `+30` (33 valores, constante por grupo
  homónimo) no coincide con el Tag de las wikis. `+46` = dos bytes (bajo 1..15 / alto 1..8);
  `+52` = máscara de bits altos.
- **Barrido de 5.165 tablas** (`scan_run2.py`, todas las `records` de 3.0.0 de 20..20000
  filas): ninguna columna u16 reproduce `+8,+16,+20,+22,+24,+28,+30,+36,+40,+44,+46,+52`
  (mejor tasa 0,50 en conjuntos densos solapados; `evidencia/barrido_tablas.txt`).
- PokoHex `item_menuicon.bin` / `text_item_es.txt` no explican `+16` ni `+32`.
## Cierre de la fila de 56 B

- **14 B con nombre verificado**: `+8, +12, +18, +26, +32, +34, +38, +39`.
- **17 B ceros medidos**: `0..7, 10, 11, 14, 15, 25, 29, 49, 50, 55`.
- **25 B sin nombre**: `+16, +20, +22, +24, +28, +30, +36, +40, +42, +43, +44, +46, +47,
  +48, +51, +52, +53, +54` (+ bytes altos de `u16+46`/`u16+52`).
- Hueco para `add`/`copy`: `+16` (identidad de serie), `+30`+`+20/+24/+28`, `+46/+52/+54`;
  copiar una fila duplica identidad y máscara.
## Cambios y verificación

- `docs/SPEC-ITEM-ROW.md` (4 campos nuevos, fuentes externas, estado y hueco);
  `pokopia/tables/registry.py` (`FieldSpec` de 8 campos en 3.0.0 y 5 en 2.0.1a);
  `tests/test_bases.py` (listas por base).
- `/c/Users/eduar/.local/bin/python3.11 run-tests.py -q` → **4 failed, 1228 passed,
  136 skipped** en 103,3 s (`evidencia/suite.txt`; los 4 fallos son los previos ajenos).
- Límites: wikis de terceros (época 2.0.1a); 12 discrepancias de `+8`; `+30, +16, +46, +52, +54` sin semántica.