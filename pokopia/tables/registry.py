"""Geometria declarada de las tablas conocidas del contenedor.

Solo metadatos de formato: cuanto mide el header, cual es el stride de fila,
cuantas filas hay y donde empieza la zona de texto. **Ninguna semantica de
contenido**: los campos se nombran por lo que la spec demuestra (`nameIndex` es
el u16 de +34 de `#983`, con `id = nameIndex + 3`), o no se nombran.

Cada tabla lleva `confidence`:
  verified   medido y contrastado con una spec del repo
  inference  geometria medida, semantica sin demostrar
"""

from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass, field, replace

from . import censo300

#: Prefijo de `source` de las 5.134 specs generadas del censo 3.0.0 (textpool +
#: records64): `cli.cmd_info` las resume en una linea por familia y los tests
#: las distinguen por este prefijo.
CENSO300_SOURCE = "censo 3.0.0"
_NOTA_TEXTPOOL = ("censo 3.0.0: 64 + 8*count + pool contiguo; idioma [NP] "
                  "(bloque sin evidencia de guion); destino [NP]; sin campos "
                  "nombrados")
_NOTA_TEXTPOOL_IDIOMA = ("censo 3.0.0: 64 + 8*count + pool contiguo; idioma "
                         "del bloque de 9 alineado (informes/t_a7defe12); "
                         "destino [NP]; sin campos nombrados")
_NOTA_RECORDS64 = "censo 3.0.0: 64 + count*stride; sin campos nombrados"
_NOTA_RECORDS64_COLA = ("censo 3.0.0: 64 + count*stride + 4 B de cola a cero; "
                        "sin campos nombrados")
_FUENTE_TEXTPOOL = ("censo 3.0.0: textpool.es_tabla, 0 problemas de validar "
                    "(docs/CENSO-3.0.0.md §6.3; tools/gen_censo300_specs.py)")
_FUENTE_RECORDS64 = ("censo 3.0.0: tamano exacto 64 + count*stride (o +4 de "
                     "cola), version@+4 (docs/CENSO-3.0.0.md §6.3; "
                     "tools/gen_censo300_specs.py)")


@dataclass(frozen=True)
class FieldSpec:
    offset: int
    type: str
    name: str
    note: str = ""
    confidence: str = "verified"


@dataclass(frozen=True)
class TableSpec:
    index: int
    kind: str                     # "records" | "text" | "textpool"
    header: int
    stride: int
    count: int
    count_field: int = 0
    version_field: int = 4
    version: int | None = None
    pool_start: int | None = None
    language: str | None = None
    fields: tuple[FieldSpec, ...] = ()
    confidence: str = "verified"
    source: str = ""
    note: str = ""

    # -- geometria -------------------------------------------------------
    def row_offset(self, row: int) -> int:
        """Posicion absoluta del primer byte de la fila dentro del payload."""
        if not 0 <= row < self.count:
            raise IndexError("fila %d fuera de rango (0..%d) de la tabla #%d"
                             % (row, self.count - 1, self.index))
        return self.header + row * self.stride

    @property
    def records_end(self) -> int:
        return self.header + self.count * self.stride


def _records(index: int, stride: int, count: int, *, version=None,
             fields=(), confidence="inference", note="",
             source="docs/ARQUITECTURA-KIT.md §3") -> TableSpec:
    return TableSpec(index=index, kind="records", header=64, stride=stride,
                     count=count, version=version, fields=fields,
                     confidence=confidence, source=source, note=note)


NAMES_LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")

#: Bloques de 9 tablas `textpool` cuyo contenido y referente estan demostrados
#: (`docs/CENSO-3.0.0.md` §4.6; medicion en `informes/t_6f7eefdb`). Cada
#: entrada es `inicio -> (que es, tabla que indexa las filas o None, evidencia)`.
#: `ref` = fila de la tabla con el mismo `count`; None = referente [NP].
#: Es ficha del censo: no son campos de `TableSpec` ni los lee el kit.
BLOQUES_TEXTPOOL: dict[int, tuple[str, str | None, str]] = {
    2412: ("descripciones de peticiones (1201; ES #2417, 614 con texto)", "#70",
           "fila; 614 = raices de #70 (609/614; J=0,984); informes/t_43d3305e"),
    2421: ("titulos de peticiones (1201; ES #2426, 686)", "#70",
           "fila; 686 = filas con id propio (681/686; J=0,986); informes/t_43d3305e"),
    4806: ("descripciones de habitat (501; ES #4811, 277)", None,
           "informes/t_43d3305e §1.4; nombres en #4797-#4805 (6 slots)"),
    5211: ("nombres de especie (1024; ES #5216, 402)", "#1654",
           "fila = id de especie (fila 466); informes/t_43d3305e §1.3"),
    5220: ("nombres de movimiento (61; ES #5225, 11)", "#1187",
           "fila = id de movimiento (fila 6); informes/t_e9df3c44"),
    5229: ("descripciones de movimiento (61; ES #5234, 8)", "#1187",
           "fila = id de movimiento; informes/t_e9df3c44"),
    5355: ("nombres de especialidad (64; ES #5360, 34)", None,
           "fila = id de especialidad (21 = pintar); informes/t_e9df3c44"),
    5409: ("mensajes de pintura y Camuflaje (354; ES #5414, 290)", None,
           "informes/t_e9df3c44 §1"),
    5454: ("cuerpo de la ayuda (501; ES #5459, 220)", None,
           "informes/t_43d3305e §1.4"),
    5463: ("titulos de la ayuda (501; ES #5468, 245)", None,
           "informes/t_43d3305e §1.4"),
    3105: ("dialogo Story_Event053 (69; ES #3110, 42 con texto)", "#1706",
           "fila; fila 1 de #1706 = ids 3105..3113; informes/t_ffcf9966"),
    3114: ("dialogo Story_Event054 (68; ES #3119, 30 con texto)", "#1706",
           "fila; fila 2 de #1706 = ids 3114..3122; informes/t_ffcf9966"),
    3123: ("dialogo Story_Event055 (92; ES #3128, 39 con texto)", "#1706",
           "fila; fila 3 de #1706 = ids 3123..3131; informes/t_ffcf9966"),
}

#: Tabla de guion paralela a un bloque de 9: `inicio -> (tabla, J, offset)`.
#: La tabla es de 16 B/fila, version 0, de la serie #1378-#1573 (su u16 +4 =
#: tabla - 1378 en el 100 % de las filas, 187 tablas) y su fila i corresponde a
#: la fila i del bloque (mismo count; J = Jaccard entre filas con byte +offset
#: no nulo y filas con texto ES, 0,85-1,00). NO es un mapa id -> fila: ningun
#: campo u16/u32 tiene por valores el conjunto de filas con texto y ninguno
#: lleva el id del bloque (docs/CENSO-3.0.0.md §4.6, informes/t_ffcf9966).
#: Solo pares con un unico maximo y J real > max barajado (200 permutaciones);
#: fuera 3456, 3519 y 4959 (varias tablas empatadas) y 3528 (#1487, count 14
#: con las 14 filas con texto: la mascara no discrimina).
GUION_PARALELO_TEXTPOOL: dict[int, tuple[int, float, int]] = {
    2565: (1380, 0.910, 0),
    2574: (1381, 0.855, 0),
    2592: (1383, 0.864, 0),
    2646: (1389, 0.865, 0),
    2655: (1390, 0.854, 0),
    2664: (1391, 0.875, 0),
    2682: (1393, 0.940, 0),
    2691: (1394, 0.864, 0),
    2826: (1409, 0.906, 0),
    2871: (1414, 0.911, 0),
    2880: (1415, 0.940, 0),
    2916: (1419, 0.913, 0),
    2970: (1425, 0.917, 0),
    2988: (1427, 0.875, 0),
    3006: (1429, 0.904, 0),
    3033: (1432, 0.889, 0),
    3051: (1434, 0.946, 0),
    3060: (1435, 0.943, 0),
    3096: (1439, 0.909, 0),
    3105: (1440, 0.864, 0),
    3123: (1442, 0.905, 0),
    3141: (1444, 0.857, 0),
    3159: (1446, 0.903, 0),
    3186: (1449, 0.939, 0),
    3249: (1456, 0.960, 0),
    3276: (1459, 0.860, 0),
    3294: (1461, 0.956, 0),
    3312: (1463, 0.962, 0),
    3321: (1464, 0.973, 0),
    3339: (1466, 1.000, 0),
    3348: (1467, 1.000, 0),
    3357: (1468, 0.944, 0),
    3726: (1509, 0.914, 0),
    3744: (1511, 0.962, 0),
    3762: (1513, 0.922, 0),
    3861: (1524, 0.889, 0),
    3879: (1526, 0.890, 0),
    3897: (1528, 0.965, 0),
    3996: (1539, 0.990, 0),
    4014: (1541, 0.984, 0),
    4023: (1542, 0.983, 0),
    4032: (1543, 1.000, 0),
    4041: (1544, 0.991, 0),
    4059: (1546, 0.937, 0),
    4104: (1551, 0.978, 0),
    4113: (1552, 0.973, 0),
    4122: (1553, 1.000, 0),
}

