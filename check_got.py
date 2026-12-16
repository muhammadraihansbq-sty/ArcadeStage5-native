#!/usr/bin/env python3
import struct, os, glob

def magic(p):
    with open(p,'rb') as f:
        b=f.read(20)
    return b[:4], b

for p in [r'F:\InitialD5-Port\original\libsegaapi.dll',
          r'F:\InitialD5-Port\original\libsegaapi.dll.backup',
          r'F:\InitialD5-Port\original\libsegaapi-stub.dll']:
    if os.path.exists(p):
        m,b = magic(p)
        print(os.path.basename(p), 'magic=', m, 'size=', os.path.getsize(p))
    else:
        print(p, 'MISSING')

print('\n-- lib dir --')
for p in glob.glob(r'F:\InitialD5-Port\original\lib\*'):
    print(' ', os.path.basename(p), os.path.getsize(p))

# GOT.plt initial contents in id5.elf
path = r'F:\InitialD5-Port\original\id5.elf'
data = open(path,'rb').read()
e_shoff = struct.unpack_from('<I', data, 32)[0]
e_shentsize = struct.unpack_from('<H', data, 46)[0]
e_shnum = struct.unpack_from('<H', data, 48)[0]
e_shstrndx = struct.unpack_from('<H', data, 50)[0]
def sh(i):
    o = e_shoff + i*e_shentsize
    return dict(name=struct.unpack_from('<I',data,o)[0], type=struct.unpack_from('<I',data,o+4)[0],
                addr=struct.unpack_from('<I',data,o+12)[0], offset=struct.unpack_from('<I',data,o+16)[0],
                size=struct.unpack_from('<I',data,o+20)[0])
secs=[sh(i) for i in range(e_shnum)]
shstr=secs[e_shstrndx]
strd=data[shstr['offset']:shstr['offset']+shstr['size']]
def nm(s): 
    e=strd.index(b'\x00',s['name']); return strd[s['name']:e].decode()
for s in secs: s['sname']=nm(s)
gotplt=next(s for s in secs if s['sname']=='.got.plt')
print(f"\n.got.plt addr=0x{gotplt['addr']:x} off=0x{gotplt['offset']:x} size=0x{gotplt['size']:x}")
for i in range(0, min(gotplt['size'],0x60), 4):
    v=struct.unpack_from('<I',data,gotplt['offset']+i)[0]
    print(f"  [0x{gotplt['addr']+i:08x}] = 0x{v:08x}")
