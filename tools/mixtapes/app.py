"""GBSound Mixtapes 1.0 — ventana del builder de discos (tkinter).

Uso:
    python tools/mixtapes/app.py
    python tools/mixtapes/app.py --romfs <carpeta de Recompia o dump> [--proyecto <pack.json>]

Flujo visible:
  1. Carpeta de Recompia -> «Cargar»: acepta la carpeta de instalación, `nup_dump`,
     `nup_dump/base`, el `romfs` o un fichero del dump; localiza el dump
     (Pokopia 2.0.1 o 3.0.0), dice cuál es y lee los discos del juego y sus
     iconos (miniaturas reales decodificadas del dump, solo lectura).
  2. Datos del pack: id, nombre, versión (semver), autores y descripción.
  3. Discos y canciones: nombre, descripción, icono (se elige en la pestaña
     de catálogo, a la vista) y 1..3 canciones por disco.
  4. Proyecto: guardar/abrir a mano o detectar el pack ya hecho en la carpeta
     mods de tu Recompia y continuarlo (mismo id, se recompone).
  5. Construir .pkmod: pregunta si instalarlo directamente en tu Recompia o
     guardarlo en otra carpeta, y deja solo el .pkmod en `mods`.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import queue
import re
import shutil
import sys
import threading
import time
import tkinter as tk
import wave
import zipfile
from tkinter import filedialog, messagebox, simpledialog, ttk

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(os.path.dirname(AQUI))
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from tools.mixtapes import construir as nucleo  # noqa: E402
from tools.mixtapes import dependencias as deps_mod  # noqa: E402
from tools.mixtapes import dump as dump_mod  # noqa: E402
from tools.mixtapes import iconos as iconos_mod  # noqa: E402
from tools.mixtapes import inventario as inv_mod  # noqa: E402
from tools.mixtapes import prefs as prefs_mod  # noqa: E402
from tools.mixtapes import biblioteca as bib_mod  # noqa: E402

FORMAT_PROY = "gbsound-mixtapes-proyecto-1"
APP_TITULO = "GBSound Mixtapes 1.0 — Builder de discos"
LOCAL = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "GBSoundMixtapes")
AUDIO_DIR_DEF = os.path.join(LOCAL, "audio")
PROY_DIR = os.path.join(LOCAL, "proyectos")
BUILD_DIR = os.path.join(LOCAL, "build")
MAX_POR_DISCO = 3
MAX_DESC = 600
MAX_NOMBRE = 120
MAX_DUR = inv_mod.DUR_MAX_S
TAM_CAT = 96
TAM_MIN = 64
ICONO_VACIO_BG = "#f0f0f0"
#: Colores del estado del dump (y del registro): verde cargado, rojo error.
COLOR_OK = "#206020"
COLOR_ERROR = "#a00000"

#: Avisos de usuario (una línea cada uno).
AVISO_ID = ("El id solo admite minúsculas sin tildes, números, guion y guion_bajo, "
            "y tiene que empezar por una letra.")
AVISO_VERSION = "Escribe la versión con tres números, por ejemplo 0.1.0."
AYUDA_TEXTO = """\
GBSound Mixtapes 1.0 — Builder de discos

1) CARGAR EL JUEGO
   Pulsa «Elegir carpeta…» y señala la carpeta donde instalaste Recompia (la que
   tiene dentro «nup_dump»). También vale la carpeta del dump. El builder solo
   lee: nunca cambia nada del juego. Al cargar verás tu versión de Pokopia, los
   discos del juego y sus iconos de verdad.

2) DATOS DEL PACK
   Id: nombre corto sin espacios (solo minúsculas, números, guion y guion_bajo).
   Versión: tres números, como 0.1.0.
   Descripción: opcional; se ve en la lista de mods.

3) DISCOS Y CANCIONES
   «+ Nuevo disco» crea un disco. Ponle nombre y descripción (es lo que se lee
   en el juego) y elige su icono en la pestaña «Catálogo de iconos»: pulsa la
   imagen que quieras.
   «Añadir canciones…» acepta cualquier archivo de audio (mp3, wav, ogg, flac…):
   se convierte solo. De 1 a 3 canciones por disco. La misma canción no se
   repite dos veces.

4) GUARDAR Y SEGUIR LUEGO
   «Guardar proyecto…» guarda tu trabajo para continuar otro día. Si ya hiciste
   un pack antes, lo encontrarás en «Packs en tu Recompia»: ábrelo para añadir
   discos y volver a construir (se reemplaza el pack con el mismo id).

5) CONSTRUIR
   «Construir .pkmod» prepara el pack y pregunta si quieres instalarlo
   directamente en tu Recompia (si ya había otra versión del mismo pack, se
   retira) o guardarlo en otra carpeta. Tarda unos minutos.

VARIOS PACKS A LA VEZ
   Puedes tener varios packs a la vez: pulsa «Juntar packs…» (fila
   Proyecto), elige 2 o más proyectos y el builder hace un solo .pkmod
   con los discos de todos. Instala ese .pkmod (no los packs sueltos: comparten
   los ficheros del juego y se pisan). Vuelve a juntarlos si añades discos.