#: Nombre de tabla de cada bloque de 9 con idioma segun el catalogo comunitario
#: ChicoEevee/PokopiaTexts (github, commit 4941282, 2026-12-10 "3.0.0 Update"; 291
#: ficheros JSON x 9 idiomas + `all/`). Identificacion por CONTENIDO: las 9 tablas
#: del bloque igualan, fila a fila y en los 9 idiomas, todas las cadenas no vacias
#: del grupo del catalogo (`informes/t_6f7eefdb/sondas/s16_comunidad.py`,
#: `out/s16-comunidad-out.txt`): 283 bloques, 2.547 tablas, 40.188.912 B = 98,51 %
#: de las 2.684 textpool, sin empates ni etiquetas repetidas. Es nombre de contenido,
#: no referente: el campo/fila del binario que usa cada bloque sigue en
#: `BLOQUES_TEXTPOOL` y en el censo §4.6.
CATALOGO_TEXTPOOL: dict[int, str] = {
    2070: "PokemonTalk_Personality00",
    2079: "PokemonTalk_Personality01",
    2088: "PokemonTalk_Personality02",
    2097: "PokemonTalk_Personality03",
    2106: "PokemonTalk_Personality04",
    2115: "PokemonTalk_Personality05",
    2124: "PokemonTalk_Personality06",
    2133: "PokemonTalk_Personality07",
    2142: "PokemonTalk_Personality08",
    2151: "PokemonTalk_Personality09",
    2160: "PokemonTalk_Personality10",
    2169: "PokemonTalk_Personality11",
    2178: "PokemonTalk_Personality12",
    2187: "PokemonTalk_Personality13",
    2196: "PokemonTalk_Personality14",
    2205: "PokemonTalk_Personality15",
    2214: "PokemonTalk_Personality16",
    2223: "PokemonTalk_Special01",
    2232: "PokemonTalk_Special02",
    2241: "PokemonTalk_Personality17",
    2268: "PokemonCry_Short",
    2277: "PokemonCry_Long",
    2286: "PokemonCry_Soft",
    2295: "PokemonCry_Loud",
    2304: "EnvParam_Humidity",
    2313: "EnvParam_Brightness",
    2322: "EnvParam_Temperature",
    2331: "FavoriteCategory_Name",
    2340: "FavoriteCategory_InText",
    2349: "Accessory_Name",
    2385: "Building_Description",
    2394: "Objective_Title",
    2403: "Objective_Text",
    2412: "HabitatChallenge_Hint",
    2421: "HabitatChallenge_Title",
    2430: "Outfit_Name",
    2439: "SpeakerName",
    2448: "PokemonRequest_Bubble",
    2457: "TownType_Name",
    2466: "CollectionCategory_Name",
    2493: "PokemonTrait_Name",
    2502: "Style_Name",
    2511: "RequestItem_Name",
    2529: "FieldObject_Inspect",
    2538: "Emote_Name",
    2556: "Story_Event001",
    2565: "Story_Event002",
    2574: "Story_Event003",
    2583: "Story_Event004",
    2592: "Story_Event005",
    2601: "Story_Event006",
    2610: "Story_Event007",
    2619: "Story_Event008",
    2628: "Story_Event009",
    2646: "Story_Event010",
    2655: "Story_Event011",
    2664: "Story_Event012",
    2673: "Story_Event013",
    2682: "Story_Event014",
    2691: "Story_Event015",
    2727: "Story_Event016",
    2736: "Story_Event017",
    2745: "Story_Event018",
    2754: "Story_Event019",
    2763: "Story_Event020",
    2772: "Story_Event021",
    2781: "Story_Event022",
    2799: "Story_Event023",
    2826: "Story_Event024",
    2835: "Story_Event025",
    2844: "Story_Event026",
    2853: "Story_Event027",
    2862: "Story_Event028",
    2871: "Story_Event029",
    2880: "Story_Event030",
    2889: "Story_Event031",
    2898: "Story_Event032",
    2907: "Story_Event033",
    2916: "Story_Event034",
    2925: "Story_Event035",
    2934: "Story_Event036",
    2943: "Story_Event037",
    2952: "Story_Event038",
    2961: "Story_Event039",
    2970: "Story_Event040",
    2979: "Story_Event041",
    2988: "Story_Event042",
    3006: "Story_Event043",
    3015: "Story_Event044",
    3024: "Story_Event045",
    3033: "Story_Event046",
    3051: "Story_Event047",
    3060: "Story_Event048",
    3069: "Story_Event049",
    3078: "Story_Event050",
    3087: "Story_Event051",
    3096: "Story_Event052",
    3105: "Story_Event053",
    3114: "Story_Event054",
    3123: "Story_Event055",
    3132: "Story_Event056",
    3141: "Story_Event057",
    3150: "Story_Event058",
    3159: "Story_Event059",
    3168: "Story_Event060",
    3177: "Story_Event061",
    3186: "Story_Event062",
    3195: "Story_Event063",
    3204: "Story_Event064",
    3213: "Story_Event065",
    3222: "Story_Event066",
    3231: "Story_Event067",
    3240: "Story_Event068",
    3249: "Story_Event069",
    3258: "Story_Event070",
    3276: "Story_Event071",
    3285: "Story_Event072",
    3294: "Story_Event073",
    3303: "Story_Event074",
    3312: "Story_Event075",
    3321: "Story_Event076",
    3330: "Story_Event077",
    3339: "Story_Event078",
    3348: "Story_Event079",
    3357: "Story_Event080",
    3456: "Habitat_FirstMeet",
    3474: "Story_Gate",
    3483: "PokemonCenter_Dialogue",
    3492: "Professor_Talk",
    3501: "Shop_Craft_Dialogue",
    3519: "Story_Special",
    3528: "Professor_Research",
    3537: "Habitat_FirstMeet02",
    3582: "Story_Event098",
    3627: "Story_Event081",
    3726: "Story_Event082",
    3735: "Story_Event083",
    3744: "Story_Event084",
    3753: "Story_Event085",
    3762: "Story_Event086",
    3771: "Story_Event087",
    3780: "Story_Event088",
    3789: "Story_Event089",
    3798: "Story_Event090",
    3807: "Story_Event091",
    3816: "Story_Event092",
    3825: "Story_Event093",
    3834: "Story_Event094",
    3843: "Story_Event095",
    3852: "Story_Event096",
    3861: "Story_Event099",
    3870: "Story_Event100",
    3879: "Story_Event101",
    3888: "Story_Event102",
    3897: "Story_Event103",
    3996: "PokemonChat_Pair01",
    4005: "PokemonChat_Pair02",
    4014: "PokemonChat_Pair03",
    4023: "PokemonChat_Pair04",
    4032: "PokemonChat_Pair05",
    4041: "PokemonChat_Pair06",
    4050: "PokemonChat_Pair07",
    4059: "PokemonChat_Pair08",
    4068: "PokemonChat_Pair09",
    4077: "PokemonChat_Pair10",
    4086: "PokemonChat_Pair11",
    4095: "PokemonChat_Pair12",
    4104: "PokemonChat_Pair13",
    4113: "PokemonChat_Pair14",
    4122: "PokemonChat_Pair15",
    4347: "Glasses_Name",
    4356: "PhotoFilter_Name",
    4365: "Pronoun_I",
    4392: "PokemonReaction_Personality00",
    4401: "PokemonReaction_Personality01",
    4410: "PokemonReaction_Personality02",
    4419: "PokemonReaction_Personality03",
    4428: "PokemonReaction_Personality04",
    4437: "PokemonReaction_Personality05",
    4446: "PokemonReaction_Personality06",
    4455: "PokemonReaction_Personality07",
    4464: "PokemonReaction_Personality08",
    4473: "PokemonReaction_Personality09",
    4482: "PokemonReaction_Personality10",
    4491: "PokemonReaction_Personality11",
    4500: "PokemonReaction_Personality12",
    4509: "PokemonReaction_Personality13",
    4518: "PokemonReaction_Personality14",
    4527: "PokemonReaction_Personality15",
    4536: "PokemonReaction_Personality16",
    4545: "PokemonReaction_Personality17",
    4554: "PokemonReaction_Personality18",
    4563: "PokemonReaction_Personality19",
    4581: "PokemonRequest_Type",
    4590: "PokemonRequest_Personality00",
    4599: "PokemonRequest_Personality01",
    4608: "PokemonRequest_Personality02",
    4617: "PokemonRequest_Personality03",
    4626: "PokemonRequest_Personality04",
    4635: "PokemonRequest_Personality05",
    4644: "PokemonRequest_Personality06",
    4653: "PokemonRequest_Personality07",
    4662: "PokemonRequest_Personality08",
    4671: "PokemonRequest_Personality09",
    4680: "PokemonRequest_Personality10",
    4689: "PokemonRequest_Personality11",
    4698: "PokemonRequest_Personality12",
    4707: "PokemonRequest_Personality13",
    4716: "PokemonRequest_Personality14",
    4725: "PokemonRequest_Personality15",
    4734: "PokemonRequest_Personality16",
    4743: "PokemonRequest_Personality17",
    4770: "PokemonRequest_PhotoScore",
    4788: "Settings_Menu",
    4806: "Habitat_Description",
    4815: "Hairstyle_Name",
    4824: "Hat_Name",
    4842: "MainQuest_Description",
    4851: "MainQuest_Title",
    4860: "MainQuest_Hint",
    4869: "TextInput_Prompt",
    4878: "UI_System",
    4887: "ItemCategory_Name",
    4896: "ItemTag_Name",
    4923: "UI_Button",
    4941: "Pants_Name",
    4950: "MainMenu_Tab",
    4968: "Lore_Diary",
    4977: "Lore_Letter",
    4986: "Lore_Magazine",
    4995: "Lore_Memo",
    5004: "Lore_Newspaper",
    5013: "Lore_Article",
    5022: "Photo_Description",
    5031: "Lore_SocialMedia",
    5040: "Lore_Postcard",
    5049: "Lore_Notice",
    5058: "Lore_News",
    5067: "Photo_Caption",
    5076: "TreasureMap_Hint",
    5085: "Gift_Name",
    5103: "Error_Message",
    5112: "Online_Notification",
    5121: "CloudIsland_Menu",
    5130: "LinkPlay_Menu",
    5139: "LinkPlay_Prompt",
    5148: "Effect_Name",
    5157: "PC_Menu",
    5166: "Pokedex_Entry",
    5175: "Pokemon_FormName",
    5193: "Pokemon_Category",
    5211: "Pokemon_Name",
    5220: "Move_Name",
    5229: "Move_Description",
    5238: "Type_Name",
    5247: "Pokemon_StatusHint",
    5265: "DreamIsland_Name",
    5274: "Rating_Name",
    5283: "Favorite_Name",
    5292: "EnvChange_Indoor",
    5301: "EnvChange_Outdoor",
    5310: "PokemonMood_Bubble",
    5319: "Pronoun_You",
    5328: "Shoes_Name",
    5337: "Memory_Title",
    5346: "Field_ShortLine",
    5355: "Specialty_Name",
    5364: "Area_Name",
    5373: "PhotoStamp_Name",
    5382: "PokemonEvent_Description",
    5391: "PokemonEvent_Title",
    5400: "PokemonEvent_Line",
    5409: "Specialty_Message",
    5418: "Greeting",
    5427: "Rank_Name",
    5436: "Tutorial_Text",
    5445: "Tutorial_Category",
    5454: "Tips_Text",
    5463: "Tips_Title",
    5472: "SideQuest_Description",
    5481: "SideQuest_Title",
    5490: "SideQuest_Line",
    5499: "Top_Name",
}

