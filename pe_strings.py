import sys, re
def strings(path, minlen=4):
    d=open(path,'rb').read()
    out=[]
    cur=bytearray()
    for b in d:
        if 32<=b<127:
            cur.append(b)
        else:
            if len(cur)>=minlen:
                out.append(cur.decode('ascii'))
            cur=bytearray()
    if len(cur)>=minlen: out.append(cur.decode('ascii'))
    return out

for p in sys.argv[1:]:
    print('='*70)
    print(p)
    ss=strings(p)
    print('total strings:',len(ss))
    keys=['SEGAAPI','SegaApi','segaapi','libsegaapi','elf','ELF','X11','XOpenDisplay','glX','wgl','opengl','OpenGL','dlsym','reloc','GOT','plt','ptrace','syscall','dongle','amAuth','sram','SRAM','Lindbergh','lindbergh','Initial','id5','guest','emulat','wine','Wine','pthread','libc','msvcrt','LoadLibrary','GetProcAddress']
    hits=[]
    for s in ss:
        for k in keys:
            if k in s:
                hits.append(s); break
    # dedupe preserving order
    seen=set(); uniq=[]
    for s in hits:
        if s not in seen:
            seen.add(s); uniq.append(s)
    for s in uniq[:200]:
        print('  ',s[:160])
