#!/usr/bin/env python3
import struct
import sys
import os

os.chdir("F:/InitialD5-Port")

with open("original/id5.elf", "rb") as f:
    data = f.read()

# ELF header (32-bit, starting at offset 0)
# e_ident is bytes 0-15, rest follows
magic = data[0:4]
class_bit = "32-bit" if data[4] == 1 else "64-bit"
endian = "LSB" if data[5] == 1 else "MSB"
os_abi = data[8]
abiversion = data[9]

print(f"Magic: {magic.hex()} ({'ELF' if magic == b'\x7fELF' else 'Bukan ELF'})")
print(f"Class: {class_bit}")
print(f"Endian: {endian}")
print(f"OS ABI: {os_abi} (0=System V)")
print(f"ABI Version: {abiversion}")

# ELF fields at fixed offsets in the file
# After e_ident (16 bytes), the ELF header fields follow
e_type = struct.unpack_from("<H", data, 16)[0]
e_machine = struct.unpack_from("<H", data, 18)[0]
e_entry = struct.unpack_from("<I", data, 24)[0]
e_phoff = struct.unpack_from("<I", data, 32)[0]
e_shoff = struct.unpack_from("<I", data, 40)[0]
e_flags = struct.unpack_from("<I", data, 44)[0]
e_ehsize = struct.unpack_from("<H", data, 52)[0]
e_phentsize = struct.unpack_from("<H", data, 54)[0]
e_phnum = struct.unpack_from("<H", data, 56)[0]
e_shentsize = struct.unpack_from("<H", data, 58)[0]
e_shnum = struct.unpack_from("<H", data, 60)[0]
e_shstrndx = struct.unpack_from("<H", data, 62)[0]

print(f"\nType: {e_type} ({'EXEC' if e_type == 2 else 'other'})")
print(f"Machine: {e_machine} ({'i386' if e_machine == 3 else 'other'})")
print(f"Entry: 0x{e_entry:08x}")
print(f"Phoff: {e_phoff}")
print(f"Shoff: {e_shoff}")
print(f"Flags: 0x{e_flags:08x}")
print(f"Ehsize: {e_ehsize}, Phentsize: {e_phentsize}, Phnum: {e_phnum}")
print(f"Shentsize: {e_shentsize}, Shnum: {e_shnum}, Shstrndx: {e_shstrndx}")

# Read section header string table
shstr_offset = e_shoff + e_shstrndx * e_shentsize
shstr_size = struct.unpack_from("<I", data, shstr_offset + 4)[0]
shstr_data = data[shstr_offset:shstr_offset + shstr_size].decode("utf-8", errors="replace")

print(f"\nSections ({e_shnum}):")
for i in range(e_shnum):
    off = e_shoff + i * e_shentsize
    sh_name_idx = struct.unpack_from("<I", data, off)[0]
    sh_type = struct.unpack_from("<I", data, off + 4)[0]
    sh_flags = struct.unpack_from("<I", data, off + 8)[0]
    sh_addr = struct.unpack_from("<I", data, off + 12)[0]
    sh_offset_val = struct.unpack_from("<I", data, off + 16)[0]
    sh_size = struct.unpack_from("<I", data, off + 20)[0]
    sh_link = struct.unpack_from("<I", data, off + 24)[0]
    sh_info = struct.unpack_from("<I", data, off + 28)[0]
    
    # Get section name from shstrtab
    name_end = shstr_data.index("\x00", sh_name_idx)
    name = shstr_data[sh_name_idx:name_end]
    
    if i < 15 or name in [".text", ".data", ".bss", ".symtab", ".dynsym", ".strtab", ".interp", ".gnu.hash"]:
        print(f"  [{i:2d}] {name:15s} type={sh_type:2d} flags=0x{sh_flags:06x} addr=0x{sh_addr:08x} size=0x{sh_size:08x} off=0x{sh_offset_val:08x} link={sh_link} info={sh_info}")