#: Fuera de los bloques de 9: #4905-#4913 son `Item_Description` (1746 filas no
#: vacias, iguales en los 9 idiomas) y el bloque rechazado #4932-#4940 (11 filas)
#: es `Language_Name` (9 tablas iguales a las 9 listas del catalogo).
CATALOGO_FUERA_DE_BLOQUES: dict[int, str] = {
    4905: "Item_Description",
    4932: "Language_Name",
}

#: Mapa activo de la base en curso. Se muta en sitio (no se reasigna) para que
#: los `from .registry import TABLES` y los tests sinteticos que lo tocan sigan
#: viendo el mismo objeto.
TABLES: dict[int, TableSpec] = {}
_BY_BASE: dict[str, dict[int, TableSpec]] = {}


def _base_tables(base) -> dict[int, TableSpec]:
    out: dict[int, TableSpec] = {}

    def add(spec: TableSpec) -> None:
        out[spec.index] = spec

    # Tablas nuevas de 3.0.0 (geometria medida; semantica NO demostrada).
    if base.new_tables:
        add(_records(40, 4, 256, confidence="inference",
                     note="3.0.0: 64 + 256*4 = 1.088 B (medido); tabla nueva, "
                          "semántica desconocida"))
        add(_records(41, 16, 32, confidence="inference",
                     note="3.0.0: 64 + 32*16 = 576 B (medido); tabla nueva, "
                          "semántica desconocida"))
        add(_records(42, 4, 256, confidence="inference",
                     note="3.0.0: 64 + 256*4 = 1.088 B; count en +0=256 (medido); "
                          "tabla nueva, semántica desconocida"))
        add(_records(43, 4, 64, confidence="inference",
                     note="3.0.0: 64 + 64*4 = 320 B; count en +0=64 (medido); "
                          "tabla nueva, semántica desconocida"))
        # Discos (H0 19-dic-2026; cierre t_25630c7e 23-dic-2026): #1097:+39
        # (ordinal) -> #537 fila -> 3 listas A/B/C -> #23 fila -> banco/srst.
        # spec: docs/SPEC-DISCOS.md; evidencia: informes/t_25630c7e/evidencia/
        add(_records(537, 24, 201, confidence="inference",
                     source="docs/SPEC-DISCOS.md §1",
                     fields=tuple(
                         FieldSpec(6 * i + 2 * j, "u16",
                                   "cue%s%d" % (n, j),
                                   note="fila de #23 (cue) de la version %d de "
                                        "la lista %s; 0 = sin version" % (j, n),
                                   confidence="verified")
                         for i, n in enumerate("ABC") for j in range(3)),
                     note="3.0.0: 64 + 201*24 = 4888 B; 60 filas no nulas (58 "
                          "discos + no discos 50, 51); 9 u16 = listas A/B/C x 3 "
                          "versiones; 318 filas de #23 de disco, 318 cue_id "
                          "distintos; cola 6 B = k repetido nvers veces y ceros "
                          "(k 1..4; semantica desconocida)"))
        add(_records(23, 12, 1001, version=2, confidence="inference",
                     source="docs/SPEC-DISCOS.md §1",
                     fields=(FieldSpec(0, "u32", "cue_id",
                                       note="sound_id del stream: 349/428 "
                                            "filas con cue_id != 0 casan con "
                                            "un sound_id de los .srst de "
                                            "data/*.file (y su .srsa gemelo); "
                                            "79 filas / 22 ids no aparecen en "
                                            "los 6 pares de bancos barridos; "
                                            "573 filas con 0 = sin cue",
                                       confidence="verified"),
                             FieldSpec(4, "u16", "duracion_s",
                                       note="duracion entera de la pista: "
                                            "round(num_samples/hz) en 211/318 "
                                            "filas con dur>0, floor 70, ceil "
                                            "5; 32 con otro valor (metadato "
                                            "viejo o cruzado); 0 = sin "
                                            "declarar (31 filas con stream)",
                                       confidence="verified"),
                             FieldSpec(6, "u16", "bucle_s",
                                       note="segundo entero en que arranca el "
                                            "bucle: round(loop_start/hz) en "
                                            "293/318 filas con dur>0, floor "
                                            "7, ceil 5, 13 otro (discos 71/72 "
                                            "cruzados y fila 540); 0 = bucle "
                                            "desde el principio (loop_start/hz"
                                            " < 0,5, 39 filas) o sin declarar "
                                            "(31 con dur=0)",
                                       confidence="verified"),
                             FieldSpec(8, "u8", "flags_b0",
                                       note="0 en las 349 filas con stream y "
                                            "en las 320 referenciadas; 1..77 "
                                            "correlativo solo en las 79 filas "
                                            "sin stream; semantica desconocida",
                                       confidence="unknown"),
                             FieldSpec(9, "u8", "flags_b1",
                                       note="familia de banco: 0x01 -> "
                                            "0x0b5db05b/0x272c6efb; 0x0A -> "
                                            "0x9d464c3c/0xf71746ba; 0x0B -> "
                                            "0x25768c1b/0x20672b3b; 349/349 "
                                            "filas con stream y 126/126 en "
                                            "2.0.1a; en #537 A/C = 0x0B y B "
                                            "= grupo (1/10/11) (medido 23-dic-"
                                            "2026)",
                                       confidence="verified"),
                             FieldSpec(10, "u8", "flags_b2",
                                       note="0 en 344/349 filas con stream; "
                                            "1 en 5 (113, 115, 135, 167, 168);"
                                            " 2/3 en las 79 sin stream; "
                                            "semantica desconocida",
                                       confidence="unknown"),
                             FieldSpec(11, "u8", "flags_b3",
                                       note="0 en las 1001 filas de 3.0.0 y "
                                            "2.0.1a; reservado",
                                       confidence="verified")),
                     note="3.0.0: 64 + 1001*12 = 12076 B en payload de 12080 "
                          "(4 B de cola); 428 filas con cue_id != 0 (573 "
                          "ceros); 320 filas referenciadas por #537 (318 de "
                          "disco + 126 y 594 de los no-discos 50/51); flags "
                          "son 4 bytes (no mascara de bits): b1 = familia de "
                          "banco; 205 valores de 2.0.1a #19 identicos; "
                          "informes/t_40a5708d"))

    # Reparto de discos en tesoros (H3, informe copiado en
    # informes/t_25630c7e/fuentes/t_c4abc095_INFORME_3.md; cierre t_25630c7e):
    # #69 = celdas de disco por grupo (auxiliar, consumidor NO LOCALIZADO);
    # #1227 = reward sets que lee Drops::Roll (desensamblado propio en
    # informes/t_25630c7e/evidencia/sonda06_binario.txt).
    if base.name == "3.0.0":
        add(_records(69, 12, 512, confidence="inference",
                     source="docs/SPEC-DISCOS.md §2",
                     fields=(FieldSpec(0, "u16", "item",
                                       note="fila de #1097 con marca de disco "
                                            "(+20==48): 288 celdas, 58/58 "
                                            "discos, 0 huerfanos; 2.0.1a #64 "
                                            "278 celdas, 53/53 discos; 0 = "
                                            "casilla vacia",
                                       confidence="verified"),
                             FieldSpec(2, "u16", "a",
                                       note="medido: 1 en 282, 12 en 6 (las de "
                                            "item 3764), 0 en vacias; "
                                            "semantica desconocida",
                                       confidence="unknown"),
                             FieldSpec(4, "u16", "b",
                                       note="medido: 0xFFFF en 282, 3764 en 6 "
                                            "(las de a=12); semantica "
                                            "desconocida",
                                       confidence="unknown"),
                             FieldSpec(6, "u16", "c",
                                       note="0xFFFF en las 512 filas; "
                                            "semantica desconocida",
                                       confidence="unknown"),
                             FieldSpec(8, "u8", "d",
                                       note="10 en las 288 con disco, 0 en las "
                                            "224 sin item; semantica desconocida",
                                       confidence="unknown"),
                             FieldSpec(9, "u8", "e",
                                       note="0 en las 512 filas (medido cero); "
                                            "semantica desconocida",
                                       confidence="unknown"),
                             FieldSpec(10, "u16", "grupo",
                                       note="clave de agrupacion: 0x0100, "
                                            "0x0200, 0x0300, 0x0400, 0x0C00 = "
                                            "43 discos base; 0x0500 = 10 del "
                                            "Pase; 0x1100 = los 58; 0x0009 = 5 "
                                            "nuevos (bytes 09 00); 0x0A00 = "
                                            "223 vacias; 0 = fila 0; que "
                                            "agrupa, desconocido",
                                       confidence="inference")),
                     note="3.0.0: 64 + 512*12 = 6.208 B; 288 celdas con item "
                          "(58 discos) + 223 vacias + fila 0; 2.0.1a #64 "
                          "analogo (278 celdas, 53 discos). Quien lee la tabla "
                          "y el significado de a..e y de la clave grupo: NO "
                          "LOCALIZADOS (medido 23-dic-2026)"))
        add(_records(1227, 28, 5500, confidence="inference",
                     source="docs/SPEC-DISCOS.md §3",
                     fields=tuple(
                         [FieldSpec(2 * j, "u16", "count%d" % j,
                                    note="count del slot %d (strb al stack "
                                         "+0xc); 0..50; 1 fila con count=0 e "
                                         "item>0 (103), 3 con count>0 e item=0 "
                                         "(3503, 4534, 5048)" % j,
                                    confidence="verified") for j in range(4)]
                         + [FieldSpec(8 + 2 * j, "u16", "weight%d" % j,
                                      note="peso del slot %d sobre 10000 "
                                           "(rand(1..0x2710)); flags=0: suma<= "
                                           "10000 (5231/5231); flags=1: cada "
                                           "uno<= 10000 (269/269); 3 filas con "
                                           "peso>0 e item=0 (3503, 4534, 5048)"
                                           % j,
                                      confidence="verified") for j in range(4)]
                         + [FieldSpec(16 + 2 * j, "u16", "item%d" % j,
                                      note="ItemId del slot %d = valor & "
                                           "0x1fff; la funcion rechaza fuera de "
                                           "1..0x176f; usados 2..4797 (857 "
                                           "distintos), todos fila de #1097; "
                                           "los 70 sets de disco = 58/58 discos"
                                           % j,
                                      confidence="verified") for j in range(4)]
                         + [FieldSpec(24, "u16", "flags",
                                      note="byte +24 = flags: solo 0/1; bit 0: "
                                           "0 = un roll sustractivo (5231 "
                                           "filas), 1 = un roll independiente "
                                           "por slot (269); byte +25 siempre 0",
                                      confidence="verified"),
                            FieldSpec(26, "u16", "reservado",
                                      note="0 en las 5500 filas (+25..+27)",
                                      confidence="verified")]),
                     note="3.0.0: 64 + 5500*28 = 154.064 B; leida por "
                          "Drops::Roll (offsets y ramas releidos en "
                          "sonda06_binario.txt); 1038 filas con contenido, "
                          "1037 con item, 857 items distintos, 70 sets de "
                          "disco; 2.0.1a #1107 identica en 5437/5500 filas"))
    elif base.name == "2.0.1a":
        # Anlogos 2.0.1a de las tablas de disco (solo geometria + nota; la
        # semantica de campos esta en la spec, aun sin campos declarados).
        add(_records(486, 12, 201, confidence="inference",
                     source="docs/SPEC-DISCOS.md §1",
                     note="2.0.1a: 64 + 201*12 = 2476 B en payload de 2480 "
                          "(4 B de cola); 55 filas no nulas (53 discos + 50, "
                          "51); 3 u16 = fila de #19 + cola 6 B; coincide con "
                          "la lista B de #537 en 196/201 (faltan 70-74)"))
        add(_records(64, 12, 512, confidence="inference",
                     source="docs/SPEC-DISCOS.md §2",
                     note="2.0.1a: 64 + 512*12 = 6208 B; analogo de #69: 278 "
                          "celdas con item = los 53 discos de #983; 233 "
                          "vacias + fila 0; grupos 1..17 y 10 (sin escalar)"))
        add(_records(1107, 28, 5500, confidence="inference",
                     source="docs/SPEC-DISCOS.md §3",
                     note="2.0.1a: 64 + 5500*28 = 154064 B; analogo de #1227: "
                          "5437/5500 filas identicas, 63 distintas, 977 con "
                          "item, 65 sets de disco = 53 discos"))

    campos_pieza = (
        FieldSpec(0, "u16", "basePieceId",
                  note="pieza canonica de la que copia la fila: ==fila en 1257/4096; "
                       "0 en 2533; otra fila en 307 (274 de los 307 difieren de su "
                       "destino en <=3 u16, mediana 3 frente a 19 en pares al azar; "
                       "307/307 destinos con +0==fila); #44[partId].+0 == partId en "
                       "1410/1738 no nulos (81,1 %); igual en 2.0.1a; "
                       "informes/t_aa7e83c9/evidencia/sonda14.txt",
                  confidence="inference"),
        FieldSpec(6, "u16", "item",
                  note="fila de #1097/#983 del objeto: PokoHex GameMapDumper.cs "
                       "'part[6]'; 3.0.0: 2130 no nulos, 1942 distintos, max 4791 < "
                       "6000, 1859 (87,3 %) en fila viva; == #40.+6 de 2.0.1a en "
                       "3776/4096; informes/t_aa7e83c9/evidencia/sonda03.txt",
                  confidence="verified"),
        FieldSpec(14, "u16", "sameNameItemRow",
                  note="fila de #1097 del mismo nombre que +6: 59 filas != 0 en "
                       "3.0.0, 54 con destino vivo y 54/54 con el mismo nombre; de "
                       "esos 54 pares la fila destino difiere de la del +6 solo en "
                       "los bytes 16, 32 y 53 de #1097 (53 pares; 1 ademas en 33 y "
                       "45); 2.0.1a: 54 != 0 y 54/54 mismo nombre; +14 igual entre "
                       "bases en 4091/4096; informes/t_eeef5063/evidencia/sonda15.txt",
                  confidence="inference"),
        FieldSpec(20, "u16", "placeClass",
                  note="clase de colocacion: 1 en 3858 filas; 10 en 207 (paredes, "
                       "tejados, cristales, aleros); 5 en 30 (escaleras, postes, "
                       "cuerdas, focos, ventanas); 0 en 1; "
                       "informes/t_aa7e83c9/evidencia/sonda17.txt",
                  confidence="inference"),
        FieldSpec(24, "u16", "categoryId",
                  note="cubeta de categoria en decenas: 0 en 1847; 40 flores, 80 "
                       "arbustos, 100 caminos, 200, 300 paredes/aleros, 400 "
                       "cortinas/tejados, 500, 600, 1000 kits y liquidos; "
                       "informes/t_aa7e83c9/evidencia/sonda17.txt",
                  confidence="inference"),
        FieldSpec(28, "u16", "surfaceId",
                  note="familia de superficie/material (18 valores): 0 ninguna "
                       "(2494), 18 paredes/alero, 9 mineral/hielo, 7 arena, 4 "
                       "arbustos, 1 tierra labrada, 5, 6, 11, 2; "
                       "informes/t_aa7e83c9/evidencia/sonda17.txt",
                  confidence="inference"),
        FieldSpec(30, "i16", "temperature",
                  note="valor termico con signo: 0 en 4064 filas; +12 (13: lava, "
                       "antorcha, fogata, canon de fuego, estufa, chimenea); -12 "
                       "(8: neveras, expositor de pasteles, roca helada, "
                       "ventilador); -2 (6: hielo, copa de postre, carambanos); "
                       "+2 (3: roca con magma, velas); +6 (2: pedrusco ardiente, "
                       "agua termal). Prediccion por lexico de nombre+descripcion: "
                       "+30>0 calor 17/18, +30<0 frio 11/13; control +30==0 "
                       "59/1828 y 11/1828; mismo dominio en 2.0.1a (4096/4096 "
                       "iguales); informes/t_eeef5063/evidencia/sonda14.txt y "
                       "sonda15.txt",
                  confidence="inference"),
    ) + ((FieldSpec(38, "u8", "new_38", note="3.0.0: 5 bytes nuevos en "
                             "+38..+42 (valores 0/1/2; semantica desconocida); 1446 "
                             "filas con alguno != 0; informes/t_aa7e83c9/evidencia/"
                             "sonda02.txt",
                             confidence="inference"),
          FieldSpec(39, "u8", "new_39", confidence="inference"),
          FieldSpec(40, "u8", "new_40", confidence="inference"),
          FieldSpec(41, "u8", "new_41", confidence="inference"),
          FieldSpec(42, "u8", "new_42", confidence="inference"),
         ) if base.name == "3.0.0" else ())
    add(_records(base.pieces_table,
                 (84 if base.name == "3.0.0" else 80), 4096, confidence="inference",
                 fields=campos_pieza,
                 note=("3.0.0: 64 + 4096*84 = 344.128 B; fila = 2.0.1a #40 [0:38] + "
                       "5 B nuevos (+38..+42) + [38:79] (el +79 de 2.0.1a, siempre 0, "
                       "no se copia); 2.978/4.096 filas exactas byte a byte y el resto "
                       "con datos actualizados; fila = pieza colocable: 7 campos con "
                       "nombre (0, 6, 14, 20, 24, 28, 30) = 14 de 84 B (16,7 %); "
                       "docs/SPEC-PIEZA-VARIACION.md"
                       if base.name == "3.0.0" else
                       "2.0.1a: 64 + 4096*80 = 327.744 B; fila = pieza colocable; "
                       "7 campos con nombre (0, 6, 14, 20, 24, 28, 30) = 14 de 80 B "
                       "(17,5 %); docs/SPEC-PIEZA-VARIACION.md")))
    add(_records(base.variations_table, 16, 4096, version=3, confidence="inference",
                 fields=(
                     FieldSpec(0, "u16", "modelId",
                               note="indice de la tabla de aspecto/modelo (#48 en 3.0.0, "
                                    "#44 en 2.0.1a, 4096x100): PokoHex GameMapDumper.cs "
                                    "'variation[0]' -> models[64+modelId*100], forma en "
                                    "+0x5B -> #46 (w,h,d); 3.0.0: 1713 distintos "
                                    "(1..3308), 1713/1713 con dimensiones validas; "
                                    "2.0.1a: 1528 distintos, 1528/1528; "
                                    "informes/t_aa7e83c9/evidencia/sonda06.txt",
                               confidence="verified"),
                     FieldSpec(2, "u16", "reservado",
                               note="0 en las 4096 filas de las dos bases",
                               confidence="verified"),
                     FieldSpec(4, "u16", "partId",
                               note="indice de la tabla de piezas (#44 en 3.0.0, #40 en "
                                    "2.0.1a): PokoHex GameMapDumper.cs 'variation[4]'; "
                                    "2163/2163 pobladas en rango (1726 distintos, max "
                                    "4090), 1553 en 2.0.1a; el indice de fila es el "
                                    "campo variation (12 bits bajos) de cada parte del "
                                    "save: 16563/16563 variaciones != 0 de 3 zonas 3.0.0 "
                                    "en fila poblada de #45; informes/t_aa7e83c9/"
                                    "evidencia/sonda03.txt y sonda08.txt",
                               confidence="verified"),
                     FieldSpec(10, "u8", "group",
                               note="mismo dominio que #1097.+42 (1: 1488, 10: 361, 11: "
                                    "200, 9: 114) e igual a +42 en 2408/2974 objetos con "
                                    "variacion poblada (81,0 %); "
                                    "informes/t_aa7e83c9/evidencia/sonda09.txt",
                               confidence="inference"),
                 ),
                 note="64 + 4096*16 = 65.600 B; fila = variacion colocable: modelId "
                      "(+0), partId (+4), group (+10); +2 ceros medidos; +6, +8, +11, "
                      "+12 y +14 sin semantica demostrada; docs/SPEC-PIEZA-VARIACION.md"))
    add(_records(base.dimensions_table, 4, 256, version=0, confidence="inference",
                 fields=(
                     FieldSpec(0, "u8", "width",
                               note="ancho en celdas: PokoHex GameMapDumper.cs lee "
                                    "sizes[64+shape*4] y MapPartInfo.cs lo publica como "
                                    "Width (+4 de su fila de salida); sus DumpTests "
                                    "fijan Width=2 para la variacion 1498 (shape 9) y "
                                    "Width=1 para la 3197 (shape 1), replicados en "
                                    "2.0.1a: informes/t_083ec3cc/evidencia/sonda05.txt",
                               confidence="verified"),
                     FieldSpec(1, "u8", "height",
                               note="alto en celdas: MapPartInfo.cs lo publica como "
                                    "Height (+5), sin test que lo fije; coherencia "
                                    "geometrica en 3.0.0: arboles shape 3/4 -> 3/4, "
                                    "ventana/telescopio shape 2 -> 2; "
                                    "informes/t_083ec3cc/evidencia/sonda10.txt",
                               confidence="inference"),
                     FieldSpec(2, "u8", "depth",
                               note="fondo en celdas: MapPartInfo.cs lo publica como "
                                    "Depth (+6), sin test que lo fije; cama/saco "
                                    "shape 45 -> 2, sofa shape 13 -> 2; "
                                    "informes/t_083ec3cc/evidencia/sonda10.txt",
                               confidence="inference"),
                     FieldSpec(3, "u8", "reserved",
                               note="0 en las 255 filas declaradas y en la 256 fisica",
                               confidence="verified"),
                 ),
                 note="64 + 256*4 = 1.088 B; el u32 de +0 dice 255 (count) y +4 0 "
                      "(version): filas 0..254 declaradas y fila fisica 255 toda a 0; "
                      "las 255 filas tienen w,h,d >= 1 (w 1..28, h 1..15, d 1..16; "
                      "184 tuplas distintas; (1,1,1) x72; filas 188..254 reservadas); "
                      "los shapes usados de #48 son 101 (1..179); "
                      "docs/SPEC-ASPECTO-MODELO.md"))
    add(_records(base.table43, 8, 4096, confidence="inference",
                 note="64 + 4096*8 = 32.832 B (medido); semántica NO demostrada"))
    add(_records(base.aspect_table, 100, 4096, version=0, confidence="inference",
                 fields=(
                     FieldSpec(91, "u8", "shape",
                               note="indice de la tabla de dimensiones (#46 3.0.0 / "
                                    "#42 2.0.1a): PokoHex GameMapDumper.cs hace "
                                    "shape=model[0x5B] -> sizes[64+shape*4]; en 3.0.0 "
                                    "los 1713 modelos usados dan 101 shapes distintos "
                                    "(1..179, ninguno 0 ni >=255) y 1713/1713 con dims "
                                    "> 0; en 2.0.1a las 2 variaciones de DumpTests "
                                    "reproducen item, shape y Width; "
                                    "informes/t_083ec3cc/evidencia/sonda05.txt",
                               confidence="verified"),
                     FieldSpec(95, "u8", "modelClass",
                               note="PokoHex GameMapDumper.cs lee model[0x5F]==2 junto a "
                                    "part[0x26]==1 (3.0.0: #44.+43) para marcar "
                                    "CanEdit ('soft furniture and toys'); en 3.0.0 esa "
                                    "conjuncion son 58 variaciones (saco de dormir, "
                                    "cama, sofa, cojin, peluche, cortina); valores en "
                                    "modelos usados {2:951, 1:635, 4:563, 0:14}; el "
                                    "resto de valores sin semantica demostrada; "
                                    "informes/t_083ec3cc/evidencia/sonda05.txt",
                               confidence="inference"),
                 ),
                 note="64 + 4096*100 = 409.664 B; count=4096 version=0; fila = modelo/"
                      "aspecto al que apuntan #45.+0 (modelId) y #45.+4 (partId); 2 B de "
                      "100 con nombre (shape verified + modelClass inference): "
                      "+0..+63 bloque de 64 B desconocido (387 filas con algun byte "
                      "!=0), +64/+66 u16 duplicado (mitades iguales de un u32), "
                      "+68/+70/+72/+74 u16 dispersos, +76..+85 cinco u16 casi siempre "
                      "0, +86..+90 y +92..+94 bytes, +96..+99 u32 de banderas; todo sin "
                      "semantica demostrada; docs/SPEC-ASPECTO-MODELO.md"))

    # Tabla de items: campos demostrados (docs/SPEC-ITEM-ROW.md; 3.0.0 t_59942542).
    if base.name == "3.0.0":
        campos_item = (
            FieldSpec(8, "u16", "tradeValue",
                      note="valor de intercambio (escalera 0,1,10,20,25,30,50,100,200,"
                           "300,400,500,1000,2000): coincide con 'Trade Value Standard' de "
                           "Serebii en 124/136 fichas muestreadas (91,2 %); 12 discrepan"
                           "cias (muros, 2 ensaladas, 1 reliquia); informes/t_02b42898/"
                           "evidencia/medidas.txt",
                      confidence="verified"),
            FieldSpec(12, "u16", "variationIndex",
                      note="indice de fila de #45 (variaciones, 4096x16): 89,2 % de "
                           "los valores no nulos caen en fila poblada (base 52,8 %) y "
                           "el barrido de desplazamiento tiene su maximo en +0; "
                           "informes/t_59942542/evidencia/resumen_verificacion.txt",
                      confidence="verified"),
            FieldSpec(16, "u16", "designId",
                      note='numero de diseno del objeto (enumeracion de autor por familias: rachas consecutivas 2200..2289, 1201..1282, 1001..1049, 7001..7093; 9999 = ninguno; no unico: 8400 en 497 gemelas, 9800 en 295 regalos); mismo valor 2.0.1a<->3.0.0 en 2254/2256 nameIndex (99,9 %); informes/t_66c1e946/evidencia/sonda21_resumen.txt',
                      confidence="inference"),
            FieldSpec(18, "u16", "nameGroupHead",
                      note="fila cabeza (la de menor +16) del grupo de filas con el "
                           "mismo nameIndex: 145 filas en 30 grupos, 145/145 apuntan a "
                           "una fila en rango con el mismo nameIndex, 30/30 cabezas se "
                           "apuntan a si mismas y no comparten familyHead (+26) (0/30); "
                           "informes/t_02b42898/evidencia/medidas.txt",
                      confidence="verified"),
            FieldSpec(20, "u16", "designGroupId",
                      note='grupo de diseno: 18 generico (1411), 1 terreno (242), 99 regalos (376), 58 papeles (119), 87 semillas (86), 48 discos (58), 70..73 platos, 273 batidos; numero propio en materiales 46..97, flores 121..156, accesorios 300..368; informes/t_66c1e946/evidencia/sonda21_resumen.txt',
                      confidence="inference"),
            FieldSpec(22, "u16", "templateId",
                      note='agrupador de plantilla (mismo valor = misma plantilla: piezas de un fosil, lienzos, tierra labrada); 462 filas, 434 valores, max 4869; no es fila de #1097 (nombre(+22) == nombre(fila) en 0/462); sonda21_resumen.txt',
                      confidence="inference"),
            FieldSpec(26, "u16", "familyHead",
                      note="= 11238 + fila de la fila cabeza de su familia: barrido de "
                           "base 11238 -> 3902 filas; 1768 cabezas, 3902/4021 filas "
                           "apuntan a una (97,0 %); 119 filas en 24 destinos no-cabeza; "
                           "informes/t_59942542/evidencia/resumen_verificacion.txt",
                      confidence="verified"),
            FieldSpec(30, "u16", "typeCode",
                      note='codigo de tipo de objeto: 33 valores (los mismos en 2.0.1a y 3.0.0); 1 en 1552, 80 regalos, 10 plantas, 14 papeles, 9 semillas, 939 platos, 932 cosecha, 49 bebidas, 36 pirotecnia; no es el Tag de las wikis; informes/t_66c1e946/evidencia/sonda21_resumen.txt',
                      confidence="inference"),
            FieldSpec(32, "u16", "bagSortOrder",
                      note="orden de la bolsa: ordenando por +32 los 1.590 objetos con "
                           "+32 != 9999 sale 98,31 % de pares concordantes con la lista "
                           "de Bulbapedia (ordenada como la bolsa; azar 50 %; +16 da "
                           "57,6 %); 9999 = sin orden (310 filas vivas); informes/"
                           "t_02b42898/evidencia/medidas.txt",
                      confidence="verified"),
            FieldSpec(34, "u16", "nameIndex",
                      note="id de texto = nameIndex + 3 (docs/SPEC-NAMES.md §6.3); "
                           "la descripcion es la fila nameIndex del textpool",
                      confidence="verified"),
            FieldSpec(36, "u16", "variantGroupId",
                      note='grupo de variante grafica: 45 valores, 552 filas; 335 regalos (362), 757 papel de pared (37), 3091..3095 accesorios por sitio, 1282 posters, 1953 vinilos, 1628 peluches; informes/t_66c1e946/evidencia/sonda11.txt',
                      confidence="inference"),
            FieldSpec(38, "u8", "bagPocket",
                      note="bolsillo/categoria de bolsa: 4 Furniture, 5 Buildings, "
                           "7 Accessories, 8 Blocks, 10 Nature, 11 Misc./Other, 13 "
                           "Utilities, 14 Kits, 15 Food, 16 Materials, 17 Key Items, "
                           "19 Outdoor (91-100 % coincide con la seccion de Serebii; "
                           "6/11 mezclan Other/Misc./Lost Relics), 18 = fila secundaria "
                           "(sin bolsillo, 1.007), 0 = 1.822 vacias + 101; el byte +39 "
                           "es el ordinal de #537 (u16 = 256*ordinal + 6); informes/"
                           "t_02b42898/evidencia/medidas.txt",
                      confidence="verified"),
            FieldSpec(39, "u8", "discOrdinal",
                      note="ordinal de fila de #537: las 58 filas con +39 != 0 caen "
                           "todas en las 60 filas no nulas de #537 (ordinales 1..74)",
                      confidence="verified"),
            FieldSpec(40, "u8", "colorVariantId",
                      note='id de variante de color: 54 filas, 52 valores distintos 1..53 (falta el 48); 10 nameIndex de flores con 5 filas de ids consecutivos (12..16, 17..21, 22..26, 27..31, 32..36, 37..41, 43..47, 49..53, 2..6, 7..11), uno con 1 fila (id 1) y los 3 lingotes con el mismo id 42; 0 en las 4.124 filas vivas restantes; igual 2.0.1a<->3.0.0 en 1.353/1.353 filas con el mismo nameIndex; informes/t_63fc40dc/evidencia/sonda09.txt',
                      confidence="inference"),
            FieldSpec(41, "u8", "dishKind",
                      note='tipo de plato cocinado: 35 filas (+46=7, +43=8); 1 ensalada (7), 2 pan (8), 3 sopa (7), 4 hamburguesa (7), 5 batido (6); informes/t_66c1e946/evidencia/sonda20.txt',
                      confidence="inference"),
            FieldSpec(42, "u8", "classCode",
                      note='clase: 1 general (3107), 10 tesoros/set de playa (605), 11 complementos vestibles (347), 9 evento/especial (119); +42 == 0 <=> fila vacia; informes/t_66c1e946/evidencia/sonda21_resumen.txt',
                      confidence="inference"),
            FieldSpec(43, "u8", "classSubCode",
                      note='1 materia prima/ingrediente (75), 8 plato cocinado (30, con +30=939); informes/t_66c1e946/evidencia/sonda20.txt',
                      confidence="inference"),
            FieldSpec(44, "u8", "materialClass",
                      note='clase de material: 32 valores, 185 filas (35 perlas y CDs 67, 31 pinturas 26, 29 fragmentos 11, 26 metales 10, 3 ladrillo/hormigon 8); informes/t_66c1e946/evidencia/sonda20.txt',
                      confidence="inference"),
            FieldSpec(46, "u8", "useKind",
                      note='clase de uso/colocacion: 15 mobiliario (955), 7 comida (565), 2 desplegable (1551), 1 terreno (242), 6 materiales (222), 13 diarios (190), 14 pistas (99), 8 discos (74), 5 accesorios (66), 18 guias (59), 21 sets (52); Tag de Bulbapedia: Decoration/Toy/Relaxation -> 2, Road -> 1 o 6, Food -> 7; informes/t_66c1e946/evidencia/sonda19.txt',
                      confidence="inference"),
            FieldSpec(47, "u8", "useSubKind",
                      note='subclase de +46: 6 kits de vivienda (362), 2 paramentos (353), 4 lienzos (295), 5 accesorios (177), 7 picnic (127), 3 (125), 8 (88); sonda20.txt',
                      confidence="inference"),
            FieldSpec(51, "u8", "foodFlavor",
                      note='solo comida (+46=7): 64 filas con 1..6, reparto 9/8/17/11/8/11; independiente de +41; informes/t_66c1e946/evidencia/sonda20.txt',
                      confidence="inference"),
        )
    else:
        # 2.0.1a: la fila [0:44] es la misma que 3.0.0 (ver geometria); los cuatro
        # campos de abajo se midieron en 3.0.0 y sus valores coinciden en las 3.675
        # filas con el mismo nameIndex en las dos bases (salvo +32, que cambia en
        # 1.322 filas por renumeracion: 64 % iguales).
        campos_item = (
            FieldSpec(8, "u16", "tradeValue",
                      note="ver 3.0.0; mismo valor que 3.0.0 en 3.675/3.675 filas "
                           "con el mismo nameIndex; informes/t_02b42898/",
                      confidence="verified"),
            FieldSpec(18, "u16", "nameGroupHead",
                      note="ver 3.0.0; mismo valor que 3.0.0 en 3.675/3.675 filas",
                      confidence="verified"),
            FieldSpec(32, "u16", "bagSortOrder",
                      note="ver 3.0.0; 2.355/3.675 filas con el mismo valor que 3.0.0 "
                           "(renumerado entre bases)",
                      confidence="verified"),
            FieldSpec(34, "u16", "nameIndex",
                      note="id de texto = nameIndex + 3 (docs/SPEC-NAMES.md §6.3)",
                      confidence="verified"),
            FieldSpec(38, "u8", "bagPocket",
                      note="ver 3.0.0; mismo valor que 3.0.0 en 3.675/3.675 filas",
                      confidence="verified"),
        )
    add(_records(
        base.item_table, base.item_stride, base.item_count, version=3,
        fields=campos_item,
        confidence="inference",
        note=("3.0.0: 64 + 6000*56 = 336.064 B; count=6000 y version=3 en +0/+4; "
              "fila = 2.0.1a #983 sin los 12 B de +44..+55: [0:44] + [56:68]→[44:56]; "
              "el u16 de +16 pasa a 0x270F (9999) en las vacias; +32 y +34 cambian "
              "de valor en algunas filas (medido)"
              if base.name == "3.0.0" else
              "2.0.1a: 64 + 4600*68 = 312.864 B; count=4600 y version=3 en +0/+4 "
              "(medido). El resto de la ficha no esta demostrado: ver SPEC-ITEM-ROW.")))

    # Descripciones: textpool medido el 19-dic-2026 en las dos bases. No es el
    # bloque de 6 slots de los nombres: `count` filas de 8 B (u32 a, u32 b) y
    # un pool contiguo con UNA cadena NUL-por-fila desde 64 + 8*count
    # (`inicio(fila) = a - 8*(count-fila)`). `textpool.validar` da 0 problemas
    # en las 9 tablas de cada base; el id de descripcion de un objeto es su
    # `nameIndex` (fila), no `nameIndex + 3` (docs/CENSO-3.0.0.md; H0).
    for i, lang in enumerate(NAMES_LANGS):
        add(TableSpec(index=base.text_desc_start + i, kind="textpool", header=64,
                      stride=8, count=base.text_count, version=base.text_version,
                      pool_start=base.text_pool_desc, language=lang,
                      confidence="verified",
                      source="docs/SPEC-NAMES.md §3.2; textpool medido 19-dic-2026",
                      note=("3.0.0: 4000 filas de 8 B; pool en 64+4000*8=32.064 "
                            "(medido, textpool.validar=0)"
                            if base.name == "3.0.0" else
                            "2.0.1a: 3001 filas de 8 B; pool en 64+3001*8=24.072 "
                            "(medido, textpool.validar=0)")))
    for i, lang in enumerate(NAMES_LANGS):
        add(TableSpec(index=base.text_names_start + i, kind="text", header=64,
                      stride=32, count=base.text_count, version=base.text_version,
                      pool_start=base.text_pool_names, language=lang,
                      confidence="verified", source="docs/SPEC-NAMES.md §3.1",
                      note=("3.0.0: 4000 filas; pool en 128.070 (=128.064+6, medido)"
                            if base.name == "3.0.0" else
                            "2.0.1a: 3001 filas; pool en 96.102 (6 ceros, medido)")))
    # Censo 3.0.0 §6.3: las 2.684 textpool y las 2.450 records64 que la
    # auditoria t_3b6193d7 clasifico por payload, declaradas con la geometria
    # ya medida (sin RE nueva). Van SIN campos (`fields=()`) y con
    # `confidence="inference"`: la semantica de un records64 NO esta demostrada
    # y el destino de un textpool sigue [NP] (informes/t_75439fa6). El idioma
    # de un textpool se declara solo en los bloques alineados de 9 con
    # evidencia de guion (283 de 298; informes/t_a7defe12).
    # Datos generados por `tools/gen_censo300_specs.py` en `censo300.py`.
    if base.name == "3.0.0":
        for index, count in censo300.TEXTPOOL:
            lang = censo300.idioma(index)
            add(TableSpec(index=index, kind="textpool", header=64, stride=8,
                          count=count, version=2, pool_start=64 + 8 * count,
                          language=lang, confidence="inference",
                          source=_FUENTE_TEXTPOOL,
                          note=(_NOTA_TEXTPOOL_IDIOMA if lang
                                else _NOTA_TEXTPOOL)))
        for index, count, stride, version, tail in censo300.RECORDS64:
            add(TableSpec(index=index, kind="records", header=64, stride=stride,
                          count=count, version=version, confidence="inference",
                          source=_FUENTE_RECORDS64,
                          note=(_NOTA_RECORDS64_COLA if tail else _NOTA_RECORDS64)))
    return out

