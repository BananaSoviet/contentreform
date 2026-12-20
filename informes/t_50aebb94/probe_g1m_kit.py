import importlib.util, os, sys
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
spec = importlib.util.spec_from_file_location("g1m_kit", r"C:/Proyectos/dev/contentreform-kit/tools/modelos/g1m.py")
mod = importlib.util.module_from_spec(spec); sys.modules["g1m_kit"] = mod; spec.loader.exec_module(mod)
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
for i in (6204, 6205, 6206):
    x = ktgl.unpack_entry(b, e[i], i)
    y = x[12:]
    try:
        doc = mod.parse_g1m(y)
        probs = mod.problemas(y)
        print("#%d parse_g1m ok keys=%s problemas=%s" % (i, sorted(doc.keys())[:12], probs[:3]))
    except Exception as exc:
        print("#%d parse_g1m FATAL %r" % (i, exc))
    try:
        cl = mod.clasificar(x)
        print("   clasificar(blob entero):", {k: cl[k] for k in list(cl)[:6]})
    except Exception as exc:
        print("   clasificar FATAL %r" % exc)
