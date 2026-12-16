use std::env;
use std::path::Path;
use std::process::Command;

fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-changed=src/trampoline.asm");

    let target = env::var("TARGET").unwrap_or_default();
    if !target.contains("i686") {
        // Only build trampolines for 32-bit target
        return;
    }

    // Check if nasm is available - use full path if found
    let nasm = which::which("nasm")
        .or_else(|_| which::which("nasm.exe"))
        .or_else(|_| std::fs::canonicalize("C:\\nasm\\nasm-2.16.01\\nasm.exe").map_err(|_| which::Error::CannotFindBinaryPath));
    let nasm = match nasm {
        Ok(n) => n,
        Err(_) => {
            eprintln!("warning: nasm not found, skipping trampoline.asm compilation");
            eprintln!("Install nasm from https://www.nasm.us/ or use: winget install NASM.NASM");
            return;
        }
    };

    let out_dir = env::var("OUT_DIR").unwrap();
    let asm_path = Path::new("src").join("trampoline.asm");
    let obj_path = Path::new(&out_dir).join("trampoline.obj");

    // Assemble trampoline.asm as 32-bit COFF
    let status = Command::new(&nasm)
        .args(["-f", "win32", "-o", obj_path.to_str().unwrap(), asm_path.to_str().unwrap()])
        .status()
        .expect("failed to run nasm");

    if !status.success() {
        panic!("nasm failed to assemble trampoline.asm");
    }

    // Pass the object file directly to the linker
    println!("cargo:rustc-link-arg={}", obj_path.to_str().unwrap());
}