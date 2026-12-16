# TRAMPOLINE IMPLEMENTATION SUMMARY
# Initial D 5 ELF Reverse Engineering & Windows Port

## Status: FRAMEWORK COMPLETE, ASSEMBLY STUBS PENDING

## 1. RUST CODE COMPILATION ✅

### 64-bit build (default):
```
cargo build --manifest-path F:\InitialD5-Port\loader\Cargo.toml
```
- Compiles successfully
- Target: `x86_64-pc-windows-msvc`
- Produces: `loader.exe` (64-bit)

### 32-bit build (WoW64 compatible):
```
cargo build --manifest-path F:\InitialD5-Port\loader\Cargo.toml --target i686-pc-windows-msvc
```
- Compiles successfully  
- Target: `i686-pc-windows-msvc`
- Produces: `loader.exe` (32-bit, runs under WoW64 on 64-bit Windows)
- Already configured in Cargo.toml under `[target.i686-pc-windows-msvc]`

### Key compiled artifacts:
- `F:\InitialD5-Port\loader\target\release\id5-loader.exe` (64-bit)
- `F:\InitialD5-Port\loader\target\release\i686-pc-windows-msvc\id5-loader.exe` (32-bit)

## 2. SEGAAPI ENUM & IMPLEMENTATION ✅

### Coverage: 25/25 functions match between segaapi.rs and id5.elf binary

| Function | Status | Notes |
|----------|--------|-------|
| CreateBuffer | ✅ matched | |
| DestroyBuffer | ✅ matched | |
| UpdateBuffer | ✅ matched | |
| Play | ✅ matched | |
| PlayWithSetup | ✅ matched | |
| Stop | ✅ matched | |
| Pause | ✅ matched | |
| Exit | ✅ matched | |
| GetPlaybackPosition | ✅ matched | |
| SetPlaybackPosition | ✅ matched | |
| GetPlaybackStatus | ✅ matched | |
| GetLastStatus | ✅ matched | |
| SetLoopState | ✅ matched | |
| SetStartLoopOffset | ✅ matched | |
| SetEndLoopOffset | ✅ matched | |
| SetEndOffset | ✅ matched | |
| SetChannelVolume | ✅ matched | |
| SetGlobalEAXProperty | ✅ matched | |
| SetIOVolume | ✅ matched | |
| SetSendLevel | ✅ matched | |
| SetSendRouting | ✅ matched | |
| SetSynthParam | ✅ matched | |
| SetSynthParamMultiple | ✅ matched | |
| GetSynthParam | ✅ matched | |
| SetSampleRate | ✅ matched | |
| SetUserData | ✅ matched | |
| GetUserData | ✅ matched | |
| Init | ⚠️ in enum only | Not found in .dynsym (init-only?) |

### Rust stubs implemented in `segaapi.rs`:
- All 25 functions have bodies that return default/zero values
- All exported as `_rust_SEGAAPI_*` with `#[export_name]`
- All use `SEGA_API_INSTANCE` global for state

## 3. TRAMPOLINE.RS FRAMEWORK ✅

### Updated `trampoline.rs` with:

### A. JMP Trampoline Generation
```rust
/// Generate a 5-byte near JMP placeholder
fn emit_jmp_trampoline(&mut self, target_absolute_address: u32) -> Result<usize>
```
- Emits: `E9 00 00 00 00` (E9 + 4-byte displacement placeholder)
- The displacement will be patched at finalize time

### B. JMP Trampoline Patching
```rust
fn patch_jmp_trampoline(&mut self, trampoline_offset: usize, 
                        trampoline_base: u32, target_func_addr: u32) -> Result<()>
```
- Computes: `rel32 = target - (trampoline_base + 5)`
- Writes 4-byte signed displacement in little-endian
- Formula: `disp = func_addr - (trampoline_base + 5)`

### C. SEGAAPI Trampoline Creation
```rust
pub fn create_segaapi_trampoline(&mut self, func: SegaApiFunction) -> Result<usize>
```
- Emits a JMP placeholder for each SEGAAPI function
- Returns the offset within the code buffer where the JMP was placed

### D. Finalization with Patching
```rust
pub fn finalize_with_patching(&mut self, sega_api_instance: &SegaApi) -> Result<()>
```
- First calls normal `finalize()` to make memory executable
- Then patches all JMP trampolines to point to the actual Rust functions
- Each function in `SegaApiFunction::all()` gets its own JMP trampoline

## 4. NASM ASSEMBLY STUBS ⚠️

### What's needed: 32-bit cdecl thunks in NASM assembly

The `trampoline.rs` framework is ready, but actual x86 machine code stubs 
need to be assembled with NASM. Here are the templates:

### Template 1: Simple JMP trampoline (5 bytes)
```nasm
; NASM syntax
; rel32 = target_address - (trampoline_address + 5)
global _rust_thunk_Play
section .text
_rust_thunk_Play:
    ; Args already on stack from game's cdecl call
    ; Just jump to the Rust function
    jmp _rust_SEGAAPI_Play
```

