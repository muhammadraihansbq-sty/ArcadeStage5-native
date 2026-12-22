# Initial D Arcade Stage 5 — PC Port

Proyek ini membuat **Initial D Arcade Stage 5 EXP 2.0** buatan arcade dapat
dimainkan di PC Windows menggunakan **Linux Loader**. Bagian utamanya adalah
launcher Windows yang menyalin dump game asli milik pengguna ke folder port,
menerapkan konfigurasi offline yang stabil, menambal salinan `id5.elf` pada
folder port, lalu menjalankan game melalui Linux Loader.

<a href="https://recomplauncher.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>

Dengan RecompLauncher: pasang game dari launcher tersebut, lalu pilih folder
dump Initial D Arcade Stage 5 EXP 2.0 milikmu saat diminta. RecompLauncher
membangun port dan memperbaruinya otomatis. Tanpa RecompLauncher, ekstrak ZIP
portable dan jalankan `AS5Launcher.exe` seperti biasa.

Panduan lengkap berbahasa Inggris/Indonesia tersedia di:

- [`launcher/README_PORT.md`](launcher/README_PORT.md) — panduan utama: build
  port, kontrol, kartu/save, musik kustom, full tune, troubleshooting, update.
- [`linuxloader/README_ID5.md`](linuxloader/README_ID5.md) — catatan khusus
  Linux Loader untuk ID5.

> **Penting:** repository dan paket rilis ini hanya berisi lapisan port PC
> (launcher, konfigurasi, script, dan dokumentasi). **Tidak ada data game
> Initial D yang disertakan.** Pengguna wajib memiliki dump game aslinya
> sendiri. Dump sumber hanya dibaca dan tidak pernah diubah.

---

## 🇮🇩 Bahasa Indonesia

### Spesifikasi yang diperlukan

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

### Dump yang didukung

Launcher dirancang untuk dump **Initial D Arcade Stage 5 EXP 2.0** yang
didukung. Folder sumber harus merupakan root dump — folder yang langsung
berisi `id5.elf` dan folder `data/` — bukan subfolder dan bukan isi arsip
yang belum diekstrak.

File inti yang diperiksa launcher antara lain `id5.elf`, `drive.elf`,
`picodaemon`, `initialD.ini`, `renderer.ini`, `lib/`, dan `data/`. Hash
`id5.elf` sumber yang dikenal akan diverifikasi; hash yang tidak dikenal
hanya dapat didaftarkan pengguna atas risikonya sendiri bila ia yakin file
itu dump miliknya. Versi game lain tidak boleh dicampur ke port ini.

### Cara pakai singkat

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

### Cara proyek ini bekerja

Secara garis besar alurnya seperti ini:

1. **Pemilihan dump.** Pengguna menunjuk folder dump asli. Launcher mendukung
   folder `dump/` bawaan paket, folder `original/`, dan lokasi lain mana pun
   lewat **BROWSE**.
2. **Copy ke port.** Seluruh dump disalin ke folder port terpisah. Kartu
   `*.crd` dari sumber sengaja tidak ikut disalin ke build baru; hanya kartu
   yang sudah ada di port yang dipertahankan.
3. **Konfigurasi offline.** Salinan port dikonfigurasi sebagai mesin
   standalone dengan emulasi card reader lokal, sehingga game tidak bergantung
   pada cabinet link/AMS atau server ALL.Net.
4. **Patch pada salinan port.** File `id5.elf` *di dalam port* ditambal agar
   timer balapan tidak lagi menghitung mundur, label timer disembunyikan,
   layar mode-select dapat dilanjutkan secara normal, dan akselerasi mobil
   dua kali lebih cepat dari diam. Hasil tambalan diverifikasi dengan SHA-256.
   Dump sumber tidak pernah diubah.
5. **Pemeriksaan sebelum start.** Launcher memeriksa kartu yang ada, membuat
   `sram.bin` bila belum ada, memindahkan kartu yang terbukti belum selesai
   ditulis ke `save-backup`, memastikan patch port tetap utuh, dan menegakkan
   setting loader yang stabil (windowed, card reader aktif, autoload kartu,
   FPS limiter).
6. **Peluncuran.** Game dijalankan melalui Linux Loader dengan ELF, folder
   port, `linuxloader.ini`, dan `controls.ini` dari paket port.
7. **Build dapat dilanjutkan.** Marker `.as5-port.json` pada folder port
   menandai status build agar rebuild/copy berikutnya dapat dilanjutkan
   dengan aman tanpa menimpa save.

### Fitur utama

- **Build port yang aman:** dump sumber tidak diubah; hanya salinan di folder
  port yang dikonfigurasi dan ditambal.
- **Patch port:** timer balapan dinonaktifkan, layar mode-select diperbaiki,
  dan akselerasi mobil dinaikkan 2× pada salinan port `id5.elf`, lalu
  diverifikasi dengan SHA-256.
