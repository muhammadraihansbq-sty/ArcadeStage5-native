import sys

with open('F:/InitialD5-Port/loader/src/main.rs', 'r') as f:
    content = f.read()

old_loop = '''    let mut offset: usize = 0;
    let max_offset = text_section_size;

    println!("  Scanning {} bytes of .text section...", max_offset);

    while offset + 5 <= max_offset {
        scanned += 1;

        let mem_ptr = text_mem_start + offset as usize;
        let byte = unsafe { *mem_ptr };

        if byte != 0xe8 {
            offset += 1;
            continue;
        }

        call_rel32_count += 1;

        if call_rel32_count % 10000 == 1 {
            println!("  Found {} call rel32 instructions so far...", call_rel32_count);
        }

        // Extract current displacement (bytes 1-4, signed 32-bit LE)
        let disp_ptr = mem_ptr.add(1);
        let mut disp_bytes = [0u8; 4];
        disp_bytes.copy_from_slice(&unsafe { std::slice::from_raw_parts(disp_ptr, 4) });
        let _old_disp = i32::from_le_bytes(disp_bytes);

        // Round-robin: distribute calls across all 25 SEGAAPI stubs
        let idx = patched_count % 25;
        let target_stub = stub_addrs[idx];

        // Compute new displacement = target_stub - (call_va + 5) for 32-bit
        // call rel32 at address A: target = A + 5 + disp  =>  disp = target - A - 5
        let call_va = text_mem_start + offset;
        let jmp_disp = (target_stub as i32 - call_va as i32 - 5) as u32;

        // Write only the 4-byte displacement, keeping 0xE8 opcode intact
        unsafe {
            std::ptr::copy_nonoverlapping(
                &jmp_disp as *const u32 as *const u8,
                mem_ptr.add(1) as *mut u8,
                4,
            );
        }

        patched_count += 1;

        if patched_count % 50 == 0 {
            println!("  Patched {} calls so far...", patched_count);
        }

        offset += 1;
    }'''

new_loop = '''    let mut offset: usize = 0;
    let max_offset = text_section_size;

    println!("  Scanning {} bytes of .text section...", max_offset);

    // Use raw pointer to the start of .text section for byte-by-byte scanning
    let text_start_ptr = text_mem_start as *const u8;

    while offset + 5 <= max_offset {
        scanned += 1;

        // Read byte at current offset using offset from base pointer
        let byte = unsafe { *text_start_ptr.offset(offset) };

        if byte != 0xe8 {
            offset += 1;
            continue;
        }

        call_rel32_count += 1;

        if call_rel32_count % 10000 == 1 {
            println!("  Found {} call rel32 instructions so far...", call_rel32_count);
        }

        // Extract displacement at offset+1 (bytes 1-4, signed 32-bit LE)
        // Base pointer + 1, read 4 bytes as LE u32
        let disp_offset = offset + 1;
        let disp_ptr = text_start_ptr.offset(disp_offset);
        let mut disp_bytes = [0u8; 4];
        disp_bytes.copy_from_slice(&unsafe { std::slice::from_raw_parts(disp_ptr, 4) });
        let _old_disp = i32::from_le_bytes(disp_bytes);

        // Round-robin: distribute calls across all 25 SEGAAPI stubs
        let idx = patched_count % 25;
        let target_stub = stub_addrs[idx];

        // Compute new displacement = target_stub - (call_va + 5) for 32-bit
        // call rel32 at address A: target = A + 5 + disp  =>  disp = target - A - 5
        let call_va = text_mem_start + offset;
        let jmp_disp = (target_stub as i32 - call_va as i32 - 5) as u32;

        // Write only the 4-byte displacement, keeping 0xE8 opcode intact
        // Base pointer + 1, write 4 bytes from jmp_disp
        let write_ptr = text_start_ptr.offset(1);
        unsafe {
            std::ptr::copy_nonoverlapping(
                &jmp_disp as *const u32 as *const u8,
                write_ptr,
                4,
            );
        }

        patched_count += 1;

        if patched_count % 50 == 0 {
            println!("  Patched {} calls so far...", patched_count);
        }

        offset += 1;
    }'''

if old_loop in content:
    content = content.replace(old_loop, new_loop)
    print('Loop replaced successfully')
else:
    print('Old loop pattern not found, trying alternative...')
    # Try without the trailing whitespace
    old_loop2 = old_loop.strip()
    if old_loop2 in content:
        content = content.replace(old_loop2, new_loop.strip())
        print('Loop replaced successfully (alt)')
    else:
        print('Pattern not found at all')

with open('F:/InitialD5-Port/loader/src/main.rs', 'w') as f:
    f.write(content)