#: primera/ultima id de texto valida (`r` en 4..count+3, docs/SPEC-NAMES.md §6)
TEXT_FIRST_ID = 4
SLOTS_PER_BLOCK = 6
SINGULAR_SLOT = 0
PLURAL_SLOT = 2


def activate(name: str, identificado: bool | None = None) -> None:
    """Activa una base: sustituye las tablas conocidas y sincroniza lectores.

    `TABLES` se muta en sitio para que las referencias ya importadas sigan
    apuntando al mapa vivo. Los modulos que guardan ids de tabla en globals
    (`nombres`, `estructuras`) se re-sincronizan aqui (import diferido para
    evitar ciclos). `identificado` se acepta por compatibilidad: solo los
    contenedores que se identifican como una base conocida llaman aqui; un
    contenedor sintetico no identificado conserva la base activa.
    """
    import sys
    from .. import bases

    spec = bases.by_name(name)
    if name not in _BY_BASE:
        _BY_BASE[name] = _base_tables(spec)
    bases.set_active(name)
    TABLES.clear()
    TABLES.update(_BY_BASE[name])

    nombres = sys.modules.get("pokopia.nombres")
    if nombres is not None and hasattr(nombres, "TEXT_TABLES"):
        nombres.ITEM_TABLE = spec.item_table
        nombres.TEXT_TABLES.clear()
        nombres.TEXT_TABLES.update({lang: spec.text_names_start + i
                                    for i, lang in enumerate(NAMES_LANGS)})
    estructuras = sys.modules.get("pokopia.estructuras")
    if estructuras is not None and hasattr(estructuras, "LOTE_TABLES"):
        estructuras.ITEM_TABLE = spec.item_table
        estructuras.LOTE_TABLES = spec.lote_tables