- **Mode offline stabil:** konfigurasi standalone dan emulasi card reader agar
  tidak bergantung pada server/link cabinet asli.
- **Kartu & save:** dukungan kartu ID, pemulihan kartu yang belum selesai
  ditulis, backup save, dan reset save yang terkontrol.
- **Garage / Full Tune:** pilihan eksplisit MT/AT dengan 999.999 D-Points.
- **Musik kustom:** ganti slot BGM pada salinan port `inid5.afs` menggunakan
  file WAV (dikonversi lokal) atau ADX milikmu sendiri.
- **Kontrol keyboard:** panah untuk steer/gas/rem, `I` untuk atas dan `K`
  untuk bawah, `J` untuk kiri dan `L` untuk kanan, `U`/`D` untuk gigi,
  `C`/`5` untuk koin, `Enter` untuk start/konfirmasi, `Backspace` untuk
  back/service, `V` view, `M` musik, `F7` kartu, `B` MenuBack.
- **Update launcher:** mulai versi 0.3.8, tombol **UPDATE** memeriksa GitHub
  Releases, meminta konfirmasi, mengunduh paket portable, memasangnya, lalu
  membuka kembali launcher baru. Di bawah RecompLauncher, RecompLauncher yang
  menangani update.

### Batasan yang diketahui

- Port ini berjalan **offline**. Fitur online/ranking/ghost yang membutuhkan
  server ALL.Net tidak tersedia.
- Teks menu di dalam dump mengikuti dump yang dipakai pengguna. Dump Jepang
  yang umum dipakai memiliki menu/teks Jepang (atau Cina pada tabel tertentu);
  bahasa Inggris penuh di dalam game membutuhkan dump English/Export.
- Kartu hanya dianggap valid setelah sesi diselesaikan sampai proses
  **GAME OVER**/eject selesai. Kartu yang ditulis setengah jalan otomatis
  dipindahkan launcher ke backup agar tidak membuat loader crash.
- **Test Mode** bersifat diagnostik. Pada dump ini menu test dapat membuat
  Linux Loader crash; fitur ini tidak diperlukan untuk bermain, save, atau
  patch timer.
- Hanya `id5.elf` dari dump yang didukung yang boleh dipakai. File dari versi
  lain dapat membuat patch gagal atau game tidak dapat berjalan.
- Pada laptop dengan dua GPU (Intel + NVIDIA), loader harus berjalan di GPU
  diskrit. Launcher mendaftarkan preferensi GPU otomatis setiap kali dibuka;
  jika artefak hitam masih muncul, jalankan launcher sekali setelah memindahkan
  paket ke folder baru, lalu restart game.

### Struktur repository

| Path | Isi |
|---|---|
| `launcher/` | Source `AS5Launcher` (Python/Tkinter), spec PyInstaller, script rilis, Inno Setup script, dokumentasi port EN/ID |
| `linuxloader/` | Konfigurasi Linux Loader ID5, bindings kontrol, `card_guard.ps1`, dan `timer_patch.ps1` |
| `loader/`, `loader-shim/`, `segaapi-dll/` | Source eksperimen loader/SEGA API pendukung (bukan jalur utama pemakaian launcher biasa) |
| `patches/` | Patch perubahan lokal Linux Loader (`linuxloader-local-changes.patch`) |
| `tools/`, `notes/` | Script dan catatan analisis pendukung |
| `Play_ID5.bat` | Fallback batch untuk menjalankan port yang sudah ada |

File yang sengaja **tidak** dimasukkan ke Git: dump game asli, salinan ELF,
log/screenshot, cache build, binary runtime pihak ketiga, dan artefak rilis.
Artefak rilis (`AS5Launcher-Port-<versi>-Windows-x64.zip`) diterbitkan sebagai
asset GitHub Release. Paketnya portable: tidak ada installer.

### Build dari source (untuk maintainer)

Prasyarat build distribusi:

- Python 3 dengan PyInstaller;
- PowerShell untuk menjalankan script rilis;
- folder `linuxloader/runtime/` tersedia secara lokal saat menjalankan
  `launcher/build_release.ps1` (binary runtime tidak di-commit di repository
  source bersih ini).

Contoh pemeriksaan dan build:

```powershell
python -m py_compile launcher\launcher.py
powershell -ExecutionPolicy Bypass -File launcher\build_release.ps1
```

Script build akan membuat EXE launcher, ZIP portable
(`AS5Launcher-Port-<versi>-Windows-x64.zip`), dan `SHA256SUMS.txt` di folder
`release/`.

Untuk mengaktifkan tombol **UPDATE** bagi pengguna, publish GitHub Release
dengan tag versi (mis. `v0.3.8.3`) dan lampirkan ZIP portable tersebut sebagai
asset. Jangan lampirkan installer/setup: RecompLauncher hanya menerima file
portable.

