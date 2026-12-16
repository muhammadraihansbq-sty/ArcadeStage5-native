import os, re
base = r'F:\InitialD5-Port\original'

# Parse initialD.ini trying shift-jis then cp932 then latin1
p = os.path.join(base,'initialD.ini')
raw = open(p,'rb').read()
for enc in ('shift_jis','cp932','latin1'):
    try:
        txt = raw.decode(enc)
        print('decoded with', enc)
        break
    except Exception:
        continue
print('--- keys/values (lines with = or [) ---')
for line in txt.splitlines():
    s=line.strip()
    if not s or s.startswith(';;') or s.startswith(';'):
        continue
    if '=' in s or s.startswith('['):
        print(s)

print('\n--- data folder (top level) ---')
for n in sorted(os.listdir(os.path.join(base,'data')))[:60]:
    fp=os.path.join(base,'data',n)
    print(('DIR ' if os.path.isdir(fp) else 'FILE'), n)

print('\n--- search for language-ish filenames ---')
for root,dirs,files in os.walk(base):
    for f in files:
        lf=f.lower()
        if any(k in lf for k in ('english','japan','lang','message','text','msg')):
            print(os.path.relpath(os.path.join(root,f), base))
