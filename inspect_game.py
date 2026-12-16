import hashlib, os
base = r'F:\InitialD5-Port\original'
for n in ['drive.elf','id5.elf','picodaemon']:
    p = os.path.join(base,n)
    d = open(p,'rb').read()
    print(f"{n}: size={len(d)} magic={d[:8]!r}")
    if n == 'id5.elf':
        print("  sha256 =", hashlib.sha256(d).hexdigest().upper())
print("\n-- initialD.ini (first 80 lines) --")
try:
    txt = open(os.path.join(base,'initialD.ini'),'rb').read().decode('latin1')
    for line in txt.splitlines()[:80]:
        print(line)
except Exception as e:
    print('err', e)