def current_base():
    from .. import bases
    return bases.current()


def get(index: int, base: str | None = None) -> TableSpec | None:
    """Geometria declarada de `index` en la base activa (o en `base`).

    Sin busqueda entre bases: los ids de tabla se desplazan de una base a otra
    y el mismo numero puede existir con otra semantica (en 3.0.0, #983 es una
    tabla de 31×48, no la de items 2.0.1a). El llamante que quiera una base
    concreta la pide por nombre.
    """
    if base is None:
        return TABLES.get(index)
    if base not in _BY_BASE:
        from .. import bases
        _BY_BASE[base] = _base_tables(bases.by_name(base))
    return _BY_BASE[base].get(index)


def known(base: str | None = None) -> list[TableSpec]:
    if base is None:
        table = TABLES
    else:
        if base not in _BY_BASE:
            from .. import bases
            _BY_BASE[base] = _base_tables(bases.by_name(base))
        table = _BY_BASE[base]
    return [table[k] for k in sorted(table)]


def table_name(index: int, base: str | None = None) -> str:
    spec = get(index, base)
    if spec is None:
        return "#%d (sin geometria declarada)" % index
    if spec.kind in ("text", "textpool"):
        if spec.language:
            return "#%d textos %s" % (index, spec.language)
        return "#%d textos (idioma sin declarar)" % index
    return "#%d registros de %d B" % (index, spec.stride)


