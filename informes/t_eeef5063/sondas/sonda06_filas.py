# -*- coding: utf-8 -*-
"""Volcado legible de filas de #44 usadas en el save con item, variaciones y modelo."""
from comun_ee import p3, v3, t48, t46, rows3, N, viva, f3, u16, nombre
import struct
from collections import defaultdict, Counter
import os, zlib
HEADER=0x124; PART_COUNT=0x58771F; PART_POOL=0x587723; PART_SIZE=16
RAIZ="C:/games/switch2/Recompia-0.25.5/save"
paths=[RAIZ+"/G00/STGDAT02.BIN",RAIZ+"/G00/STGDAT03.BIN",RAIZ+"/B00/STGDAT01.BIN",
       RAIZ+"/account/020000000000000070636552484e4341/G00/STGDAT01.BIN"]
pu=Counter(); vu=Counter()
for path in paths:
    if not os.path.isfile(path): continue
    raw=open(path,"rb").read(); declared=struct.unpack_from("<i",raw,0x10)[0]
    payload=zlib.decompress(raw[HEADER:declared])
    cnt=struct.unpack_from("<i",payload,PART_COUNT)[0]
    for i in range(cnt):
        loc=struct.unpack_from("<I",payload,PART_POOL+i*PART_SIZE+4)[0]
        v=loc&0xFFF
        if not v: continue
        vu[v]+=1; pu[u16(v3[v],4)]+=1

byp=defaultdict(list)
for i in range(4096):
    if any(v3[i]): byp[u16(v3[i],4)].append(i)

def iteminfo(r):
    it=u16(p3[r],6)
    if not (0<it<N and viva(it)): return None
    row=rows3[it]
    return dict(it=it, name=nombre(it), pocket=row[38], type=f3(row,30), cls=row[42],
                sub=row[43], mat=row[44], use=row[46], usub=row[47], color=row[40],
                dgrp=f3(row,20))

sel=[r for r,_ in pu.most_common(8)]+[2,116]
for r in sel:
    row=p3[r]; it=iteminfo(r)
    print("\n=== #44[%d]  save_uses=%d  item=%s" % (r, pu[r], it))
    flds=[]
    for o in range(0,84,2):
        v=u16(row,o)
        flds.append("%02d:%d"%(o,v))
    print("  u16:", " ".join(flds))
    print("  u8 :", " ".join("%02d:%d"%(o,row[0]) for o in range(0,84) if row[o]!=0))
    vs=byp[r]
    print("  variaciones (%d): " % len(vs))
    for v in vs[:12]:
        vr=v3[v]; m=u16(vr,0)
        mr=t48[m] if 0<m<4096 else b""
        sh=mr[0x5B] if mr else -1; f5f=mr[0x5F] if mr else -1
        d=t46[sh] if 0<=sh<256 else b""
        print("    var %4d uso=%-4d mod %4d g6=%-5d g8=%-4d g10=%-3d g11=%-2d g12=%-5d g14=%-5d shape=%d 5f=%d dims=%s"
              % (v, vu[v], m, u16(vr,6), u16(vr,8), vr[10], vr[11], u16(vr,12), u16(vr,14),
                 sh, f5f, (d[0], d[1], d[2]) if d else None))
