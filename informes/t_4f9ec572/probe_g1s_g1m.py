#!/usr/bin/env python3
"""Sonda: estructura de los 3 g1m y 6 g1s del contenedor 3.0.0 (solo lectura)."""
import os, struct, sys, hashlib

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl  # noqa: E402
from pokopia import g1s  # noqa: E402
import importlib.util
spec = importlib.util.spec_from_file_location("g1m_kit", os.path.join(KIT, "tools", "modelos", "g1m.py"))
g1m = importlib.util.module_from_spec(spec); sys.modules["g1m_kit"] = g1m; spec.loader.exec_module(g1m)

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = os.path.join(ROMFS, "LI_C0_R.IDX")
binp = os.path.join(ROMFS, "LD_C0_R.BIN")
entries = ktgl.read_index(idx)
data = ktgl.read_file(binp)
print("ROMFS entries", len(entries))

for i in (6204, 6205, 6206):
    blob = ktgl.unpack_entry(data, entries[i], i)
    print("\n#%d blob=%d first16=%s" % (i, len(blob), blob[:16].hex()))
    version, offset, size = struct.unpack_from("<III", blob, 0)
    print("  envoltorio: version=%d offset=%d size=%d (len-12=%d)" % (version, offset, size, len(blob)-12))
    body = blob[12:]
    g = g1m.parse_g1m(body)
    print("  G1M ver=%r tamano=%d primer=%d reservado=%d n_chunks=%d problemas=%s" % (
        g["version"], g["tamano"], g["offset_primer_chunk"], g["reservado"], g["n_chunks"], g["problemas"]))
    for c in g["chunks"]:
        print("    chunk magic=%s ver=%r tamano=%d offset=%d" % (c["magic"], c["version"], c["tamano"], c["offset"]))
        if c["magic"] in ("GM1G", "G1MG"):
            gmg = g1m.parse_g1mg(c["datos"])
            print("      GM1G ver=0x%08x tamano=%d plataforma=%r caja=%s n_sec=%d problemas=%s" % (
                gmg["version"], gmg["tamano"], gmg["plataforma"], gmg["caja"], gmg["n_secciones"], gmg["problemas"]))
            for s in gmg["secciones"]:
                print("        sec 0x%08x %-18s tam=%d count=%d offset=%d %s" % (
                    s["magic"], s["tipo"], s["tamano"], s["count"], s["offset"],
                    ("buffers=%d" % len(s.get("buffers", []))) if "buffers" in s else
                    ("submeshes=%d" % len(s.get("submeshes", []))) if "submeshes" in s else ""))
    print("  problemas():", g1m.problemas(body))
    geo = g1m.geometria(g)
    print("  geo: gm1g_version=0x%08x secciones=%s verts=%d idx=%d tris=%d" % (
        geo["gm1g_version"], geo["secciones"], geo["vertices"], geo["indices"], geo["triangulos"]))
    for m in geo["mallas"]:
        print("    malla sub=%d topo=%s v=%d idx=%d tris=%d deg=%d max=%s" % (
            m["submesh"], m["topologia"], m["vertices"], m["indices"], m["triangulos"],
            m["triangulos_degenerados"], m["max_indice"]))

print("\n== g1s ==")
for i in (6207, 6209, 6291, 6292, 6294, 6295):
    blob = ktgl.unpack_entry(data, entries[i], i)
    pkg = g1s.parse_package(blob)
    ok = g1s.pack_package(pkg) == blob
    names = [n.decode("ascii", "replace") for n in pkg.names()]
    totals = [struct.unpack_from("<I", blob, 4 + 8*k)[0] + struct.unpack_from("<I", blob, 4 + 8*k + 4)[0] for k in range(len(pkg.shaders))]
    print("#%d blob=%d count=%d pack_ident=%s sha257=%s" % (i, len(blob), len(pkg.shaders), ok, hashlib.sha256(blob).hexdigest()[:16]))
    print("   names:", names[:6], "..." if len(names) > 6 else "")
    print("   shader sizes:", [s.size for s in pkg.shaders][:10], "..." if len(pkg.shaders) > 10 else "")
