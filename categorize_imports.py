#!/usr/bin/env python3
import struct
from collections import defaultdict, Counter
PATH = r'F:\InitialD5-Port\original\id5.elf'
data = open(PATH,'rb').read()
e_shoff=struct.unpack_from('<I',data,32)[0]; e_shentsize=struct.unpack_from('<H',data,46)[0]
e_shnum=struct.unpack_from('<H',data,48)[0]; e_shstrndx=struct.unpack_from('<H',data,50)[0]
def sh(i):
    o=e_shoff+i*e_shentsize
    return dict(name=struct.unpack_from('<I',data,o)[0],type=struct.unpack_from('<I',data,o+4)[0],
                addr=struct.unpack_from('<I',data,o+12)[0],offset=struct.unpack_from('<I',data,o+16)[0],
                size=struct.unpack_from('<I',data,o+20)[0],link=struct.unpack_from('<I',data,o+24)[0],
                entsize=struct.unpack_from('<I',data,o+36)[0],info=struct.unpack_from('<I',data,o+28)[0])
secs=[sh(i) for i in range(e_shnum)]
shstr=secs[e_shstrndx]; sd=data[shstr['offset']:shstr['offset']+shstr['size']]
def name(o):
    e=sd.index(b'\x00',o); return sd[o:e].decode('utf-8','replace')
for s in secs: s['sname']=name(s['name'])

dynsym=next(s for s in secs if s['sname']=='.dynsym')
dynstr=next(s for s in secs if s['sname']=='.dynstr')
st=data[dynstr['offset']:dynstr['offset']+dynstr['size']]
def sname(o):
    e=st.index(b'\x00',o); return st[o:e].decode('utf-8','replace')

imports=[]
n=dynsym['size']//dynsym['entsize']
for i in range(n):
    o=dynsym['offset']+i*dynsym['entsize']
    st_name=struct.unpack_from('<I',data,o)[0]
    st_shndx=struct.unpack_from('<H',data,o+14)[0]
    if st_shndx==0 and st_name!=0:
        imports.append(sname(st_name))

def classify(nm):
    if nm.startswith('SEGAAPI') or nm.startswith('bcSram') or nm.startswith('am') or 'Sram' in nm:
        return 'SEGA'
    if nm.startswith('gl') or nm.startswith('GL') or nm.startswith('cg') or nm.startswith('Cg') or nm in ('glXQueryServerString',):
        if nm.startswith('cg') or nm.startswith('Cg'): return 'Cg'
        return 'GL'
    if nm.startswith('X') or nm in ('XSetInputFocus','XFreePixmap'): return 'X11'
    if nm.startswith('EVP') or nm.startswith('SSL') or nm.startswith('BIO') or nm.startswith('OPENSSL'): return 'OpenSSL'
    if nm.startswith('pthread') or nm.startswith('sem_') or nm.startswith('__pthread'): return 'pthread'
    if nm.startswith('__') or nm in ('printf','malloc','free','memcpy','memset','memmove','strlen','strcmp','strcpy','fopen','fclose','fread','fwrite','usleep','mkdir','fgetc','towlower','iswctype','strchr','strncat','vsprintf','fdopen','ferror','strtod','abs','atoi','sscanf','sprintf','qsort','signal','raise','getenv','exit','abort'):
        return 'libc'
    return 'other'

groups=defaultdict(list)
for nm in imports:
    groups[classify(nm)].append(nm)

print(f"Total imports: {len(imports)}\n")
for g in sorted(groups, key=lambda k:-len(groups[k])):
    lst=groups[g]
    print(f"== {g}: {len(lst)} ==")
    print('   ' + ', '.join(sorted(set(lst))[:60]))
    print()
