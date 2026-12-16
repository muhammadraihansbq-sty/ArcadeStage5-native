#!/usr/bin/env python3
import struct, sys
PATH = r'F:\InitialD5-Port\original\id5.elf'
data = open(PATH,'rb').read()

e_shoff = struct.unpack_from('<I', data, 32)[0]
e_shentsize = struct.unpack_from('<H', data, 46)[0]
e_shnum = struct.unpack_from('<H', data, 48)[0]
e_shstrndx = struct.unpack_from('<H', data, 50)[0]
e_entry = struct.unpack_from('<I', data, 24)[0]
def sh(i):
    o=e_shoff+i*e_shentsize
    return dict(name=struct.unpack_from('<I',data,o)[0],type=struct.unpack_from('<I',data,o+4)[0],
                addr=struct.unpack_from('<I',data,o+12)[0],offset=struct.unpack_from('<I',data,o+16)[0],
                size=struct.unpack_from('<I',data,o+20)[0],link=struct.unpack_from('<I',data,o+24)[0],
                entsize=struct.unpack_from('<I',data,o+36)[0])
secs=[sh(i) for i in range(e_shnum)]
shstr=secs[e_shstrndx]
sd=data[shstr['offset']:shstr['offset']+shstr['size']]
def name(o):
    e=sd.index(b'\x00',o); return sd[o:e].decode('utf-8','replace')
for s in secs: s['sname']=name(s['name'])

try:
    import capstone
    HAS_CS=True
except Exception as e:
    HAS_CS=False
    print('no capstone:', e)

def disasm(addr, n, label):
    print(f"\n== {label} @ 0x{addr:x} ==")
    # find section
    for s in secs:
        if s['addr']<=addr<s['addr']+s['size']:
            off=s['offset']+(addr-s['addr'])
            code=data[off:off+n]
            if HAS_CS:
                md=capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
                for ins in md.disasm(code, addr):
                    print(f"  0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
            else:
                print(code.hex())
            return
    print('  not in section')

disasm(e_entry, 64, '_start (entry)')

# symbol table .dynsym + .symtab
# find .symtab (type 2) and its linked strtab
for s in secs:
    if s['type']==2: # SYMTAB
        strtab=secs[s['link']]
        st=data[strtab['offset']:strtab['offset']+strtab['size']]
        def sname(o):
            e=st.index(b'\x00',o); return st[o:e].decode('utf-8','replace')
        n=s['size']//s['entsize']
        print(f"\n== .symtab entries: {n} ==")
        targets={'main','_start','__libc_start_main','SEGAAPI_Init','SEGAAPI_CreateBuffer','WinMain','amMain'}
        found=[]
        for i in range(n):
            o=s['offset']+i*s['entsize']
            st_name=struct.unpack_from('<I',data,o)[0]
            st_value=struct.unpack_from('<I',data,o+4)[0]
            st_size=struct.unpack_from('<I',data,o+8)[0]
            st_info=data[o+12]
            st_shndx=struct.unpack_from('<H',data,o+14)[0]
            nm=sname(st_name)
            if nm in targets or (nm.startswith('SEGAAPI') and st_shndx!=0):
                found.append((nm,st_value,st_size,st_shndx,st_info))
        for nm,val,sz,si,info in found:
            print(f"  {nm:40s} value=0x{val:08x} size={sz} shndx={si} info=0x{info:02x}")
        break

# PLT stub disasm for SEGAAPI_SetSampleRate got 0x8c591bc -> plt entry
print("\n== PLT header + first few stubs ==")
plt=next(s for s in secs if s['sname']=='.plt')
disasm(plt['addr'], 64, '.plt head')
