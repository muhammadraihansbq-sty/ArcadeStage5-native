import sys
from collections import defaultdict

sec = None
imports = []
needed = []
for line in open(sys.argv[1], encoding='utf-16'):
    line = line.strip()
    if line.startswith('['):
        sec = line
        continue
    if not line:
        continue
    if sec == '[NEEDED]':
        needed.append(line)
    elif sec == '[IMPORT]':
        imports.append(line)

groups = defaultdict(list)
for s in imports:
    if s.startswith('glX'): groups['GLX'].append(s)
    elif s.startswith('glut'): groups['GLUT'].append(s)
    elif s.startswith('glu'): groups['GLU'].append(s)
    elif s.startswith('gl'): groups['OpenGL (gl*)'].append(s)
    elif s.startswith('X'): groups['X11'].append(s)
    elif s.startswith('pthread') or s.startswith('sem_'): groups['pthread/sem'].append(s)
    elif s.startswith('cg'): groups['Cg'].append(s)
    elif s.startswith(('SSL','ssl','EVP','RSA','MD5','SHA','BIO','ERR','CRYPTO','DES','AES')): groups['OpenSSL'].append(s)
    elif s.startswith('_Z') or s.startswith('__cxa') or s.startswith('__gxx'): groups['C++ runtime'].append(s)
    elif s in ('ioctl','open','close','read','write','mmap','munmap','socket','connect','bind','sendto','recvfrom','dlopen','dlsym','shmget','shmat','select','poll'): groups['sistem/IO (penting)'].append(s)
    else: groups['libc/lainnya'].append(s)

print("NEEDED:", *needed, sep="\n  ")
print("\nTotal IMPORT:", len(imports))
for g, items in sorted(groups.items()):
    print("\n== %s: %d ==" % (g, len(items)))
    if g in ('sistem/IO (penting)', 'C++ runtime', 'OpenSSL', 'Cg', 'GLX', 'GLUT', 'GLU', 'pthread/sem'):
        print("  " + ", ".join(items[:80]))
