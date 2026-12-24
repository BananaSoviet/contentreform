#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prueba de generalizacion del metodo (t_38d2d865): Lapras (forma 28) con la
misma receta declarativa por color. NO se empaqueta ni se firma: solo `analizar`
y PNG de la textura resultante. Fuente del shiny: PokeAPI official-artwork
shiny/131.png (descargado 2026-12-21), violeta dominante H=272.6 S=0.42 V=0.83
RGB [172.5,126.3,211.6].
"""
import json, os

KIT = r"C:/Proyectos/dev/contentreform-kit"
RUTA = os.path.join(KIT, "tools", "modelos", "recetas", "lapras.json")

rec = {
    "esquema": 1,
    "id": "lapras",
    "especie": "Lapras",
    "forma": 28,
    "cadena": {"paquete": "PM00131_RAPURASU_00_00", "modelo_oid": "0xae2da01c",
               "g1m": "0xc19f427a", "ktid": "0xbfd39b41"},
    "objetivo": {
        "tono": 272.6,
        "fuente_shiny": "PokeAPI/sprites official-artwork shiny/131.png "
                        "(https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/shiny/131.png), "
                        "descargado y medido el 2026-12-21: 34.506 px violeta de 69.565 opacos, RGB medio [172.5,126.3,211.6], "
                        "H=272.6, S=0.42, V=0.83.",
        "fuente_normal": "Textura del dump (medir --form 28, 2026-12-21): clase dominante azul [93.0,180.9,229.9] "
                         "H=201.5 S=0.60 V=0.90 (59,3 %) y crema [239.0,233.0,156.0] H=55.6 S=0.35 V=0.94 (31,2 %).",
        "nota": "Misma plantilla que Gyarados (ronda 4): region principal azul<->crema -> violeta<->crema; "
                "boca/lengua originales conservadas por filtro de tono; segundo albedo azul puro -> violeta. "
                "Prueba de generalizacion sin firmar (no se construye .pkmod).",
    },
    "seleccion": {"formato": "dxt1", "ancho": 1024, "alto": 1024},
    "regiones": [
        {
            "nombre": "cuerpo",
            "g1t": ["0xc7319021", "0x40e258b7"],
            "reglas": [
                {"tipo": "proyeccion", "nombre": "albedo_azul_violeta_crema",
                 "extremos": [[93.0, 180.9, 229.9], [239.0, 233.0, 156.0]],
                 "destino": [[172.5, 126.3, 211.6], [239.0, 233.0, 156.0]],
                 "cuantizar": True, "umbral": 0.5},
                {"tipo": "conservar", "nombre": "boca_lengua_original",
                 "filtro": {"h_min": 330.0, "h_max": 25.0, "s_min": 0.25}, "pisa": True},
            ],
        },
        {
            "nombre": "azul_puro",
            "g1t": ["0x84057649"],
            "reglas": [
                {"tipo": "proyeccion", "nombre": "azul_puro_violeta",
                 "extremos": [[8.0, 79.2, 251.8], [8.0, 93.7, 248.5]],
                 "destino": [[172.5, 126.3, 211.6], [172.5, 126.3, 211.6]]},
            ],
        },
    ],
    "validacion": {"diff_fuera_visible_max": 96, "diff_fuera_medio_max": 1.0,
                   "familia_restante_max": 0, "azules_restantes_max": 0,
                   "palidos_frios_max": 0, "alfa_transparentes_pintados_max": 0,
                   "solapes_max": 0, "pixeles_repintados_min": 1, "sin_clasificar_max": 0},
    "mod": {"id": "shinydex-lapras", "version": "0.1.0", "nombre": "Shinydex prueba: Lapras",
            "descripcion": "Prueba de generalizacion de la plantilla de color (sin firmar)."},
}

with open(RUTA, "w", encoding="utf-8", newline="\n") as fh:
    json.dump(rec, fh, indent=1, ensure_ascii=False)
    fh.write("\n")
print("escrita", RUTA, os.path.getsize(RUTA), "B")
