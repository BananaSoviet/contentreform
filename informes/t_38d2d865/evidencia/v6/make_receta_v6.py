#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genera la receta v6 de Gyarados (ronda 4): regla por color del normal -> color del shiny.

Sin mapa anatomico, sin piezas, sin iconos (G3 firmado no se toca):
  cabeza (mat0, 0x68f55f96/0x255da9c0): azul->rojo(233,52,58), blanco/gris->blanco(252,252,252),
      boca/lengua originales (filtro de tono rojo) se conservan.
  cuerpo (mat1, 0xfd33cf35/0xb99c195f): azul->rojo(233,52,58), crema->crema(228,215,126),
      palidos (S<=0.12: dientes/labios blancos)->blanco neutro(252,252,252).
  sombra (0xb25fcecf): mapa de sombreado a blanco (identidad).
"""
import json, os, sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
RUTA = os.path.join(KIT, "tools", "modelos", "recetas", "gyarados.json")

with open(RUTA, encoding="utf-8") as fh:
    vieja = json.load(fh)

ROJO = [233.0, 52.0, 58.0]
BLANCO = [252.0, 252.0, 252.0]

rec = {
    "esquema": 1,
    "id": "gyarados",
    "especie": "Gyarados",
    "forma": 121,
    "cadena": vieja["cadena"],
    "objetivo": {
        "tono": 357.24,
        "regla_de_serie": "color del Pokemon normal -> color del shiny, texel a texel: "
                          "todo lo azul del normal (H 150..255, S>=0.12) pasa al rojo del cuerpo "
                          "(233,52,58; medido en textura 238.7,53.3,58.3); lo blanco/crema se queda "
                          "blanco/crema; boca y lengua originales se conservan; el mapa de "
                          "sombreado queda neutro.",
        "fuente_shiny": vieja["objetivo"]["fuente_shiny"],
        "fuente_normal": vieja["objetivo"]["fuente_normal"],
        "nota": "H del destino = H del ancla azul (197.24) + 160 = 357.24. Ronda 4 (t_38d2d865): "
                "se elimina el mapa anatomico de la v5; la receta es la plantilla de serie "
                "(pares de color del normal -> shiny) y se copia tal cual cambiando los RGB medidos "
                "y la cadena.",
    },
    "fdata_mundo": vieja["fdata_mundo"],
    "seleccion": vieja["seleccion"],
    "regiones": [
        {
            "nombre": "cabeza",
            "g1t": ["0x68f55f96", "0x255da9c0"],
            "materiales": {"0": ["0x68f55f96", "0x255da9c0"],
                           "1": ["0xfd33cf35", "0xb99c195f"]},
            "reglas": [
                {
                    "tipo": "proyeccion",
                    "nombre": "albedo_azul_rojo_blanco",
                    "extremos": [[52.0, 181.0, 233.0], [214.0, 217.0, 214.0]],
                    "destino": [ROJO, BLANCO],
                    "cuantizar": True,
                    "umbral": 0.5,
                },
                {
                    "tipo": "conservar",
                    "nombre": "boca_lengua_original",
                    "filtro": {"h_min": 330.0, "h_max": 25.0, "s_min": 0.25},
                    "pisa": True,
                },
            ],
        },
        {
            "nombre": "cuerpo",
            "g1t": ["0xfd33cf35", "0xb99c195f"],
            "materiales": {"1": ["0xfd33cf35", "0xb99c195f"]},
            "reglas": [
                {
                    "tipo": "proyeccion",
                    "nombre": "albedo_azul_rojo_crema",
                    "extremos": [[52.0, 181.0, 233.0], [228.0, 215.0, 126.0]],
                    "destino": [ROJO, [228.0, 215.0, 126.0]],
                    "cuantizar": True,
                    "umbral": 0.5,
                },
                {
                    "tipo": "escala",
                    "nombre": "blancos_neutros",
                    "par": [BLANCO, BLANCO],
                    "v_min": 0.5,
                    "v_max": 0.95,
                    "filtro": {"s_max": 0.12},
                    "pisa": True,
                },
            ],
        },
        {
            "nombre": "sombra",
            "g1t": ["0xb25fcecf"],
            "reglas": [
                {"tipo": "solido", "nombre": "sombra_neutra", "destino": [255.0, 255.0, 255.0]},
            ],
        },
    ],
    "validacion": vieja["validacion"],
    "mod": {
        "id": "shinydex-gyarados",
        "version": "0.1.0",
        "nombre": "Shinydex piloto: Gyarados",
        "cabecera": vieja["mod"]["cabecera"],
        "etiqueta_iconos": "regla anterior (G3 firmado, no se toca en ronda 4)",
        "descripcion": "Piloto Shinydex 3.0.0 (ronda 4): repinta Gyarados por COLOR del normal -> "
                       "shiny, sin mapa anatomico: todo lo azul del normal (cabeza, cresta/frillo, "
                       "espigas, cola, bigotes) pasa al rojo del cuerpo (233,52,58); blanco de "
                       "aletas/dientes y crema del vientre quedan blanco/crema; boca y lengua "
                       "originales se conservan; mapa de sombreado neutro (identidad). Solo "
                       "0x738d2a35.fdata; los iconos (0x00011c54.fdata, G3) no se tocan.",
        "comentario": [
            "Receta v6 (ronda 4, t_38d2d865): plantilla de serie por color, sin piezas.",
            "  cabeza (0x68f55f96/0x255da9c0): proyeccion cuantizada azul(52,181,233)<->blanco",
            "    (214,217,214) -> rojo(233,52,58)<->blanco(252,252,252), umbral 0.5 (azul claro y",
            "    azul oscuro -> rojo; blanco y gris -> blanco); boca/lengua originales conservadas",
            "    por filtro de tono rojo (h 330..25, s>=0.25), que pisa al final.",
            "  cuerpo (0xfd33cf35/0xb99c195f): proyeccion cuantizada azul<->crema(228,215,126) ->",
            "    rojo<->crema; palidos S<=0.12 (dientes/labios blancos) -> blanco neutro 252.",
            "  sombra (0xb25fcecf): mapa de sombreado a blanco = identidad (no tiñe).",
            "  causa v5: el mapa anatomico pintaba blanco el frillo, las espigas y la aleta de cola",
            "    (que en el normal son AZULES) y rojo oscuro la corona; en pantalla salian gris y",
            "    marron. Aqui manda el color original: azul -> rojo, sin piezas.",
            "  gates: azules_restantes=0, palidos_frios=0, familia_restante=0, diff_fuera<=1.0",
        ],
        "why_mundo": "bundle de personajes 3.0.0 con los 5 g1t DXT1 1024x1024 de Gyarados repintados "
                     "por color del normal -> shiny (cabeza, cresta/frillo, espigas, cola y bigotes "
                     "al rojo del cuerpo 233,52,58; blanco de aletas y dientes y crema del vientre "
                     "intactos; boca/lengua conservadas; mapa de sombreado blanco neutro); resto de "
                     "entradas byte a byte del dump. Iconos fuera de esta ronda (G3 firmado).",
    },
}

with open(RUTA, "w", encoding="utf-8", newline="\n") as fh:
    json.dump(rec, fh, indent=1, ensure_ascii=False)
    fh.write("\n")
print("escrita", RUTA, os.path.getsize(RUTA), "B")
