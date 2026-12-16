#!/usr/bin/env python3
from elftools.elf.elffile import ELFFile
from elftools.elf.sections import SymbolTableSection

with open("original/id5.elf", "rb") as f:
    elf = ELFFile(f)

# Print basic ELF info
print(f"Class: {elf.e_ident['EI_CLASS']}")
print(f"Type: {elf.e_type} (2=EXEC)")
print(f"Machine: {elf.e_machine} (3=i386)")
print(f"Entry: 0x{elf.e_entry:x}")

# Interpreter
interp = elf.get_section_by_name('.interp')
if interp:
    data = interp.data()
    print(f"interpreter: {data.decode().rstrip(chr(0))}")
else:
    print("interpreter: tidak ada")

# Segments
print("\n[SEGMEN]")
for seg in elf.iter_segments():
    print(f"  {seg['p_type']} vaddr=0x{seg['p_vaddr']:x} memsz=0x{seg['p_memsz']:x} flags=0x{seg['p_flags']:x}")

# Dynamic needed
print("\n[NEEDED]")
dyn = elf.get_section_by_name('.dynamic')
if isinstance(dyn, ELFFile.sections.DynamicSection):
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
        if s['st_info']['type'] == 'STT_FUNC' and s['st_shndx'] != 'SHN_UNDEF':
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
        print(f"  {name}: size=0x{sec.size:x} addr=0x{sec['sh_addr']:x} link={sec.link} info={sec.info}")

# Import symbols from dynsym
print("\n[IMPORT - dynsym undef]")
dsym = elf.get_section_by_name('.dynsym')
if dsym:
    for s in dsym.iter_symbols():
        if s['st_shndx'] == 'SHN_UNDEF' and s.name:
            print(f"  {s.name}")

PYEOF