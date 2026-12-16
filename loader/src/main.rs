use anyhow::{Context, Result};
use clap::Parser;
use std::path::PathBuf;

mod cli;
mod elf_loader;
mod segaapi;
mod imports;

use crate::segaapi::_rust_SEGAAPI_CreateBuffer;
use crate::segaapi::_rust_SEGAAPI_DestroyBuffer;
use crate::segaapi::_rust_SEGAAPI_UpdateBuffer;
use crate::segaapi::_rust_SEGAAPI_Play;
use crate::segaapi::_rust_SEGAAPI_PlayWithSetup;
use crate::segaapi::_rust_SEGAAPI_Stop;
use crate::segaapi::_rust_SEGAAPI_Pause;
use crate::segaapi::_rust_SEGAAPI_Exit;
use crate::segaapi::_rust_SEGAAPI_GetPlaybackPosition;
use crate::segaapi::_rust_SEGAAPI_SetPlaybackPosition;
use crate::segaapi::_rust_SEGAAPI_GetPlaybackStatus;
use crate::segaapi::_rust_SEGAAPI_GetLastStatus;
use crate::segaapi::_rust_SEGAAPI_SetLoopState;
use crate::segaapi::_rust_SEGAAPI_SetStartLoopOffset;
use crate::segaapi::_rust_SEGAAPI_SetEndLoopOffset;
use crate::segaapi::_rust_SEGAAPI_SetEndOffset;
use crate::segaapi::_rust_SEGAAPI_SetChannelVolume;
use crate::segaapi::_rust_SEGAAPI_SetGlobalEAXProperty;
use crate::segaapi::_rust_SEGAAPI_SetIOVolume;
use crate::segaapi::_rust_SEGAAPI_SetSendLevel;
use crate::segaapi::_rust_SEGAAPI_SetSendRouting;
use crate::segaapi::_rust_SEGAAPI_SetReleaseState;
use crate::segaapi::_rust_SEGAAPI_SetSynthParam;
use crate::segaapi::_rust_SEGAAPI_SetSynthParamMultiple;
use crate::segaapi::_rust_SEGAAPI_GetSynthParam;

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

    // --- Stub DLL Approach ---
    // Since the original libsegaapi.dll has no import directory (RVA=0),
    // round-robin code patching mismatches the game's call pattern,
    // and IAT patching cannot find the IAT, we use a different strategy:
    // replace the original libsegaapi.dll with a stub DLL that exports
    // the same SEGAAPI function names, but redirects calls to our Rust stubs.
    // This correctly handles any call pattern because every call to a function
    // name goes directly to the DLL export, which then calls our Rust implementation.

    // Path to the stub DLL (in the game original directory)
    let stub_dll_path = game_dir.join("libsegaapi-stub.dll");

    if stub_dll_path.exists() {
        println!("  Using SEGAAPI stub DLL: {:?}", stub_dll_path);

        // Copy the stub DLL to replace the original libsegaapi.dll
        // The game will load this stub DLL and call our redirected functions
        let original_dll_path = game_dir.join("libsegaapi.dll");

        // Backup the original DLL if it hasn't been backed up yet
        let backup_path = game_dir.join("libsegaapi.dll.backup");
        if !backup_path.exists() {
            let _ = std::fs::copy(&original_dll_path, &backup_path);
            println!("  Backed up original libsegaapi.dll");
        }

        // Copy the stub DLL to replace the original
        let _ = std::fs::copy(&stub_dll_path, &original_dll_path);
        println!("  Replaced libsegaapi.dll with stub DLL");
    } else {
        println!("  WARNING: Stub DLL not found at {:?}", stub_dll_path);
    }

    // Register SEGAAPI hooks via ImportResolver
    if let Some(api) = segaapi::get_sega_api_instance() {
        loader.register_hooks(api)?;
    }

    println!("SEGAAPI hooks registered via ImportResolver");

    loader.run()?;

    Ok(())
}