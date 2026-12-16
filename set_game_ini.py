import re, sys

path = r'F:\InitialD5-Port\original\initialD.ini'
data = open(path, 'rb').read()

def set_key(data, key, value):
    # match "KEY = value" possibly with trailing comment, keep newline style
    pat = re.compile(rb'^(\s*' + key.encode() + rb'\s*=\s*)([^;\r\n]*?)(\s*;.*)?(\r?\n|$)', re.M)
    m = pat.search(data)
    if not m:
        return data, False
    newline = m.group(4) or b'\n'
    repl = m.group(1) + value.encode() + (m.group(3) or b'') + newline
    return data[:m.start()] + repl + data[m.end():], True

pairs = []
for arg in sys.argv[1:]:
    k, _, v = arg.partition('=')
    pairs.append((k.strip(), v.strip()))

for k, v in pairs:
    data, ok = set_key(data, k, v)
    print(('SET  ' if ok else 'MISS ') + f'{k} = {v}')

open(path, 'wb').write(data)
print('written', len(data), 'bytes')