# Symtab
print("\n--- Symtab ---")
for i in range(e_shnum):
    off = e_shoff + i * e_shentsize
    sh_name_idx = struct.unpack_from("<I", data, off)[0]
    sh_type = struct.unpack_from("<I", data, off + 4)[0]
    sh_flags = struct.unpack_from("<I", data, off + 8)[0]
    sh_addr = struct.unpack_from("<I", data, off + 12)[0]
    sh_offset_val = struct.unpack_from("<I", data, off + 16)[0]
    sh_size = struct.unpack_from("<I", data, off + 20)[0]
    sh_link = struct.unpack_from("<I", data, off + 24)[0]
    sh_info = struct.unpack_from("<I", data, off + 28)[0]
    
    name_end = shstr_data.index("\x00", sh_name_idx)
    name = shstr_data[sh_name_idx:name_end]
    
    if name == ".symtab":
        print(f"Found .symtab at offset 0x{sh_offset_val:08x}, size 0x{sh_size:08x}")
        print(f"  Link: {sh_link} (strtab), Info: {sh_info}")
        
        # Parse symbols - each symbol is 16 bytes for 32-bit
        num_syms = sh_size // 16
        strtab_offset = sh_link  # sh_link points to strtab section index
        
        # Find strtab section
        strtab_section_idx = None
        for j in range(e_shnum):
            off2 = e_shoff + j * e_shentsize
            sname_idx = struct.unpack_from("<I", data, off2)[0]
            sname_end = shstr_data.index("\x00", sname_idx)
            sname = shstr_data[sname_idx:sname_end]
            if sname == ".strtab":
                strtab_section_idx = j
                break
        
        if strtab_section_idx is not None:
            strtab_off = e_shoff + strtab_section_idx * e_shentsize
            strtab_szie = struct.unpack_from("<I", data, strtab_off + 20)[0]
            # strtab data
            strtab_data = data[strtab_off + 24:strtab_off + 24 + strtab_szie].decode("utf-8", errors="replace")
        
        print(f"  Total symbols: {num_syms}")
        
        # Read all symbols and print function-type ones
        print(f"  First 50 symbols:")
        func_count = 0
        for s in range(min(num_syms, 200)):
            sym_off = e_shoff + i * e_shentsize + 32 + s * 16  # symbol entries start after shdr header fields
            # Actually symbol table starts at sh_offset, each entry is 16 bytes
            sym_entry_off = sh_offset_val + s * 16
            
            st_name = struct.unpack_from("<I", data, sym_entry_off)[0]
            st_value = struct.unpack_from("<I", data, sym_entry_off + 4)[0]
            st_size = struct.unpack_from("<I", data, sym_entry_off + 8)[0]
            st_info = data[sym_entry_off + 12]
            st_other = data[sym_entry_off + 13]
            st_shndx = struct.unpack_from("<H", data, sym_entry_off + 14)[0]
            
            # Get name from strtab
            # st_name is an offset into strtab
            if st_name < len(strtab_data):
                name = ""
                # Find the null-terminated string
                # strtab_data is the whole section; we need to handle offsets
                # Actually strtab_data starts at offset 24 in the section (after sh_name, sh_type, etc.)
                # But the strtab section content starts at content offset
                # Let's just use the string directly if we can
                try:
                    # strtab is just null-terminated strings
                    # The offset st_name points to within the strtab section's data
                    # But we need the actual content offset in the file
                    # strtab_section has content at sh_offset_val
                    # Let me compute differently
                    content_offset = struct.unpack_from("<I", data, strtab_off + 20)[0]  # sh_offset
                    if st_name < strtab_szie:
                        # Get the string at that offset from the section content
                        # But we read strtab_data from offset 24 which is wrong
                        pass
                except:
                    pass
            
            # Simpler: just print the raw info
            if st_info & 0x0F == 0x02:  # STT_FUNC
                func_count += 1
                if func_count <= 30:
                    # Try to get name
                    print(f"    [{func_count}] value=0x{st_value:08x} size=0x{st_size:04x} info=0x{st_info:02x} shndx={st_shndx}")
            elif func_count <= 30 and (st_info & 0x0F) in [0x02, 0x03]:
                # Another attempt
                pass
        
        print(f"\n  Found {func_count} function symbols (out of {num_syms} total)")
        break