# --- lectura de payloads con geometria ------------------------------------

class TableError(ValueError):
    """El payload no cuadra con la geometria declarada."""


def check_header(spec: TableSpec, blob: bytes, *, modificado: bool = False) -> tuple[int, int]:
    """Comprueba count/version del header y devuelve (count, version).

    Por defecto el `count` tiene que ser exactamente el declarado: un dump de
    otra version o un payload corrupto falla aqui, y debe fallar. Con
    `modificado=True` (el flag `--modificado` de la CLI) se admite que un
    contenedor **derivado** del dump traiga mas filas que el declarado
    (docs/AÑADIR-FILAS.md); entonces la estructura se comprueba contra el
    `count` real, no contra el declarado, y el llamante recibe ese count real
    para derivar la geometria con `con_conteo`. El `version` no admite deriva
    en ninguno de los dos modos: es el marcador de formato.
    """
    if len(blob) < spec.header:
        raise TableError("#%d: payload de %d B, header de %d B"
                         % (spec.index, len(blob), spec.header))
    count = struct.unpack_from("<I", blob, spec.count_field)[0]
    version = struct.unpack_from("<I", blob, spec.version_field)[0]
    if count != spec.count and not modificado:
        raise TableError("#%d: count del header %d != %d declarado"
                         % (spec.index, count, spec.count))
    if spec.version is not None and version != spec.version:
        raise TableError("#%d: version del header %d != %d declarado"
                         % (spec.index, version, spec.version))
    records_end = spec.header + count * spec.stride
    if len(blob) < records_end:
        raise TableError("#%d: payload de %d B y el area de registros acaba en %d"
                         % (spec.index, len(blob), records_end))
    return count, version


