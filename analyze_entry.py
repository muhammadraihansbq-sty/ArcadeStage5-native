#!/usr/bin/env python3
import struct
import sys

# Read the ELF file
with open(r"F:\InitialD5-Port\original\id5.elf", "rb") as f:
    elf = f.read()

print(f"ELF size: {len(elf)} bytes")

# ELF identification
print(f"Magic: {elf[0:4]}")
print(f"Class (1=32bit, 2=64bit): {elf[4]}")
print(f"Data (1=LSB, 2=MSB): {elf[5]}")

# 32-bit LE ELF - correct offsets
if elf[4] == 1 and elf[5] == 1:
    e_entry = struct.unpack_from('<I', elf, 24)[0]
    e_phoff = struct.unpack_from('<I', elf, 28)[0]
    e_shoff = struct.unpack_from('<I', elf, 32)[0]
    e_flags = struct.unpack_from('<I', elf, 36)[0]
    e_ehsize = struct.unpack_from('<H', elf, 40)[0]
    e_phentsize = struct.unpack_from('<H', elf, 42)[0]
    e_phnum = struct.unpack_from('<H', elf, 44)[0]
    e_shentsize = struct.unpack_from('<H', elf, 46)[0]
    e_shnum = struct.unpack_from('<H', elf, 48)[0]
    e_shstrndx = struct.unpack_from('<H', elf, 50)[0]
    
    # Program headers
    print(f"\n--- Program Headers ---")
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        if off + 32 > len(elf):
            break
        p_type = struct.unpack_from('<I', elf, off)[0]
        p_vaddr = struct.unpack_from('<I', elf, off + 8)[0]
        p_filesz = struct.unpack_from('<I', elf, off + 16)[0]
        p_memsz = struct.unpack_from('<I', elf, off + 20)[0]
        
        type_names = {1: "PT_LOAD", 2: "PT_DYNAMIC", 3: "PT_INTERP"}
        tname = type_names.get(p_type, f"0x{p_type:x}")
        print(f"  Phdr[{i}]: {tname}, vaddr=0x{p_vaddr:x}, filesz=0x{p_filesz:x}, memsz=0x{p_memsz:x}")
        
        if p_type == 1:
            print(f"    -> PT_LOAD at vaddr 0x{p_vaddr:x}")

    # Section headers - find .text
    print(f"\n--- Section Headers ---")
    
    # Get section header string table
    shstr_idx = e_shstrndx
    shstr_hdr_off = e_shoff + shstr_idx * e_shentsize
    shstr_offset = struct.unpack_from('<I', elf, shstr_hdr_hdr_off + 12)[0] if False else 0
    
    # Simpler: just read all sections
    for i in range(e_shnum):
        sh_off = e_shoff + i * e_shentsize
        if sh_off + e_shentsize > len(elf):
            break
        
        sh_name_idx = struct.unpack_from('<I', elf, sh_off)[0]
        sh_type = struct.unpack_from('<I', elf, sh_off + 4)[0]
        sh_addr = struct.unpack_from('<I', elf, sh_off + 8)[0]
        sh_offset_val = struct.unpack_from('<I', elf, sh_off + 12)[0]
        sh_size_val = struct.unpack_from('<I', elf, sh_off + 16)[0]
        
        # Read section name from shstrtab
        # We need the shstrtab section's data
        # The shstrtab is the section pointed to by e_shstrndx
        # Its offset within the file is... hmm
        
        # Actually let me just find the shstrtab offset
        # The section header at index e_shstrndx contains the name string table
        shstr_hdr_off = e_shoff + shstr_idx * e_shentsize
        if shstr_hdr_off + 40 <= len(elf):
            shstr_name_idx_in_hdr = struct.unpack_from('<I', elf, shstr_hdr_off)[0]
        
        # OK let me try: read the name bytes directly by accessing the strtab
        # The sh_name field is an index into the section header string table
        # which is a STRTAB section. But we can also just try to read
        # the name from the shstrtab by using sh_name as index into 
        # the string data starting at the offset found from the shstrtab section
        
        # For now, just print what we know and identify .text by size/address
        if sh_size_val > 0x1000:  # Skip tiny sections
            # Try to decode name
            # sh_name is an index into the string table pointed by e_shstrndx
            # Let me just get the string table data
            pass
        
        # Check if this is .text based on typical patterns
        # .text usually has sh_addr that matches the first PT_LOAD vaddr
        is_likely_text = (sh_size_val > 0x500000 and sh_addr > 0x8048000 and sh_addr < 0x900000)
        
        if is_likely_text:
            # Try reading the name
            # sh_name_idx points into the section header string table
            # The string table is at the offset stored in the shstrtab section header
            # Let me just try a different approach: read the name from the strtab
            # using sh_name as index
            
            # Actually, the simplest approach: just look at all sections and 
            # find the one with .text name
            pass
    
    # Let me try to find .text by name using the shstrtab
    print(f"\n--- Finding .text by name ---")
    
    # Get the section header string table offset and data
    # The section at index e_shstrndx has type STRTAB (3) and contains section names
    shstr_section_off = e_shoff + shstr_idx * e_shentsize
    shstr_type = struct.unpack_from('<I', elf, shsection_section_off + 4)[0] if False else 0
    
    # Actually, let me just read the sh_name indices and then later map them
    # to names by reading the shstrtab
    
    # Read the shstrtab section data
    # For a STRTAB section, the data is just null-terminated strings
    # The offset of the STRTAB section in the file is given by sh_offset of the section header
    # But we need to find which section is the shstrtab
    
    # Alternative approach: iterate through all sections, collect (name_idx, type, addr, size)
    # and then find the one named .text
    
    print(f"Collecting section info...")
    sections = []
    for i in range(e_shnum):
        sh_off = e_shoff + i * e_shentsize
        if sh_off + e_shentsize > len(elf):
            break
        
        sh_name_idx = struct.unpack_from('<I', elf, sh_off)[0]
        sh_type = struct.unpack_from('<I', elf, sh_off + 4)[0]
        sh_addr = struct.unpack_from('<I', elf, sh_off + 8)[0]
        sh_offset_val = struct.unpack_from('<I', elf, sh_off + 12)[0]
        sh_size_val = struct.unpack_from('<I', elf, sh_off + 16)[0]
        
        sections.append((i, sh_name_idx, sh_type, sh_addr, sh_offset_val, sh_size_val))
    
    # Now find the shstrtab section (the one with type STRTAB/3)
    shstrtab_section = None
    for idx, name_idx, stype, addr, offset, size in sections:
        if stype == 3:  # STRTAB
            shstrtab_section = (idx, name_idx, stype, addr, offset, size)
            break
    
    if shstrtab_section:
        idx, name_idx, stype, addr, offset, size = shstrtab_section
        # Read the string data
        str_data = elf[offset:offset + size]
        
        # Find .text section by name_idx
        print(f"shstrtab at section {idx}, file offset 0x{offset:x}, size 0x{size:x}")
        print(f"String data size: {len(str_data)}")
        
        # The sh_name_idx of .text section gives us the position in the string table
        # Let's find section whose name_idx matches or just look for .text
        for idx2, name_idx2, stype2, addr2, offset2, size2 in sections:
            # Read name from str_data at position name_idx2
            if name_idx2 < len(str_data):
                # Find null terminator
                null_pos = str_data.find(b'\x00', name_idx2)
                if null_pos >= 0:
                    name = str_data[name_idx2:null_pos].decode('utf-8', errors='replace')
                else:
                    name = str_data[name_idx2:].decode('utf-8', errors='replace')[:64]
                
                if name in ['.text', '.rodata', '.data', '.bss'] or size2 > 0x100000:
                    print(f"  Section[{idx2}]: name={name}, type={stype2}, addr=0x{addr2:x}, offset=0x{offset2:x}, size=0x{size2:x}")
                    
                    if name == '.text':
                        # Found .text! Disassemble
                        text_data = elf[offset2:offset2 + size2]
                        print(f"\n    .text found at file offset 0x{offset2:x}, size 0x{size2:x}, vaddr 0x{addr2:x}")
                        print(f"    Entry point: 0x{e_entry:x}")
                        entry_off = e_entry - addr2
                        print(f"    Entry offset within .text: 0x{entry_off:x}")
                        
                        # Disassemble first bytes
                        print(f"\n    First 64 bytes of .text:")
                        for j in range(0, min(64, len(text_data)), 4):
                            hex_str = ' '.join(f'{b:02x}' for b in text_data[j:j+4])
                            print(f"      +0x{j:02x}: {hex_str}")
                        
                        # Look for call instructions near entry point
                        print(f"\n    Scanning for call rel32 (0xe8) near entry point:")
                        pos = 0
                        while pos < min(128, len(text_data)):
                            if text_data[pos] == 0xe8:
                                disp = struct.unpack_from('<i', text_data, pos + 1)[0]
                                target = (pos + 5) + disp
                                print(f"      0xe8 at +0x{pos:x}: disp={disp} -> target 0x{target:x}")
                            pos += 1
                        
                        # Check the call at 0x33fcc (game perspective)
                        # .text vaddr starts at addr2, which is likely 0x8048000 or similar
                        # The game's .text is at base + 0x8000
                        # call at 0x33fcc -> .text offset = 0x33fcc - base_relative
                        # But we need to know the base. From main.rs: .text at base + 0x8000
                        # and entry at 0x33fb0 from base
                        # So base = entry_va - 0x33fb0
                        # But entry_va = 0x807bfb0, so base = 0x807bfb0 - 0x33fb0 = 0x8048000
                        # Then .text at base + 0x8000 = 0x8048000 + 0x8000 = 0x80c000? That doesn't match.
                        # Actually, looking at the PT_LOAD: vaddr=0x8048000, filesz=0xc0fbae
                        # So the .text section is within this segment.
                        
                        # The .text section offset within the PT_LOAD segment...
                        # Let me just look at the call at virtual address 0x33fcc
                        # From the loader: .text section starts at base + 0x8000
                        # and entry point relative offset is 0x33fb0
                        # So the game's base address when loaded is such that:
                        # entry point is at base + 0x33fb0
                        # And .text starts at base + 0x8000
                        
                        # The call at 0x33fcc is at virtual address 0x33fcc from base
                        # In the .text section (which starts at base + 0x8000), 
                        # this call is at offset 0x33fcc - 0x8000 = 0xB3EC
                        
                        call_offset = 0x33fcc - 0x8000
                        print(f"\n    Call at game 0x33fcc -> .text offset 0x{call_offset:x}")
                        if call_offset < len(text_data):
                            byte = text_data[call_offset]
                            print(f"    Byte: 0x{byte:02x}")
                            if byte == 0xe8:
                                disp = struct.unpack_from('<i', text_data, call_offset + 1)[0]
                                print(f"    => call rel32, disp={disp} (0x{disp:x})")
                                # Target = call_va + 5 + disp
                                # call_va = base + 0x33fcc
                                # But we need base. From entry point:
                                # entry_va = base + 0x33fb0 = 0x807bfb0
                                # so base = 0x807bfb0 - 0x33fb0 = 0x8048000
                                base = e_entry - 0x33fb0
                                call_va = base + 0x33fcc
                                target_va = call_va + 5 + disp
                                print(f"       call_va = 0x{call_va:x} (base 0x{base:x} + 0x33fcc)")
                                print(f"       target_va = 0x{target_va:x}")
                                # The original target would have been in the original ELF
                                # Let's see what's at that target address
                                # Actually, the displacement was originally pointing to
                                # some function in the original libsegaapi.so
                                # Now we're patching to SEGAAPI stubs
                            elif byte == 0xe9:
                                disp = struct.unpack_from('<i', text_data, call_offset + 1)[0]
                                target = (call_offset + 5) + disp
                                print(f"    => jmp rel32, disp={disp} (0x{disp:x}) -> target 0x{target:x}")
                            else:
                                for j in range(4):
                                    if call_offset + j < len(text_data):
                                        print(f"    +{j}: 0x{text_data[call_offset+j]:02x}")