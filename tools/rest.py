import re
sec=None; imps=[]
for l in open('notes/id5_info.txt', encoding='utf-16'):
    l=l.strip()
    if l.startswith('['): sec=l; continue
    if sec=='[IMPORT]' and l: imps.append(l)
std=re.compile(r'^(gl|glX|glu|glut|X|pthread|sem_|cg|SSL|EVP|RSA|ERR|__cxa)')
rest=[s for s in imps if not std.match(s)]
odd=[s for s in rest if re.match(r'^(am|sega|Sega|sa[A-Z_]|_?Z)', s)]
print('bukan standar:', len(rest))
print('kandidat libsegaapi/am*:', len(odd))
print(', '.join(odd))
print('\nSEMUA sisa:')
print(', '.join(sorted(rest)))
