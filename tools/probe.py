from elftools.elf.elffile import ELFFile
f = ELFFile(open('original/id5.elf', 'rb'))
st = f.get_section_by_name('.symtab')
names = [s.name for s in st.iter_symbols()
         if s['st_info']['type'] == 'STT_FUNC' and s['st_shndx'] != 'SHN_UNDEF']
print('fungsi terdefinisi:', len(names))
for kw in ['JVS', 'jvs', 'Pico', 'pico', 'Dongle', 'dongle', 'Sega', 'Card', 'card', 'Network', 'Sound', 'Input']:
    m = [n for n in names if kw in n]
    print(kw, len(m), m[:8])