def con_conteo(spec: TableSpec, count: int) -> TableSpec:
    """Geometria derivada del `count` real de un contenedor derivado.

    La spec formula la geometria en terminos del `count` del header, no como
    constantes: el area de registros es `header + stride*count` y, en las
    tablas de texto, el pool arranca justo despues (SPEC-NAMES §11.2). Aqui se
    aplica ese mismo desplazamiento al `pool_start` declarado, lo que conserva
    su anomalia conocida (`#4638` arranca 1 B despues de lo esperado).
    Sin cambio de `count` devuelve el propio spec: para el dump canonico no hay
    geometria nueva.
    """
    if count == spec.count:
        return spec
    pool = spec.pool_start
    if pool is not None:
        pool = pool + spec.stride * (count - spec.count)
    return replace(spec, count=count, pool_start=pool)


def read_row(spec: TableSpec, blob: bytes, row: int) -> bytes:
    start = spec.row_offset(row)
    return blob[start:start + spec.stride]


def parse_textpool(spec: TableSpec, blob: bytes) -> tuple[list[bytes], bool]:
    """Trocea un textpool (descripciones): una cadena por fila, contigua.

    Geometria medida: 64 B de cabecera, `count` registros de 8 B (`u32 a`,
    `u32 b`) y pool desde `pool_start` (64 + 8*count). `inicio(fila) =
    a - 8*(count - fila)`. Devuelve `count` slots (uno por fila) y
    `terminado=True` si cada cadena acaba en NUL y empieza donde acabo la
    anterior.
    """
    if spec.pool_start is None:
        raise TableError("#%d: no es una tabla de texto" % spec.index)
    if len(blob) < spec.pool_start:
        raise TableError("#%d: payload de %d B y el pool empieza en %d"
                         % (spec.index, len(blob), spec.pool_start))
    pool = blob[spec.pool_start:]
    slots: list[bytes] = []
    anterior_fin = -1
    for fila in range(spec.count):
        a = struct.unpack_from("<I", blob, spec.header + fila * spec.stride)[0]
        ini = a - spec.stride * (spec.count - fila)
        if not 0 <= ini < len(pool):
            raise TableError("#%d fila %d: inicio %d fuera del pool de %d B"
                             % (spec.index, fila, ini, len(pool)))
        if ini != anterior_fin + 1:
            raise TableError("#%d fila %d: inicio %d no es contiguo con %d"
                             % (spec.index, fila, ini, anterior_fin))
        fin = pool.find(b"\x00", ini)
        if fin < 0:
            raise TableError("#%d fila %d: cadena sin NUL de cierre"
                             % (spec.index, fila))
        slots.append(pool[ini:fin])
        anterior_fin = fin
    return slots, True


