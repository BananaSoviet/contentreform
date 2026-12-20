#!/usr/bin/env python3
import os, sys, collections
KIT=r"C:/Proyectos/dev/contentreform-kit"; sys.path.insert(0,KIT)
from pokopia.container import ktgl
from pokopia import bases, tables, g1t
from pokopia.tables import registry
ROMFS=r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
entries=ktgl.read_index(os.path.join(ROMFS,"LI_C0_R.IDX"))
bindata=ktgl.read_file(os.path.join(ROMFS,"LD_C0_R.BIN"))
base=bases.identify(os.path.join(ROMFS,"LI_C0_R.IDX"),os.path.join(ROMFS,"LD_C0_R.BIN"),check_md5=True)
tables.activate(base.name)
specs={s.index for s in registry.known(base.name)}
mg=collections.Counter(); ok=0; bad=0; texs=0
for i,e in enumerate(entries):
    if i in specs: continue
    blob=ktgl.unpack_entry(bindata,e,i)
    if not blob: continue
    head=blob[:4]
    if len(head)==4 and all(32<=c<127 for c in head):
        key=head.decode('ascii'); mg[key]+=1
        if key=='GT1G':
            try:
                d=g1t.parse(blob, source_name='#%d'%i); ok+=1; texs+=len(d.textures)
            except Exception:
                bad+=1
print("printable magic groups", mg.most_common(20))
print("unknown GT1G parse ok",ok,"bad",bad,"texturas",texs)
