"""Inspect AS5Launcher.exe (PyInstaller) - list archive TOC and dump main script constants."""
import struct, sys, io, marshal, dis, types

path = sys.argv[1] if len(sys.argv) > 1 else r"F:\InitialD5-Port\AS5 PC Launcher\AS5Launcher.exe"
data = open(path, 'rb').read()

# PyInstaller cookie magic: MEI\014\013\012\013\016 (8 bytes)
MAGIC = b'MEI\x0c\x0b\x0a\x0b\x0e'
idx = data.rfind(MAGIC)
print("cookie offset:", idx, "file size:", len(data))
if idx == -1:
    sys.exit("no pyinstaller cookie")

# cookie: PyInstaller uses big-endian '!8sIIii64s' (88 bytes total)
try:
    magic, pkglen, tocpos, toclen, pyver = struct.unpack_from('>8sIIiI', data, idx)
    pylib = data[idx+28:idx+92].split(b'\0')[0].decode('latin1')
    print("format: big-endian, pyver:", pyver, "pylib:", pylib, "pkglen:", pkglen, "tocpos:", tocpos, "toclen:", toclen)
except Exception as e:
    print("unpack fail", e)
    sys.exit(1)

# package starts at: filesize - pkglen (overlay)
overlay = len(data) - pkglen
print("overlay offset:", overlay)
toc_abs = overlay + tocpos

# TOC entry (big-endian, PyInstaller CArchive): i elen, I offset, I dlen, I ulen, B cflag, B typecode, name...
entries = []
p = toc_abs
end = toc_abs + toclen
while p + 19 <= end:
    (elen,) = struct.unpack_from('>i', data, p)
    if elen <= 19 or p + elen > len(data):
        break
    epos, dlen, ulen, cflag, tcode = struct.unpack_from('>IIIBB', data, p + 4)
    typ = chr(tcode)
    name = data[p+18:p+elen].split(b'\0')[0].decode('utf-8', 'replace')
    entries.append((typ, name, epos, ulen, cflag))
    p += elen

print("TOC entries:", len(entries))
for typ, name, epos, usize, cflag in entries:
    if typ in ('s', 'm', 'M', 'n') or name.endswith(('.pyc',)) or 'script' in name.lower() or name.lower() in ('main','as5launcher','launcher','app','ui'):
        print(f"  {typ} {name!r} pos={epos} size={usize} cflag={cflag}")

# Extract script entries (type 's') and disassemble to show string constants
def get_data(epos, usize):
    return data[overlay+epos:overlay+epos+usize]

for typ, name, epos, usize, cflag in entries:
    if typ == 's':
        raw = get_data(epos, usize)
        # entries may be zlib-compressed (cflag==1)
        if cflag == 1:
            import zlib
            try:
                raw = zlib.decompress(raw)
            except Exception as e:
                print("  zlib fail:", e)
        print("\n=== SCRIPT:", name, "bytes:", len(raw))
        try:
            # script data is a marshalled code object (possibly with 16-byte header in older versions)
            code = None
            for skip in (0, 16, 4):
                try:
                    code = marshal.loads(raw[skip:])
                    if isinstance(code, types.CodeType):
                        break
                    code = None
                except Exception:
                    code = None
            if code is None:
                print("  could not unmarshal; raw head:", raw[:32])
                continue
            def walk(c, depth=0):
                consts = []
                for k in c.co_consts:
                    if isinstance(k, str) and len(k) > 1:
                        consts.append(k)
                    elif isinstance(k, types.CodeType):
                        consts.extend(walk(k, depth+1))
                return consts
            strs = walk(code)
            seen = set()
            for s in strs:
                if s in seen:
                    continue
                seen.add(s)
                print("   |", repr(s)[:300])
        except Exception as e:
            print("  disasm fail:", e)
