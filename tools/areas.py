from elftools.elf.elffile import ELFFile
import re
f = ELFFile(open('original/id5.elf','rb'))
st = f.get_section_by_name('.symtab')
names = [s.name for s in st.iter_symbols() if s['st_info']['type']=='STT_FUNC' and s['st_shndx']!='SHN_UNDEF']
for pat in [r'^am[A-Z]', r'JVS', r'PicoLib', r'Serial|serial|Tty|tty', r'Shm|shm', r'Audio|Sound|Wave|Sega[A-Z]']:
    m = sorted(set(n for n in names if re.search(pat, n)))
    print('\n##', pat, len(m))
    print(', '.join(m[:60]))
