from elftools.elf.elffile import ELFFile
import re
f = ELFFile(open('original/id5.elf','rb'))
st = f.get_section_by_name('.symtab')
names = sorted(set(s.name for s in st.iter_symbols() if s['st_info']['type']=='STT_FUNC' and s['st_shndx']!='SHN_UNDEF'))
for pat in [r'PicoLib', r'[Ss]hm']:
    m = [n for n in names if re.search(pat, n)]
    print('\n##', pat, len(m))
    for n in m:
        print('  ', n[:100])
