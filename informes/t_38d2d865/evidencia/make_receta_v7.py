#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Receta v7 (ronda 4, t_38d2d865): cabeza+cola enteras al rojo del cuerpo (tambien
las aletas que en el normal son blanco/grls), boca/lengua conservadas; cuerpo igual."""
import json, sys

RUTA = sys.argv[1]
rec = json.load(open(RUTA, encoding="utf-8"))

cab = rec["regiones"][0]
assert cab["nombre"] == "cabeza"
cab["reglas"] = [
    {
        "tipo": "proyeccion",
        "nombre": "cabeza_y_cola_a_rojo_del_cuerpo",
        "extremos": [[52.0, 181.0, 233.0], [214.0, 217.0, 214.0]],
        "destino": [[233.0, 52.0, 58.0], [233.0, 52.0, 58.0]],
        "cuantizar": True,
        "umbral": 0.5,
    },
    {
        "tipo": "conservar",
        "nombre": "boca_lengua_original",
        "filtro": {"h_min": 330.0, "h_max": 25.0, "s_min": 0.25},
        "pisa": True,
    },
]

rec["objetivo"]["regla_de_serie"] = (
    "color del Pokemon normal -> color del shiny, texel a texel por region: en la region cabeza (atlas de cabeza, aletas y cola; g1t 0x68f55f96/0x255da9c0) "
    "TODO el atlas opaco (azul claro, azul oscuro, blanco y gris del normal) pasa al rojo del "
    "cuerpo (233,52,58; medido en textura 239,53,58), salvo boca y lengua que se conservan; en "
    "la region cuerpo el azul -> rojo, la crema del vientre queda intacta y los blancos frios "
    "(dientes) a blanco neutro; el mapa de sombreado queda neutro."
)
rec["objetivo"]["nota"] = (
    "H del destino = H del ancla azul (197.24) + 160 = 357.24. Ronda 4 (t_38d2d865) v7: la "
    "v6 dejaba blancas las aletas de cabeza/cola (en el atlas del normal son blanco/gris: "
    "aleta_mejilla, aleta_dorsal, mitad de aleta_cola) y en pantalla se leian grises ('la "
    "cabeza mitad gris, la corona no cambio, la cola gris'). Edu pide cabeza entera y cola al "
    "mismo rojo del cuerpo y cero zonas grises: en la region cabeza el blanco/gris tambien va "
    "al rojo del cuerpo. La crema del vientre y los dientes (region cuerpo) no se tocan."
)

mod = rec["mod"]
mod["descripcion"] = (
    "Piloto Shinydex 3.0.0 (ronda 4, v7): repinta Gyarados por COLOR del normal -> shiny, sin "
    "mapa anatomico: cabeza entera, cresta/corona, frillos, cuernos, bigotes, aletas dorsales y "
    "aleta caudal al mismo rojo del cuerpo (233,52,58); la crema del vientre y los dientes "
    "quedan intactos; boca y lengua originales se conservan; mapa de sombreado neutro "
    "(identidad). Solo 0x738d2a35.fdata; los iconos (0x00011c54.fdata, G3) no se tocan."
)
mod["comentario"] = [
    "Receta v7 (ronda 4, t_38d2d865): plantilla de serie por color, sin piezas.",
    "  cabeza (0x68f55f96/0x255da9c0): proyeccion cuantizada azul<->blanco/gris -> rojo(233,52,58)",
    "    en los DOS extremos: azul claro, azul oscuro (corona/cuernos), blanco y gris (aletas de",
    "    la cabeza, dorsales y cola) caen todos en el MISMO rojo del cuerpo; boca y lengua",
    "    originales conservadas por filtro de tono rojo (h 330..25, s>=0.25) con pisa.",
    "  cuerpo (0xfd33cf35/0xb99c195f): proyeccion cuantizada azul<->crema(228,215,126) ->",
    "    rojo<->crema; palidos S<=0.12 (dientes/labios) -> blanco neutro 252.",
    "  sombra (0xb25fcecf): mapa de sombreado a blanco = identidad (no tiñe).",
    "  v6 -> v7: en la v6 el atlas de cabeza mapeaba blanco/gris a blanco y las aletas de",
    "    cabeza/cola (blancas en el normal) seguian blancas: en pantalla, media cabeza y la",
    "    cola grises. Ahora el blanco/gris de esa region va al rojo del cuerpo. Evidencia:",
    "    auditoria texel a texel del atlas y render del g1m con los 4 materiales.",
    "  gates: azules_restantes=0, palidos_frios=0, familia_restante=0, diff_fuera<=1.0",
]
mod["why_mundo"] = (
    "bundle de personajes 3.0.0 con los 5 g1t DXT1 1024x1024 de Gyarados repintados por color "
    "del normal -> shiny (cabeza entera, cresta, frillos, cuernos, bigotes, aletas dorsales y "
    "cola al rojo del cuerpo 233,52,58; crema del vientre y dientes intactos; boca/lengua "
    "conservadas; mapa de sombreado blanco neutro); resto de entradas byte a byte del dump. "
    "Iconos fuera de esta ronda (G3 firmado)."
)

# regresion: se rellena tras construir (marcador)
rec["regresion"]["fdata_sha256"] = {k: "PENDIENTE" for k in rec["regresion"]["fdata_sha256"]}
for h in rec["regresion"]["g1t"]:
    rec["regresion"]["g1t"][h]["sha256_despues"] = "PENDIENTE"

with open(RUTA, "w", encoding="utf-8") as fh:
    json.dump(rec, fh, indent=1, ensure_ascii=False)
    fh.write("\n")
print("escrito", RUTA)
