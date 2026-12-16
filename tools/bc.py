from elftools.elf.elffile import ELFFile
f = ELFFile(open('original/id5.elf','rb'))
st = f.get_section_by_name('.symtab')
fs = sorted((s['st_value'], s['st_size'], s.name) for s in st.iter_symbols()
            if s['st_info']['type']=='STT_FUNC' and 0x08947600 <= s['st_value'] <= 0x08948900)
for a, sz, n in fs:
    print('%08x %5d %s' % (a, sz, n))
