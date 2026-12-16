"""Dump disassembly of the 'launcher' script from AS5Launcher.exe, focusing on how loader.exe is invoked."""
import struct, sys, marshal, types, dis, zlib, io

path = r"F:\InitialD5-Port\AS5 PC Launcher\AS5Launcher.exe"
data = open(path, 'rb').read()
MAGIC = b'MEI\x0c\x0b\x0a\x0b\x0e'
idx = data.rfind(MAGIC)
magic, pkglen, tocpos, toclen, pyver = struct.unpack_from('>8sIIiI', data, idx)
overlay = len(data) - pkglen
toc_abs = overlay + tocpos

entries = []
p = toc_abs
end = toc_abs + toclen
while p + 19 <= end:
    (elen,) = struct.unpack_from('>i', data, p)
    if elen <= 19 or p + elen > len(data):
        break
    epos, dlen, ulen, cflag, tcode = struct.unpack_from('>IIIBB', data, p + 4)
    name = data[p+18:p+elen].split(b'\0')[0].decode('utf-8', 'replace')
    entries.append((chr(tcode), name, epos, ulen, cflag))
    p += elen

code = None
for typ, name, epos, ulen, cflag in entries:
    if typ == 's' and name == 'launcher':
        raw = data[overlay+epos:overlay+epos+ulen]
        if cflag == 1:
            raw = zlib.decompress(raw)
        code = marshal.loads(raw)
        break

assert code is not None

# print all functions and their docstrings/consts related to running loader
def walk(c, path=""):
    yield path + c.co_name, c
    for k in c.co_consts:
        if isinstance(k, types.CodeType):
            yield from walk(k, path + c.co_name + ".")

funcs = list(walk(code))
print("=== functions ===")
for n, c in funcs:
    print(" ", n, "args:", c.co_varnames[:c.co_argcount])

# find the function containing 'loader.exe' / '--game'
buf = io.StringIO()
for n, c in funcs:
    strs = [k for k in c.co_consts if isinstance(k, str)]
    if any('loader' in s or s in ('--game', '--work', '--keys') for s in strs):
        print("\n=== DISASM:", n, "===")
        dis.dis(c, file=buf)
        out = buf.getvalue()
        # print only window around interesting lines
        lines = out.splitlines()
        for i, ln in enumerate(lines):
            if any(t in ln for t in ("loader.exe", "--game", "--work", "--keys", "Popen", "subprocess", "frozen", "dirname", "join")):
                lo, hi = max(0, i-6), min(len(lines), i+10)
                print("\n".join(lines[lo:hi]))
                print("-----")
