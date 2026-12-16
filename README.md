# Initial D Arcade Stage 5 — PC Port

Proyek ini membuat **Initial D Arcade Stage 5 EXP 2.0** buatan arcade dapat
dimainkan di PC Windows menggunakan **Linux Loader**. Bagian utamanya adalah
launcher Windows yang menyalin dump game asli milik pengguna ke folder port,
menerapkan konfigurasi offline yang stabil, menambal salinan `id5.elf` pada
folder port, lalu menjalankan game melalui Linux Loader.

> **Penting:** repository dan paket rilis ini hanya berisi lapisan port PC
> (launcher, konfigurasi, script, dan dokumentasi). **Tidak ada data game
> Initial D yang disertakan.** Pengguna wajib memiliki dump game aslinya
> sendiri. Dump sumber hanya dibaca dan tidak pernah diubah.

Panduan lengkap berbahasa Inggris/Indonesia tersedia di:

- [`launcher/README_PORT.md`](launcher/README_PORT.md) — panduan utama: build
  port, kontrol, kartu/save, musik kustom, full tune, troubleshooting, update.
- [`linuxloader/README_ID5.md`](linuxloader/README_ID5.md) — catatan khusus
  Linux Loader untuk ID5.

## Spesifikasi yang diperlukan

| Komponen | Syarat / rekomendasi |
|---|---|
| Sistem operasi | Windows 10 atau Windows 11 **64-bit** |
| Prosesor | CPU 64-bit modern yang mampu menjalankan game/loader 32-bit (ditangani otomatis oleh launcher). Tidak ada minimum CPU resmi dari dump arcade-nya. |
| Memori | 4 GB minimum praktis; **8 GB direkomendasikan** agar copy/build dan game berjalan nyaman di Windows modern |
| GPU | GPU yang mendukung DirectX/OpenGL; **NVIDIA direkomendasikan** untuk kompatibilitas terbaik dengan jalur render Linux Loader |
| Penyimpanan | Dump asli biasanya **4–6 GB**. Karena launcher membuat salinan port penuh, siapkan ruang kosong sekitar ukuran dump untuk folder port — secara praktis siapkan **8–12 GB total** bila dump dan port berada di volume yang sama. Rebuild tidak perlu menyalin ulang file yang sudah sama. |
| Dump game | Dump asli milikmu sendiri: **Initial D Arcade Stage 5 EXP 2.0 (SBTS / DVP-0084)**. Folder dump harus langsung berisi `id5.elf`, `data/`, `lib/`, `initialD.ini`, dan `renderer.ini` |
| Input | Keyboard wajib untuk kontrol default. Gamepad opsional dan dapat dipetakan lewat menu kontrol. |
| Internet | Hanya diperlukan untuk tombol **UPDATE** (cek/unduh versi launcher dari GitHub Releases). Bermain offline tidak membutuhkan koneksi. |
| Hak akses | Launcher dapat dijalankan tanpa administrator. Folder port harus dapat ditulis dan memiliki ruang kosong yang cukup. |

Catatan teknis: `AS5Launcher.exe` adalah aplikasi 64-bit, sedangkan Linux
Loader dan game-nya 32-bit. Perbedaan ini normal dan ditangani launcher.

## Cara pakai singkat

