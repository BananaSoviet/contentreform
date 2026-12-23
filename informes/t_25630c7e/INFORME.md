# t_25630c7e — Semántica de `#537`, `#69` y `#1227` (3.0.0) con contraste 2.0.1a
23-dic-2026. Solo lectura de los dos dumps y del save 3.0.0. Evidencia literal:
`evidencia/sonda01.txt`…`sonda06_binario.txt` y `evidencia/tests.txt` (sondas en
`sondas/`, carga común `comun.py`). Spec: `docs/SPEC-DISCOS.md`. Registro:
`pokopia/tables/registry.py` (`#537/#23/#69/#1227` y análogos 2.0.1a
`#486/#64/#1107`). Pruebas nuevas: `tests/test_discos_specs.py`.
## Resultado
- **`#537` (#486) — fila de disco**, índice `#1097.+39` (58/58 discos).
  [P] 24 B = listas `A/B/C` de 3 `u16` (versiones) + cola 6 B. Los 9 `u16` son
  filas de `#23` (**verified**): 318 referencias de disco, 318 distintas, todas
  en 300..618 y con `cue_id` distinto; 0 problemas de forma en 60 filas no
  nulas (58 discos + no discos 50/51). [P] `#486` 2.0.1a = 3 `u16` + cola y
  coincide con lista `B` + cola de `#537` en 196/201 (faltan 70–74). [P] `A/B/C`
  nunca comparten fila; 106/106 versiones dan 3 `cue_id` distintos; dur/bucle
  iguales en 104/106 (excepción ord 17). Flags `#23`: A y C `0xB00`×106; B
  `0x100`×83/`0xA00`×15/`0xB00`×8. [NP] Semántica de la cola `k` (1..4, constante
  por disco) y qué lista usa el juego en cada contexto.
- **`#69` (#64) — celdas de disco por grupo (auxiliar).** [P] 512×12 B: 288
  celdas con item (58 discos distintos, todos `#1097` con `+20==48`, 0
  huérfanos) + 223 vacías + fila 0; `#64`: 278 celdas, 53 discos. `item`
  **verified**; `grupo` **inference**: `0x0100/0200/0300/0400/0C00`=43 base,
  `0x0500`=10 del Pase, `0x1100`=58, `0x0009`=5 nuevos (bytes `09 00`),
  `0x0A00`=vacías. 3764 es el único con `a=12, b=3764` (6 celdas). [P] `a..e`
  medidos (`a` 1/12; `b` 0xFFFF/3764; `c` 0xFFFF en 512; `d` 10/0; `e` 0):
  **unknown**. Consumidor **NO LOCALIZADO** (H3 §3.3); `grupo`↔zona es [H].
- **`#1227` (#1107) — reward sets que lee `Drops::Roll`.** [P] Relectura propia
  (`sonda06_binario.txt`): `Drops::Roll @0x823b38`; vtable `0x340fd20`, `+0x48`
  →`mov w0,#0x4cb` (1227); `flags` en byte `+0x18`; `rand(1..10000)` (`0x2710`);
  `tbnz` bit 0 → rama sustractiva o independiente por slot; pesos `+8..+0xe`,
  items `+0x10..+0x16` con `&0x1fff` y rechazo fuera de `1..0x176f`, count
  `+0..+6` a `strb`. [P] Predicción en 5.500 filas: flags sólo 0/1 (5.231/269);
  flags=0 suma de pesos ≤10.000 (5.231/5.231); flags=1 cada peso ≤10.000
  (269/269); items 2..4797 (857 distintos), todos en `#1097`; 70 sets de disco
  = 58/58 discos (`count=1, weight=10000, flags=0`). [P] 1.038 filas con
  contenido (1.037 con item); 3 filas peso>0 e item=0 (3503, 4534, 5048) y 1
  count=0 e item>0 (103), documentadas. [P] `#1107`: 5.437/5.500 filas
  idénticas, 63 distintas (61 sólo 3.0.0, 2 con item distinto), 65 sets de
  disco = 53/53 discos. [NP] Ejecución del reparto en partida.
- **Save 3.0.0** (`…/save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN`,
  solo lectura): 114/130 huecos, 110 ids distintos; **4 discos** (3751, 3760,
  3764, 3768, cantidad 1); los 4 en `#69` y `#1227`.
## % de bytes con nombre semántico (3.0.0)
| tabla | con nombre | % | ceros medidos | desconocidos |
|---|---|---|---|---|
| `#537` | 18 B (9 `u16` verified) | **75,0 %** | — | 6 B (cola) |
| `#23` | 12 B (4 campos inference) | **100 %** | — | — |
| `#69` | 4 B (`item` verified + `grupo` inference) | **33,3 %** | 1 B (`e`) | 7 B (`a,b,c,d`) |
| `#1227` | 25 B (24 arrays + `flags`, verified) | **89,3 %** | 3 B (+25..+27) | — |
## Pruebas
`run-tests.py` completo: **1.233 passed, 136 skipped, 4 failed**; los 4 ajenos
conocidos (`test_check_contenido_juego`, 2× `test_check_repo`,
`test_paridad_k_editarea`). Se instalaron en `.venv` `numpy` y `pillow` para
recolectar `tests/test_paridad_l_integracion.py` (de otra tarjeta en curso).

```
refs de discos a #23: 318 ; distintas: 318 ; en 300..618: 318/318 ; cue_id != 0: 318/318
flags=0: 5231 filas, suma weights <=10000: 5231 ; max suma=10000
sets con disco: 70 ; discos distintos: 58/58 ; ausentes: []
4 failed, 1233 passed, 136 skipped in 95.27s (0:01:35)
```
