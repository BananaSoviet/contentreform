import sys
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.tables import registry
registry.activate("3.0.0")
ts = registry.TABLES
print("specs", len(ts))
for i in sorted(ts):
    s = ts[i]
    if s.source.startswith("censo 3.0.0") or s.source.startswith("docs/CENSO"):
        continue
    print(f"#{i} kind={s.kind} hdr={s.header} stride={s.stride} count={s.count} ver={s.version} fields={len(s.fields)} conf={s.confidence} lang={s.language}")
    for f in s.fields:
        print(f"    +{f.offset} {f.type} {f.name} [{f.confidence}] {f.note[:110]}")
