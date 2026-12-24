import os, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
NSO=os.environ.get("PKP_NSO_OUT","C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
BASE=0x7100000000
t=open(os.path.join(NSO,"text.bin"),"rb").read()
md=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN)
for a in sys.argv[1:]:
    s=int(a,16); e=s+0x100
    print("==== 0x%x" % s)
    for ins in md.disasm(t[s:e+0x60], BASE+s):
        print("  %x: %-10s %s" % (ins.address-BASE, ins.mnemonic, ins.op_str))
