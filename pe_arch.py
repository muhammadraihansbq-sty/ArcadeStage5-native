import struct, sys
for p in sys.argv[1:]:
    try:
        d=open(p,'rb').read()
        e_lfanew=struct.unpack_from('<I',d,0x3c)[0]
        sig=d[e_lfanew:e_lfanew+4]
        machine=struct.unpack_from('<H',d,e_lfanew+4)[0]
        magic=struct.unpack_from('<H',d,e_lfanew+24)[0]
        m={0x14c:'i386 (32-bit)',0x8664:'x86-64 (64-bit)',0x1c0:'ARM',0xaa64:'ARM64'}.get(machine,hex(machine))
        print(f"{p}: {m}  optional_magic=0x{magic:x}")
    except Exception as e:
        print(p,'ERR',e)