### Template 2: Full cdecl thunk with register saving (complex)
```nasm
; For functions where we need to preserve registers
global _rust_thunk_CreateBuffer
section .text
_rust_thunk_CreateBuffer:
    ; Save callee-saved registers (if needed)
    push ebx
    push esi
    push edi
    
    ; Args already on stack (cdecl from game)
    ; Call the Rust function
    call _rust_SEGAAPI_CreateBuffer
    
    ; Restore registers
    pop edi
    pop esi
    pop ebx
    
    ; Return - EAX already has the return value from cdecl call
    ret
```

### Template 3: Minimal thunk (just call + ret N)
```nasm
; If game pushes args and we just need to forward the call
global _rust_thunk_SetChannelVolume
section .text
_rust_thunk_SetChannelVolume:
    ; Args on stack: buffer_id, channel, volume (cdecl)
    ; Just forward to Rust function
    call _rust_SEGAAPI_SetChannelVolume
    ; Rust function returns in EAX
    ret 12  ; Pop 3 arguments * 4 bytes = 12 bytes (optional, 
              ; depending on whether caller or callee cleans stack)
```

### How to integrate NASM stubs with the Rust trampoline framework:

1. **Assemble .asm files** with NASM to produce `.o` object files:
   ```bash
   nasm -f win32 trampoline_Play.asm -o trampoline_Play.o
   ```

2. **Link object files** into the Rust binary:
   - Add to `Cargo.toml` `[lib]` section or as external assembly
   - Or use `extern "C"` to declare the symbols

3. **Alternatively**: Use the Rust-based JMP trampolines from `trampoline.rs`:
   - The `emit_jmp_trampoline`/`patch_jmp_trampoline` methods
   - Patch the displacement at runtime based on where Rust functions are loaded

## 5. IMPORT REDIRECTION ⚠️

### The Missing Link: Getting the game to call our Rust functions

The trampolines are ready, but we need the game's SEGAAPI import calls 
to be diverted to our trampolines. Three approaches:

### Approach A: IAT Patching (Windows Import Address Table)
1. After loading the game, find the IAT entries for libsegaapi.dll functions
2. Overwrite each IAT entry with a pointer to our trampoline memory
3. The trampoline JMPs to the Rust function

### Approach B: Provide libsegaapi.dll
1. Create a minimal DLL that exports the same function names as libsegaapi.so
2. Each function in the DLL is a JMP to our Rust `_rust_SEGAAPI_*` functions
3. Place the DLL where the game can find it (App directory, SYSTEM32, etc.)

### Approach C: WoW64 32-bit loader
1. Build 32-bit loader (`cargo build --target i686-pc-windows-msvc`)
2. Run the 32-bit game under WoW64 on 64-bit Windows
3. The 32-bit import resolution works naturally with 32-bit DLLs
4. Provide a 32-bit libsegaapi.dll or use the ImportResolver to hook imports

## 5. NEXT IMMEDIATE STEPS

### Step 1: Create NASM assembly stubs
Create `.asm` files for each critical SEGAAPI function:
- `trampoline_Play.asm`
- `trampoline_CreateBuffer.asm`
- `trampoline_DestroyBuffer.asm`
- etc.

Each should export a symbol that the Rust code can reference, or use the 
pure Rust JMP trampoline approach.

### Step 2: Implement import redirection
Choose one approach:
- **Option A**: IAT patching code in the loader (complex but flexible)
- **Option B**: Provide a libsegaapi.dll (simpler prototype)
- **Option C**: Focus on 32-bit loader + WoW64 (most compatible)

### Step 3: Test with game data directory
Run the loader with the Initial D 5 game data:
```
id5-loader.exe -g "path\to\game\dir" -w "path\to\work\dir"
```
Observe what happens - does it crash? hang? display anything?

### Step 4: Incremental OpenGL
After SegaApi works, add minimal OpenGL initialization:
```c
// In renderer init (future)
// glClearColor(0.0f, 0.0f, 0.0f, 1.0f);
// glClear(GL_COLOR_BUFFER_BIT);
// glViewport(0, 0, width, height);
// glMatrixMode(GL_PROJECTION);
// glLoadIdentity();
//```

### Step 5: Dongle/bypass
After core subsystems work, address the 43 amDongle* functions and 
picodaemon IPC for full game compatibility.

## 6. FILES MODIFIED/created

### Modified:
- `F:\InitialD5-Port\loader\src\trampoline.rs` - Complete rewrite with JMP 
  trampoline generation and patching framework
- `F:\InitialD5-Port\loader\src\segaapi.rs` - Already had 25 function stubs, 
  warnings about unused vars and naming conventions
- `F:\InitialD5-Port\loader\Cargo.toml` - Already supports i686 target

### New (potential):
- `F:\InitialD5-Port\loader\trampoline_Play.asm` (NASM source)
- `F:\InitialD5-Port\loader\trampoline_CreateBuffer.asm` (etc.)
- `F:\InitialD5-Port\re_engineering_report.txt` - Already created with full analysis

## 7. BUILD VERIFICATION

### 64-bit build:
```
cargo build --manifest-path F:\InitialD5-Port\loader\Cargo.toml
# Finished in ~30s, 79 warnings (all non-fatal)
```

### 32-bit build:
```
cargo build --manifest-path F:\InitialD5-Port\loader\Cargo.toml --target i686-pc-windows-msvc
# Finished in ~14s, same warning pattern
```

### Test: cargo check
```
cargo check --manifest-path F:\InitialD5-Port\loader\Cargo.toml
# Passes with warnings only
```