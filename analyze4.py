#!/usr/bin/env python3
from elftools.elf.elffile import ELFFile
from elftools.elf.dynamic import DynamicSection

# Open file without 'with' to keep it open for ELFFile streaming
f = open("original/id5.elf", "rb")
elf = ELFFile(f)

h = elf.header

# Access e_ident fields
ei = h.e_ident
print(f"Class: {ei['EI_CLASS']} (32=i386)")
etype = {2: 'EXEC'}.get(h.e_type, str(h.e_type))
print(f"Type: {etype}")
emachine = {3: 'i386'}.get(h.e_machine, str(h.e_machine))
print(f"Machine: {emachine}")
print(f"Entry: 0x{h.e_entry:x}")

# Interpreter
interp = elf.get_section_by_name('.interp')
if interp:
    data = interp.data()
    data_str = data.decode()
    print(f"interpreter: {data_str.rstrip(chr(0))}")
else:
    print("interpreter: tidak ada")

# Segments
print("\n[SEGMEN]")
for seg in elf.iter_segments():
    print(f"  {seg['p_type']} vaddr=0x{seg['p_vaddr']:x} memsz=0x{seg['p_memsz']:x} flags=0x{seg['p_flags']:x}")

# Dynamic needed
print("\n[NEEDED]")
dyn = elf.get_section_by_name('.dynamic')
if isinstance(dyn, DynamicSection):
    for t in dyn.iter_tags('DT_NEEDED'):
        print(f"  {t.needed}")

# Symtab
print("\n[.symtab]")
st = elf.get_section_by_name('.symtab')
if st:
    print(f"  jumlah simbol: {st.num_symbols()}")
    
    # Function symbols
    funcs = []
    for s in st.iter_symbols():
        info = s['st_info']
        if info['type'] == 'STT_FUNC' and s['st_shndx'] != 'SHN_UNDEF':
            funcs.append(s.name)
    print(f"  fungsi terdefinisi: {len(funcs)}")
    
    print("\n  Contoh fungsi (first 20):")
    for n in funcs[:20]:
        print(f"    {n}")
    
    # Keywords
    keywords = ['JVS', 'jvs', 'Pico', 'pico', 'Dongle', 'dongle', 'Sega', 'Card', 'card', 'Network', 'Sound', 'Input']
    print("\n  Fungsi per keyword:")
    for kw in keywords:
        m = [n for n in funcs if kw.lower() in n.lower()]
        if m:
            print(f"    {kw}: {len(m)} -> {m[:3]}")
else:
    print("  .symtab tidak ditemukan (binary mungkin stripped)")

# Sections
print("\n[SECTIONS - section headers count subset]")
for sec in elf.iter_sections():
    name = sec.name
    if name in ['.text', '.data', '.bss', '.symtab', '.dynsym', '.strtab', '.interp', '.hash', '.note', '.dynamic']:
        print(f"  {name}: addr=0x{sec['sh_addr']:x} off=0x{sec['sh_offset']:x} sh_size=0x{sec['sh_size']:x}")

# Import symbols from dynsym
print("\n[IMPORT - dynsym undef]")
dsym = elf.get_section_by_name('.dynsym')
if dsym:
    for s in dsym.iter_symbols():
        if s['st_shndx'] == 'SHN_UNDEF' and s.name:
            print(f"  {s.name}")

f.close()