1. Instal/ekstrak paket launcher, lalu jalankan `AS5Launcher.exe`.
2. Taruh isi dump di folder **`dump`** di samping launcher, atau klik
   **OPEN**/**BROWSE** pada **SOURCE DUMP** dan pilih folder yang langsung
   berisi `id5.elf`.
3. Pilih **PORT FOLDER**. Default-nya
   `%LOCALAPPDATA%\AS5Launcher\InitialD5`.
4. Klik **BUILD PORT** dan tunggu proses copy + patch selesai.
5. Setelah status menunjukkan **PORT BUILT / VERIFIED**, klik
   **START ENGINE**.
6. Untuk menyimpan progres, buat kartu ID di dalam game dan selesaikan sesi
   sampai banner **GAME OVER** / kartu keluar. Kartu yang valid akan otomatis
   dimuat pada sesi berikutnya.

## Fitur utama

- **Build port yang aman:** dump sumber tidak diubah; hanya salinan di folder
  port yang dikonfigurasi dan ditambal.
- **Patch port:** timer balapan dinonaktifkan dan layar mode-select diperbaiki
  pada salinan port `id5.elf`, lalu diverifikasi dengan SHA-256.
- **Mode offline stabil:** konfigurasi standalone dan emulasi card reader agar
  tidak bergantung pada server/link cabinet asli.
- **Kartu & save:** dukungan kartu ID, pemulihan kartu yang belum selesai
  ditulis, backup save, dan reset save yang terkontrol.
- **Garage / Full Tune:** pilihan eksplisit MT/AT dengan 999.999 D-Points.
- **Musik kustom:** ganti slot BGM pada salinan port `inid5.afs` menggunakan
  file WAV (dikonversi lokal) atau ADX milikmu sendiri.
- **Kontrol keyboard:** panah untuk steer/gas/rem, `U`/`D` untuk gigi,
  `C`/`5` untuk koin, `Enter` untuk start/konfirmasi, `Backspace` untuk
  back/service, `V` view, `M` musik, `F7` kartu, `B` MenuBack.
- **Update launcher:** mulai versi 0.3.6, tombol **UPDATE** memeriksa GitHub
  Releases, meminta konfirmasi, mengunduh Setup, memasangnya secara silent,
  lalu membuka kembali launcher baru.

## Struktur repository

| Path | Isi |
|---|---|
| `launcher/` | Source `AS5Launcher` (Python/Tkinter), spec PyInstaller, script rilis, Inno Setup script, dokumentasi port EN/ID |
| `linuxloader/` | Konfigurasi Linux Loader ID5, bindings kontrol, `card_guard.ps1`, dan `timer_patch.ps1` |
| `loader/`, `loader-shim/`, `segaapi-dll/` | Source eksperimen loader/SEGA API pendukung |
| `patches/` | Patch perubahan lokal Linux Loader (`linuxloader-local-changes.patch`) |
| `tools/`, `notes/` | Script dan catatan analisis pendukung |
| `Play_ID5.bat` | Fallback batch untuk menjalankan port yang sudah ada |

File yang sengaja **tidak** dimasukkan ke Git: dump game asli, salinan ELF,
log/screenshot, cache build, binary runtime pihak ketiga, dan artefak rilis.
Artefak rilis (`AS5Launcher-Port-<versi>.zip` dan
`AS5Launcher-Port-Setup-<versi>.exe`) diterbitkan sebagai asset GitHub
Release.

## Build dari source (untuk maintainer)

Prasyarat build distribusi:

- Python 3 dengan PyInstaller;
- Inno Setup 7 untuk membangun installer;
- folder `linuxloader/runtime/` tersedia secara lokal saat menjalankan
  `launcher/build_release.ps1` (binary runtime tidak di-commit di repository
  source bersih ini).

Contoh pemeriksaan dan build:

```powershell
python -m py_compile launcher\launcher.py
powershell -ExecutionPolicy Bypass -File launcher\build_release.ps1
```

Script build akan membuat EXE launcher, ZIP portable, Inno Setup installer,
dan `SHA256SUMS.txt` di folder `release/`.

Untuk mengaktifkan tombol **UPDATE** bagi pengguna, publish GitHub Release
dengan tag versi (mis. `v0.3.6`) dan lampirkan
`AS5Launcher-Port-Setup-<versi>.exe` sebagai asset.

## Lisensi dan catatan

Linux Loader dilisensikan di bawah CC BY-NC-SA 4.0; teks lisensinya disertakan
di `linuxloader/LICENSE-linuxloader.txt`. Initial D Arcade Stage 5 adalah
merek dagang SEGA. Proyek ini adalah proyek fan-made untuk kompatibilitas PC
dan tidak berafiliasi dengan SEGA. Tidak ada data game yang didistribusikan di
repository ini; pengguna harus menyediakan dump yang diperoleh secara legal.
