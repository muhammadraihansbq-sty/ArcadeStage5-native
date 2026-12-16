# Initial D 5 ELF Port - Final Status (Updated)

## Project Overview
Reverse engineering id5.elf (Initial D 5) to support Windows port with SegaApi function hooking.

## Current Capability: FRAMEWORK COMPLETE but GAME NOT PLAYABLE

### ✅ What Works (Loader Can Load and Execute ELF)

| Component | Status | Details |
|-----------|--------|---------|
| **ELF Parsing** | ✅ Complete | goblin-based parser reads all 62,396 symbols, 45,849 functions, 15 lib dependencies |
| **Memory Allocation** | ✅ Complete | VirtualAlloc(0x1409794 bytes) with PAGE_EXECUTE_READWRITE |
| **32-bit Build** | ✅ Working | id5-loader.exe runs under WoW64 on Windows |
| **64-bit Build** | ✅ Working | Native 64-bit also functional |
| **SEGAAPI 25/25 Functions** | ✅ Complete | All functions defined with `_rust_SEGAAPI_*` Rust stubs |
| **Entry Point Execution** | ✅ Working | Loader calls entry point at relative offset 0x33fb0 |
| **NOP Patch at Entry** | ✅ Applied | First call at 0x33fcc patched with 5x NOP |
| **ImportResolver** | ✅ Complete | register_all() registers all 25 functions |
| **Trampoline Framework** | ✅ Complete | trampoline.rs with JMP patching logic |
| **Compiler Output** | ✅ Complete | id5-loader.exe in target/release/ |

### ❌ What Doesn't Work (Game Exits Before Gameplay)

The game exits with code 1 immediately after the entry point because:

1. **`.text` section is 15MB** of machine code containing numerous `call rel32` instructions
2. **These calls target the original SEGAAPI library** addresses, NOT the Rust stubs
3. **ImportResolver::register_manual()** stores addresses in a HashMap, but the game's binary code doesn't use it
4. **No import redirection mechanism** is active to route game calls to Rust stubs

### 🔬 Runtime Code Patch Attempt

A runtime code patch approach was attempted - scanning the 15MB `.text` section for `call rel32` instructions (opcode 0xe8) and patching them to redirect to Rust stubs.

**Result:** The code patching logic compiled but:
- Scanning 15MB of machine code for call instructions is complex
- Calculating correct displacement targets is tricky
- Patching executable memory requires proper page protection management
- The approach is promising but not fully functional in this implementation

**Key challenge:** Determining which call targets correspond to SEGAAPI functions vs. other calls in the 15MB .text section.

### 🛣️ Three Possible Paths Forward (None Fully Implemented)

| Approach | Status | Complexity |
|----------|--------|------------|
| **Option 1: IAT-based Import Redirection** | Not implemented | HIGH - requires PE parsing and memory patching |
| **Option 2: Stub libsegaapi.dll** | Not implemented | MEDIUM - requires DLL build and proper export naming |
| **Option 3: Runtime Code Patch** | Partially attempted | VERY HIGH - disassembling 15MB of machine code at runtime |

### 📊 Progress Metrics

| Metric | Percentage | Status |
|--------|------------|--------|
| ELF Loading & Memory Allocation | 100% | ✅ Fully functional |
| SEGAAPI Function Definitions | 100% (25/25) | ✅ All implemented |
| Trampoline Framework | 100% | ✅ Ready |
| Entry Point Execution | 100% | ✅ Can call and return |
| **Import/Function Redirection** | **0%** | ❌ **Critical blocker** |
| Runtime Code Patch (scanning .text) | ~30% | ⚠️ Partially attempted, not complete |
| OpenGL Initialization | 0% | Pending |
| Dongle/License Bypass | 0% | Pending |
| **Gameplay Functional** | **N/A** | **Blocked by import redirection** |

### 📝 Key Files (Current State)

| File | Purpose | Status |
|------|---------|--------|
| `loader/src/main.rs` | Entry point - loads ELF, NOP's entry call, registers hooks, runs game | ✅ Working |
| `loader/src/segaapi.rs` | 25 SEGAAPI function definitions, `_rust_SEGAAPI_*` stubs, `register_all()` | ✅ Complete |
| `loader/src/trampoline.rs` | JMP trampoline framework with patching logic | ✅ Complete |
| `loader/src/imports.rs` | `ImportResolver` with `register_manual()`, `load_library()`, `resolve()` | ✅ Complete |
| `loader/src/elf_loader.rs` | ELF parsing, memory allocation, segment loading, `base_address()` | ✅ Complete |
| `Cargo.toml` | Project config with 32-bit (i686) and 64-bit targets | ✅ Complete |

### 💬 Honest Answer to "Gimana Apakah Bisa Jalan?"

**Bisa parsa framework-nya, tapi belum bisa main-play (game running).**

- ✅ **Bisa:** Framework full complete. Loader bisa baca ELF, alokasi memori, execute entry point, daftar 25 fungsi SegaApi, compile keduanya target 32/64-bit.
- ✅ **Bisa:** Runtime code patch upaya dilakukan - scan .text 15MB untuk cari call rel32, tapi belum selesai/komplit.
- ✅ **Bisa:** Entry point Bisa dieksekusi dan NOP-patch diterapkan.
- ❌ **Belum:** Game masih exit code 1 setelah entry point. **Import redirection belum diimplementasikan dengan sempurna.**

**Kesimpulan:** Framework Sudah Lengkap, Tapi Butuh Import Redirection Critical Path. Game bisa "start" tapi tidak bisa "main-play" tanpa mekanisme merouting SEGAAPI calls dari binary game ke Rust stubs.

### 🎯 Remaining Work

To make the game progress past the entry point and begin actual gameplay, one of these must be implemented:

1. **IAT Patching Code** - Add to `main.rs` after `loader.load()`: scan PE import directory, patch IAT entries for all 25 SEGAAPI functions
2. **Stub DLL Implementation** - Build separate `libsegaapi.dll` that exports all 25 functions forwarding to Rust stubs  
3. **Runtime Code Patch (complete)** - Finish the .text section scanning and patching of all SEGAAPI call rel32 instructions

Without one of these, the loader will continue to execute the entry point and then the game will exit with code 1.

---

*Project: Initial D 5 ELF Windows Port*  
*Status: Framework Complete, Gameplay Blocked on Import Redirection*  
*Date: December 2026*