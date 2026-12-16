use anyhow::Result;
use std::collections::HashMap;
use std::ffi::CString;
use std::path::Path;

/// Raw Windows API types for library loading
type HMODULE = *mut std::ffi::c_void;
type FARPROC = *mut std::ffi::c_void;

extern "system" {
    fn LoadLibraryA(lplibfilename: *const i8) -> HMODULE;
    fn GetProcAddress(hmodule: HMODULE, lpprocname: *const i8) -> FARPROC;
    fn GetModuleHandleA(lplibmodulename: *const i8) -> HMODULE;
}

pub struct ImportResolver {
    libraries: HashMap<String, HMODULE>,
    symbols: HashMap<String, FARPROC>,
}

impl ImportResolver {
    pub fn new() -> Self {
        Self {
            libraries: HashMap::new(),
            symbols: HashMap::new(),
        }
    }

    pub fn load_library(&mut self, name: &str, game_dir: &Path) -> Result<HMODULE> {
        // First check if already loaded
        if let Some(&handle) = self.libraries.get(name) {
            return Ok(handle);
        }

        // Try to load from game directory first
        let lib_path = game_dir.join(name);
        let path_str = lib_path.to_string_lossy().into_owned();
        let cstr = match CString::new(path_str.as_str()) {
            Ok(s) => s,
            Err(_) => anyhow::bail!("Invalid path encoding: {}", path_str),
        };
        let handle = unsafe { LoadLibraryA(cstr.as_ptr()) };

        // Try without .so extension for Linux libs
        let alt_name = name.strip_suffix(".so").unwrap_or(name);
        if alt_name != name {
            let alt_cstr = match CString::new(alt_name) {
                Ok(s) => s,
                Err(_) => anyhow::bail!("Invalid alt library name: {}", alt_name),
            };
            let handle2 = unsafe { LoadLibraryA(alt_cstr.as_ptr()) };
            if !handle2.is_null() {
                self.libraries.insert(name.to_string(), handle2);
                return Ok(handle2);
            }
        }

        self.libraries.insert(name.to_string(), handle);
        Ok(handle)
    }

    pub fn resolve(&mut self, lib_name: &str, symbol: &str) -> Result<FARPROC> {
        let key = format!("{}::{}", lib_name, symbol);

        if let Some(&addr) = self.symbols.get(&key) {
            return Ok(addr);
        }

        let handle = self.libraries.get(lib_name).copied().unwrap_or_else(|| unsafe { GetModuleHandleA(std::ptr::null()) });

        let symbol_cstr = match CString::new(symbol) {
            Ok(s) => s,
            Err(_) => anyhow::bail!("Invalid symbol name: {}", symbol),
        };
        let addr = unsafe { GetProcAddress(handle, symbol_cstr.as_ptr()) };

        if addr.is_null() {
            anyhow::bail!("Symbol not found: {} in {}", symbol, lib_name);
        }

        self.symbols.insert(key, addr);
        Ok(addr)
    }

    pub fn register_manual(&mut self, name: &str, addr: FARPROC) {
        self.symbols.insert(name.to_string(), addr);
    }

    pub fn register_dummy(&mut self, symbol: &str) {
        // Dummy function that returns 0 or null
        let dummy_addr = unsafe { std::mem::transmute::<extern "C" fn() -> i32, FARPROC>(dummy_func) };
        self.symbols.insert(symbol.to_string(), dummy_addr);
    }
}

extern "C" fn dummy_func() -> i32 {
    0
}