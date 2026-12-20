#!/usr/bin/env python3
"""Formatos/dimensiones de las 70 entradas GT1G del contenedor KTGL (no .fdata)."""
import json, os, sys, collections
KIT=r"C:/Proyectos/dev/contentreform-kit"; sys.path.insert(0,KIT)
from pokopia.container import ktgl
from pokopia import bases, tables, g1t, textures
from pokopia.tables import registry
ROMFS=r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT=os.path.dirname(os.path.abspath(__file__))
idx=os.path.join(ROMFS,"LI_C0_R.IDX"); binp=os.path.join(ROMFS,"LD_C0_R.BIN")
entries=ktgl.read_index(idx); bindata=ktgl.read_file(binp)
base=bases.identify(idx,binp,check_md5=True); tables.activate(base.name)
specs={s.index for s in registry.known(base.name)}
fmts=collections.Counter(); dims=collections.Counter(); texs=0; ok_entries=0; bad=0; entries_n=0
for i,e in enumerate(entries):
    if i in specs: continue
    blob=ktgl.unpack_entry(bindata,e,i)
    if not blob or blob[:4] != b"GT1G": continue
    entries_n += 1
    try:
        d=g1t.parse(blob, source_name="#%d"%i)
    except Exception:
        bad += 1; continue
    ok_entries += 1
    for t in d.textures:
        texs += 1; fmts[t.format_code]+=1; dims["%dx%d"%(t.width,t.height)]+=1
w=sum(n for c,n in fmts.items() if textures.encodable(c))
wb=sum(n for c,n in fmts.items() if c in textures.ENCODABLE_BC)
print("entradas GT1G contenedor",entries_n,"ok",ok_entries,"bad",bad,"texturas",texs)
print("formatos", [(("0x%02x"%c),g1t.format_of(c).name,n,textures.encodable(c),c in textures.ENCODABLE_BC) for c,n in sorted(fmts.items(), key=lambda kv:-kv[1])])
print("dimensiones top", dims.most_common(20))
print("writable encodable",w,"/",texs,round(100*w/texs,2) if texs else 0,"%; ENCODABLE_BC",wb,"/",texs,round(100*wb/texs,2) if texs else 0)
json.dump({"entradas":entries_n,"ok":ok_entries,"bad":bad,"texturas":texs,
           "formatos":[{"code":"0x%02x"%c,"nombre":g1t.format_of(c).name,"texturas":n,
                        "writable_encodable":textures.encodable(c),"writable_bc":c in textures.ENCODABLE_BC} for c,n in sorted(fmts.items(), key=lambda kv:-kv[1])],
           "dimensiones":dict(dims.most_common()),"writable_encodable":w,"writable_bc":wb},
          open(os.path.join(OUT,"container-g1t-summary.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
