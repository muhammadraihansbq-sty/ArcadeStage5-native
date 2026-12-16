#!/usr/bin/env python3
import struct

with open('F:\InitialD5-Port\original\id5.elf', 'rb') as f:
    data = f.read()

entry_offset = 0x33fb0

# Read 20 bytes starting at entry offset to handle cross-chunk instructions
read_bytes = data[entry_offset:entry_offset+20]
print(f"First 20 bytes at .text offset 0x{entry_offset:x}:")
for i in range(0, 20, 1):
    b = read_bytes[i]
    # Try to identify instructions
    if i < 20:
        # Check for call rel32 (e8 XXXXXXXX)
        if b == 0xe8 and i + 4 < 20:
            # displacement is next 4 bytes
            disp_bytes = read_bytes[i+1:i+5]
            disp = struct.unpack_from('<i', disp_bytes, 0)[0]
            target = (entry_offset + i + 5) + disp
            print(f"  offset 0x{entry_offset+i:x}: 0xe8 call rel32 = 0x{target:x} (disp=0x{disp:x})")
        elif b == 0xe9 and i + 4 < 20:  # jmp rel32
            disp_bytes = read_bytes[i+1:i+5]
            disp = struct.unpack_from('<i', disp_bytes, 0)[0]
            target = (entry_offset + i + 5) + disp
            print(f"  offset 0x{entry_offset+i:x}: 0xe9 jmp rel32 = 0x{target:x} (disp=0x{disp:x})")
        elif b == 0xcc:  # int 3
            print(f"  offset 0x{entry_offset+i:x}: 0xcc int3 (breakpoint)")
        elif b == 0xc3:  # ret
            print(f"  offset 0x{entry_offset+i:x}: 0xc3 ret")
        elif b == 0x90:  # nop
            print(f"  offset 0x{entry_offset+i:x}: 0x90 nop")
        else:
            print(f"  offset 0x{entry_offset+i:x}: 0x{b:02x} other")
    else:
        print(f"  offset 0x{entry_offset+i:x}: 0x{b:02x} (end)")

print()

# Also try to identify the call instruction specifically
# The call at 0x33fcc (from earlier analysis) - let's verify
call_offset = 0x33fcc
print(f"\nChecking call at offset 0x{call_offset:x}:")
# Read 5 bytes starting at call_offset
call_bytes = data[call_offset:call_offset+5]
if len(call_bytes) >= 5:
    opcode = call_bytes[0]
    print(f"  Bytes at 0x{call_offset:x}: {call_bytes[0]:02x} {call_bytes[1]:02x} {call_bytes[2]:02x} {call_bytes[3]:02x} {call_bytes[4]:02x}")
    if opcode == 0xe8:
        # displacement is bytes 1-4, but they might span beyond the 5-byte read if near end
        # Actually call rel32 is exactly 5 bytes: e8 + disp32
        if len(call_bytes) == 5:
            disp = struct.unpack_from('<i', call_bytes, 1)[0]
            target = (call_offset + 5) + disp
            print(f"  -> This is call rel32, displacement=0x{disp:x}, target=0x{target:x}")
        else:
            print(f"  -> Not enough bytes for call rel32")
    elif opcode == 0xe9:
        print(f"  -> This is jmp rel32")
