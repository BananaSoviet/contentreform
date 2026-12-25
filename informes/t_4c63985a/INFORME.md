# t_4c63985a · Gyarados rojo — un material (mat1) para las 6 submallas

## Construido (`evidencia/pack*.out`)
- **A (pedida)** `build/pkmod/shinydex-gyarados-mat1-0.1.0.pkmod` — 711.982.788 B — sha256 `e3a099319cf0388f23cd0af7f75b26e3144cbcf52e42d8b3d32f7c76b92b60ed` (2 empaquetados, mismo sha). Payload `0x738d2a35.fdata` 719.767.549 B sha256 `95968263…`.
- **B (alternativa medida, no pedida)** `build/pkmod/shinydex-gyarados-mat1b-0.1.0.pkmod` — 711.982.734 B — sha256 `b02117a357f9ac7447af05d65fbf241fc6af11f3bb26a16b57eac6f0cc166c21` (2 empaquetados, mismo sha). Payload sha256 `5dae6286…`.

## g1m 0x709613eb (352.200 → 352.212 B; b070bd2e… → bea89017… (A) / d4869bd3… (B))
- A: MATERIALS mat0 76 B (5 tex, sin DIRT) → copia literal de mat1 88 B (6 tex, con DIRT), sección 352→364 B, mat1/2/3 intactos; SUBMESH sub0/sub2 `(shaderParamIndex, materialIndex)` (0,0)→(1,1), sub3/sub4 siguen (2,2)/(3,3). Solo 7 campos escalares + el bloque; geometría (v=4349, idx=19146, tris=6382), SHADER_PARAMS, atributos y buffers idénticos (`entrada_y_diff.out`).
- B: mat0 = bloque de mat1 con los ids de albedo de mat0 → `[0,10,8,9,1,2]` (COLOR 0x68f55f96 y type19 0x255da9c0 de cabeza; SHADING 10, NORMAL 8, DIRT 9 de mat1); sub0/sub2 siguen (0,0).

## Verificado en frío (`validaciones*.txt`, `verificar_frio.out`)
- A y B: `pkp mod validate` (carpeta y .pkmod) OK 0 errores/0 avisos; `mod apply --dry-run` OK, sin parches; `mod try --seco` OK, instalaría en `mods/` sin escribir.
- Aplicado a copia del dump: md5 8a939757… → 32e449a2… (A) / 8d257fb3… (B); roundtrip repack byte a byte idéntico; del dump solo difieren 6 de 7.711 entradas (g1m + 5 g1t del v7), 0 bytes fuera de sus ranuras; dump sigue `d7103a51…`.

## Predicción para la captura — corregida por medición (`prediccion.out`)
- Tarjeta esperaba corona/aletas/cola «al rojo claro». Medido: reasignar sub0/sub2 a mat1 cambia también el atlas (UV de 0x68f55f96 leen 0xfd33cf35): corona 50,1 rojo/49,9 crema, frillo 46,1/39,0 (+14,9 blanco), aleta_cola 39,4 rojo/60,6 crema, espigas 52,1/45,7, aleta_dorsal 64,8/35,2, aleta_mejilla 72,5/27,5, mandíbulas 27,9 rojo/70,7 crema, boca_fondo 74,9 rojo/14,8 crema/10,3 blanco. **A no da «todo rojo»: da rojo con parches crema y cambia la boca.**
- **A en pantalla**: parches CLAROS (crema 230,215,123 / rojo ≈(216–240,48,48), no (144,0,0)/(120,0,0) ni oscuros) → el oscuro venía del material de mat0; si sale OSCURO → causa en COLOR de vértice, normales o shader: se para.
- **B en pantalla**: piezas de cabeza siguen 100 % rojas del v7 (corona, espigas, aletas; mandíbulas granate, boca coral) con SHADING/DIRT/NORMAL de mat1; sale claro → causa = material; sale oscuro → el bloque MATERIALS no basta (shader 0 por otro lado, COLOR o normales).
- Límites: receta v7, dump, save y docs públicas intactos; sin instalar ni lanzar; sin push. Método, comandos y reproducción: `DETALLE.md`.
