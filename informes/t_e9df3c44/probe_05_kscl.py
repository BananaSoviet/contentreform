"""05 — Busqueda de tokens en los scripts LCSK (tipo kscl) del dump 3.0.0.

Uso: python probe_05_kscl.py <romfs> [token ...]
Por defecto: paint color skill menu.
Imprime fichero, name_hash, offset y la cadena ASCII que contiene el token.
"""
import os
import sys

from probe_util import KIT
from pokopia import fdata

romfs = sys.argv[1]
toks = [t.encode() for t in (sys.argv[2:] or ["paint", "color", "skill", "menu"])]
n_kscl = 0
hits = 0
vistos = set()
for ruta in fdata.find_fdata(romfs):
    for ent in fdata.iter_entries(ruta):
        if ent.type_ktid != 0x5599AA51:
            continue
        n_kscl += 1
        blob = fdata.read_entry_from(ruta, ent)
        for t in toks:
            p = 0
            while True:
                i = blob.find(t, p)
                if i < 0:
                    break
                s = blob.rfind(b"\x00", 0, i) + 1
                e = blob.find(b"\x00", i)
                ctx = blob[s:e][:90]
                key = (os.path.basename(ruta), ent.name_hash, ctx)
                if key not in vistos:
                    vistos.add(key)
                    if any(k in ctx.lower() for k in
                           (b"paint", b"itemcolor", b"skill", b"color")):
                        print("%s 0x%08x %r" % key)
                        hits += 1
                p = i + 1
print("kscl=%d cadenas_con_token=%d" % (n_kscl, hits))
