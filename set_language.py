import shutil, re, os
p = r'F:\InitialD5-Port\original\initialD.ini'
bak = p + '.bak'
if not os.path.exists(bak):
    shutil.copy2(p, bak)
    print('backed up ->', bak)
raw = open(p,'rb').read()

def replace_setting(data, key, newval):
    pat = re.compile(rb'(' + re.escape(key.encode()) + rb'\s*=\s*)([0-9A-Za-z_]+)')
    new, n = pat.subn(lambda m: m.group(1) + str(newval).encode(), data, count=1)
    return new, n

for key, val in [('LANGUAGE_SETTING', 1), ('REGION_SETTING', 1)]:
    raw, n = replace_setting(raw, key, val)
    print(f'{key} replaced: {n}')

open(p,'wb').write(raw)
raw2 = open(p,'rb').read().decode('latin1')
for line in raw2.splitlines():
    s=line.strip()
    if s.startswith('LANGUAGE_SETTING') or s.startswith('REGION_SETTING'):
        print('NOW:', s)
