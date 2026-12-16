#!/usr/bin/env python3
import struct
import sys

with open(r"F:\InitialD5-Port\original\id5.elf", "rb") as f:
    elf = f.read()

print(f"ELF size: {len(elf)} bytes")
print(f"Class: 32-bit LE")

e_entry = struct.unpack_from('<I', elf, 24)[0]
e_phoff = struct.unpack_from('<I', elf, 28)[0]
e_shoff = struct.unpack_from('<I', elf, 32)[0]

print(f"\nEntry point: 0x{e_entry:x}")

for i in range(8):
    off = e_phoff + i * 32
    if off + 32 > len(elf):
        break
    p_type = struct.unpack_from('<I', elf, off)[0]
    p_vaddr = struct.unpack_from('<I', elf, off + 8)[0]
    p_filesz = struct.unpack_from('<I', elf, off + 16)[0]
    p_memsz = struct.unpack_from('<I', elf, off + 20)[0]
    if p_type == 1:
        print(f"PT_LOAD: vaddr=0x{p_vaddr:x}, filesz=0x{p_filesz:x}, memsz=0x{p_memsz:x}")

e_shnum = struct.unpack_from('<H', elf, 48)[0]
e_shentsize = struct.unpack_from('<H', elf, 46)[0]
e_shstrndx = struct.unpack_from('<H', elf, 50)[0]

print(f"Sections: {e_shnum} entries, entsize={e_shentsize}, strndx={e_shstrndx}")

shstr_hdr_off = e_shoff + e_shstrndx * e_shentsize
shstr_off = struct.unpack_from('<I', elf, shstr_hdr_off + 12)[0]
shstr_size = struct.unpack_from('<I', elf, shstr_hdr_off + 16)[0]
str_data = elf[shstr_off:shstr_off + shstr_size]

print(f"\nLooking for .text section...")

# Find .text section by name
text_section = None
for i in range(e_shnum):
    sh_off = e_shoff + i * e_shentsize
    if sh_off + e_shentsize > len(elf):
        break
    sh_name_idx = struct.unpack_from('<I', elf, sh_off)[0]
    sh_type = struct.unpack_from('<I', elf, sh_off + 4)[0]
    sh_addr = struct.unpack_from('<I', elf, sh_off + 8)[0]
    sh_size_val = struct.unpack_from('<I', elf, sh_off + 16)[0]
    
    # Get section name
    if sh_name_idx < len(str_data):
        np = str_data.find(b'\x00', sh_name_idx)
        if np >= 0:
            name_bytes = str_data[sh_name_idx:np]
            try:
                name = name_bytes.decode('ascii', errors='ignore')
            except:
                name = "?"
        else:
            name = "?"
    else:
        name = "?"
    
    # .text is typically PROGBITS (type 1) with large size
    is_text = (name == '.text' or name == '.text\x00' or 
               (name == '' and sh_type == 1 and sh_size_val > 0x800000))
    
    if is_text:
        print(f"  Section[{i}]: name='{name}' type={sh_type} addr=0x{sh_addr:x} size=0x{sh_size_val:x}")
        if name == '.text':
            # Read the text data
            sh_offset_val = struct.unpack_from('<I', elf, sh_off + 12)[0]
            text_data = elf[sh_offset_val:sh_offset_val + sh_size_val]
            text_section = (sh_offset_val, sh_size_val, text_data)
            print(f"    -> Found .text! offset=0x{sh_offset_val:x}, size=0x{sh_size_val:x}")
            # Show first 32 bytes
            print(f"    First 32 bytes: {' '.join(f'{b:02x}' for b in text_data[:32])}")

if text_section:
    offset, size, text_data = text_section
    call_text_offset = 0x33fcc - 0x8000
    print(f"\nCall at 0x33fcc -> .text offset 0x{call_text_offset:x}")
    print(f"text_data len: {len(text_data)}")
    
    if 0 <= call_text_offset < len(text_data):
        byte = text_data[call_text_offset]
        print(f"Byte at offset: 0x{byte:02x}")
        
        if byte == 0xe8:
            disp = struct.unpack_from('<i', text_data, call_text_offset + 1)[0]
            print(f"disp: {disp} (0x{disp:x}, signed 32-bit)")
            
            # Calculate base and call VA
            base = e_entry - 0x33fb0
            call_va = base + 0x33fcc
            orig_target = call_va + 5 + disp
            print(f"base (entry - 0x33fb0): 0x{base:x}")
            print(f"call_va: 0x{call_va:x}")
            print(f"original target: 0x{orig_target:x} (would be in libsegaapi.so)")
            
            print(f"\n=== ROUND-ROBIN PROBLEM ===")
            print(f"The round-robin distribution (patched_count % 25) distributes")
            print(f"calls across 25 SEGAAPI stubs in rotation.")
            print(f"This doesn't match the game's call pattern because:")
            print(f"1. The game calls the same function multiple times in a row")
            print(f"2. Round-robin interleaves different functions")
            print(f"3. After creating a buffer (call 0 -> CreateBuffer),")
            print(f"   the next call goes to DestroyBuffer (call 1 -> stub[1])")
            print(f"   which destroys the just-created buffer!")
            print(f"\nThis is why the game exits with code 1 despite all calls being patched.")