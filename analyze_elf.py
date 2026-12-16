#!/usr/bin/env python3
import struct

with open('F:\\InitialD5-Port\\original\\id5.elf', 'rb') as f:
    data = f.read()

# Read ELF header
ei = data[:16]
e_type = struct.unpack_from('<H', data, 16)[0]
e_machine = struct.unpack_from('<H', data, 18)[0]
e_entry = struct.unpack_from('<I', data, 24)[0]
e_phoff = struct.unpack_from('<I', data, 32)[0]
e_shoff = struct.unpack_from('<I', data, 40)[0]
e_shentsize = struct.unpack_from('<H', data, 58)[0]
e_shnum = struct.unpack_from('<H', data, 60)[0]
e_shstrndx = struct.unpack_from('<H', data, 62)[0]

print(f"Type: {e_type}, Machine: {e_machine}, Entry: 0x{e_entry:x}")
print(f"Phoff: {e_phoff}, Shoff: {e_shoff}")

# Read section headers to find .dynsym, .dynstr, .plt
sh_strx_off = e_shoff + e_shstrndx * e_shentsize
sh_strx_size = struct.unpack_from('<I', data, sh_strx_off + 4)[0]
sh_strx_data = data[sh_strx_off:sh_strx_off+sh_strx_size].decode('utf-8', errors='replace')

print(f"\nSections:")
for i in range(e_shnum):
    sh_off = e_shoff + i * e_shentsize
    sh_name_raw = struct.unpack_from('<I', data, sh_off)[0]
    # Find end of name (null byte)
    sh_name = ""
    for c in range(sh_name_raw % 256, -1, -1):
        if c < len(sh_strx_data):
            if sh_strx_data[c:c+1] == '\x00':
                sh_name_end = c
                break
    if not sh_name:
        # Try simpler approach
        try:
            sh_name_end = sh_strx_data.index('\x00', sh_name_raw)
            sh_name = sh_strx_data[sh_name_raw:sh_name_end]
        except:
            sh_name = f"sec{i}"
    
    sh_type = struct.unpack_from('<I', data, sh_off + 4)[0]
    sh_flags = struct.unpack_from('<I', data, sh_off + 8)[0]
    sh_addr = struct.unpack_from('<I', data, sh_off + 12)[0]
    sh_offset = struct.unpack_from('<I', data, sh_off + 16)[0]
    sh_size = struct.unpack_from('<I', data, sh_off + 20)[0]
    
    if sh_name in ['.dynsym', '.dynstr', '.plt', '.got', '.got.plt', '.rel.dyn', '.rel.plt', '.hash', '.strtab']:
        print(f"  {sh_name}: offset=0x{sh_offset:x}, size=0x{sh_size:x}, addr=0x{sh_addr:x}")
        if sh_name == '.dynsym':
            # Read some symbol entries
            print(f"    First few dynsym entries:")
            sym_off = sh_addr
            sym_entry_size = 24
            for j in range(min(10, sh_size // sym_entry_size)):
                if sym_off + j*sym_entry_size + 23 < len(data):
                    sym_st_name = struct.unpack_from('<I', data, sym_off + j*sym_entry_size)[0]
                    sym_st_info = struct.unpack_from('<B', data, sym_off + j*sym_entry_size + 18)[0]
                    sym_st_other = struct.unpack_from('<B', data, sym_off + j*sym_entry_size + 19)[0]
                    sym_shndx = struct.unpack_from('<H', data, sym_off + j*sym_entry_size + 20)[0]
                    print(f"    sym[{j}]: name_idx={sym_st_name}, info=0x{sym_st_info:x}, shndx={sym_shndx}")