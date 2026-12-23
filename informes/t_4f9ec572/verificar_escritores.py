#!/usr/bin/env python3
"""Comprueba los escritores g1s/g1m contra el dump 3.0.0 (solo lectura)."""
import os, sys, hashlib, importlib.util

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl  # noqa: E402
from pokopia import g1s  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "g1m_kit", os.path.join(KIT, "tools", "modelos", "g1m.py"))
g1m = importlib.util.module_from_spec(spec)
sys.modules["g1m_kit"] = g1m
spec.loader.exec_module(g1m)

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
print("dump:", len(entries), "entradas; md5 bin", hashlib.md5(data).hexdigest())

ok_s = 0
tot_s = 0
for i in (6207, 6209, 6291, 6292, 6294, 6295):
    blob = ktgl.unpack_entry(data, entries[i], i)
    pkg = g1s.parse_package(blob)
    ident = g1s.pack_package(pkg) == blob
    probs = g1s.validar(pkg)
    ok_s += int(ident and not probs)
    tot_s += len(blob)
    print("g1s #%d blob=%d shaders=%d roundtrip=%s problemas=%d" %
          (i, len(blob), len(pkg.shaders), ident, len(probs)))
print("g1s: %d/6 identicos, %d B" % (ok_s, tot_s))

ok_m = 0
tot_m = 0
for i in (6204, 6205, 6206):
    blob = ktgl.unpack_entry(data, entries[i], i)
    ent = g1m.parse_entrada_g1m(blob)
    ident = g1m.reconstruir_entrada_g1m(ent) == blob
    probs = g1m.validar_entrada_g1m(ent)
    geo = g1m.geometria(g1m.parse_g1m(blob[12:]))
    ok_m += int(ident and not probs and not g1m.problemas(blob[12:]))
    tot_m += len(blob)
    print("g1m #%d blob=%d chunks=%d geometria=(v=%d i=%d tris=%d) roundtrip=%s problemas=%s" %
          (i, len(blob), len(ent.g1m.chunks), geo["vertices"], geo["indices"],
           geo["triangulos"], ident, probs))
print("g1m: %d/3 identicos, %d B" % (ok_m, tot_m))
