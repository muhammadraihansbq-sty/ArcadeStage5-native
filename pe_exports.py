import struct, sys
def parse_exports(path):
    d=open(path,'rb').read()
    e_lfanew=struct.unpack_from('<I',d,0x3c)[0]
    machine=struct.unpack_from('<H',d,e_lfanew+4)[0]
    nsec=struct.unpack_from('<H',d,e_lfanew+6)[0]
    opt=e_lfanew+24
    magic=struct.unpack_from('<H',d,opt)[0]
    pe64 = magic==0x20b
    # data directories offset
    dd = opt + (112 if pe64 else 96)
    export_rva, export_size = struct.unpack_from('<II', d, dd)
    # section headers
    sec_off = opt + struct.unpack_from('<H',d,e_lfanew+20)[0]
    secs=[]
    for i in range(nsec):
        o=sec_off+i*40
        name=d[o:o+8].rstrip(b'\x00').decode('latin1')
        vsize=struct.unpack_from('<I',d,o+8)[0]
        vaddr=struct.unpack_from('<I',d,o+12)[0]
        rawsize=struct.unpack_from('<I',d,o+16)[0]
        rawptr=struct.unpack_from('<I',d,o+20)[0]
        secs.append((vaddr,vsize,rawptr,rawsize,name))
    def rva2off(rva):
        for vaddr,vsize,rawptr,rawsize,name in secs:
            if vaddr<=rva<vaddr+max(vsize,rawsize):
                return rawptr+(rva-vaddr)
        return None
    print(f"{path}: {'64' if pe64 else '32'}-bit, export rva=0x{export_rva:x} size=0x{export_size:x}")
    if export_rva==0:
        print("  NO EXPORTS")
        return
    o=rva2off(export_rva)
    (Characteristics,TimeDateStamp,Major,Minor,NameRva,Base,NumFuncs,NumNames,AddrFuncs,AddrNames,AddrOrd)=struct.unpack_from('<IIHHIIIIIII',d,o)
    print(f"  dllname rva=0x{NameRva:x} base={Base} funcs={NumFuncs} names={NumNames}")
    no=rva2off(AddrNames); of=rva2off(AddrFuncs)
    names=[]
    for i in range(NumNames):
        nrva=struct.unpack_from('<I',d,no+i*4)[0]
        so=rva2off(nrva)
        end=d.index(b'\x00',so); names.append(d[so:end].decode('latin1'))
    print("  exports:", len(names))
    for nm in names: print("   ",nm)

for p in sys.argv[1:]:
    parse_exports(p)
