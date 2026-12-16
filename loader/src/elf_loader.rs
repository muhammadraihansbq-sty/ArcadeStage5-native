//! ELF loader for Windows using goblin and raw memory allocation.
//! Based on the i686-pc-windows-msvc target.

use anyhow::{Context, Result};
use goblin::elf::Elf;
use std::fs;
use std::path::Path;
use std::ptr;

const SRAM_SIZE: usize = 0x40000;

// Windows API for memory allocation
type LPVOID = *mut std::ffi::c_void;

extern "system" {
    fn VirtualAlloc(lpAddress: LPVOID, dwSize: usize, flAllocationType: u32, flProtect: u32) -> LPVOID;
}

const MEM_COMMIT: u32 = 0x1000;
const MEM_RESERVE: u32 = 0x2000;
const PAGE_EXECUTE_READWRITE: u32 = 0x40;

use crate::imports::ImportResolver;
use crate::segaapi::SegaApi;

pub struct ElfLoader {
    work_dir: Box<Path>,
    elf_data: Vec<u8>,
    base_address: *mut u8,
    entry_point: usize,
    sram: Vec<u8>,
    resolver: ImportResolver,
}

impl ElfLoader {
    pub fn new(game_dir: &Path, work_dir: &Path) -> Result<Self> {
        let elf_path = game_dir.join("id5.elf");
        let elf_data = fs::read(&elf_path).context("Failed to read id5.elf")?;

        let sram_path = work_dir.join("sram.bin");
        let sram = if sram_path.exists() {
            fs::read(&sram_path).context("Failed to read sram.bin")?
        } else {
            vec![0u8; SRAM_SIZE]
        };

        Ok(Self {
            work_dir: work_dir.to_path_buf().into_boxed_path(),
            elf_data,
            base_address: ptr::null_mut(),
            entry_point: 0,
            sram,
            resolver: ImportResolver::new(),
        })
    }

    // Add public method to get base address
    pub fn base_address(&self) -> *mut u8 {
        self.base_address
    }

    // Public accessor for elf_data (needed for .text section scanning)
    pub fn elf_data(&self) -> &[u8] {
        &self.elf_data
    }

    pub fn register_hooks(&mut self, api: &SegaApi) -> Result<()> {
        println!("Registering SEGAAPI hooks...");
        api.register_all(&mut self.resolver)?;
        Ok(())
    }

    pub fn load(&mut self) -> Result<()> {
        println!("Parsing id5.elf with goblin...");
        let elf = Elf::parse(&self.elf_data).context("Failed to parse ELF file")?;

        let mut min_vaddr = u64::MAX;
        let mut max_vaddr = 0u64;

        for ph in &elf.program_headers {
            if ph.p_type == goblin::elf::program_header::PT_LOAD {
                if ph.p_vaddr < min_vaddr {
                    min_vaddr = ph.p_vaddr;
                }
                let end_vaddr = ph.p_vaddr + ph.p_memsz;
                if end_vaddr > max_vaddr {
                    max_vaddr = end_vaddr;
                }
            }
        }

        let base_map_addr = min_vaddr & !0xFFF;
        let total_size = (max_vaddr - base_map_addr) as usize;
        self.entry_point = (elf.entry - base_map_addr) as usize;

        println!("Allocating 0x{:x} bytes for ELF image...", total_size);

        let load_addr = unsafe {
            VirtualAlloc(
                ptr::null_mut(),
                total_size,
                MEM_COMMIT | MEM_RESERVE,
                PAGE_EXECUTE_READWRITE,
            )
        };

        if load_addr.is_null() {
            anyhow::bail!("VirtualAlloc failed to allocate ELF memory");
        }

        self.base_address = load_addr as *mut u8;
        let base_usize = self.base_address as usize;

        for ph in &elf.program_headers {
            if ph.p_type == goblin::elf::program_header::PT_LOAD {
                let vaddr_offset = (ph.p_vaddr - base_map_addr) as usize;
                let dest = (base_usize + vaddr_offset) as *mut u8;
                let file_offset = ph.p_offset as usize;
                let file_size = ph.p_filesz as usize;
                let mem_size = ph.p_memsz as usize;

                println!("Loading segment: vaddr=0x{:x}, dest={:p}", ph.p_vaddr, dest);

                if file_size > 0 {
                    unsafe {
                        ptr::copy_nonoverlapping(
                            self.elf_data.as_ptr().add(file_offset),
                            dest,
                            file_size,
                        );
                    }
                }

                if mem_size > file_size {
                    unsafe {
                        ptr::write_bytes(dest.add(file_size), 0, mem_size - file_size);
                    }
                }
            }
        }

        let sram_path = self.work_dir.join("sram.bin");
        fs::write(&sram_path, &self.sram).context("Failed to write sram.bin")?;

        println!("ELF loaded successfully at base {:p}", self.base_address);
        Ok(())
    }

    pub fn run(&mut self) -> Result<()> {
        println!("Executing id5.elf at entry point relative offset 0x{:x}...", self.entry_point);

        if self.base_address.is_null() || self.entry_point == 0 {
            anyhow::bail!("ELF not loaded properly");
        }

        let entry_fn: extern "C" fn() -> i32 = unsafe {
            std::mem::transmute(self.base_address.add(self.entry_point))
        };

        println!("Calling entry point...");
        let result = entry_fn();
        println!("Game exited with code: {}", result);

        Ok(())
    }
}