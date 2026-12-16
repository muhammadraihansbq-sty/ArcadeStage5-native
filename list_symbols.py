#!/usr/bin/env python3
import struct

with open('F:\InitialD5-Port\original\id5.elf', 'rb') as f:
    data = f.read()

e_shoff = struct.unpack_from('<I', data, 40)[0]
e_shentsize = struct.unpack_from('<H', data, 58)[0]
e_shnum = struct.unpack_from('<H', data, 60)[0]
e_shstrndx = struct.unpack_from('<H', data, 62)[0]

sh_strx_off = e_shoff + e_shstrndx * e_shentsize
sh_strx_size = struct.unpack_from('<I', data, sh_strx_off + 4)[0]
sh_strx_data = data[sh_strx_off:sh_strx_off+sh_strx_size].decode('utf-8', errors='replace')

for i in range(e_shnum):
    sh_off = e_shoff + i * e_shentsize
    sh_name_raw = struct.unpack_from('<I', data, sh_off)[0]
    try:
        null_pos = sh_strx_data.index(chr(0), sh_name_raw % 256)
        sh_name = sh_strx_data[sh_name_raw % 256:null_pos]
    except:
        sh_name = f'sec{i}'
    
    sh_type = struct.unpack_from('<I', data, sh_off + 4)[0]
    sh_addr = struct.unpack_from('<I', data, sh_off + 12)[0]
    sh_size = struct.unpack_from('<I', data, sh_off + 20)[0]
    
    if sh_name in ['.dynsym', '.dynstr', '.hash', '.plt', '.got']:
        print(f'{sh_name}: addr=0x{sh_addr:x}, size=0x{sh_size:x}')
        if sh_name == '.dynsym':
            sym_count = sh_size // 24
            print(f'  Symbol count: {sym_count}')
            sym_addr = sh_addr
            for j in range(min(20, sym_count)):
                st_name_idx = struct.unpack_from('<I', data, sym_addr + j*24)[0]
                st_info = data[sym_addr + j*24 + 18]
                st_other = data[sym_addr + j*24 + 19]
                st_shndx = struct.unpack_from('<H', data, sym_addr + j*24 + 20)[0]
                if st_name_idx < len(sh_strx_data):
                    name_end = sh_strx_data.index(chr(0), st_name_idx)
                    name = sh_strx_data[st_name_idx:name_end]
                    print(f'  sym[{j}]: name={name}, info=0x{st_info:x}, shndx={st_shndx}')