### Lisensi dan catatan

Linux Loader dilisensikan di bawah CC BY-NC-SA 4.0; teks lisensinya disertakan
di `linuxloader/LICENSE-linuxloader.txt`. Initial D Arcade Stage 5 adalah
merek dagang SEGA. Proyek ini adalah proyek fan-made untuk kompatibilitas PC
dan tidak berafiliasi dengan SEGA. Tidak ada data game yang didistribusikan di
repository ini; pengguna harus menyediakan dump yang diperoleh secara legal.

---

## 🇬🇧 English

This project makes the arcade game **Initial D Arcade Stage 5 EXP 2.0**
playable on a Windows PC through **Linux Loader**. Its main component is a
Windows launcher that copies the user's own original game dump into a port
folder, applies a stable offline configuration, patches the port copy of
`id5.elf`, and launches the game through Linux Loader.

> **Important:** this repository and its release packages contain only the PC
> port layer (launcher, configuration, scripts, and documentation). **No
> Initial D game data is included.** Users must supply their own legally
> obtained dump. The source dump is treated as read-only and is never
> modified.

### Requirements

| Component | Requirement / recommendation |
|---|---|
| Operating system | 64-bit Windows 10 or Windows 11 |
| Processor | A modern 64-bit CPU capable of running the 32-bit loader/game (handled automatically by the launcher). There is no official CPU minimum from the arcade dump. |
| Memory | 4 GB practical minimum; **8 GB recommended** for comfortable building/copying and gameplay on modern Windows |
| GPU | GPU with DirectX/OpenGL support; **NVIDIA recommended** for the best compatibility with the Linux Loader rendering path |
| Storage | The original dump is typically **4–6 GB**. Because the launcher makes a full port copy, leave roughly one dump's worth of free space for the port folder — practically **8–12 GB total** when dump and port share a volume. Rebuilds skip files that are already identical. |
| Game dump | Your own original dump: **Initial D Arcade Stage 5 EXP 2.0 (SBTS / DVP-0084)**. The dump root must directly contain `id5.elf`, `data/`, `lib/`, `initialD.ini`, and `renderer.ini` |
| Input | Keyboard required for the default controls. Gamepad optional and remappable in the controls menu. |
| Internet | Only needed for the **UPDATE** button (checking/downloading launcher versions from GitHub Releases). Offline play needs no connection. |
| Privileges | The launcher runs without administrator rights. The port folder must be writable and have enough free space. |

Technical note: `AS5Launcher.exe` is a 64-bit application, while Linux Loader
and the game are 32-bit. This is normal and handled by the launcher.

### Supported dump

The launcher targets the supported **Initial D Arcade Stage 5 EXP 2.0** dump.
The source folder must be the dump root — the folder directly containing
`id5.elf` and the `data/` directory — not a subfolder and not an unextracted
archive.

Core files checked by the launcher include `id5.elf`, `drive.elf`,
`picodaemon`, `initialD.ini`, `renderer.ini`, `lib/`, and `data/`. Known
source `id5.elf` hashes are verified; an unknown hash can only be registered
by the user at their own risk if they are certain the file is their own dump.
Files from other game versions must not be mixed into this port.

### Quick start

