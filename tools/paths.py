import re
d = open('original/id5.elf','rb').read()
for m in sorted(set(re.findall(rb'/(?:dev|tmp|proc|home)/[\x21-\x7e]{2,40}', d))):
    print(m.decode())
