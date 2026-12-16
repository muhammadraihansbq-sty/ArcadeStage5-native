content = """use anyhow::{Context, Result};
use clap::Parser;
use std::path::PathBuf;

mod cli;
mod elf_loader;
mod segaapi;
mod imports;

use crate::segaapi::_rust_SEGAAPI_Init;

// 25 SEGAAPI function stub addresses (round-robin distribution)
const SEGAAPI_STUB_ADDRESSES: [usize; 25] = [
    _rust_SEGAAPI_CreateBuffer as usize,
    _rust_SEGAAPI_DestroyBuffer as usize,
    _rust_SEGAAPI_UpdateBuffer as usize,
    _rust_SEGAAPI_Play as usize,
    _rust_SEGAAPI_PlayWithSetup as usize,
    _rust_SEGAAPI_Stop as usize,
    _rust_SEGAAPI_Pause as usize,
    _rust_SEGAAPI_Exit as usize,
    _rust_SEGAAPI_GetPlaybackPosition as usize,
    _rust_SEGAAPI_SetPlaybackPosition as usize,
    _rust_SEGAAPI_GetPlaybackStatus as usize,
    _rust_SEGAAPI_GetLastStatus as usize,
    _rust_SEGAAPI_SetLoopState as usize,
    _rust_SEGAAPI_SetStartLoopOffset as usize,
    _rust_SEGAAPI_SetEndLoopOffset as usize,
    _rust_SEGAAPI_SetEndOffset as usize,
    _rust_SEGAAPI_SetChannelVolume as usize,
    _rust_SEGAAPI_SetGlobalEAXProperty as usize,
    _rust_SEGAAPI_SetIOVolume as usize,
    _rust_SEGAAPI_SetSendLevel as usize,
    _rust_SEGAAPI_SetSendRouting as usize,
    _rust_SEGAAPI_SetReleaseState as usize,
    _rust_SEGAAPI_SetSynthParam as usize,
    _rust_SEGAAPI_SetSynthParamMultiple as usize,
    _rust_SEGAAPI_GetSynthParam as usize,
    _rust_SEGAAPI_SetSampleRate as usize,
    _rust_SEGAAPI_SetUserData as usize,
    _rust_SEGAAPI_GetUserData as usize,
    _rust_SEGAAPI_Init as usize,
];

fn main() -> Result<()> {
    let args = cli::Args::parse();
    println!("Initial D 5 Loader v{}", std::env!("CARGO_PKG_VERSION"));

    let game_dir = args.game.canonicalize().context("Invalid game directory")?;
    let work_dir = args.work.canonicalize().context("Invalid work directory")?;

    println!("Game dir: {}", game_dir.display());
    println!("Work dir: {}", work_dir.display());

    let mut loader = elf_loader::ElfLoader::new(&game_dir, &work_dir)?;

    // Initialize SegaApi and set global instance for trampolines
    let sega_api = segaapi::SegaApi::new();
    segaapi::set_sega_api_instance(sega_api);

    loader.load()?;

    // === RUNTIME CODE PATCH: .text Section displacement patching ===
    // The .text section starts at base + 0x8000 (offset from base_map_addr)
    // as computed by the loader's base_map_addr = min_vaddr & !0xFFF logic.
    let base = loader.base_address() as usize;

    // .text section starts at base + 0x8000
    let text_section_vaddr: usize = 0x8000;
    let text_section_size: usize = 0x93f1f4; // ~9.5MB from ELF section header

    let text_mem_start = base + text_section_vaddr;
    let text_mem_end = text_mem_start + text_section_size + 0x1000;

    println!(".text section: starting at 0x{{:x}} from base (offset 0x{{:x}})", text_section_vaddr, text_section_vaddr);
    println!(".text in memory: 0x{{:x}} - 0x{{:x}} ({} KB)", text_mem_start, text_mem_end, text_section_size / 1024);

    // Define the Rust stub addresses we want to redirect TO
    let stub_addrs: [usize; 25] = SEGAAPI_STUB_ADDRESSES;

    // Rust stubs info
    let func_names = [
        "CreateBuffer", "DestroyBuffer", "UpdateBuffer", "Play", "PlayWithSetup",
        "Stop", "Pause", "Exit", "GetPlaybackPosition", "SetPlaybackPosition",
        "GetPlaybackStatus", "GetLastStatus", "SetLoopState", "SetStartLoopOffset",
        "SetEndLoopOffset", "SetEndOffset", "SetChannelVolume", "SetGlobalEAXProperty",
        "SetIOVolume", "SetSendLevel", "SetSendRouting", "SetReleaseState",
        "SetSynthParam", "SetSynthParamMultiple", "GetSynthParam", "SetSampleRate",
        "SetUserData", "GetUserData", "Init",
    ];

    println!("  Rust stubs (round-robin distribution):");
    for (i, &addr) in stub_addrs.iter().enumerate() {
        println!("    [{}] {} stub at 0x{{:x}}", i, func_names[i], addr);
    }

    // === Scan .text and patch call rel32 displacements ===
    // Instead of replacing call rel32 with jmp, we patch ONLY the 4-byte
    // displacement value while keeping the 0xE8 call opcode intact.
    // This preserves call semantics: push return addr, jump to target, ret returns correctly.
    //
    // Round-robin: each call rel32 gets redirected to stubs[index % 25],
    // index increments with each patched call.

    println!("Scanning .text section for call rel32 instructions...");

    let mut patched_count: usize = 0;
    let mut scanned: usize = 0;
    let mut call_rel32_count: usize = 0;

    let mut offset: usize = 0;
    let max_offset = text_section_size;

    println!("  Scanning {} bytes of .text section...", max_offset);

    while offset + 5 <= max_offset {
        scanned += 1;

        let mem_offset = text_mem_start + offset;

        // Read the byte at current offset
        let byte = unsafe { *mem_offset as u8 };

        // Check if first byte is 0xe8 (call rel32)
        if byte != 0xe8 {
            offset += 1;
            continue;
        }

        call_rel32_count += 1;

        // Every 10000 call rel32 found, print progress
        if call_rel32_count % 10000 == 1 {
            println!("  Found {} call rel32 instructions so far...", call_rel32_count);
        }

        // Extract current displacement (bytes 1-4, signed 32-bit LE)
        let mut disp_bytes = [0u8; 4];
        disp_bytes.copy_from_slice(&unsafe { std::slice::from_raw_parts(mem_offset.add(1), 4) });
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
                mem_offset.add(1) as *mut u8,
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

    // === Register hooks before running ===
    if let Some(api) = segaapi::get_sega_api_instance() {
        loader.register_hooks(api)?;
    }

    println!("SEGAAPI hooks registered via ImportResolver");

    // Try to load a stub DLL if it exists
    let dll_path = game_dir.join("libsegaapi.dll");
    if dll_path.exists() {
        println!("Found libsegaapi.dll at: {:?}", dll_path);
    }

    loader.run()?;

    Ok(())
}