#![windows_subsystem = "windows"]

// Shim untuk AS5 PC Launcher.
//
// Launcher (AS5Launcher.exe) memanggil:
//     loader.exe --game <dir> --work <dir> --keys <file>   (cwd = <dir>)
// Sedangkan linuxloader.exe memakai:
//     linuxloader.exe <game>\id5.elf -g <game> -c <config> -o <controls>
//
// Shim ini menjembatani keduanya: memvalidasi path, lalu menjalankan
// linuxloader.exe dan meneruskan exit code-nya. Output game diarahkan
// ke log di work folder (atau folder shim jika work tidak ada).

use std::env;
use std::fs::{self, File};
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

#[link(name = "user32")]
extern "system" {
    fn MessageBoxW(hwnd: isize, text: *const u16, caption: *const u16, utype: u32) -> i32;
}

const MB_ERR: u32 = 0x10; // MB_ICONERROR

fn msgbox(text: &str) {
    let title: Vec<u16> = "AS5 PC Launcher".encode_utf16().chain(std::iter::once(0)).collect();
    let body: Vec<u16> = text.encode_utf16().chain(std::iter::once(0)).collect();
    unsafe { MessageBoxW(0, body.as_ptr(), title.as_ptr(), MB_ERR); }
}

fn fail(text: &str) -> ! {
    msgbox(text);
    std::process::exit(1);
}

/// Parser sederhana untuk loader_shim.ini (key=value, komentar #/;).
fn load_ini(path: &Path) -> Vec<(String, String)> {
    let mut out = Vec::new();
    if let Ok(text) = fs::read_to_string(path) {
        for line in text.lines() {
            let line = line.trim();
            if line.is_empty() || line.starts_with('#') || line.starts_with(';') {
                continue;
            }
            if let Some((k, v)) = line.split_once('=') {
                out.push((k.trim().to_lowercase(), v.trim().trim_matches('"').to_string()));
            }
        }
    }
    out
}

fn ini_get<'a>(kv: &'a [(String, String)], key: &str) -> Option<&'a str> {
    kv.iter().find(|(k, _)| k == key).map(|(_, v)| v.as_str())
}

/// Nilai absolut jika relatif, diselesaikan terhadap folder shim.
fn resolve(base: &Path, p: &str) -> PathBuf {
    let p = PathBuf::from(p);
    if p.is_absolute() {
        p
    } else {
        base.join(p)
    }
}

fn main() {
    // ---- parse argumen gaya launcher ----
    let args: Vec<String> = env::args().skip(1).collect();
    let mut game: Option<PathBuf> = None;
    let mut work: Option<PathBuf> = None;
    let mut keys: Option<PathBuf> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--game" if i + 1 < args.len() => {
                game = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--work" if i + 1 < args.len() => {
                work = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--keys" if i + 1 < args.len() => {
                keys = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            _ => i += 1,
        }
    }
    let game = match game {
        Some(g) => g,
        None => fail("Argumen --game tidak diberikan oleh launcher."),
    };

    // ---- lokasi dasar ----
    let exe = env::current_exe().unwrap_or_else(|_| PathBuf::from("."));
    let shim_dir = exe.parent().unwrap_or(Path::new(".")).to_path_buf();

    // ---- konfigurasi opsional loader_shim.ini ----
    let ini = load_ini(&shim_dir.join("loader_shim.ini"));

    let pick = |key: &str, candidates: &[PathBuf]| -> PathBuf {
        if let Some(v) = ini_get(&ini, key) {
            return resolve(&shim_dir, v);
        }
        for c in candidates {
            if c.exists() {
                return c.clone();
            }
        }
        candidates[0].clone()
    };

    // Kandidat urut: (1) file di folder launcher, (2) proyek di folder induk.
    let parent = shim_dir.join("..");
    let ll = pick(
        "linuxloader",
        &[
            shim_dir.join("linuxloader.exe"),
            parent.join("linuxloader").join("runtime").join("linuxloader.exe"),
        ],
    );
    let cfg = pick(
        "config",
        &[
            shim_dir.join("linuxloader.ini"),
            parent.join("linuxloader").join("linuxloader.ini"),
        ],
    );
    let ctrl = pick(
        "controls",
        &[
            shim_dir.join("controls.ini"),
            parent.join("linuxloader").join("controls.ini"),
        ],
    );
    let elf_name = ini_get(&ini, "elf").unwrap_or("id5.elf");
    let elf = game.join(elf_name);

    // ---- validasi ----
    if !ll.exists() {
        fail(&format!(
            "linuxloader.exe tidak ditemukan:\n{}\n\nLetakkan linuxloader.exe di folder launcher \
             atau sesuaikan loader_shim.ini.",
            ll.display()
        ));
    }
    if !elf.exists() {
        fail(&format!(
            "File game tidak ditemukan:\n{}\n\nFolder game harus berisi {}.",
            elf.display(),
            elf_name
        ));
    }

    // ---- log di work folder (atau folder shim) ----
    let log_dir = match &work {
        Some(w) => {
            let _ = fs::create_dir_all(w);
            w.clone()
        }
        None => shim_dir.clone(),
    };
    let out_path = log_dir.join("linuxloader.out.log");
    let err_path = log_dir.join("linuxloader.err.log");

    let out = File::create(&out_path)
        .map(|mut f| {
            let _ = writeln!(f, "[shim] linuxloader = {}", ll.display());
            let _ = writeln!(f, "[shim] elf         = {}", elf.display());
            let _ = writeln!(f, "[shim] game dir    = {}", game.display());
            if let Some(k) = &keys {
                let _ = writeln!(f, "[shim] keys        = {} (dilewati; linuxloader memakai controls.ini)", k.display());
            }
            let _ = writeln!(f, "[shim] ------------------------------------------------");
            Stdio::from(f)
        })
        .unwrap_or_else(|_| Stdio::null());
    let err = File::create(&err_path)
        .map(Stdio::from)
        .unwrap_or_else(|_| Stdio::null());

    // ---- jalankan linuxloader (argumen disusun seperti Play_ID5.bat) ----
    let mut cmd = Command::new(&ll);
    cmd.arg(&elf);
    cmd.arg("-g").arg(&game);
    if cfg.exists() {
        cmd.arg("-c").arg(&cfg);
    }
    if ctrl.exists() {
        cmd.arg("-o").arg(&ctrl);
    }
    if let Some(dir) = ll.parent() {
        cmd.current_dir(dir);
    }
    cmd.stdout(out).stderr(err);

    match cmd.status() {
        Ok(status) => std::process::exit(status.code().unwrap_or(0)),
        Err(e) => fail(&format!(
            "Gagal menjalankan linuxloader:\n{}\n\n{}",
            ll.display(),
            e
        )),
    }
}