1. Install/extract the launcher package and run `AS5Launcher.exe`.
2. Put the dump contents in the **`dump`** folder next to the launcher, or
   click **OPEN**/**BROWSE** next to **SOURCE DUMP** and select the folder
   that directly contains `id5.elf`.
3. Choose a **PORT FOLDER**. The default is
   `%LOCALAPPDATA%\AS5Launcher\InitialD5`.
4. Click **BUILD PORT** and wait for the copy + patch process to finish.
5. When the status shows **PORT BUILT / VERIFIED**, click **START ENGINE**.
6. To save progress, create an ID card in-game and finish the session until
   the **GAME OVER** / card-eject sequence completes. A valid card then
   auto-loads on the next session.

### How this project works

1. **Dump selection.** The user points the launcher at the original dump. The
   bundled `dump/` folder, an `original/` folder, and arbitrary locations via
   **BROWSE** are supported.
2. **Copy to the port.** The whole dump is copied to a separate port folder.
   Source `*.crd` cards are deliberately not copied into a fresh build; only
   cards already present in the port are kept.
3. **Offline configuration.** The port copy is configured as a standalone
   machine with a local card-reader emulation, so the game does not depend on
   the original cabinet link/AMS hardware or an ALL.Net server.
4. **Port patching.** The `id5.elf` *inside the port* is patched so the race
   timer no longer counts down, timer labels are hidden, the mode-select screen
   can proceed normally, and cars accelerate twice as fast from a standstill.
   The patched result is verified with SHA-256. The source dump is never
   modified.
5. **Pre-launch checks.** The launcher inspects existing cards, creates
   `sram.bin` when missing, moves provably unfinished cards to `save-backup`,
   confirms the port patch is intact, and enforces stable loader settings
   (windowed, card reader enabled, card autoload, FPS limiter).
6. **Launch.** The game is started through Linux Loader with the port's ELF,
   port folder, `linuxloader.ini`, and `controls.ini`.
7. **Resumable builds.** An `.as5-port.json` marker records build state so a
   later rebuild can resume safely without overwriting saves.

### Main features

- **Safe port building:** the source dump is never modified; only the port
  copy is configured and patched.
- **Port patch:** the race timer is removed, the mode-select screen is fixed,
  and car acceleration is doubled on the port copy of `id5.elf`, verified with
  SHA-256.
- **Stable offline mode:** standalone configuration and card-reader emulation
  without the original server/cabinet link.
- **Cards & saves:** ID-card support, recovery of unfinished cards, save
  backups, and controlled save resets.
- **Garage / Full Tune:** explicit MT/AT choice with 999,999 D-Points.
- **Custom music:** replace BGM slots in the port copy of `inid5.afs` with
  your own WAV (converted locally) or ADX files.
- **Keyboard controls:** arrows steer/gas/brake, `I` up and `K` down, `J`
  left and `L` right, `U`/`D` gears, `C`/`5` coin, `Enter` start/confirm,
  `Backspace` back/service, `V` view, `M` music, `F7` card, `B` MenuBack.
- **Launcher updates:** from version 0.3.8, the **UPDATE** button checks
  GitHub Releases, asks for confirmation, downloads the portable package,
  installs it, and reopens the updated launcher. Under RecompLauncher,
  RecompLauncher handles updates instead.

### Known limitations

- The port runs **offline**. Online/ranking/ghost features that require an
  ALL.Net server are unavailable.
- In-game text follows the user's dump. Common Japanese dumps ship
  Japanese (or Chinese in some tables) menu text; full in-game English
  requires an English/Export dump.
- A card is only valid after a session finishes through the full
  **GAME OVER**/eject sequence. Half-written cards are automatically moved to
  backup by the launcher so they cannot crash the loader.
- **Test Mode** is diagnostic only. On this dump the test menu can crash
  Linux Loader; it is not needed for play, saves, or the timer patch.
- Only `id5.elf` from the supported dump may be used. Files from other
  versions can make patching fail or prevent the game from running.
- On hybrid Intel/NVIDIA laptops the loader must run on the discrete GPU. The
  launcher registers this preference automatically at startup; if black
  strips remain, open the launcher once after moving the package to a new
  folder, then restart the game.

### Repository layout

| Path | Contents |
|---|---|
| `launcher/` | `AS5Launcher` source (Python/Tkinter), PyInstaller spec, release script, Inno Setup script, EN/ID port documentation |
| `linuxloader/` | ID5 Linux Loader configuration, control bindings, `card_guard.ps1`, and `timer_patch.ps1` |
| `loader/`, `loader-shim/`, `segaapi-dll/` | Supporting loader/SEGA API experiment sources (not required for normal launcher use) |
| `patches/` | Local Linux Loader changes (`linuxloader-local-changes.patch`) |
| `tools/`, `notes/` | Supporting analysis scripts and notes |
| `Play_ID5.bat` | Batch fallback for running an existing port |

Intentionally excluded from Git: the original game dump, ELF copies,
logs/screenshots, build caches, third-party runtime binaries, and release
artifacts. Release artifacts (`AS5Launcher-Port-<version>-Windows-x64.zip`)
are published as GitHub Release assets. The package is portable: there is no
installer.

### Building from source (maintainers)

Distribution build requirements:

- Python 3 with PyInstaller;
- PowerShell to run the release script;
- a local `linuxloader/runtime/` folder when running
  `launcher/build_release.ps1` (runtime binaries are not committed to this
  clean source repository).

Example check and build:

```powershell
python -m py_compile launcher\launcher.py
powershell -ExecutionPolicy Bypass -File launcher\build_release.ps1
```

The build script produces the launcher EXE, the portable ZIP
(`AS5Launcher-Port-<version>-Windows-x64.zip`), and `SHA256SUMS.txt` under
`release/`.

To enable the **UPDATE** button for users, publish a GitHub Release with the
version tag (e.g. `v0.3.8.3`) and attach that portable ZIP as an asset. Don't
attach an installer/setup: RecompLauncher only accepts portable files.

### Licence and notes

Linux Loader is licensed under CC BY-NC-SA 4.0; its licence text is included
in `linuxloader/LICENSE-linuxloader.txt`. Initial D Arcade Stage 5 is a SEGA
trademark. This is a fan-made PC compatibility project and is not affiliated
with SEGA. No game data is distributed in this repository; users must provide
their own legally obtained dump.
