use clap::Parser;
use std::path::PathBuf;

#[derive(Parser, Debug)]
#[command(name = "id5-loader", about = "Initial D 5 ELF Loader for Windows")]
pub struct Args {
    /// Game directory containing id5.elf
    #[arg(long, value_name = "DIR")]
    pub game: PathBuf,

    /// Work directory for sram.bin, logs, etc.
    #[arg(long, value_name = "DIR")]
    pub work: PathBuf,

    /// Keys configuration file
    #[arg(long, value_name = "FILE")]
    pub keys: Option<PathBuf>,

    /// Enable debug logging
    #[arg(short, long)]
    pub debug: bool,
}