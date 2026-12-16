#!/usr/bin/env python3
"""Analyze id5.elf dynamic linking: imports, relocations, PLT, GOT."""
import struct, sys

PATH = r'F:\InitialD5-Port\original\id5.elf'
with open(PATH, 'rb') as f:
    data = f.read()

# ELF header
assert data[:4] == b'\x7fELF', "not ELF"
ei_class = data[4]
ei_data = data[5]
assert ei_class == 1, f"expected 32-bit ELF, got class {ei_class}"
assert ei_data == 1, "expected little endian"

e_type = struct.unpack_from('<H', data, 16)[0]
e_machine = struct.unpack_from('<H', data, 18)[0]
e_entry = struct.unpack_from('<I', data, 24)[0]
e_phoff = struct.unpack_from('<I', data, 28)[0]
e_shoff = struct.unpack_from('<I', data, 32)[0]
e_phentsize = struct.unpack_from('<H', data, 42)[0]
e_phnum = struct.unpack_from('<H', data, 44)[0]
e_shentsize = struct.unpack_from('<H', data, 46)[0]
e_shnum = struct.unpack_from('<H', data, 48)[0]
e_shstrndx = struct.unpack_from('<H', data, 50)[0]

print(f"ELF type={e_type} machine={e_machine} entry=0x{e_entry:x}")
print(f"phoff=0x{e_phoff:x} phnum={e_phnum} shoff=0x{e_shoff:x} shnum={e_shnum} shstrndx={e_shstrndx}")

# Section headers
def sh(i):
    o = e_shoff + i * e_shentsize
    return dict(
        name=struct.unpack_from('<I', data, o)[0],
        type=struct.unpack_from('<I', data, o+4)[0],
        flags=struct.unpack_from('<I', data, o+8)[0],
        addr=struct.unpack_from('<I', data, o+12)[0],
        offset=struct.unpack_from('<I', data, o+16)[0],
        size=struct.unpack_from('<I', data, o+20)[0],
        link=struct.unpack_from('<I', data, o+24)[0],
        info=struct.unpack_from('<I', data, o+28)[0],
        addralign=struct.unpack_from('<I', data, o+32)[0],
        entsize=struct.unpack_from('<I', data, o+36)[0],
    )

sections = [sh(i) for i in range(e_shnum)]
shstr = sections[e_shstrndx]
shstr_data = data[shstr['offset']:shstr['offset']+shstr['size']]

def name_at(tab, off):
    end = tab.index(b'\x00', off)
    return tab[off:end].decode('utf-8', 'replace')

for s in sections:
    s['sname'] = name_at(shstr_data, s['name'])

print("\n== Sections of interest ==")
for s in sections:
    if s['sname'] in ('.dynsym','.dynstr','.plt','.got','.got.plt','.rel.dyn','.rel.plt','.hash','.gnu.hash','.text','.init','.fini','.dynamic','.interp'):
        print(f"  {s['sname']:12s} type={s['type']:#x} addr=0x{s['addr']:x} off=0x{s['offset']:x} size=0x{s['size']:x} entsize={s['entsize']} link={s['link']} info={s['info']}")

# dynamic section
dyn = next((s for s in sections if s['sname']=='.dynamic'), None)
dynsym = next((s for s in sections if s['sname']=='.dynsym'), None)
dynstr = next((s for s in sections if s['sname']=='.dynstr'), None)