REPARTO DE TESOROS
Cada disco nuevo entra en el reparto de tesoros del juego. Si el pack pasa de 10
discos, al construir se abre una lista de discos que puedes retirar del reparto:
marca como máximo tantas como canciones insertes (o ninguna). Los 10 discos fijos
de la balda no se tocan; a los marcados solo se les quita su sitio en el reparto.
Que el disco nuevo salga como tesoro está medido en las tablas del juego, pero
todavía no se ha probado en partida.
"""


def fmt_dur(seg):
    seg = int(round(seg))
    return "%d:%02d:%02d" % (seg // 3600, (seg % 3600) // 60, seg % 60)


def fmt_bytes(n):
    n = float(n or 0)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return ("%d %s" % (n, u)) if u == "B" else ("%.1f %s" % (n, u))
        n = n / 1024.0
    return str(n)


def wav_dur(ruta):
    with wave.open(ruta, "rb") as w:
        return w.getnframes() / float(w.getframerate()), w.getnchannels(), w.getframerate()


def version_legible(base: str | None) -> str:
    """Nombre de versión del juego para mostrar: 2.0.1a -> '2.0.1'."""
    if base == "2.0.1a":
        return "2.0.1"
    return base or "?"


def limpiar_texto(t: str | None) -> str:
    """Texto de descripción legible: los saltos del juego pasan a saltos normales."""
    return (t or "").replace("<br>", "\n").replace("<br/>", "\n")


def proyecto_vacio():
    return {"format": FORMAT_PROY, "romfs": "",
            "mod": {"id": "gbsound-mixtapes-pack",
                    "name": "GBSound Mixtapes 1.0 — mi pack",
                    "version": "0.1.0", "authors": ["Edu"],
                    "descripcion": ""},
            "discos": [], "retirar": []}


# ---------------------------------------------------------------------------
# Lógica pura (se prueba sin ventana)
# ---------------------------------------------------------------------------
_RE_PREP = re.compile(r"preparando (\d+) pista")
_RE_PREP_OK = re.compile(r"^  disco \d+ \(.+\) v\d+: .+ -> ")
_RE_PLAN = re.compile(r"— plan: \d+ disco")
_RE_ENCODE_OK = re.compile(r"^  pista (\d+)/(\d+) ")
_RE_SRST = re.compile(r"^srst ")
_RE_MODTOML = re.compile(r"^mod\.toml: ")
_RE_PKMOD = re.compile(r"^pkmod: ")

PASOS = {1: "Preparando canciones", 2: "Codificando canciones",
         3: "Escribiendo el pack", 4: "Empaquetando .pkmod"}


class Avance:
    """Progreso real de la construcción a partir de los mensajes del núcleo.

    Unidades reales: una por canción preparada + una por canción codificada +
    una por escribir el pack + una por empaquetar el .pkmod = 2·P + 3.
    """

    def __init__(self, pistas: int = 0):
        self.pistas = max(0, int(pistas))
        self.unidades = 2 * self.pistas + 3
        self.hechos = 0
        self.paso = 1
        self.detalle = ""

    @property
    def pct(self) -> int:
        if self.unidades <= 0:
            return 0
        return max(0, min(100, int(round(100.0 * self.hechos / self.unidades))))

    def texto(self) -> str:
        t = "Paso %d de 4 · %s" % (self.paso, PASOS.get(self.paso, ""))
        if self.detalle:
            t += " — " + self.detalle
        return t

    def marcar_empaquetando(self):
        self.paso = 4
        self.detalle = ""
        self.hechos = max(self.hechos, 2 * self.pistas + 2)

    def procesar(self, linea: str) -> bool:
        """Actualiza el avance con una línea del núcleo. True si cambió algo."""
        if not linea:
            return False
        m = _RE_PREP.search(linea)
        if m:
            self.pistas = int(m.group(1))
            self.unidades = 2 * self.pistas + 3
            self.paso, self.hechos, self.detalle = 1, 0, "0 de %d" % self.pistas if self.pistas else ""
            return True
        if _RE_PREP_OK.match(linea):
            self.paso = 1
            self.hechos = min(self.pistas, self.hechos + 1)
            self.detalle = "%d de %d" % (self.hechos, self.pistas)
            return True
        if _RE_PLAN.search(linea):
            self.paso, self.hechos, self.detalle = 2, self.pistas, "0 de %d" % self.pistas
            return True
        m = _RE_ENCODE_OK.match(linea)
        if m:
            self.paso = 2
            self.hechos = self.pistas + int(m.group(1))
            self.detalle = "%d de %d" % (int(m.group(1)), int(m.group(2)))
            return True
        if _RE_SRST.match(linea):
            self.paso, self.hechos, self.detalle = 3, 2 * self.pistas, ""
            return True
        if _RE_MODTOML.match(linea):
            self.paso, self.hechos, self.detalle = 3, 2 * self.pistas + 1, ""
            return True
        if _RE_PKMOD.match(linea):
            self.paso, self.hechos, self.detalle = 4, self.unidades, ""
            return True
        return False


def validar_id(texto: str) -> bool:
    """True si el id es válido como id final de mod."""
    return bool(nucleo.MOD_ID_RE.match(texto or ""))


def id_es_prefijo_valido(texto: str) -> bool:
    """True si lo tecleado puede acabar siendo un id válido (o está vacío)."""
    return texto == "" or bool(re.match(r"^[a-z][a-z0-9_-]{0,63}$", texto))


def nombre_pkmod(mod_id: str, version: str) -> str:
    return "%s-%s.pkmod" % (mod_id, version)


def packs_en_directorio(mods_dir: str, proy_dir: str | None = None) -> list[dict]:
    """Packs .pkmod de discos hechos en una carpeta mods, con su proyecto si lo hay."""
    if proy_dir is None:
        proy_dir = PROY_DIR
    out = []
    if not mods_dir or not os.path.isdir(mods_dir):
        return out
    try:
        nombres = sorted(os.listdir(mods_dir))
    except OSError:
        return out
    for nombre in nombres:
        if not nombre.lower().endswith(".pkmod"):
            continue
        raiz = nombre[:-len(".pkmod")]
        m = re.match(r"^(.+)-(\d+(?:\.\d+){0,2}(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?)$", raiz)
        if not m:
            continue
        mod_id, ver = m.group(1), m.group(2)
        ruta = os.path.join(mods_dir, nombre)
        proy = os.path.join(proy_dir, mod_id + ".proyecto.json")
        tiene_proy = os.path.isfile(proy)
        if not tiene_proy and not leer_manifest_pkmod(ruta).get("gbsound"):
            continue
        out.append({"id": mod_id, "version": ver, "pkmod": ruta,
                    "bytes": os.path.getsize(ruta) if os.path.isfile(ruta) else 0,
                    "mtime": os.path.getmtime(ruta) if os.path.isfile(ruta) else 0,
                    "proyecto": proy if tiene_proy else None})
    out.sort(key=lambda d: -d["mtime"])
    return out


def leer_manifest_pkmod(ruta: str) -> dict:
    """Lee id/nombre/autores/descripción del mod.toml dentro de un .pkmod."""
    datos = {}
    try:
        with zipfile.ZipFile(ruta) as z:
            nombres = z.namelist()
            nombre_toml = next((n for n in nombres if n.lower().endswith("mod.toml")
                                and n.count("/") <= 1), None)
            if not nombre_toml:
                return datos
            txt = z.read(nombre_toml).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001 — un .pkmod roto no debe impedir abrir la ventana
        return datos
    for clave, campo in (("id", "id"), ("version", "version"),
                         ("name", "name"), ("description", "description")):
        m = re.search(r"(?m)^%s\s*=\s*(\".*\"|\[.*\])" % campo, txt)
        if not m:
            continue
        try:
            datos[clave] = json.loads(m.group(1))
        except Exception:  # noqa: BLE001
            pass
    datos["gbsound"] = ("generado por el builder" in txt
                        or "tools/mixtapes" in txt or "GBSound Mixtapes" in txt
                        or any(n.endswith("0x05d525ae.fdata") or n.endswith("0x272c6efb.file")
                               for n in nombres))
    return datos


def _mover_a_retirados(mods_dir: str, nombre: str) -> str:
    """Mueve un .pkmod a mods/_retirados/ sin pisar uno que ya esté ahí."""
    retirados = os.path.join(mods_dir, "_retirados")
    os.makedirs(retirados, exist_ok=True)
    destino = os.path.join(retirados, nombre)
    if os.path.exists(destino):
        raiz, ext = os.path.splitext(nombre)
        n = 2
        while os.path.exists(destino):
            destino = os.path.join(retirados, "%s-%d%s" % (raiz, n, ext))
            n += 1
    os.replace(os.path.join(mods_dir, nombre), destino)
    return destino


def retirar_pkmods_del_mismo_id(mods_dir: str, mod_id: str, conservar: str | None = None) -> list[dict]:
    """Retira a mods/_retirados/ los .pkmod de `mod_id` anteriores a la instalación.

    El id se lee del mod.toml de cada paquete, no del nombre del fichero.
    `conservar` es el .pkmod recién construido que debe quedarse en mods/.
    Devuelve la lista de paquetes retirados con su versión y su destino.
    """
    retirados = []
    if not mods_dir or not os.path.isdir(mods_dir):
        return retirados
    conservar_abs = os.path.normcase(os.path.abspath(conservar)) if conservar else None
    for nombre in sorted(os.listdir(mods_dir)):
        if not nombre.lower().endswith(".pkmod"):
            continue
        ruta = os.path.join(mods_dir, nombre)
        if not os.path.isfile(ruta):
            continue
        if conservar_abs and os.path.normcase(os.path.abspath(ruta)) == conservar_abs:
            continue
        datos = leer_manifest_pkmod(ruta)
        if datos.get("id") != mod_id:
            continue
        version = datos.get("version") or "?"
        destino = _mover_a_retirados(mods_dir, nombre)
        retirados.append({"archivo": nombre, "id": mod_id, "version": version,
                          "ruta": ruta, "destino": destino})
    return retirados


# ---------------------------------------------------------------------------
# Ventana
# ---------------------------------------------------------------------------
class MixtapeApp:
    def __init__(self, root, romfs="", proyecto=""):
        self.root = root
        root.title(APP_TITULO)
        root.geometry("1300x960")
        root.minsize(1120, 820)
        self.proy = proyecto_vacio()
        self.inv = None
        self.aps_vanilla = []
        self.aps_propias = []
        self.aps = []
        self.ap_nombre = {}
        self.ap_num = {}
        self.fotos = {}
        self.cat_frames = {}
        self.sel = None
        self.cola = queue.Queue()
        self.ocupado = False
        self._cargando_editor = False
        self._id_prev = "gbsound-mixtapes-pack"
        self._ver_ok = True
        self._avance = Avance(0)
        self._empaq_desde = None
        self._timer_empaq = False
        self.ultimo_pkmod = None
        self.audio_dir = AUDIO_DIR_DEF
        self.ruta_proyecto = None
        self.romfs_resuelto = None
        self.prefs = prefs_mod.cargar()
        self.packs = []
        self._construir_ui()
        self._refrescar_todo()
        root.after(120, self._bombear_cola)
        if romfs:
            self.var_romfs.set(romfs)
            self._cargar_dump()
        if proyecto:
            self._cargar_proyecto(proyecto)
        if not romfs and not proyecto:
            self._restaurar_ultimo()

    # ------------------------------------------------------------ arranque
    def _restaurar_ultimo(self):
        ult_romfs = (self.prefs.get("ultimo_romfs")
                     or self.prefs.get("ultima_carpeta") or "")
        if ult_romfs and os.path.exists(ult_romfs):
            self.var_romfs.set(ult_romfs)
        ult_proy = self.prefs.get("ultimo_proyecto", "")
        if ult_proy and os.path.isfile(ult_proy):
            try:
                self._cargar_proyecto(ult_proy)
                return
            except Exception as exc:  # noqa: BLE001 — no impedir abrir la ventana
                self._log("No se pudo abrir el último proyecto: %s" % exc)
        if ult_romfs and os.path.exists(ult_romfs):
            self._cargar_dump()

    def _recordar(self, **kw):
        if prefs_mod.guardar(kw):
            self.prefs.update({k: v for k, v in kw.items() if v})

    # ------------------------------------------------------------------ UI
    def _construir_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(3, weight=1)

        # 1) dump -----------------------------------------------------------
        self.frm_top = ttk.Frame(self.root, padding=(10, 8, 10, 2))
        self.frm_top.grid(row=0, column=0, sticky="ew")
        ttk.Label(self.frm_top, text="1) Juego:").pack(side="left")
        self.var_romfs = tk.StringVar()
        self.ent_romfs = ttk.Entry(self.frm_top, textvariable=self.var_romfs)
        self.ent_romfs.pack(side="left", fill="x", expand=True, padx=6)
        self.btn_elegir = ttk.Button(self.frm_top, text="Elegir carpeta…",
                                     command=self._elegir_romfs)
        self.btn_elegir.pack(side="left")
        self.btn_cargar = ttk.Button(self.frm_top, text="Cargar", command=self._cargar_dump)
        self.btn_cargar.pack(side="left", padx=6)
        self.lbl_dump = ttk.Label(self.frm_top, text="sin cargar")
        self.lbl_dump.pack(side="left", padx=4)

        self.frm_error_dump = ttk.Frame(self.root, padding=(10, 0, 10, 2))
        self.lbl_error_dump = ttk.Label(self.frm_error_dump, text="", foreground="#a00000",
                                        wraplength=980, justify="left")
        self.lbl_error_dump.pack(side="left", fill="x", expand=True)
        self.btn_reintentar = ttk.Button(self.frm_error_dump, text="Elegir otra carpeta…",
                                         command=self._elegir_romfs)
        self.btn_reintentar.pack(side="left")

        # proyectos ----------------------------------------------------------
        self.frm_proy = ttk.Frame(self.root, padding=(10, 2, 10, 2))
        self.frm_proy.grid(row=1, column=0, sticky="ew")
        ttk.Label(self.frm_proy, text="Proyecto:").pack(side="left")
        ttk.Button(self.frm_proy, text="Guardar proyecto…",
                   command=self._guardar_proyecto).pack(side="left", padx=4)
        ttk.Button(self.frm_proy, text="Abrir proyecto…",
                   command=self._abrir_proyecto_dlg).pack(side="left")
        self.btn_juntar = ttk.Button(self.frm_proy, text="Juntar packs…",
                                     command=self._juntar_packs)
        self.btn_juntar.pack(side="left", padx=4)
        ttk.Label(self.frm_proy, text="   Packs en tu Recompia:").pack(side="left")
        self.var_pack = tk.StringVar()
        self.cb_pack = ttk.Combobox(self.frm_proy, textvariable=self.var_pack,
                                    state="readonly", width=42)
        self.cb_pack.pack(side="left", padx=4)
        self.btn_abrir_pack = ttk.Button(self.frm_proy, text="Abrir",
                                         command=self._abrir_pack_combo, state="disabled")
        self.btn_abrir_pack.pack(side="left")

        # 2) datos del pack ---------------------------------------------------
        self.frm_datos = ttk.LabelFrame(self.root, text="2) Datos del pack", padding=8)
        self.frm_datos.grid(row=2, column=0, sticky="ew", padx=10, pady=4)
        f1 = ttk.Frame(self.frm_datos)
        f1.pack(fill="x")
        ttk.Label(f1, text="id:").pack(side="left")
        self.var_id = tk.StringVar(value=self.proy["mod"]["id"])
        self.ent_id = ttk.Entry(f1, textvariable=self.var_id, width=24)
        self.ent_id.pack(side="left", padx=(2, 4))
        self.lbl_id_aviso = ttk.Label(f1, text="", foreground="#a00000")
        self.lbl_id_aviso.pack(side="left", padx=(0, 10))
        ttk.Label(f1, text="Nombre:").pack(side="left")
        self.var_mname = tk.StringVar(value=self.proy["mod"]["name"])
        ttk.Entry(f1, textvariable=self.var_mname, width=34).pack(side="left", padx=(2, 10))
        ttk.Label(f1, text="Versión:").pack(side="left")
        self.var_ver = tk.StringVar(value=self.proy["mod"]["version"])
        self.ent_ver = ttk.Entry(f1, textvariable=self.var_ver, width=12)
        self.ent_ver.pack(side="left", padx=(2, 2))
        self.lbl_ver_aviso = ttk.Label(f1, text="", foreground="#a00000")
        self.lbl_ver_aviso.pack(side="left", padx=(0, 10))
        ttk.Label(f1, text="Autor(es):").pack(side="left")
        self.var_aut = tk.StringVar(value=", ".join(self.proy["mod"]["authors"]))
        ttk.Entry(f1, textvariable=self.var_aut, width=16).pack(side="left", padx=2)

        f2 = ttk.Frame(self.frm_datos)
        f2.pack(fill="x", pady=(6, 0))
        ttk.Label(f2, text="Descripción del pack (opcional):").pack(anchor="w")
        self.txt_mdesc = tk.Text(f2, height=3, wrap="word", font="TkDefaultFont")
        self.txt_mdesc.pack(fill="x", pady=(2, 0))
        self.txt_mdesc.insert("1.0", self.proy["mod"]["descripcion"])

        self.var_id.trace_add("write", self._id_cambiado)
        self.var_ver.trace_add("write", self._ver_cambiada)
        self.ent_ver.bind("<FocusOut>", self._ver_afuera)

        # 3) pestañas -----------------------------------------------------------
        self.nb = ttk.Notebook(self.root)
        self.nb.grid(row=3, column=0, sticky="nsew", padx=10, pady=4)
        self.tab_discos = ttk.Frame(self.nb, padding=8)
        self.tab_cat = ttk.Frame(self.nb, padding=8)
        self.tab_ayuda = ttk.Frame(self.nb, padding=8)
        self.nb.add(self.tab_discos, text="3) Discos y canciones")
        self.nb.add(self.tab_cat, text="Catálogo de iconos")
        self.nb.add(self.tab_ayuda, text="Ayuda")
        self._ui_discos()
        self._ui_catalogo()
        self._ui_ayuda()

        # 5) construir + mensajes ---------------------------------------------
        self.frm_pie = ttk.LabelFrame(self.root, text="4) Construir", padding=6)
        self.frm_pie.grid(row=4, column=0, sticky="ew", padx=10, pady=(2, 8))
        self.btn_construir = ttk.Button(self.frm_pie, text="Construir .pkmod",
                                        command=self._construir)
        self.btn_construir.pack(side="left")
        self.pbar = ttk.Progressbar(self.frm_pie, mode="determinate", maximum=100,
                                    length=340)
        self.pbar.pack(side="left", padx=8)
        self.lbl_prog = ttk.Label(self.frm_pie, text="Listo", width=46)
        self.lbl_prog.pack(side="left")
        self.lbl_pct = ttk.Label(self.frm_pie, text="", width=16)
        self.lbl_pct.pack(side="left")

        self.txt_log = tk.Text(self.root, height=6, wrap="word", state="disabled",
                               font="TkDefaultFont")
        self.txt_log.grid(row=5, column=0, sticky="ew", padx=10, pady=(0, 8))
        self.txt_log.tag_configure("error", foreground=COLOR_ERROR)
        self.txt_log.tag_configure("ok", foreground=COLOR_OK)

    def _ui_discos(self):
        self.tab_discos.columnconfigure(0, weight=1)
        self.tab_discos.columnconfigure(1, weight=1)
        self.tab_discos.rowconfigure(0, weight=1)
        izq = ttk.Frame(self.tab_discos)
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        izq.rowconfigure(1, weight=1)
        ttk.Label(izq, text="Discos de tu pack").grid(row=0, column=0, sticky="w")
        self.tv_discos = ttk.Treeview(izq, columns=("nombre", "canciones"), show="headings",
                                      height=8, selectmode="browse")
        self.tv_discos.heading("nombre", text="Nombre del disco")
        self.tv_discos.heading("canciones", text="Canciones")
        self.tv_discos.column("nombre", width=300, anchor="w")
        self.tv_discos.column("canciones", width=180, anchor="center")
        self.tv_discos.grid(row=1, column=0, sticky="nsew")
        self.tv_discos.bind("<<TreeviewSelect>>", self._sel_disco)
        bts = ttk.Frame(izq)
        bts.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        self.btn_nuevo = ttk.Button(bts, text="+ Nuevo disco", command=self._nuevo_disco)
        self.btn_nuevo.pack(side="left")
        self.btn_quitar_disco = ttk.Button(bts, text="Quitar disco", command=self._quitar_disco)
        self.btn_quitar_disco.pack(side="left", padx=6)
        self.lbl_capacidad = ttk.Label(izq, text="", wraplength=420, justify="left")
        self.lbl_capacidad.grid(row=3, column=0, sticky="w", pady=(6, 0))

        der = ttk.LabelFrame(self.tab_discos, text="Disco seleccionado", padding=8)
        der.grid(row=0, column=1, sticky="nsew")
        der.columnconfigure(1, weight=1)

        ttk.Label(der, text="Nombre (se lee en el juego):").grid(row=0, column=0, sticky="w")
        self.var_dnombre = tk.StringVar()
        self.ent_dnombre = ttk.Entry(der, textvariable=self.var_dnombre)
        self.ent_dnombre.grid(row=0, column=1, columnspan=2, sticky="ew", padx=(6, 0))
        ttk.Label(der, text="Descripción (es el Detalle del disco):").grid(
            row=1, column=0, sticky="nw", pady=(6, 0))
        self.txt_ddesc = tk.Text(der, height=5, wrap="word", font="TkDefaultFont")
        self.txt_ddesc.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(6, 0), pady=(6, 0))
        self.lbl_desc_ct = ttk.Label(der, text="0 / %d" % MAX_DESC)
        self.lbl_desc_ct.grid(row=2, column=2, sticky="e")

        apf = ttk.Frame(der)
        apf.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        ttk.Label(apf, text="Icono:").pack(side="left")
        self.lbl_ap_mini = tk.Label(apf, text="(sin icono)", bg=ICONO_VACIO_BG)
        self.lbl_ap_mini.pack(side="left", padx=6)
        self.lbl_apinfo = ttk.Label(apf, text="—", wraplength=330, justify="left")
        self.lbl_apinfo.pack(side="left", padx=4)
        self.btn_ap = ttk.Button(apf, text="Elegir icono…", command=self._ir_catalogo)
        self.btn_ap.pack(side="left", padx=4)

        ttk.Label(der, text="Canciones de este disco (1 a 3):").grid(
            row=4, column=0, sticky="w", pady=(8, 0))
        self.tv_canc = ttk.Treeview(der, columns=("titulo", "archivo", "dur"), show="headings",
                                    height=4, selectmode="browse")
        self.tv_canc.heading("titulo", text="Título")
        self.tv_canc.heading("archivo", text="Archivo")
        self.tv_canc.heading("dur", text="Duración")
        self.tv_canc.column("titulo", width=190, anchor="w")
        self.tv_canc.column("archivo", width=150, anchor="w")
        self.tv_canc.column("dur", width=70, anchor="center")
        self.tv_canc.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(2, 0))
        cbt = ttk.Frame(der)
        cbt.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(4, 0))
        self.btn_canc_add = ttk.Button(cbt, text="Añadir canciones…",
                                       command=self._anadir_canciones)
        self.btn_canc_add.pack(side="left")
        self.btn_canc_ren = ttk.Button(cbt, text="Renombrar título…",
                                       command=self._renombrar_cancion)
        self.btn_canc_ren.pack(side="left", padx=6)
        self.btn_canc_quit = ttk.Button(cbt, text="Quitar canción", command=self._quitar_cancion)
        self.btn_canc_quit.pack(side="left")

        self.var_dnombre.trace_add("write", self._editor_cambiado)
        self.txt_ddesc.bind("<<Modified>>", self._desc_modificada)

    def _ui_catalogo(self):
        fila = ttk.Frame(self.tab_cat)
        fila.pack(fill="x")
        self.lbl_cat = ttk.Label(fila, text="", wraplength=820, justify="left")
        self.lbl_cat.pack(side="left")
        ttk.Button(fila, text="Volver a Discos", command=self._volver_discos).pack(side="right")
        self.frm_cat_vanilla = ttk.Frame(self.tab_cat)
        self.frm_cat_vanilla.pack(fill="x", pady=(8, 4))
        self.lbl_cat_propias = ttk.Label(self.tab_cat,
                                         text="Iconos propios (no los usa ningún disco del juego):")
        self.lbl_cat_propias.pack(anchor="w", pady=(6, 0))
        self.frm_cat_propias = ttk.Frame(self.tab_cat)
        self.frm_cat_propias.pack(fill="x", pady=(4, 0))

    def _ui_ayuda(self):
        t = tk.Text(self.tab_ayuda, wrap="word", font="TkDefaultFont", relief="flat",
                    height=22)
        t.pack(fill="both", expand=True)
        t.insert("1.0", AYUDA_TEXTO)
        t.configure(state="disabled")

    # ------------------------------------------------------- cola/mensajes
    def _log(self, msg, error=False, ok=False):
        self.txt_log.configure(state="normal")
        etiqueta = ("error",) if error else (("ok",) if ok else ())
        self.txt_log.insert("end", msg + "\n", etiqueta)
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _bombear_cola(self):
        try:
            while True:
                tipo, dato = self.cola.get_nowait()
                if tipo == "log":
                    self._log(dato)
                elif tipo == "log_error":
                    self._log(dato, error=True)
                elif tipo == "avance":
                    self._avance_ui(dato)
                elif tipo == "dump_ok":
                    self._dump_ok(*dato)
                elif tipo == "error_dump":
                    self._error_dump(dato)
                elif tipo == "iconos_listos":
                    self._iconos_listos(*dato)
                elif tipo == "error":
                    self._error(dato)
                elif tipo == "hecho":
                    self._fin_ocupado(dato)
                elif tipo == "construido":
                    self._hecho_construir(dato)
                elif tipo == "llamar":
                    try:
                        dato()
                    except Exception as exc:  # noqa: BLE001
                        self._log("Error: %s" % exc, error=True)
        except queue.Empty:
            pass
        self.root.after(120, self._bombear_cola)

    def _ocupar(self, texto):
        self.ocupado = True
        self.btn_construir.configure(state="disabled")
        self.btn_juntar.configure(state="disabled")
        self.btn_nuevo.configure(state="disabled")
        self.btn_cargar.configure(state="disabled")
        self.btn_elegir.configure(state="disabled")
        self.lbl_prog.configure(text=texto)
        self.pbar.configure(value=0)
        self.lbl_pct.configure(text="")
        self.root.configure(cursor="watch")

    def _fin_ocupado(self, ok_txt=None, color=None):
        self.ocupado = False
        self.btn_construir.configure(state="normal")
        self.btn_juntar.configure(state="normal")
        self.btn_nuevo.configure(state="normal")
        self.btn_cargar.configure(state="normal")
        self.btn_elegir.configure(state="normal")
        self.root.configure(cursor="")
        if ok_txt:
            self.lbl_prog.configure(text=ok_txt, foreground=color or "")

    def _en_hilo(self, fn, titulo):
        if self.ocupado:
            return
        self._ocupar(titulo)
        self.root.configure(cursor="watch")

        def runner():
            try:
                res = fn()
                self.cola.put(("hecho", None))
                return res
            except Exception as exc:  # noqa: BLE001 — se muestra al usuario
                self.cola.put(("error", str(exc)))

        threading.Thread(target=runner, daemon=True).start()

    # -------------------------------------------------------------- dump
    def _elegir_romfs(self):
        inicial = self.prefs.get("ultima_carpeta") or self.prefs.get("ultimo_romfs") or ""
        if not (inicial and os.path.isdir(inicial)):
            inicial = ""
        d = filedialog.askdirectory(title="Elige la carpeta donde instalaste Recompia",
                                    initialdir=inicial or None, mustexist=True)
        if not d:
            return
        self.var_romfs.set(d)
        self._recordar(ultima_carpeta=d)
        self._cargar_dump()

    def _cargar_dump(self):
        if self.ocupado:
            return
        ruta = self.var_romfs.get().strip()
        if not ruta:
            self._elegir_romfs()
            return
        self._ocultar_error_dump()
        if self.ocupado:
            return
        self.lbl_dump.configure(text="cargando…", foreground="")
        self._ocupar("Leyendo tu juego…")

        def runner():
            try:
                self._tarea_cargar(ruta)
            except (dump_mod.DumpError, ValueError, FileNotFoundError) as exc:
                self.cola.put(("error_dump", str(exc)))
                self.cola.put(("hecho", None))
            except Exception as exc:  # noqa: BLE001
                self.cola.put(("error", str(exc)))

        threading.Thread(target=runner, daemon=True).start()

    def _tarea_cargar(self, ruta):
        t0 = time.time()
        deps_mod.asegurar_backend()
        res = dump_mod.resolver(ruta)
        inv = inv_mod.cargar(res.romfs)
        vanilla = inv.apariencias_usadas()
        propias = inv.apariencias_propias()
        imgs = {a.head_row: iconos_mod.miniatura(inv.romfs, a.sprite_info, TAM_CAT)
                for a in vanilla}
        minis = {a.head_row: iconos_mod.miniatura(inv.romfs, a.sprite_info, TAM_MIN)
                 for a in vanilla + propias}
        self.cola.put(("dump_ok", (res, inv, imgs, minis, time.time() - t0)))

    def _dump_ok(self, res, inv, imgs, minis, dt):
        self.inv = inv
        self.romfs_resuelto = res.romfs
        self._recordar(ultimo_romfs=res.romfs)
        self.aps_vanilla = inv.apariencias_usadas()
        self.aps_propias = inv.apariencias_propias()
        self.aps = self.aps_vanilla + self.aps_propias
        self._numerar_aps()
        self._guardar_fotos(imgs, minis)
        ver = version_legible(inv.base_name)
        self.lbl_dump.configure(
            text="Pokopia %s ✓ · %d discos · %d iconos" % (ver, len(inv.discos), len(self.aps_vanilla)),
            foreground=COLOR_OK)
        self._log("Juego cargado: Pokopia %s, %d discos y %d iconos." % (
            ver, len(inv.discos), len(self.aps_vanilla)), ok=True)
        for n in res.notas[1:]:
            self._log("  · " + n.strip())
        self._construir_catalogo()
        self._refrescar_packs()
        if not self.proy["discos"] and not self.ruta_proyecto:
            self._auto_retomar_pack()
        self._refrescar_todo()
        self._fin_ocupado("Juego cargado", color=COLOR_OK)
        if not iconos_mod.backend_disponible():
            self._ofrecer_iconos()

    def _ofrecer_iconos(self):
        """Sin decodificador de texturas: lo dice y ofrece arreglarlo solo."""
        if deps_mod.congelado():
            self._log("No se pueden pintar los iconos: falta la librería de texturas en el "
                      "programa. Vuelve a descargarlo.", error=True)
            return
        self._log("Faltan los gráficos de texturas para pintar los iconos en este equipo.",
                  error=True)
        if messagebox.askyesno(
                "GBSound Mixtapes",
                "Faltan los gráficos de texturas para pintar los iconos en este equipo.\n\n"
                "¿Quieres que el builder lo arregle ahora? Se hace una sola vez.",
                parent=self.root):
            self._arreglar_iconos()

    def _arreglar_iconos(self):
        if self.ocupado:
            return
        self._ocupar("Preparando los gráficos de texturas…")

        def runner():
            ok, salida = deps_mod.instalar_imagecodecs()
            self.cola.put(("hecho", None))
            self.cola.put(("iconos_listos", (ok, salida)))

        threading.Thread(target=runner, daemon=True).start()

    def _iconos_listos(self, ok, salida):
        if ok:
            self._log("Gráficos de texturas listos: ya se pueden pintar los iconos.", ok=True)
            self._cargar_dump()
        else:
            self._log("No se pudieron preparar los gráficos de texturas: %s" % salida,
                      error=True)

    def _error_dump(self, msg):
        self.lbl_dump.configure(text="error", foreground=COLOR_ERROR)
        self.lbl_error_dump.configure(text=msg)
        if not self.frm_error_dump.winfo_manager():
            self.frm_error_dump.grid(row=1, column=0, sticky="ew")
        self._log(msg, error=True)

    def _ocultar_error_dump(self):
        if self.frm_error_dump.winfo_manager():
            self.frm_error_dump.grid_remove()

    def _numerar_aps(self):
        self.ap_nombre = {}
        self.ap_num = {}
        for i, a in enumerate(self.aps_vanilla, 1):
            n = self._nombre_disco_vanilla(a.discos[0]) if a.discos else ""
            extra = " · como «%s»" % n if n else ""
            self.ap_num[a.head_row] = ("Apariencia", i)
            self.ap_nombre[a.head_row] = "Apariencia %d (%d disco%s del juego%s)" % (
                i, len(a.discos), "" if len(a.discos) == 1 else "s", extra)
        for i, a in enumerate(self.aps_propias, 1):
            self.ap_num[a.head_row] = ("Icono propio", i)
            self.ap_nombre[a.head_row] = ("Icono propio %d (nadie lo usa en el juego)" % i)

    def _nombre_disco_vanilla(self, row):
        d = next((x for x in self.inv.discos if x.row == row), None)
        if d is None:
            return ""
        return limpiar_texto(d.nombre_es or d.nombre_en or "").strip()

    def _guardar_fotos(self, imgs, minis):
        from PIL import ImageTk  # noqa: PLC0415
        self.fotos, self.fotos_mini = {}, {}
        for h, im in imgs.items():
            self.fotos[h] = ImageTk.PhotoImage(im) if im is not None else None
        for h, im in minis.items():
            self.fotos_mini[h] = ImageTk.PhotoImage(im) if im is not None else None

    # ---------------------------------------------------------- catálogo
    def _construir_catalogo(self):
        for w in (self.frm_cat_vanilla, self.frm_cat_propias):
            for c in w.winfo_children():
                c.destroy()
        self.cat_frames = {}
        cols = 6
        for i, a in enumerate(self.aps_vanilla):
            self._tile(self.frm_cat_vanilla, a, i // cols, i % cols)
        cols_p = 12
        for i, a in enumerate(self.aps_propias):
            self._tile(self.frm_cat_propias, a, i // cols_p, i % cols_p, grande=False)
        self._marcar_ap_sel()

    def _tile(self, padre, a, fila, col, grande=True):
        marco = tk.Frame(padre, bd=3, relief="flat", bg=ICONO_VACIO_BG,
                         padx=3, pady=3, cursor="hand2")
        marco.grid(row=fila, column=col, padx=4, pady=4, sticky="n")
        foto = (self.fotos if grande else self.fotos_mini).get(a.head_row)
        if foto is not None:
            lbl = tk.Label(marco, image=foto, bg=ICONO_VACIO_BG, cursor="hand2")
        else:
            lbl = tk.Label(marco, text="(sin imagen)", width=14, height=6,
                           bg=ICONO_VACIO_BG, cursor="hand2")
        lbl.pack()
        tipo, num = self.ap_num.get(a.head_row, ("Apariencia", 0))
        etiqueta = ("%s %d" % (tipo, num)) if grande else "Propio %d" % num
        nom = tk.Label(marco, text=etiqueta, bg=ICONO_VACIO_BG,
                       font=("TkDefaultFont", 9, "bold"), cursor="hand2")
        nom.pack()
        if grande:
            sub = "la usa 1 disco" if len(a.discos) == 1 else "la usan %d discos" % len(a.discos)
            s = tk.Label(marco, text=sub, bg=ICONO_VACIO_BG, font=("TkDefaultFont", 8),
                         cursor="hand2")
            s.pack()
        else:
            s = None
        for w in (marco, lbl, nom, s):
            if w is not None:
                w.bind("<Button-1>", lambda _e, h=a.head_row: self._elegir_ap(h))
        self.cat_frames[a.head_row] = marco

    def _marcar_ap_sel(self):
        sel_ap = None
        if self.sel is not None and self.sel < len(self.proy["discos"]):
            sel_ap = self.proy["discos"][self.sel].get("apariencia")
        for h, marco in self.cat_frames.items():
            if h == sel_ap:
                marco.configure(relief="solid", bg="#cfe8ff")
                for c in marco.winfo_children():
                    c.configure(bg="#cfe8ff")
            else:
                marco.configure(relief="flat", bg=ICONO_VACIO_BG)
                for c in marco.winfo_children():
                    c.configure(bg=ICONO_VACIO_BG)

    def _ir_catalogo(self):
        if self.sel is None:
            messagebox.showinfo("GBSound Mixtapes", "Primero elige o crea un disco.", parent=self.root)
            return
        self.nb.select(self.tab_cat)

    def _volver_discos(self):
        self.nb.select(self.tab_discos)

    def _elegir_ap(self, head_row):
        if self.sel is None or self.sel >= len(self.proy["discos"]):
            messagebox.showinfo("GBSound Mixtapes",
                                "Elige un disco en la pestaña «Discos y canciones» y vuelve a "
                                "pulsar el icono que quieras.", parent=self.root)
            return
        self.proy["discos"][self.sel]["apariencia"] = int(head_row)
        self._marcar_ap_sel()
        self._sincronizar_ap()
        self._refrescar_discos()
        self._log("Icono de «%s»: %s" % (self.proy["discos"][self.sel]["nombre"],
                                         self.ap_nombre.get(head_row, "—")))

    def _texto_ap_corto(self, head_row):
        tipo, num = self.ap_num.get(head_row, ("Apariencia", 0))
        return "%s %d" % (tipo, num)

    # ------------------------------------------------------- datos del pack
    def _id_cambiado(self, *_):
        txt = self.var_id.get()
        if self._cargando_editor:
            return
        if not id_es_prefijo_valido(txt):
            self.var_id.set(self._id_prev)
            self.lbl_id_aviso.configure(text=AVISO_ID)
            return
        self._id_prev = txt
        self.lbl_id_aviso.configure(text="")

    def _ver_cambiada(self, *_):
        txt = self.var_ver.get().strip()
        if not txt:
            self._ver_ok = False
            self.lbl_ver_aviso.configure(text=AVISO_VERSION)
            return
        try:
            norm = nucleo.normalizar_version(txt)
        except nucleo.BuilderError:
            self._ver_ok = False
            self.lbl_ver_aviso.configure(text=AVISO_VERSION)
            return
        self._ver_ok = True
        self.lbl_ver_aviso.configure(
            text="" if norm == txt else "se guardará como %s" % norm,
            foreground="#206020")

    def _ver_afuera(self, *_):
        txt = self.var_ver.get().strip()
        try:
            norm = nucleo.normalizar_version(txt)
        except nucleo.BuilderError:
            return
        if norm != txt:
            self.var_ver.set(norm)
            self.lbl_ver_aviso.configure(text="", foreground="#a00000")

    # --------------------------------------------------------------- discos
    def _refrescar_todo(self):
        self._refrescar_discos()
        self._cargar_editor()
        self._marcar_ap_sel()

    def _nuevo_disco(self):
        if not self.inv:
            messagebox.showinfo("GBSound Mixtapes", "Primero carga tu juego (paso 1).", parent=self.root)
            return
        n = len(self.proy["discos"]) + 1
        usados = {d.get("apariencia") for d in self.proy["discos"]}
        libres = [a for a in self.aps_propias if a.head_row not in usados]
        if not libres:
            libres = [a for a in self.aps if a.head_row not in usados]
        ap_def = libres[0].head_row if libres else (self.aps[0].head_row if self.aps else None)
        self.proy["discos"].append({"nombre": "♪Mi disco nuevo %d♪" % n, "descripcion": "",
                                    "apariencia": ap_def, "versiones": []})
        self.sel = len(self.proy["discos"]) - 1
        self._refrescar_discos()
        self._cargar_editor()
        self._marcar_ap_sel()
        self._log("Disco nuevo. Ponle nombre, descripción y canciones; el icono se cambia en "
                  "«Catálogo de iconos».")

    def _quitar_disco(self):
        if self.sel is None:
            return
        if not messagebox.askyesno("GBSound Mixtapes", "¿Quitar el disco «%s» del proyecto?"
                                   % self.proy["discos"][self.sel]["nombre"], parent=self.root):
            return
        del self.proy["discos"][self.sel]
        self.sel = 0 if self.proy["discos"] else None
        self._refrescar_discos()
        self._cargar_editor()
        self._marcar_ap_sel()

    def _sel_disco(self, _ev=None):
        s = self.tv_discos.selection()
        if s and int(s[0]) != self.sel:
            self.sel = int(s[0])
            self._cargar_editor()

    def _refrescar_discos(self):
        self.tv_discos.delete(*self.tv_discos.get_children())
        tot = 0
        for i, d in enumerate(self.proy["discos"]):
            tot += len(d.get("versiones", []))
            ap = d.get("apariencia")
            nom_ap = self._texto_ap_corto(ap) if ap is not None else "—"
            self.tv_discos.insert("", "end", iid=str(i), values=(
                d.get("nombre") or "(sin nombre)",
                "%d/%d · %s" % (len(d.get("versiones", [])), MAX_POR_DISCO, nom_ap)))
        if self.sel is not None and self.sel >= len(self.proy["discos"]):
            self.sel = len(self.proy["discos"]) - 1 if self.proy["discos"] else None
        if self.sel is not None and self.tv_discos.selection() != (str(self.sel),):
            self.tv_discos.selection_set(str(self.sel))
        if self.inv is None:
            self.lbl_capacidad.configure(text="")
            return
        cap = self.inv.capacidad()
        quedan = cap["filas_libres_cues"] // max(1, self.inv.n_listas)
        self.lbl_capacidad.configure(
            text="%d disco(s), %d canción(es). Te quedan %d canciones por añadir "
                 "(y hasta 3 por disco)." % (len(self.proy["discos"]), tot, max(0, quedan - tot)))

    def _desc_modificada(self, *_):
        self.txt_ddesc.edit_modified(False)
        self._editor_cambiado()

    def _editor_cambiado(self, *_):
        if self._cargando_editor or self.sel is None or self.sel >= len(self.proy["discos"]):
            return
        d = self.proy["discos"][self.sel]
        d["nombre"] = self.var_dnombre.get()
        d["descripcion"] = self.txt_ddesc.get("1.0", "end-1c")
        n = len(d["descripcion"])
        self.lbl_desc_ct.configure(
            text="%d / %d" % (n, MAX_DESC),
            foreground="#a00000" if n > MAX_DESC else "")
        if self.tv_discos.exists(str(self.sel)):
            ap = d.get("apariencia")
            nom_ap = self._texto_ap_corto(ap) if ap is not None else "—"
            self.tv_discos.item(str(self.sel), values=(
                d.get("nombre") or "(sin nombre)",
                "%d/%d · %s" % (len(d.get("versiones", [])), MAX_POR_DISCO, nom_ap)))

    def _habilitar_editor(self, on):
        estado = "normal" if on else "disabled"
        self.ent_dnombre.configure(state=estado)
        self.txt_ddesc.configure(state=estado)
        for w in (self.btn_ap, self.btn_quitar_disco, self.btn_canc_add,
                  self.btn_canc_ren, self.btn_canc_quit):
            w.configure(state=estado)
        self.btn_nuevo.configure(state="normal")

    def _cargar_editor(self):
        on = self.sel is not None and self.inv is not None
        self.txt_ddesc.configure(state="normal")
        self.tv_canc.delete(*self.tv_canc.get_children())
        self._cargando_editor = True
        try:
            if self.sel is None or self.sel >= len(self.proy["discos"]):
                self.var_dnombre.set("")
                self.txt_ddesc.delete("1.0", "end")
                self.lbl_desc_ct.configure(text="0 / %d" % MAX_DESC, foreground="")
                self.lbl_apinfo.configure(text="—")
            else:
                d = self.proy["discos"][self.sel]
                self.var_dnombre.set(d.get("nombre", ""))
                self.txt_ddesc.delete("1.0", "end")
                self.txt_ddesc.insert("1.0", d.get("descripcion", ""))
                self.txt_ddesc.edit_modified(False)
                n = len(d.get("descripcion", ""))
                self.lbl_desc_ct.configure(
                    text="%d / %d" % (n, MAX_DESC),
                    foreground="#a00000" if n > MAX_DESC else "")
                for j, v in enumerate(d.get("versiones", [])):
                    self.tv_canc.insert("", "end", iid=str(j), values=(
                        v["titulo"], os.path.basename(v["ruta"]), fmt_dur(v.get("dur_s", 0))))
        finally:
            self._cargando_editor = False
            self._habilitar_editor(on)
        self._sincronizar_ap()
        self._marcar_ap_sel()
        if self.sel is not None and self.tv_discos.selection() != (str(self.sel),):
            self.tv_discos.selection_set(str(self.sel))

    def _sincronizar_ap(self):
        if self.sel is None or self.inv is None or self.sel >= len(self.proy["discos"]):
            self.lbl_apinfo.configure(text="—")
            return
        ap = self.proy["discos"][self.sel].get("apariencia")
        if ap is None or ap not in self.ap_nombre:
            self.lbl_apinfo.configure(text="Sin icono: elige uno en «Catálogo de iconos».")
            self.lbl_ap_mini.configure(image="", text="")
            return
        foto = self.fotos_mini.get(int(ap))
        if foto is not None:
            self.lbl_ap_mini.configure(image=foto, text="")
            self.lbl_ap_mini.image = foto
        else:
            self.lbl_ap_mini.configure(image="", text="(sin imagen)")
        self.lbl_apinfo.configure(text=self.ap_nombre.get(int(ap), "—"))

    def _anadir_canciones(self):
        if self.sel is None or not self.inv:
            messagebox.showinfo("GBSound Mixtapes", "Elige un disco primero.", parent=self.root)
            return
        rutas = filedialog.askopenfilenames(
            title="Canciones para «%s»" % self.proy["discos"][self.sel]["nombre"],
            filetypes=[("Audio (cualquier formato)",
                        "*.mp3 *.wav *.ogg *.flac *.m4a *.aac *.opus *.wma *.mp4 *.webm"),
                       ("Todos", "*.*")])
        if not rutas:
            return
        self._en_hilo(lambda: self._tarea_anadir(list(rutas)), "Preparando canciones…")

    def _tarea_anadir(self, rutas):
        try:
            self._tarea_anadir_int(rutas)
        finally:
            self.cola.put(("llamar", lambda: (self._cargar_editor(), self._refrescar_discos())))

    def _tarea_anadir_int(self, rutas):
        idx = self.sel
        d = self.proy["discos"][idx]
        shas = {}
        for i, dd in enumerate(self.proy["discos"]):
            for v in dd.get("versiones", []):
                shas[v.get("sha256")] = (i, dd["nombre"], v["titulo"])
        cap = self.inv.capacidad()
        for r in rutas:
            if len(d.get("versiones", [])) >= MAX_POR_DISCO:
                self.cola.put(("log_error", "«%s» ya tiene %d canciones (el máximo es %d): "
                                            "no se añade %s"
                               % (d["nombre"], len(d["versiones"]), MAX_POR_DISCO,
                                  os.path.basename(r))))
                continue
            tot = sum(len(x.get("versiones", [])) for x in self.proy["discos"])
            quedan = cap["filas_libres_cues"] // max(1, self.inv.n_listas)
            if tot >= quedan:
                raise nucleo.BuilderError(
                    "Ya no caben más canciones en tu juego: el máximo con este dump es %d."
                    % quedan)
            wav, sha, info = nucleo.preparar_wav(r, self.audio_dir)
            if sha in shas:
                i0, nd, tt = shas[sha]
                self.cola.put(("log_error", "%s ya está en «%s» (%s): no se repite."
                               % (os.path.basename(r), nd, tt)))
                continue
            dur, ch, rate = wav_dur(wav)
            dur_s = int(math.ceil(dur))
            if dur_s > MAX_DUR:
                raise nucleo.BuilderError(
                    "%s dura %s y el juego admite como máximo %s por canción."
                    % (os.path.basename(r), fmt_dur(dur_s), fmt_dur(MAX_DUR)))
            titulo = os.path.splitext(os.path.basename(r))[0]
            if "versiones" not in d:
                d["versiones"] = []
            d["versiones"].append({"titulo": titulo, "ruta": os.path.abspath(r), "wav": wav,
                                   "sha256": sha, "dur_s": dur_s,
                                   "bytes": info["bytes"], "sample_rate": rate,
                                   "channels": ch, "num_samples": int(round(dur * rate))})
            shas[sha] = (idx, d["nombre"], titulo)
            self.cola.put(("log", "Canción añadida a «%s»: %s (%s)."
                           % (d["nombre"], titulo, fmt_dur(dur))))

    def _renombrar_cancion(self):
        if self.sel is None:
            return
        s = self.tv_canc.selection()
        if not s:
            messagebox.showinfo("GBSound Mixtapes", "Selecciona la canción en la lista.",
                                parent=self.root)
            return
        j = int(s[0])
        v = self.proy["discos"][self.sel]["versiones"][j]
        t = simpledialog.askstring("Título de la canción",
                                   "Título (se usa como nombre de la pista):",
                                   initialvalue=v["titulo"], parent=self.root)
        if t:
            v["titulo"] = t.strip()[:80]
            self._cargar_editor()

    def _quitar_cancion(self):
        if self.sel is None:
            return
        s = self.tv_canc.selection()
        if not s:
            return
        j = int(s[0])
        v = self.proy["discos"][self.sel]["versiones"].pop(j)
        self._log("Canción quitada de «%s»: %s" % (self.proy["discos"][self.sel]["nombre"],
                                                   v["titulo"]))
        self._cargar_editor()
        self._refrescar_discos()

    # ------------------------------------------------------- proyecto
    def _volcar_proy(self):
        self.proy["romfs"] = self.romfs_resuelto or self.var_romfs.get().strip()
        ver = self.var_ver.get().strip()
        try:
            ver = nucleo.normalizar_version(ver)
        except nucleo.BuilderError:
            pass
        self.proy["mod"] = {
            "id": self.var_id.get().strip(),
            "name": self.var_mname.get().strip(),
            "version": ver,
            "authors": [a.strip() for a in self.var_aut.get().split(",") if a.strip()],
            "descripcion": self.txt_mdesc.get("1.0", "end-1c").strip(),
        }

    def _guardar_proyecto(self, ruta=None):
        self._volcar_proy()
        if not ruta:
            os.makedirs(PROY_DIR, exist_ok=True)
            ruta = filedialog.asksaveasfilename(
                title="Guardar proyecto del builder", defaultextension=".json",
                initialdir=PROY_DIR,
                filetypes=[("Proyecto GBSound Mixtapes", "*.json")],
                initialfile="%s.proyecto.json" % (self.proy["mod"]["id"] or "mixtape"))
        if not ruta:
            return
        self._escribir_proyecto(ruta, self.proy)
        self.ruta_proyecto = ruta
        self._recordar(ultimo_proyecto=os.path.abspath(ruta))
        self._log("Proyecto guardado: %s" % ruta)
        self._refrescar_packs()

    @staticmethod
    def _escribir_proyecto(ruta, proy):
        os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
        with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(proy, fh, indent=2, ensure_ascii=False)
            fh.write("\n")

    def _abrir_proyecto_dlg(self):
        inicial = self.prefs.get("ultimo_proyecto", "") or PROY_DIR
        kwargs = {}
        if os.path.isdir(inicial):
            kwargs["initialdir"] = inicial
        elif os.path.isdir(os.path.dirname(inicial)):
            kwargs["initialdir"] = os.path.dirname(inicial)
        ruta = filedialog.askopenfilename(
            title="Abrir proyecto del builder", defaultextension=".json",
            filetypes=[("Proyecto GBSound Mixtapes", "*.json"), ("Todos", "*.*")], **kwargs)
        if ruta:
            try:
                self._cargar_proyecto(ruta)
            except Exception as exc:  # noqa: BLE001
                self._log("No se pudo abrir el proyecto: %s" % exc, error=True)
                messagebox.showerror("GBSound Mixtapes", "No se pudo abrir ese proyecto:\n\n%s" % exc,
                                     parent=self.root)

    def _cargar_proyecto(self, ruta, recordar=True):
        with open(ruta, encoding="utf-8") as fh:
            p = json.load(fh)
        if p.get("format") != FORMAT_PROY:
            raise nucleo.BuilderError("ese archivo no es un proyecto del builder")
        self.proy = p
        self.proy.setdefault("mod", proyecto_vacio()["mod"])
        self.proy.setdefault("discos", [])
        self.proy.setdefault("retirar", [])
        for d in self.proy["discos"]:
            d.setdefault("versiones", [])
            d.setdefault("descripcion", "")
            d.setdefault("nombre", "")
        self.ruta_proyecto = ruta
        if recordar:
            self._recordar(ultimo_proyecto=os.path.abspath(ruta))
        self._poner_datos_en_ui()
        self.sel = 0 if self.proy["discos"] else None
        self._log("Proyecto abierto: %s (%d disco(s))." % (os.path.basename(ruta),
                                                            len(self.proy["discos"])))
        rp = self.proy.get("romfs") or ""
        if rp and os.path.isdir(rp):
            if self.inv is None:
                self.var_romfs.set(rp)
                self._cargar_dump()
                return
            try:
                r2 = dump_mod.resolver(rp)
            except Exception:  # noqa: BLE001 — la carpeta del proyecto ya no sirve
                r2 = None
            if r2 and os.path.normcase(r2.romfs) != os.path.normcase(self.romfs_resuelto or ""):
                self.var_romfs.set(rp)
                self._cargar_dump()
                return
        self._refrescar_todo()

    def _poner_datos_en_ui(self):
        self._cargando_editor = True
        try:
            m = self.proy["mod"]
            self.var_id.set(m.get("id", ""))
            self._id_prev = m.get("id", "")
            self.var_mname.set(m.get("name", ""))
            ver = m.get("version", "0.1.0")
            try:
                ver = nucleo.normalizar_version(ver)
            except nucleo.BuilderError:
                pass
            self.var_ver.set(ver)
            aut = m.get("authors", [])
            if isinstance(aut, str):
                aut = [a.strip() for a in aut.split(",") if a.strip()]
            self.var_aut.set(", ".join(aut))
            self.txt_mdesc.delete("1.0", "end")
            self.txt_mdesc.insert("1.0", m.get("descripcion", ""))
            if self.proy.get("romfs"):
                self.var_romfs.set(self.proy["romfs"])
        finally:
            self._cargando_editor = False
        self.lbl_id_aviso.configure(text="")

    # ------------------------------------------------- packs en la Recompia
    def _mods_dir(self):
        romfs = self.romfs_resuelto or self.var_romfs.get().strip()
        if not romfs:
            return None
        recompia = dump_mod.recompia_de(romfs)
        if not recompia:
            return None
        return os.path.join(recompia, "mods")

    def _refrescar_packs(self):
        mods = self._mods_dir()
        self.packs = packs_en_directorio(mods) if mods else []
        vals = []
        for p in self.packs:
            estado = "continuar" if p["proyecto"] else "sin proyecto guardado"
            vals.append("%s %s · %s" % (p["id"], p["version"], estado))
        self.cb_pack.configure(values=vals)
        if vals:
            if self.var_pack.get() not in vals:
                self.var_pack.set(vals[0])
            self.btn_abrir_pack.configure(state="normal")
        else:
            self.var_pack.set("")
            self.btn_abrir_pack.configure(state="disabled")

    def _auto_retomar_pack(self):
        if not self.packs:
            return
        con = [p for p in self.packs if p["proyecto"]]
        if not con:
            self._log("Hay %d pack(s) en tu Recompia sin proyecto guardado: ábrelo en "
                      "«Packs en tu Recompia» si quieres continuarlo." % len(self.packs))
            return
        p = con[0]
        try:
            self._cargar_proyecto(p["proyecto"], recordar=False)
            self._log("Pack encontrado en tu Recompia: %s %s (%d disco(s)). Puedes añadir "
                      "discos y volver a construir: se reemplaza el mismo pack."
                      % (p["id"], p["version"], len(self.proy["discos"])))
        except Exception as exc:  # noqa: BLE001
            self._log("No se pudo retomar el pack de tu Recompia: %s" % exc, error=True)

    def _abrir_pack_combo(self):
        i = self.cb_pack.current()
        if i < 0 or i >= len(self.packs):
            return
        p = self.packs[i]
        if p["proyecto"]:
            try:
                self._cargar_proyecto(p["proyecto"])
            except Exception as exc:  # noqa: BLE001
                messagebox.showerror("GBSound Mixtapes",
                                     "No se pudo abrir el proyecto de ese pack:\n\n%s" % exc,
                                     parent=self.root)
            return
        datos = leer_manifest_pkmod(p["pkmod"])
        if not messagebox.askyesno(
                "GBSound Mixtapes",
                "El pack %s %s no tiene proyecto guardado (se hizo con otra versión del "
                "builder).\n\nSi lo abres, sus discos actuales se sustituyen por los que "
                "pongas ahora al reconstruir. ¿Continuar?"
                % (p["id"], p["version"]), parent=self.root):
            return
        self.proy = proyecto_vacio()
        self.proy["mod"] = {
            "id": p["id"], "name": datos.get("name") or p["id"],
            "version": p["version"],
            "authors": datos.get("authors") or self.proy["mod"]["authors"],
            "descripcion": datos.get("description") or "",
        }
        self.ruta_proyecto = None
        self.sel = None
        self._poner_datos_en_ui()
        self._refrescar_todo()
        self._log("Abierto el pack %s %s para continuarlo: añade discos y pulsa "
                  "«Construir .pkmod»." % (p["id"], p["version"]))

    # --------------------------------------------------------- biblioteca
    def _proyectos_guardados(self):
        """Proyectos del builder disponibles para juntar: PROY_DIR y packs con proyecto."""
        rutas = []
        vistos = set()

        def ver(r):
            if not r or not os.path.isfile(r):
                return
            k = os.path.normcase(os.path.abspath(r))
            if k not in vistos:
                vistos.add(k)
                rutas.append(os.path.abspath(r))

        try:
            for nombre in sorted(os.listdir(PROY_DIR)):
                if nombre.lower().endswith(".proyecto.json"):
                    ver(os.path.join(PROY_DIR, nombre))
        except OSError:
            pass
        for p in getattr(self, "packs", []) or []:
            if p.get("proyecto"):
                ver(p["proyecto"])
        ver(getattr(self, "ruta_proyecto", None))
        return rutas

    def _juntar_packs(self):
        if self.ocupado:
            return
        if not self.inv:
            messagebox.showinfo("GBSound Mixtapes", "Primero carga tu juego (paso 1).",
                                parent=self.root)
            return
        items = []
        for r in self._proyectos_guardados():
            try:
                p = bib_mod.leer_pack(r)
            except Exception:  # noqa: BLE001 — un json suelto no debe romper la lista
                continue
            pistas = sum(len(d.get("versiones") or []) for d in p["discos"])
            items.append({"ruta": r, "proy": p, "pistas": pistas})
        if len(items) < 2:
            messagebox.showinfo(
                "GBSound Mixtapes",
                "Para juntar hace falta que haya al menos dos proyectos guardados.\n\n"
                "Guarda cada pack con «Guardar proyecto…» (o desde «Packs en tu "
                "Recompia») y vuelve a pulsar «Juntar packs…».",
                parent=self.root)
            return
        sel = self._dialogo_biblioteca(items)
        if not sel:
            return
        destino = self._preguntar_destino(nombre_pkmod(sel["id"], sel["version"]))
        if not destino:
            return
        out_dir, directo = destino
        self._avance = Avance(sel["pistas"])
        self._empaq_desde = None
        self._en_hilo(lambda: self._tarea_biblioteca(sel, out_dir, directo),
                      "Construyendo la biblioteca…")
        self._avance_ui(self._avance)
        self.pbar.configure(value=0)

    def _dialogo_biblioteca(self, items):
        """Ventana para elegir 2+ proyectos y los datos del .pkmod biblioteca."""
        dlg = tk.Toplevel(self.root)
        dlg.title("Juntar varios packs en una biblioteca")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.resizable(False, False)
        ttk.Label(dlg, padding=(10, 8, 10, 2),
                  text="Elige los packs que van a vivir juntos (Ctrl+clic para varios):").pack(anchor="w")
        lb = tk.Listbox(dlg, selectmode="extended", height=10, width=92,
                        exportselection=False)
        lb.pack(padx=10, pady=4, fill="both")
        for i, it in enumerate(items):
            p = it["proy"]
            lb.insert("end", "%s · %d disco(s) · %d canción(es) — %s"
                      % (bib_mod.etiqueta_pack(p), len(p["discos"]), it["pistas"],
                         os.path.basename(it["ruta"])))
            lb.selection_set(i)
        f = ttk.Frame(dlg, padding=(10, 6, 10, 2))
        f.pack(fill="x")
        ttk.Label(f, text="id:").pack(side="left")
        var_id = tk.StringVar(value="gbsound-mixtapes-biblioteca")
        ttk.Entry(f, textvariable=var_id, width=26).pack(side="left", padx=(2, 8))
        ttk.Label(f, text="Nombre:").pack(side="left")
        var_nombre = tk.StringVar(value="GBSound Mixtapes — biblioteca")
        ttk.Entry(f, textvariable=var_nombre, width=34).pack(side="left", padx=(2, 8))
        ttk.Label(f, text="Versión:").pack(side="left")
        var_ver = tk.StringVar(value="0.1.0")
        ttk.Entry(f, textvariable=var_ver, width=10).pack(side="left", padx=2)
        ttk.Label(dlg, padding=(10, 0, 10, 4), wraplength=640, justify="left",
                  text="Se construye un solo .pkmod con los discos de todos los packs "
                       "elegidos: un único contenedor, banco y srst. Instálalo en lugar "
                       "de los packs sueltos (que no se suman entre sí).").pack(anchor="w")
        res = {}

        def aceptar():
            idxs = list(lb.curselection())
            if len(idxs) < 2:
                messagebox.showinfo("GBSound Mixtapes",
                                    "Elige al menos dos packs (Ctrl+clic para varios).",
                                    parent=dlg)
                return
            mi_id = var_id.get().strip()
            if not validar_id(mi_id):
                messagebox.showerror("GBSound Mixtapes", AVISO_ID, parent=dlg)
                return
            try:
                ver = nucleo.normalizar_version(var_ver.get().strip())
            except nucleo.BuilderError:
                messagebox.showerror("GBSound Mixtapes", AVISO_VERSION, parent=dlg)
                return
            elegidos = [items[i] for i in idxs]
            autores = [a.strip() for a in self.var_aut.get().split(",") if a.strip()] or ["Edu"]
            meta = {"id": mi_id, "name": var_nombre.get().strip() or mi_id,
                    "version": ver, "authors": autores}
            try:
                fusion, _rep = bib_mod.componer(
                    [(bib_mod.etiqueta_pack(it["proy"]), it["proy"]) for it in elegidos],
                    mod=meta, romfs=self.romfs_resuelto or self.var_romfs.get().strip())
            except bib_mod.BibliotecaError as exc:
                messagebox.showerror("GBSound Mixtapes",
                                     "No se pueden juntar esos packs:\n\n%s" % exc,
                                     parent=dlg)
                return
            res["sel"] = {
                "id": mi_id, "name": meta["name"], "version": ver, "authors": autores,
                "descripcion": fusion["mod"].get("descripcion", ""),
                "rutas": [it["ruta"] for it in elegidos],
                "pistas": sum(it["pistas"] for it in elegidos),
            }
            dlg.destroy()

        def cancelar():
            res["sel"] = None
            dlg.destroy()

        b = ttk.Frame(dlg, padding=(10, 4, 10, 10))
        b.pack(fill="x")
        ttk.Button(b, text="Cancelar", command=cancelar).pack(side="right")
        ttk.Button(b, text="Construir biblioteca", command=aceptar).pack(side="right", padx=6)
        self.root.wait_window(dlg)
        return res.get("sel")

    def _tarea_biblioteca(self, sel, out_dir, directo):
        m = {"id": sel["id"], "name": sel["name"], "version": sel["version"],
             "authors": sel["authors"], "descripcion": sel["descripcion"]}
        nombre_base = "%s-%s" % (m["id"], m["version"])
        carpeta = os.path.join(BUILD_DIR, nombre_base + ".biblioteca")
        if os.path.isdir(carpeta):
            shutil.rmtree(carpeta, ignore_errors=True)
        os.makedirs(BUILD_DIR, exist_ok=True)
        os.makedirs(out_dir, exist_ok=True)
        tecnico = []
        avance = self._avance

        def log_cb(s):
            tecnico.append(s)
            if avance.procesar(s):
                self.cola.put(("avance", {"paso": avance.paso, "pct": avance.pct,
                                          "texto": avance.texto(), "hechos": avance.hechos,
                                          "unidades": avance.unidades}))

        ts = time.time()
        proys = [bib_mod.leer_pack(r) for r in sel["rutas"]]
        bib_mod.construir_biblioteca(self.romfs_resuelto, proys, carpeta, mod=m,
                                     log=log_cb, work_dir=os.path.join(carpeta, "entrada"))
        avance.marcar_empaquetando()
        self.cola.put(("avance", {"paso": 4, "pct": avance.pct, "texto": avance.texto(),
                                  "hechos": avance.hechos, "unidades": avance.unidades,
                                  "empaquetando": True}))
        compilar = nucleo.compilar_pkmod(carpeta, self.romfs_resuelto, out_dir, log=log_cb)
        pkg = compilar.get("package") if isinstance(compilar, dict) else getattr(compilar, "package", None)
        if not pkg or not os.path.exists(pkg):
            cand = os.path.join(out_dir, nombre_base + ".pkmod")
            pkg = cand if os.path.exists(cand) else pkg
        if not pkg or not os.path.exists(pkg):
            raise nucleo.BuilderError("No se pudo crear el archivo del pack en %s" % out_dir)
        retirados = []
        if directo:
            retirados = retirar_pkmods_del_mismo_id(out_dir, m["id"], conservar=pkg)
        try:
            bib_mod.guardar_biblioteca(os.path.join(PROY_DIR, m["id"] + ".biblioteca.json"),
                                       list(sel["rutas"]), mod=m)
        except OSError:
            pass
        shutil.rmtree(carpeta, ignore_errors=True)
        try:
            with open(os.path.join(BUILD_DIR, nombre_base + ".log"), "w",
                      encoding="utf-8", newline="\n") as fh:
                fh.write("\n".join(tecnico) + "\n")
        except OSError:
            pass
        self.cola.put(("construido", {"pkg": pkg, "bytes": os.path.getsize(pkg),
                                      "dir": os.path.dirname(os.path.abspath(pkg)),
                                      "directo": directo, "seg": time.time() - ts,
                                      "id": m["id"], "version": m["version"],
                                      "retirados": retirados,
                                      "biblioteca": len(sel["rutas"])}))

    # ---------------------------------------------------------- construir
    def _construir(self):
        if self.ocupado:
            return
        if not self.inv:
            messagebox.showinfo("GBSound Mixtapes", "Primero carga tu juego (paso 1).",
                                parent=self.root)
            return
        self._volcar_proy()
        err = self._validar_para_construir()
        if err:
            messagebox.showerror("Faltan cosas", "No se puede construir todavía:\n\n" + err,
                                 parent=self.root)
            return
        if len(self.proy["discos"]) > 10:
            maximo = min(sum(len(d.get("versiones") or []) for d in self.proy["discos"]),
                         len(self.inv.retirables()))
            sel = self._dialogo_retirada(maximo)
            if sel is None:
                self._log("Construcción cancelada en la lista de retirada.")
                return
            self.proy["retirar"] = sel
            self._log("Retirada: %d disco(s) del juego (%s)."
                      % (len(sel), ", ".join(str(r) for r in sel) or "ninguno"))
        else:
            self.proy["retirar"] = []
        destino = self._preguntar_destino()
        if not destino:
            return
        out_dir, directo = destino
        snap = copy.deepcopy(self.proy)
        self._avance = Avance(sum(len(d["versiones"]) for d in snap["discos"]))
        self._empaq_desde = None
        self._en_hilo(lambda: self._tarea_construir(snap, out_dir, directo),
                      "Construyendo el pack…")
        self._avance_ui(self._avance)
        self.pbar.configure(value=0)

    def _preguntar_destino(self, nombre=None):
        """Pregunta dónde dejar el .pkmod. Devuelve (carpeta, directo) o None."""
        mods = self._mods_dir()
        ver = self._version_normalizada()
        nombre = nombre or nombre_pkmod(self.var_id.get().strip(), ver)
        dlg = tk.Toplevel(self.root)
        dlg.title("¿Dónde quieres el pack?")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.resizable(False, False)
        ttk.Label(dlg, text="¿Qué quieres hacer con el pack?", padding=8).pack(anchor="w")
        var = tk.StringVar(value="directo" if (mods and os.path.isdir(mods)) else "otro")
        f = ttk.Frame(dlg, padding=(12, 4, 12, 8))
        f.pack(fill="both")
        op1 = ttk.Radiobutton(
            f, variable=var, value="directo",
            text="Instalarlo en mi Recompia y usarlo ya\n    → %s" % (
                os.path.join(mods, nombre) if mods else "(no se encontró Recompia)"),
            state="normal" if (mods and os.path.isdir(mods)) else "disabled")
        op1.pack(anchor="w", pady=4)
        op2 = ttk.Radiobutton(f, variable=var, value="otro",
                              text="Guardarlo en otra carpeta (yo elijo cuál)")
        op2.pack(anchor="w", pady=4)
        res = {}

        def aceptar():
            res["v"] = var.get()
            dlg.destroy()

        def cancelar():
            res["v"] = None
            dlg.destroy()

        b = ttk.Frame(dlg, padding=(12, 4, 12, 10))
        b.pack(fill="x")
        ttk.Button(b, text="Cancelar", command=cancelar).pack(side="right")
        ttk.Button(b, text="Continuar", command=aceptar).pack(side="right", padx=6)
        dlg.wait_window()
        if not res.get("v"):
            return None
        if res["v"] == "directo":
            return (mods, True)
        inicial = self.prefs.get("ultima_salida") or os.path.join(KIT, "build")
        out_dir = filedialog.askdirectory(
            title="Elige la carpeta donde guardar el .pkmod", initialdir=inicial,
            mustexist=False, parent=self.root)
        if not out_dir:
            return None
        self._recordar(ultima_salida=out_dir)
        return (out_dir, False)

    def _version_normalizada(self):
        try:
            return nucleo.normalizar_version(self.var_ver.get().strip())
        except nucleo.BuilderError:
            return self.var_ver.get().strip() or "0.1.0"

    def _validar_para_construir(self):
        p = self.proy
        m = p["mod"]
        errs = []
        if self.inv is not None and self.inv.base_name != "3.0.0":
            errs.append("• Tu juego es la versión %s y este builder solo construye mods con la "
                        "3.0.0. Puedes ver el catálogo y los iconos, pero no construir."
                        % version_legible(self.inv.base_name))
        if not validar_id(m.get("id", "")):
            errs.append("• " + AVISO_ID)
        try:
            nucleo.normalizar_version(m.get("version", ""))
        except nucleo.BuilderError:
            errs.append("• " + AVISO_VERSION)
        if not m.get("name"):
            errs.append("• Falta el nombre del pack.")
        if not m.get("authors"):
            errs.append("• Falta el autor.")
        if not p["discos"]:
            errs.append("• No hay ningún disco: pulsa «+ Nuevo disco».")
        tot = 0
        for i, d in enumerate(p["discos"], 1):
            if not (d.get("nombre") or "").strip():
                errs.append("• Disco %d: falta el nombre." % i)
            elif len(d["nombre"]) > MAX_NOMBRE:
                errs.append("• Disco %d: el nombre es demasiado largo (máx. %d caracteres)."
                            % (i, MAX_NOMBRE))
            if not (d.get("descripcion") or "").strip():
                errs.append("• Disco %d: falta la descripción." % i)
            elif len(d["descripcion"]) > MAX_DESC:
                errs.append("• Disco %d: la descripción pasa de %d caracteres (%d)."
                            % (i, MAX_DESC, len(d["descripcion"])))
            if d.get("apariencia") is None:
                errs.append("• Disco %d: falta el icono (elígelo en «Catálogo de iconos»)." % i)
            elif self.inv and d["apariencia"] not in {a.head_row for a in self.aps}:
                errs.append("• Disco %d: el icono elegido no existe en tu juego." % i)
            vs = d.get("versiones") or []
            if not (1 <= len(vs) <= MAX_POR_DISCO):
                errs.append("• Disco %d: tiene que llevar de 1 a %d canciones (tiene %d)."
                            % (i, MAX_POR_DISCO, len(vs)))
            for v in vs:
                if not os.path.exists(v.get("wav", "")) and not os.path.exists(v.get("ruta", "")):
                    errs.append("• Disco %d, canción «%s»: falta el archivo de música."
                                % (i, v.get("titulo")))
            tot += len(vs)
        if self.inv is not None:
            quedan = self.inv.capacidad()["filas_libres_cues"] // max(1, self.inv.n_listas)
            if tot > quedan:
                errs.append("• Son %d canciones y en tu juego caben %d." % (tot, quedan))
        ret = [int(r) for r in (p.get("retirar") or [])]
        if len(set(ret)) != len(ret):
            errs.append("• Retirada: hay discos repetidos.")
        if self.inv is not None and ret:
            validos = {d.row for d in self.inv.retirables()}
            estaticos = {d.row for d in self.inv.estaticos()}
            for r in ret:
                if r in estaticos:
                    errs.append("• Retirada: el disco %d es uno de los 10 discos fijos de la "
                                "balda y no se puede quitar." % r)
                elif r not in validos:
                    errs.append("• Retirada: el disco %d no es un disco del juego que se pueda "
                                "retirar del reparto." % r)
        if len(ret) > tot:
            errs.append("• Retirada: %d disco(s) y solo insertas %d canción(es): el tope es el nº "
                        "de canciones insertadas." % (len(ret), tot))
        if ret and len(p["discos"]) <= 10:
            errs.append("• Retirada: solo se ofrece con más de 10 discos nuevos (tienes %d)."
                        % len(p["discos"]))
        if not os.path.exists(os.path.join(p.get("romfs", ""), "LD_C0_R.BIN")):
            errs.append("• La carpeta del juego no es válida: vuelve a cargarla (paso 1).")
        return "\n".join(errs)

    def _dialogo_retirada(self, maximo):
        """Lista de discos del juego que se pueden retirar del reparto (nunca los 10 fijos).

        Devuelve las filas marcadas (puede ser vacía) o None si se cancela la
        construcción. Solo se llama con más de 10 discos nuevos.
        """
        ret = self.inv.retirables()
        prev = set(self.proy.get("retirar") or ())
        dlg = tk.Toplevel(self.root)
        dlg.title("Retirar discos del juego del reparto")
        dlg.transient(self.root)
        dlg.grab_set()
        out = {"sel": None}
        ttk.Label(dlg, padding=(10, 10, 10, 4), wraplength=780, justify="left", text=(
            "Tu pack crea %d discos nuevos (más de 10): los tesoros del juego se reparten "
            "entre más discos y toca a menos. Si quieres, puedes retirar discos del juego "
            "del reparto (reliquias, fósiles y peluches).\n"
            "· Marca como máximo %d disco(s) (los mismos que canciones insertas).\n"
            "· Los 10 discos fijos de la balda no salen aquí y no se tocan.\n"
            "· A los marcados solo se les quita su sitio en el reparto; su nombre, su "
            "descripción y sus canciones quedan intactos.\n"
            "· Puedes no marcar ninguno: el pack se construye igual."
            % (len(self.proy["discos"]), maximo))).pack(anchor="w")
        cont = ttk.Frame(dlg, padding=(10, 4))
        cont.pack(fill="both", expand=True)
        vars_ = {}
        for i, d in enumerate(ret):
            v = tk.BooleanVar(value=d.row in prev)
            vars_[d.row] = v
            ttk.Checkbutton(cont, variable=v, text=self._nombre_disco_vanilla(d.row)).grid(
                row=i % 16, column=i // 16, sticky="w", padx=6, pady=1)
        pie = ttk.Frame(dlg, padding=(10, 4, 10, 10))
        pie.pack(fill="x")
        est = ttk.Label(pie, foreground="#a31414")
        est.pack(side="right", padx=6)

        def _ok():
            sel = sorted(r for r, v in vars_.items() if v.get())
            if len(sel) > maximo:
                est.configure(text="Marcados %d > tope %d" % (len(sel), maximo))
                dlg.bell()
                return
            out["sel"] = sel
            dlg.destroy()

        ttk.Button(pie, text="Aceptar", command=_ok).pack(side="left")
        ttk.Button(pie, text="Cancelar", command=dlg.destroy).pack(side="left", padx=6)
        dlg.wait_window()
        return out["sel"]

    def _tarea_construir(self, snap, out_dir, directo):
        m = snap["mod"]
        ver = nucleo.normalizar_version(m["version"])
        m["version"] = ver
        nombre_base = "%s-%s" % (m["id"], ver)
        carpeta = os.path.join(BUILD_DIR, nombre_base + ".pack")
        if os.path.isdir(carpeta):
            shutil.rmtree(carpeta, ignore_errors=True)
        os.makedirs(BUILD_DIR, exist_ok=True)
        os.makedirs(out_dir, exist_ok=True)
        tecnico = []
        avance = self._avance

        def log_cb(s):
            tecnico.append(s)
            if avance.procesar(s):
                self.cola.put(("avance", {"paso": avance.paso, "pct": avance.pct,
                                          "texto": avance.texto(), "hechos": avance.hechos,
                                          "unidades": avance.unidades}))

        ts = time.time()
        nucleo.construir(snap["romfs"], snap["discos"], carpeta, mod_id=m["id"],
                         mod_name=m["name"], version=ver, authors=m["authors"],
                         descripcion=m.get("descripcion", ""),
                         retirar=tuple(snap.get("retirar") or ()),
                         work_dir=os.path.join(carpeta, "entrada"), log=log_cb)
        avance.marcar_empaquetando()
        self.cola.put(("avance", {"paso": 4, "pct": avance.pct, "texto": avance.texto(),
                                  "hechos": avance.hechos, "unidades": avance.unidades,
                                  "empaquetando": True}))
        compilar = nucleo.compilar_pkmod(carpeta, snap["romfs"], out_dir, log=log_cb)
        pkg = compilar.get("package") if isinstance(compilar, dict) else getattr(compilar, "package", None)
        if not pkg or not os.path.exists(pkg):
            cand = os.path.join(out_dir, nombre_base + ".pkmod")
            pkg = cand if os.path.exists(cand) else pkg
        if not pkg or not os.path.exists(pkg):
            raise nucleo.BuilderError("No se pudo crear el archivo del pack en %s" % out_dir)
        # la carpeta de trabajo no se queda en mods: se borra al terminar
        shutil.rmtree(carpeta, ignore_errors=True)
        # al instalar en la Recompia, la versión anterior del mismo id se retira
        retirados = []
        if directo:
            retirados = retirar_pkmods_del_mismo_id(out_dir, m["id"], conservar=pkg)
        # el trabajo técnico (traza del núcleo) queda en un .log fuera de mods
        try:
            with open(os.path.join(BUILD_DIR, nombre_base + ".log"), "w",
                      encoding="utf-8", newline="\n") as fh:
                fh.write("\n".join(tecnico) + "\n")
        except OSError:
            pass
        # memoria del pack para retomarlo desde la carpeta mods
        snap = dict(snap)
        snap["mod"] = dict(m)
        try:
            self._escribir_proyecto(os.path.join(PROY_DIR, m["id"] + ".proyecto.json"), snap)
        except OSError:
            pass
        self.cola.put(("construido", {"pkg": pkg, "bytes": os.path.getsize(pkg),
                                      "dir": os.path.dirname(os.path.abspath(pkg)),
                                      "directo": directo, "seg": time.time() - ts,
                                      "id": m["id"], "version": ver,
                                      "retirados": retirados}))

    # ------------------------------------------------- ui de avance/errores
    def _avance_ui(self, d):
        if isinstance(d, Avance):
            self.pbar.configure(value=d.pct)
            self.lbl_prog.configure(text=d.texto())
            self.lbl_pct.configure(text="%d %%" % d.pct)
            return
        self.pbar.configure(value=d.get("pct", 0))
        self._avance_texto = d.get("texto", "")
        self.lbl_prog.configure(text=self._avance_texto)
        self.lbl_pct.configure(text="%d %%" % d.get("pct", 0))
        if d.get("empaquetando"):
            self._empaq_desde = time.time()
            self._timer_empaq = True
            self.root.after(500, self._tictac_empaq)

    def _tictac_empaq(self):
        if not self._timer_empaq or self._empaq_desde is None:
            return
        seg = int(time.time() - self._empaq_desde)
        self.lbl_prog.configure(text="Paso 4 de 4 · Empaquetando .pkmod — %d s" % seg)
        self.root.after(500, self._tictac_empaq)

    def _hecho_construir(self, d):
        self._timer_empaq = False
        self._fin_ocupado("Pack listo", color=COLOR_OK)
        self.pbar.configure(value=100)
        self.lbl_prog.configure(text="Pack listo")
        self.lbl_pct.configure(text="100 %")
        self.ultimo_pkmod = d["pkg"]
        self._recordar(ultimo_pkmod=d["pkg"])
        retirados = d.get("retirados") or []
        aviso_retirada = ""
        if retirados:
            if len(retirados) == 1:
                r = retirados[0]
                aviso_retirada = (
                    "Se sustituyó la versión anterior: %s %s. El paquete anterior queda "
                    "guardado en mods/_retirados/ y ya no se carga."
                    % (r.get("id") or "?", r.get("version") or "?"))
            else:
                aviso_retirada = (
                    "Se sustituyeron las versiones anteriores: %s. Quedan guardadas en "
                    "mods/_retirados/ y ya no se cargan."
                    % ", ".join("%s %s" % (r.get("id") or "?",
                                           r.get("version") or "?") for r in retirados))
            self._log("Versión anterior retirada: %s" % ", ".join(
                "%s → %s" % (r.get("archivo", "?"), r.get("destino", "?")) for r in retirados))
        self._log("Pack listo: %s (%s, %.0f s)%s" % (
            d["pkg"], fmt_bytes(d["bytes"]), d["seg"],
            (" — " + aviso_retirada) if aviso_retirada else ""))
        self._refrescar_packs()
        n_bib = d.get("biblioteca")
        que = ("Biblioteca de %d packs" % n_bib) if n_bib else "Pack"
        if d.get("directo"):
            cuerpo = ("Ya está instalado en tu Recompia:\n\n%s\n\nTamaño: %s\n\n"
                      % (d["pkg"], fmt_bytes(d["bytes"])))
            if aviso_retirada:
                cuerpo += aviso_retirada + "\n\n"
            cuerpo += "Abre el juego y entra en Mods para usarlo."
        else:
            cuerpo = ("%s guardado en:\n\n%s\n\nTamaño: %s\n\nCopia el archivo .pkmod a la "
                      "carpeta mods de tu Recompia (o instálalo con Modtopia) para usarlo."
                      % (que, d["pkg"], fmt_bytes(d["bytes"])))
        cuerpo += ("\n\nPuedes tener varios packs de discos a la vez: júntalos con «Juntar "
                   "packs…» y se construye un solo .pkmod con los discos de todos. Dos packs "
                   "sueltos instalados a la vez no se suman (comparten los ficheros del juego).")
        messagebox.showinfo("GBSound Mixtapes — pack listo", cuerpo, parent=self.root)

    def _error(self, msg):
        self._timer_empaq = False
        self._fin_ocupado("Error", color=COLOR_ERROR)
        self.pbar.configure(value=0)
        self.lbl_pct.configure(text="")
        self._log("No se pudo terminar: %s" % msg, error=True)
        messagebox.showerror("GBSound Mixtapes", "No se pudo terminar:\n\n%s" % msg, parent=self.root)


def diagnostico_entorno() -> dict:
    """Qué lleva dentro el programa: versiones y rutas de las piezas que usa."""
    import platform  # noqa: PLC0415
    est = deps_mod.asegurar_backend()
    datos = {"frozen": est.get("frozen"), "python": platform.python_version(),
             "executable": sys.executable, "numpy": None, "imagecodecs": None,
             "PIL": None, "ffmpeg": est.get("ffmpeg"), "ffmpeg_version": None}
    for clave, modulo in (("numpy", "numpy"), ("imagecodecs", "imagecodecs"),
                          ("PIL", "PIL")):
        try:
            m = __import__(modulo)
            datos[clave] = getattr(m, "__version__", "?")
        except Exception:  # noqa: BLE001 — se informa en el diagnóstico
            datos[clave] = None
    if datos["ffmpeg"]:
        try:
            import subprocess  # noqa: PLC0415
            r = subprocess.run([datos["ffmpeg"], "-version"], capture_output=True,
                               text=True, timeout=30)
            datos["ffmpeg_version"] = (r.stdout or "").splitlines()[0] if r.stdout else None
        except Exception:  # noqa: BLE001
            pass
    # prueba real del decodificador de texturas: un bloque BC7 de 4x4 a ceros
    datos["bcn_decode"] = None
    try:
        import imagecodecs  # noqa: PLC0415
        import numpy as np  # noqa: PLC0415
        datos["bcn_decode"] = int(np.asarray(
            imagecodecs.bcn_decode(bytes(16), imagecodecs.BCN.FORMAT.BC7,
                                   shape=(4, 4, 4))).shape[0])
    except Exception as exc:  # noqa: BLE001 — se informa en el diagnóstico
        datos["bcn_decode"] = "ERROR %s: %s" % (type(exc).__name__, exc)
    return datos


def diagnostico_iconos(romfs: str) -> dict:
    """Prueba real de una miniatura del dump (para saber por qué no se pinta)."""
    out = {"romfs": romfs, "backend": deps_mod.asegurar_backend()}
    try:
        res = dump_mod.resolver(romfs)
        inv = inv_mod.cargar(res.romfs)
        aps = inv.apariencias_usadas()
        out["apariencias"] = len(aps)
        if aps:
            a = aps[0]
            out["apariencia"] = a.head_row
            out["sprite_info"] = a.sprite_info
            out["pagina"] = iconos_mod.pagina_debug(res.romfs, a.sprite_info)
            im = iconos_mod.miniatura(res.romfs, a.sprite_info, 96)
            out["miniatura"] = None if im is None else list(im.size)
    except Exception as exc:  # noqa: BLE001 — diagnóstico
        import traceback  # noqa: PLC0415
        out["error"] = "%s: %s" % (type(exc).__name__, exc)
        out["traza"] = traceback.format_exc()[-1500:]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=APP_TITULO)
    ap.add_argument("--romfs", default="", help="carpeta de Recompia o dump (nup_dump/base/romfs)")
    ap.add_argument("--proyecto", default="", help="proyecto .json a cargar")
    ap.add_argument("--captura", default="", help="(prueba) guarda captura de la ventana y sale")
    ap.add_argument("--pestana", default="", help="(prueba) pestaña a mostrar: discos, catalogo, ayuda")
    ap.add_argument("--diagnostico", default="",
                    help="(prueba) escribe en ese fichero qué lleva dentro el programa y sale")
    ap.add_argument("--diagnostico-iconos", default="",
                    help="(prueba) prueba a pintar un icono del dump de --romfs y escribe el resultado")
    a = ap.parse_args(argv)
    if a.diagnostico or a.diagnostico_iconos:
        datos = diagnostico_entorno()
        if a.diagnostico_iconos:
            datos["iconos"] = diagnostico_iconos(a.romfs)
        destino = a.diagnostico or a.diagnostico_iconos
        texto = json.dumps(datos, ensure_ascii=False, indent=2)
        with open(destino, "w", encoding="utf-8") as fh:
            fh.write(texto + "\n")
        return 0
    root = tk.Tk()
    app = MixtapeApp(root, romfs=a.romfs, proyecto=a.proyecto)
    if a.pestana:
        mapa = {"discos": app.tab_discos, "catalogo": app.tab_cat, "ayuda": app.tab_ayuda}
        if a.pestana in mapa:
            app.nb.select(mapa[a.pestana])
    if a.captura:
        limite = {"t": time.time() + 90}

        def grabar():
            from PIL import ImageGrab
            try:
                root.attributes("-topmost", True)
                root.lift()
                root.focus_force()
            except Exception:  # noqa: BLE001
                pass
            root.update()
            x, y = root.winfo_rootx(), root.winfo_rooty()
            w, h = root.winfo_width(), root.winfo_height()
            img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
            img.save(a.captura)
            print("captura:", a.captura, img.size)
            root.destroy()

        def esperar():
            if app.ocupado and time.time() < limite["t"]:
                root.after(250, esperar)
                return
            root.after(800, grabar)

        root.after(400, esperar)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
