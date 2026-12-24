"""Constantes u32 de los ids/hashes de itemcolor en main (movz+movk en text, literal en data/rodata)."""
import os, struct
NSO=os.environ.get("PKP_NSO_OUT","C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
t=open(os.path.join(NSO,"text.bin"),"rb").read(); rod=open(os.path.join(NSO,"rodata.bin"),"rb").read(); dat=open(os.path.join(NSO,"data.bin"),"rb").read()
n=len(t)//4; w=struct.unpack("<%dI"%n, t[:n*4])
C={"kscl_base":0x63fbda46,"kscl_win":0xbaa3f21b,"kscl_otro":0xd0dd82e1,"rec_base":0x3b6a4a42,"rec_win":0x8e97a64d,"rec_otro":0xe38e17c7}
for name,c in C.items():
    lo=c&0xffff; hi=c>>16; raw=struct.pack("<I",c)
    lit_ro=rod.find(raw); lit_da=dat.find(raw)
    hits=0; first=[]
    for i,ins in enumerate(w):
        if (ins&0x7F800000)==0x52800000 and ((ins>>21)&3)==0 and (ins&0xffff)==lo:
            sf=ins>>31; rd=ins&0x1f; ok=(hi==0)
            for k in range(1,8):
                if i+k>=n: break
                w2=w[i+k]
                if (w2&0x7F800000)==0x72800000 and (w2>>31)==sf and ((w2>>21)&3)==1 and (w2&0x1f)==rd:
                    if (w2&0xffff)==hi: ok=True
                    break
                if (w2&0x1f)==rd and ((w2&0x7F800000) in (0x52800000,0x72800000)): break
            if ok:
                hits+=1
                if len(first)<5: first.append(hex(i*4))
    print("%-12s 0x%08x ro=%s data=%s movz_movk=%d %s"%(name,c,hex(0x2890000+lit_ro) if lit_ro>=0 else "-",hex(0x3394000+lit_da) if lit_da>=0 else "-",hits,first))
