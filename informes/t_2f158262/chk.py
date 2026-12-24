import os
from capstone import *
from capstone.arm64 import *
NSO=os.environ.get("PKP_NSO_OUT","C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
t=open(os.path.join(NSO,"text.bin"),"rb").read()
md=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN); md.detail=True
for ins in md.disasm(t[0xbc0b4:0xbc120],0x7100000000+0xbc0b4):
    print(hex(ins.address-0x7100000000), ins.mnemonic, ins.op_str, [ (o.type, hex(getattr(o,'imm',0))) for o in ins.operands])
