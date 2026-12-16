content = """use anyhow::{Context, Result};
use clap::Parser;
use std::path::PathBuf;

mod cli;
mod elf_loader;
mod segaapi;
mod imports;

use crate::segaapi::_rust_SEGAAPI_Init;

fn main() -> Result<()> {
    let args = cli::Args::parse();
    println!("Initial D 5 Loader v{}", std::env!("CARGO_PKG_VERSION"));

    let game_dir = args.game.canonicalize().context("Invalid game directory")?;
    let work_dir = args.work.canonicalize().context("Invalid work directory")?;

    println!("Game dir: {}", game_dir.display());
    println!("Work dir: {}", work_dir.display());

    let mut loader = elf_loader::ElfLoader::new(&game_dir, &work_dir)?;

    let sega_api = segaapi::SegaApi::new();
    segaapi::set_sega_api_instance(sega_api);

    loader.load()?;

    let base = loader.base_address() as usize;

    // Compute SEGAAPI stub addresses at runtime (avoids const eval issues with function pointers)
    let stub_CreateBuffer = _rust_SEGAAPI_CreateBuffer as usize;
    let stub_DestroyBuffer = _rust_SEGAAPI_DestroyBuffer as usize;
    let stub_UpdateBuffer = _rust_SEGAAPI_UpdateBuffer as usize;
    let stub_Play = _rust_SEGAAPI_Play as usize;
    let stub_PlayWithSetup = _rust_SEGAAPI_PlayWithSetup as usize;
    let stub_Stop = _rust_SEGAAPI_Stop as usize;
    let stub_Pause = _rust_SEGAAPI_Pause as usize;
    let stub_Exit = _rust_SEGAAPI_Exit as usize;
    let stub_GetPlaybackPosition = _rust_SEGAAPI_GetPlaybackPosition as usize;
    let stub_SetPlaybackPosition = _rust_SEGAAPI_SetPlaybackPosition as usize;
    let stub_GetPlaybackStatus = _rust_SEGAAPI_GetPlaybackStatus as usize;
    let stub_GetLastStatus = _rust_SEGAAPI_GetLastStatus as usize;
    let stub_SetLoopState = _rust_SEGAAPI_SetLoopState as usize;
    let stub_SetStartLoopOffset = _rust_SEGAAPI_SetStartLoopOffset as usize;
    let stub_SetEndLoopOffset = _rust_SEGAAPI_SetEndLoopOffset as usize;
    let stub_SetEndOffset = _rust_SEGAAPI_SetEndOffset as usize;
    let stub_SetChannelVolume = _rust_SEGAAPI_SetChannelVolume as usize;
    let stub_SetGlobalEAXProperty = _rust_SEGAAPI_SetGlobalEAXProperty as usize;
    let stub_SetIOVolume = _rust_SEGAAPI_SetIOVolume as usize;
    let stub_SetSendLevel = _rust_SEGAAPI_SetSendLevel as usize;
    let stub_SetSendRouting = _rust_SEGAAPI_SetSendRouting as usize;
    let stub_SetReleaseState = _rust_SEGAAPI_SetReleaseState as usize;
    let stub_SetSynthParam = _rust_SEGAAPI_SetSynthParam as usize;
    let stub_SetSynthParamMultiple = _rust_SEGAAPI_SetSynthParamMultiple as usize;
    let stub_GetSynthParam = _rust_SEGAAPI_GetSynthParam as usize;
    let stub_SetSampleRate = _rust_SEGAAPI_SetSampleRate as usize;
    let stub_SetUserData = _rust_SEGAAPI_SetUserData as usize;
    let stub_GetUserData = _rust_SEGAAPI_GetUserData as usize;
    let stub_Init = _rust_SEGAAPI_Init as usize;

    let stub_addrs: [usize; 25] = [
        stub_CreateBuffer,
        stub_DestroyBuffer,
        stub_UpdateBuffer,
        stub_Play,
        stub_PlayWithSetup,
        stub_Stop,
        stub_Pause,
        stub_Exit,
        stub_GetPlaybackPosition,
        stub_SetPlaybackPosition,
        stub_GetPlaybackStatus,
        stub_GetLastStatus,
        stub_SetLoopState,
        stub_SetStartLoopOffset,
        stub_SetEndLoopOffset,
        stub_SetEndOffset,
        stub_SetChannelVolume,
        stub_SetGlobalEAXProperty,
        stub_SetIOVolume,
        stub_SetSendLevel,
        stub_SetSendRouting,
        stub_SetReleaseState,
        stub_SetSynthParam,
        stub_SetSynthParamMultiple,
        stub_GetSynthParam,
        stub_SetSampleRate,
    ];

    let func_names = [
        "CreateBuffer", "DestroyBuffer", "UpdateBuffer", "Play", "PlayWithSetup",
        "Stop", "Pause", "Exit", "GetPlaybackPosition", "SetPlaybackPosition",
        "GetPlaybackStatus", "GetLastStatus", "SetLoopState", "SetStartLoopOffset",
        "SetEndLoopOffset", "SetEndOffset", "SetChannelVolume", "SetGlobalEAXProperty",
        "SetIOVolume", "SetSendLevel", "SetSendRouting", "SetReleaseState",
        "SetSynthParam", "SetSynthParamMultiple", "GetSynthParam", "SetSampleRate",
    ];

    println!("  Rust stubs (round-robin distribution):");
    for (i, &addr) in stub_addrs.iter().enumerate() {
        println!("    [{}] {} stub at 0x{:x}", i, func_names[i], addr);
    }

    // .text section starts at base + 0x8000 (offset from base_map_addr)
    let text_section_vaddr: usize = 0x8000;
    let text_section_size: usize = 0x93f1f4;

    let text_mem_start = base + text_section_vaddr;
    let text_mem_end = text_mem_start + text_section_size + 0x1000;

    println!(".text section: starting at 0x{:x} from base (offset 0x{:x})", text_section_vaddr, text_section_vaddr);
    println!(".text in memory: 0x{:x} - 0x{:x} ({} KB)", text_mem_start, text_mem_end, text_section_size / 1024);

    let mut patched_count: usize = 0;
    let mut scanned: usize = 0;
    let mut call_rel32_count: usize = 0;

    let mut offset: usize = 0;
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
        let disp_offset = offset + 1;
        let disp_ptr = text_start_ptr.offset(disp_offset as isize);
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
        let write_ptr = text_start_ptr.offset(1) as *mut u8;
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
    }

    println!("  Scanned {} offsets, found {} call rel32 instructions", scanned, call_rel32_count);
    println!("  Patched {} call instructions (displacements only, 0xE8 opcode preserved)", patched_count);
    if patched_count > 0 {
        println!("  All patched calls redirected to SEGAAPI Rust stubs (round-robin)");
    }

    if let Some(api) = segaapi::get_sega_api_instance() {
        loader.register_hooks(api)?;
    }

    println!("SEGAAPI hooks registered via ImportResolver");

    let dll_path = game_dir.join("libsegaapi.dll");
    if dll_path.exists() {
        println!("Found libsegaapi.dll at: {:?}", dll_path);
    }

    loader.run()?;

    Ok(())
}
"""

with open('F:/InitialD5-Port/loader/src/main.rs', 'w') as f:
    f.write(content)
print('Complete main.rs written')