def rebuild_textpool(spec: TableSpec, blob: bytes, slots: list[bytes],
                     changed: tuple[int, ...] | list[int] = ()) -> bytes:
    """Reconstruye un payload textpool a partir de sus cadenas por fila.

    Conserva la cabecera, el flag `b` de cada fila no escrita y la cola de
    relleno que va tras el ultimo NUL; las filas de `changed` pasan a `b = 1`
    si su texto es no vacio (o `b = 0` si queda vacio), que es lo medido en las
    filas con texto del dump (`H0`: sin `b = 1` el Detalle sale en blanco).
    Recalcula los `a`: `a = stride*(count - fila) + inicio`.
    """
    if spec.pool_start is None:
        raise TableError("#%d: no es una tabla de texto" % spec.index)
    if len(slots) != spec.count:
        raise TableError("#%d: %d cadenas para %d filas"
                         % (spec.index, len(slots), spec.count))
    if len(blob) < spec.pool_start:
        raise TableError("#%d: payload de %d B y el pool empieza en %d"
                         % (spec.index, len(blob), spec.pool_start))
    viejos, _ = parse_textpool(spec, blob)
    cola = blob[spec.pool_start + sum(len(s) + 1 for s in viejos):]
    flags = [struct.unpack_from("<I", blob, spec.header + r * spec.stride + 4)[0]
             for r in range(spec.count)]
    for r in changed:
        if not 0 <= r < spec.count:
            raise TableError("#%d: fila %d fuera de rango (0..%d)"
                             % (spec.index, r, spec.count - 1))
        flags[r] = 1 if slots[r] else 0
    out = bytearray(blob[:spec.pool_start])
    pool = bytearray()
    for r, texto in enumerate(slots):
        inicio = len(pool)
        struct.pack_into("<II", out, spec.header + r * spec.stride,
                         spec.stride * (spec.count - r) + inicio, flags[r])
        pool += texto + b"\x00"
    return bytes(out) + bytes(pool) + cola


def parse_pool(spec: TableSpec, blob: bytes) -> tuple[list[bytes], bool]:
    """Trocea la zona de texto en slots NUL-delimitados.

    Devuelve (slots, terminado). `terminado` dice si el ultimo slot acaba en NUL
    (si no, hay una cola sin terminador que se conserva al reserializar). En un
    textpool (`kind = "textpool"`) hay un slot por fila y se lee con los
    registros `a`, no partiendo el pool por NUL.
    """
    if spec.pool_start is None:
        raise TableError("#%d: no es una tabla de texto" % spec.index)
    if spec.kind == "textpool":
        return parse_textpool(spec, blob)
    if len(blob) < spec.pool_start:
        raise TableError("#%d: payload de %d B y el pool empieza en %d"
                         % (spec.index, len(blob), spec.pool_start))
    pool = blob[spec.pool_start:]
    slots: list[bytes] = []
    pos = 0
    while True:
        end = pool.find(b"\x00", pos)
        if end < 0:
            slots.append(pool[pos:])
            return slots, False
        slots.append(pool[pos:end])
        pos = end + 1
        if pos >= len(pool):
            return slots, True


def build_pool(slots: list[bytes], terminated: bool = True) -> bytes:
    out = b"".join(slot + b"\x00" for slot in slots[:-1])
    out += slots[-1] + (b"\x00" if terminated else b"")
    return out


def shift_text_records(spec: TableSpec, blob: bytes, old_slots: list[bytes],
                       new_slots: list[bytes], count: int | None = None,
                       old_pool_start: int | None = None) -> bytes:
    """Reapunta los seis int32 de cada registro al mover los textos del pool.

    Modelo medido (PokoHex `GameItemDumper.cs` para 2.0.1a, `berichan/PokoHex`
    GPL-3.0; misma formula comprobada en 3.0.0 `#4919`): la fila `r` del
    payload (32 B en `64 + 32*r`) guarda seis int32 **relativos a su propio
    campo**: el texto del slot `j` empieza en `(64 + 32*r + 4*j) + int32_j`.
    El pool esta en orden de fila: el slot `j` de la fila `r >= 1` ocupa el
    chunk `6*(r-1)+j` (chunks NUL-delimitados desde `pool_start`); la fila 0
    apunta a los 6 B de separacion anteriores al pool. El bloque de un
    `text_id` del kit (`ordinal = 6*(text_id-4)+j`) es justo el de la fila
    `r = text_id - 3` (de ahi el `id = nameIndex + 3`).

    Regla de desplazamiento: si un chunk cambia de largo, el int32 `j` de la
    fila `r` suma el delta acumulado de los chunks **anteriores** al suyo
    (exclusivo: el puntero cae en el inicio del chunk, no en su fin; canon 18
    §2). Se traduce por direccion —inicio de chunk viejo -> inicio del mismo
    chunk nuevo— y no por ordinal, de modo que un pool con chunks en otro orden
    o un cambio de base del pool (`old_pool_start` != `spec.pool_start`, p. ej.
    al insertar una fila de 32 B antes del pool) salen igual de bien. Los
    punteros que no caen en un inicio de chunk (la fila 0, o contenedores
    sinteticos con registros a cero) se dejan como estan.

    `blob` trae los registros correspondientes a `old_slots`; devuelve una copia
    con los registros nuevos. El pool no se toca aqui.
    """
    if spec.kind != "text" or spec.stride != 32:
        raise TableError("#%d: no es una tabla de nombres de 32 B" % spec.index)
    if len(new_slots) < len(old_slots):
        raise TableError("#%d: %d slots -> %d (se pierden slots)"
                         % (spec.index, len(old_slots), len(new_slots)))
    n = len(old_slots)
    viejo_base = spec.pool_start if old_pool_start is None else old_pool_start
    nuevo_base = spec.pool_start
    if viejo_base is None or nuevo_base is None:
        raise TableError("#%d: tabla de texto sin pool_start" % spec.index)
    old_start: dict[int, int] = {}
    pos = viejo_base
    for o in range(n):
        old_start[pos] = o
        pos += len(old_slots[o]) + 1
    new_pos: list[int] = []
    pos = nuevo_base
    for o in range(n):
        new_pos.append(pos)
        pos += len(new_slots[o]) + 1
    if count is None:
        count = spec.count
    out = bytearray(blob)
    for r in range(1, count):
        rec = spec.header + spec.stride * r
        if rec + spec.stride > len(out):
            break
        ints = struct.unpack_from("<6i", out, rec)
        nuevos = []
        cambio = False
        for j in range(SLOTS_PER_BLOCK):
            campo = rec + 4 * j
            o = old_start.get(campo + ints[j])
            if o is None:
                nuevos.append(ints[j])
                continue
            valor = new_pos[o] - campo
            if valor != ints[j]:
                cambio = True
            nuevos.append(valor)
        if cambio:
            struct.pack_into("<6i", out, rec, *nuevos)
    return bytes(out)


def text_records_ok(spec: TableSpec, blob_old: bytes, blob_new: bytes,
                    old_slots: list[bytes], new_slots: list[bytes],
                    count: int | None = None) -> bool:
    """True si los registros de `blob_new` son `blob_old` + delta del pool."""
    esperado = shift_text_records(spec, blob_old, old_slots, new_slots, count=count)
    if count is None:
        count = spec.count
    fin = spec.header + spec.stride * count
    return blob_new[spec.header:fin] == esperado[spec.header:fin]


def _textpool_fila(spec: TableSpec, text_id: int, slot: int = SINGULAR_SLOT) -> int:
    """El textpool tiene UNA cadena por fila: el id es la fila y el slot es 0."""
    if slot != SINGULAR_SLOT:
        raise TableError("slot %d: el textpool #%d tiene un solo texto por fila "
                         "(slot 0)" % (slot, spec.index))
    if not 0 <= text_id < spec.count:
        raise TableError("fila de texto %d fuera de rango (0..%d) de #%d"
                         % (text_id, spec.count - 1, spec.index))
    return text_id


def slot_ordinal(spec: TableSpec, text_id: int, slot: int = SINGULAR_SLOT) -> int:
    """Ordinal del slot de `(id, slot)` segun docs/SPEC-NAMES.md §6."""
    if spec.kind == "textpool":
        return _textpool_fila(spec, text_id, slot)
    if not TEXT_FIRST_ID <= text_id <= spec.count + 3:
        raise TableError("id de texto %d fuera de rango (%d..%d) de #%d"
                         % (text_id, TEXT_FIRST_ID, spec.count + 3, spec.index))
    if not 0 <= slot < SLOTS_PER_BLOCK:
        raise TableError("slot %d fuera de 0..%d" % (slot, SLOTS_PER_BLOCK - 1))
    return SLOTS_PER_BLOCK * (text_id - TEXT_FIRST_ID) + slot


def block_slots(spec: TableSpec, slots: list[bytes], text_id: int) -> list[bytes]:
    """Los slots del bloque de `text_id`, en orden `+0` -> `+5`.

    Devuelve los que existan: el ultimo bloque del pool puede estar truncado (en
    `#4650` hay 18.003 slots para 18.006 huecos, docs/SPEC-NAMES.md §6), y el
    criterio de `expect_sha256` hashea lo que hay, no huecos vacios inventados.
    En un textpool el bloque es la unica cadena de la fila `text_id`.
    """
    if spec.kind == "textpool":
        fila = _textpool_fila(spec, text_id, SINGULAR_SLOT)
        return slots[fila:fila + 1]
    if not TEXT_FIRST_ID <= text_id <= spec.count + 3:
        raise TableError("id de texto %d fuera de rango (%d..%d) de #%d"
                         % (text_id, TEXT_FIRST_ID, spec.count + 3, spec.index))
    base = SLOTS_PER_BLOCK * (text_id - TEXT_FIRST_ID)
    return slots[base:base + SLOTS_PER_BLOCK]


def block_sha256(spec: TableSpec, slots: list[bytes], text_id: int) -> str:
    """sha256 del bloque de `text_id` — criterio de `expect_sha256`.

    Contrato (docs/MOD-FORMAT.md §3.1): se hashea la **concatenacion de los bytes
    de los slots del bloque, en orden `+0` -> `+5`, tal cual estan en el pool**.
    Sin terminador NUL, sin separador, sin normalizacion Unicode y sin
    recodificar. Hexadecimal en minusculas, 64 caracteres.
    """
    return hashlib.sha256(b"".join(block_slots(spec, slots, text_id))).hexdigest()


def _initial_base() -> str:
    from .. import bases

    detected = bases.detect_env()
    return detected.name if detected is not None else bases.DEFAULT


activate(_initial_base())
