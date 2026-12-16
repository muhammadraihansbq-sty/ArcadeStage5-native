from elftools.elf.elffile import ELFFile
from elftools.elf.dynamic import DynamicSection
import sys

with open(sys.argv[1], 'rb') as f:
    elf = ELFFile(f)
    print("class:", elf['e_ident']['EI_CLASS'], "type:", elf['e_type'],
          "machine:", elf['e_machine'], "entry:", hex(elf['e_entry']))
    interp = elf.get_section_by_name('.interp')
    print("interpreter:", interp.data().decode().strip('\0') if interp else "tidak ada (statis?)")
    print("\n[SEGMEN]")
    for seg in elf.iter_segments():
        print(seg['p_type'], hex(seg['p_vaddr']), hex(seg['p_memsz']), seg['p_flags'])
    dyn = elf.get_section_by_name('.dynamic')
    if isinstance(dyn, DynamicSection):
        print("\n[NEEDED]")
        for t in dyn.iter_tags('DT_NEEDED'):
            print(t.needed)
    sym = elf.get_section_by_name('.dynsym')
    if sym:
        print("\n[IMPORT]")
        for s in sym.iter_symbols():
            if s['st_shndx'] == 'SHN_UNDEF' and s.name:
                print(s.name)
    st = elf.get_section_by_name('.symtab')
    print("\n[.symtab ada?]", "ya, %d simbol" % st.num_symbols() if st else "tidak (stripped)")