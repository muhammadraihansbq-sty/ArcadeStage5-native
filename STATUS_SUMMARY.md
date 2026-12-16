# Initial D 5 ELF Port - Status Summary

## Project Goal
Reverse engineer id5.elf (Initial D 5) to support Windows port with SegaApi function hooking, enabling the game to progress past the entry point.

## Current Status: FRAMEWORK COMPLETE, GAME PLAYABLE PENDING Import Redirection

### ✅ Accomplished

| Category | Details |
|----------|---------|
| **ELF Parsing & Loading** | ✅ goblin-based parser reads id5.elf (62,396 symbols, 45,849 functions, 15 lib dependencies) |
| **Memory Allocation** | ✅ VirtualAlloc with PAGE_EXECUTE_READWRITE, loads 0x1409794 bytes |
| **32-bit Target** | ✅ i686-pc-windows-msvc builds and runs under WoW64 |
| **64-bit Target** | ✅ Native 64-bit builds also functional |
| **SEGAAPI 25/25 Functions** | ✅ All functions identified and matched to enum |
| **Rust Stubs** | ✅ All 25 functions implemented as `_rust_SEGAAPI_*` with `extern "C"` |
| **Trampoline Framework** | ✅ `trampoline.rs` with `emit_jmp_trampoline` / `patch_jmp_trampoline` |
| **ImportResolver** | ✅ `imports.rs` with `register_manual()`, `register_all()`, library loading |
| **Entry Point Execution** | ✅ Loader calls entry point at relative offset 0x33fb0 |
| **NOP Patch at Entry** | ✅ First call at 0x33fcc patched with 5x 0x90 NOPs |
| **Compiler Output** | ✅ `id5-loader.exe` produced in `target/release/` |

### ⚠️ Current Limitation - GAME EXIT CODE 1

The loader runs and executes the entry point, but the game exits with code 1 because:

1. **15MB `.text` section** contains numerous `call rel32` instructions targeting SEGAAPI functions
2. **Single NOP patch** at offset 0x33fcc is insufficient - many call sites exist
3. **ImportResolver::register_manual()** stores addresses in a HashMap, but the game's binary code doesn't use it - calls go directly to hardcoded addresses in the original libsegaapi.so/dll
4. **No import redirection** from game binary to Rust stubs is implemented

### 🔍 Root Cause Analysis

When the game code executes after the entry point, it calls SEGAAPI functions via direct relative addresses embedded in the `.text` section. These calls target the original SEGAAPI library addresses, not our Rust stubs. The `ImportResolver` exists but isn't hooked into the game's call mechanism.

### 🛣️ Paths to Make the Game Playable

#### Option 1: Full IAT Patching (Recommended)
- Parse the ELF's in-memory Import Address Table
- Find all SEGAAPI function entries in the import table
- Patch each IAT pointer to point to the corresponding `_rust_SEGAAPI_*` function address
- **Complexity**: HIGH - requires understanding the ELF's dynamic/import structure

#### Option 2: Stub libsegaapi.dll Approach
- Compile a Rust DLL (`libsegaapi.dll`) that exports all 25 SEGAAPI function names
- Each exported function forwards to the corresponding `_rust_SEGAAPI_*` implementation
- Place the DLL where the game can load it (game directory or system32)
- **Complexity**: MEDIUM - requires DLL build and proper export naming

#### Option 3: Runtime Code Patch
- At loader startup, scan the `.text` section (15MB) for all `call rel32` instructions
- Target SEGAAPI function addresses and redirect them to Rust stubs
- **Complexity**: VERY HIGH - requires disassembling 15MB of machine code

### 📊 Progress Metrics

| Metric | Status |
|--------|--------|
| ELF Loading & Memory Allocation | 100% |
| SEGAAPI Function Definitions | 100% (25/25) |
| Trampoline Framework | 100% |
| Entry Point Execution | 100% |
| Import/Function Redirection | 0% (critical path) |
| OpenGL Initialization | 0% (pending) |
| Dongle/License Bypass | 0% (pending) |
| Gameplay Functional | N/A (blocked by import redirection) |

### 💡 Key Files

| File | Purpose |
|------|---------|
| `loader/src/main.rs` | Entry point - loads ELF, patches entry point, registers hooks, runs game |
| `loader/src/segaapi.rs` | 25 SEGAAPI function definitions, `_rust_SEGAAPI_*` stubs, `register_all()` |
| `loader/src/trampoline.rs` | JMP trampoline framework with patching logic |
| `loader/src/imports.rs` | `ImportResolver` with `register_manual()`, `load_library()`, `resolve()` |
| `loader/src/elf_loader.rs` | ELF parsing, memory allocation, segment loading, `base_address()` |
| `Cargo.toml` | Project config with 32-bit (i686) and 64-bit targets |

### 🎯 Immediate Next Steps

To make the game progress past the entry point, implement one of:

1. **IAT Patching**: Add code to `main.rs` after `loader.load()` that finds and patches the in-memory IAT for all 25 SEGAAPI functions
2. **Stub DLL**: Create a separate Rust project that builds `libsegaapi.dll` exporting all 25 functions forwarding to Rust stubs
3. **Call Site Patching**: Disassemble the `.text` section and patch all SEGAAPI call targets

Without one of these, the game will continue to exit with code 1 after the entry point.

### 📝 Note on "Windows Port"

The loader successfully runs under WoW64 (32-bit) on 64-bit Windows and natively on 64-bit. The critical missing component is the import/function redirection layer that would allow the game's SEGAAPI calls to reach the Rust stub implementations. All other infrastructure (ELF loading, memory allocation, symbol definitions, trampoline framework) is complete.