if dyn and dynsym and dynstr:
    strtab = data[dynstr['offset']:dynstr['offset']+dynstr['size']]
    def dynsym_at(i):
        o = dynsym['offset'] + i*dynsym['entsize']
        st_name = struct.unpack_from('<I', data, o)[0]
        st_value = struct.unpack_from('<I', data, o+4)[0]
        st_size = struct.unpack_from('<I', data, o+8)[0]
        st_info = data[o+12]
        st_other = data[o+13]
        st_shndx = struct.unpack_from('<H', data, o+14)[0]
        nm = name_at(strtab, st_name) if st_name < len(strtab) else f"<bad {st_name}>"
        return dict(name=nm, value=st_value, size=st_size, info=st_info, shndx=st_shndx, other=st_other)

    print("\n== .dynamic entries ==")
    for off in range(0, dyn['size'], 8):
        tag = struct.unpack_from('<i', data, dyn['offset']+off)[0]
        val = struct.unpack_from('<I', data, dyn['offset']+off+4)[0]
        if tag == 0:
            break
        names = {1:'NEEDED',2:'PLTRELSZ',3:'PLTGOT',4:'HASH',5:'STRTAB',6:'SYMTAB',7:'RELA',8:'RELASZ',
                 9:'RELAENT',10:'STRSZ',11:'SYMENT',12:'INIT',13:'FINI',14:'SONAME',15:'RPATH',16:'SYMBOLIC',
                 17:'REL',18:'RELSZ',19:'RELENT',20:'PLTREL',21:'DEBUG',22:'TEXTREL',23:'JMPREL',24:'BIND_NOW',
                 25:'INIT_ARRAY',26:'FINI_ARRAY',27:'INIT_ARRAYSZ',28:'FINI_ARRAYSZ',30:'FLAGS'}
        tn = names.get(tag, f'tag{tag}')
        extra = ''
        if tag == 1:  # NEEDED
            extra = ' -> ' + name_at(strtab, val)
        elif tag in (5,6,4,3):
            extra = f' (0x{val:x})'
        print(f"  {tn:12s} 0x{val:x}{extra}")

    # Find JMPREL / PLTRELSZ / PLTGOT
    dynvals = {}
    for off in range(0, dyn['size'], 8):
        tag = struct.unpack_from('<i', data, dyn['offset']+off)[0]
        val = struct.unpack_from('<I', data, dyn['offset']+off+4)[0]
        if tag == 0: break
        dynvals[tag] = val

    jmprel = dynvals.get(23, 0)
    pltrelsz = dynvals.get(2, 0)
    pltgot = dynvals.get(3, 0)
    rel = dynvals.get(17, 0)
    relsz = dynvals.get(18, 0)
    relt = dynvals.get(20, 1)  # 1=REL, 7=RELA

    def vaddr_to_off(addr):
        for s in sections:
            if s['addr'] <= addr < s['addr']+s['size'] and s['type'] != 8:
                return s['offset'] + (addr - s['addr'])
        # fallback via program headers
        return None

    print(f"\n== PLT relocations (JMPREL) ==")
    print(f"  jmprel=0x{jmprel:x} pltrelsz=0x{pltrelsz:x} pltgot=0x{pltgot:x} reltype={'RELA' if relt==7 else 'REL'}")
    off = vaddr_to_off(jmprel)
    if off is not None:
        entsize = 12 if relt == 7 else 8
        count = pltrelsz // entsize
        segaapi = []
        for i in range(count):
            o = off + i*entsize
            r_offset = struct.unpack_from('<I', data, o)[0]
            r_info = struct.unpack_from('<I', data, o+4)[0]
            sym_idx = r_info >> 8
            rtype = r_info & 0xff
            sym = dynsym_at(sym_idx)
            if 'Sega' in sym['name'] or 'SEGA' in sym['name'] or 'sega' in sym['name']:
                segaapi.append((i, r_offset, rtype, sym['name']))
            if i < 40 or 'Sega' in sym['name'] or 'SEGA' in sym['name']:
                print(f"  [{i:3d}] got=0x{r_offset:08x} type={rtype} sym[{sym_idx}] {sym['name']}")
        print(f"\n  Total PLT relocs: {count}, SEGA-named: {len(segaapi)}")

    print(f"\n== .rel.dyn relocations ==")
    off2 = vaddr_to_off(rel)
    if off2 is not None:
        entsize = 12 if relt == 7 else 8
        count = relsz // entsize
        print(f"  rel=0x{rel:x} relsz=0x{relsz:x} count={count}")
        # show unique symbols referenced
        from collections import Counter
        c = Counter()
        for i in range(count):
            o = off2 + i*entsize
            r_info = struct.unpack_from('<I', data, o+4)[0]
            sym_idx = r_info >> 8
            if sym_idx == 0: continue
            sym = dynsym_at(sym_idx)
            c[sym['name']] += 1
        for nm, cnt in c.most_common(40):
            print(f"    {cnt:4d}  {nm}")

# Undefined symbols (imports)
print("\n== Undefined dynamic symbols (imports) ==")
if dynsym and dynstr:
    strtab = data[dynstr['offset']:dynstr['offset']+dynstr['size']]
    n = dynsym['size'] // dynsym['entsize']
    undef = []
    for i in range(n):
        o = dynsym['offset'] + i*dynsym['entsize']
        st_name = struct.unpack_from('<I', data, o)[0]
        st_shndx = struct.unpack_from('<H', data, o+14)[0]
        if st_shndx == 0 and st_name != 0:
            undef.append(name_at(strtab, st_name))
    print(f"  total undefined: {len(undef)}")
    for u in undef:
        if 'ega' in u or 'SRAM' in u or 'sram' in u:
            print(f"    SEGA-ish: {u}")
    print("  first 30:", undef[:30])
