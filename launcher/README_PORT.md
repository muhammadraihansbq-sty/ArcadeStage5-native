# Initial D Arcade Stage 5 — PC Port Builder

This package contains **only the PC port layer**: the launcher, the Linux
Loader runtime, configuration and documentation. It does **not** contain any
Initial D game data.

You must already own the original game dump (the folder with `id5.elf` and the
`data` directory). The launcher copies that dump into a playable port, applies
the stable offline configuration, and verifies the result.

The package includes an empty **`dump`** folder next to the launcher. Copy the
contents of your dump into it, or keep the dump anywhere else and select it
with **SOURCE DUMP → BROWSE**.

> **Bahasa Indonesia — cara singkat**
> 1. Install / extract paket ini.
> 2. Jalankan `AS5Launcher.exe`.
> 3. Taruh dump asli di folder **`dump`** di samping launcher, atau pilih
>    folder lain lewat **SOURCE DUMP → BROWSE**. Folder dump harus langsung
>    berisi `id5.elf` (ukuran dump biasanya 4–6 GB).
> 4. Di **PORT FOLDER**, pilih folder tujuan build. Default:
>    `%LOCALAPPDATA%\AS5Launcher\InitialD5`.
> 5. Klik **BUILD PORT** dan tunggu proses copy + patch selesai.
> 6. Setelah status **PORT BUILT / VERIFIED**, klik **START ENGINE**.
> 7. Untuk menyimpan progres, buat kartu ID di dalam game lalu selesaikan
>    balapan sampai banner **GAME OVER** dan kartu keluar. Kartu yang valid
>    akan otomatis dimuat pada sesi berikutnya.
> 8. Untuk memperbarui launcher, klik **UPDATE**. Jika ada versi baru di
>    GitHub Releases, launcher akan meminta konfirmasi, mengunduh paket
>    portable, memasangnya, lalu membuka lagi launcher versi baru.
>
> Free space yang dibutuhkan kurang lebih sama dengan ukuran dump asli.
> File game asli tidak akan diubah. Save hanya disimpan di folder port.

## Requirements

| Item | Requirement |
|------|-------------|
| OS | Windows 10 / 11, 64-bit |
| GPU | DirectX/OpenGL capable; NVIDIA recommended |
| Original dump | Initial D Arcade Stage 5 EXP 2.0 (SBTS / DVP-0084) |
| Required source files | `id5.elf`, `data/`, `lib/`, `initialD.ini`, `renderer.ini` |
| Free disk space | About the size of the original dump (typically 4–6 GB) |
| Runtime | Bundled Linux Loader 3.0.15 (32-bit) |

The launcher is 64-bit. The loader and the game are 32-bit; this is normal and
is handled automatically.

## First run — build the port

1. Start `AS5Launcher.exe`.
2. Put the dump in the **`dump`** folder next to `AS5Launcher.exe`, or click
   **BROWSE** next to **SOURCE DUMP** and select the root of the dump anywhere
   on your drives. The folder must directly contain `id5.elf`.
   The launcher also auto-detects `dump` / `original` in its own folder,
   `%LOCALAPPDATA%\AS5Launcher`, and the current working directory.
3. Choose a **PORT FOLDER**. The default is
   `%LOCALAPPDATA%\AS5Launcher\InitialD5`; you may pick another drive/folder.
4. Click **BUILD PORT** (or press `F5`).
5. Wait while the launcher copies the game files. The progress bar shows
   copied size and percentage. Press `ESC` to cancel; the partial copy is kept
   and the next **BUILD PORT** resumes.
6. When the status says **PORT BUILT** and **VERIFIED**, click **START ENGINE**.

What the build does:

- copies the complete source dump into the port folder (source `*.crd` cards
  are deliberately not copied; only cards already in the port are kept);
- writes the offline save settings into the port's `initialD.ini`:
  - `SEAT_NUMBER = STANDALONE` (prevents the cabinet-link / AMS exit);
  - `CARD_RW_ENABLE = 1` (enables the emulated ID-card reader);
  - `SERVER_PROFILE = 0` (local profile, no ALL.Net server);
- patches the port's `id5.elf` so the race timer no longer counts down, the
  on-screen timer labels are hidden, and cars accelerate twice as fast from a
  standstill (the source dump itself is never modified);
- verifies the SHA-256 of the patched `id5.elf`;
- writes `.as5-port.json` so rebuilds can be resumed safely.

The source dump is only read, and the port folder must be a different folder.
Rebuilds keep `sram.bin`, `eeprom.bin` and `InidCrd*.crd` from the port
folder. When launching, the launcher also enforces `FULLSCREEN = false`,
`EMULATE_ID_CARD_READER = true`, `id_cardfile_autoload = true` and the FPS
limiter in `linuxloader.ini`.

## Updating the launcher

The launcher checks GitHub Releases automatically a few seconds after it
opens. When a newer version is published, an in-app banner appears near the
top of the launcher window with **INSTALL NOW** and a dismiss button, and the
**UPDATE** button shows the new version. No separate popup window is opened.
The check is silent when you are up to date or offline, so it does not
interrupt play or building. It can be disabled with `"update_notify": false`
in `launcher_config.json`.

You can also click **UPDATE** in the UTILITIES row (or press `F6`) at any time.
That check opens the release dialog directly. The launcher checks
GitHub Releases for
[`muhammadraihansbq-sty/ArcadeStage5-native`](https://github.com/muhammadraihansbq-sty/ArcadeStage5-native/releases).
If a newer version is published, it shows the version/release notes and asks
for confirmation. After you confirm, it downloads the matching
`AS5Launcher-Port-<version>-Windows-x64.zip` (or a legacy Setup `.exe`),
verifies the published size/SHA-256 when available, closes the launcher,
copies the new files over it, and reopens the updated launcher.

Updating only replaces the launcher package. Your original dump, built port,
configuration, and saves are not removed. An internet connection is required
for the check and download. If the button says there is no release yet, the
repository has no published GitHub release for the launcher to install.

When the launcher runs under **RecompLauncher** (`RECOMPLAUNCHER=1`), it never
checks for, downloads or installs updates itself: RecompLauncher keeps it up
to date. The UPDATE button then says so instead. RecompLauncher also passes a
data folder, so the loader configuration, the built port and the launcher
settings live together under that one folder.

## ID card and saves

Progress is stored in three files inside the port folder:

| File | Purpose |
|------|---------|
| `sram.bin` | Game settings / machine state |
| `eeprom.bin` | Loader and cabinet settings |
| `InidCrd000.crd` | Your driver card: name, points, cars and garage |

The launcher emulates the card reader and auto-loads the first valid
`InidCrd*.crd` at boot. The **SAVE / CARD** line in the launcher shows the
driver name and points, or warns when a card needs recovery.

### Creating the first card

1. Launch the game and insert a coin (`C` or `5`), then press start (`Enter` or `1`).
2. Choose to create a new licence card and complete the avatar, name and car
   selection screens.
3. Finish at least one race.
4. End the run normally and let the **GAME OVER** sequence finish, including
   the card-eject/save banner. Do not close the game window while the card is
   being written.

A card is only valid after that complete save. If you quit early, the file is
left half-written and the loader can crash on the next boot.

### Buying car upgrades (Full Tune + MAX D-POINTS)

Open **GARAGE / FULL TUNE** in the launcher (or press `F9`) before starting
the game. The window shows the detected card and offers two buttons:

- **FULL TUNE · MT** — manual transmission: tune bytes `FF FF` + 999,999
  D-Points.
- **FULL TUNE · AT** — automatic transmission: tune bytes `FF 7F` + 999,999
  D-Points.

The launcher backs the card up to `save-backup\fulltune-...`, writes the tune
to every car in the garage, fills the points counter to 999,999 and verifies
the result. Start the game, open **GARAGE → TUNING**, and the upgrades will be
unlocked. The D-Points can be refilled with the same tool after they are spent.
Close the game normally so the card is saved. Only a complete card can be
edited; an unfinished file is never touched.

### Unlimited race time (removed)

The port removes the race timer entirely by applying a three-site patch to the
port's `id5.elf`:

1. **Freeze** the time-left counter at `0x082AA665` — the subtraction that
   normally decreases the remaining race time is NOPed (`29 fb` → `90 90`).
2. **Hide** the timer label at `0x080D1778` — the `setTopBar_DispTimeLeft`
   function is replaced with a `ret` (`53` → `c3`), so the clock never appears
   on-screen.
3. **Hide** the timer label at `0x080D1832` — the
   `setTopBar_TimeLeftEl` function is similarly replaced (`56` → `c3`).

The result is that the race clock stays at its starting value and is invisible;
the race never ends on time and no on-screen timer disturbs the player. Since
0.3.8.1 the same patch also doubles the 16-float acceleration coefficient table
at file offset `0x997B20`, so cars accelerate twice as fast from a standstill
(top speed is unchanged). The patch is applied when the port is built, checked
again on every **START ENGINE**, and re-applied if the file was restored from a
backup. Your source dump is never modified.

`RACE_TIME_INFINITE = 1` in `initialD.ini` is still written for older builds,
but this EXP 2.0 dump ignores that key; the binary patches are what actually
work. If the launcher reports **TIMER PATCH FAILED**, rebuild the port from the
untouched dump.

### Custom music

The port can replace any of the 14 race BGM slots in the game's audio archive
(`data/SOUND/inid5.afs`). Open **CUSTOM MUSIC** in the launcher (or press `F8`)
before starting the game.

**How to add custom music:**

1. Choose a music file. The launcher accepts:
   - **CRI ADX** (`.adx`) — used as-is.
   - **16-bit PCM WAV** (`.wav`, mono or stereo) — converted to ADX inside the
     launcher, so no extra tools are needed.
2. Pick a **BGM slot** number (1–14).
3. Click **INJECT BGM**. The launcher rebuilds the archive, keeps every entry
   aligned, and verifies the new entry. The first injection renames the
   untouched archive to `inid5.afs.original`; later injections build from the
   current archive.
4. Start the game and choose that BGM in race setup. **RESTORE ORIGINAL** puts
   the untouched archive back at any time.

**Important notes:**

- The source dump's `data/SOUND/inid5.afs` is never modified; only the port
  copy is edited.
- Only 16-bit PCM WAV is converted. Convert 24-bit or compressed formats to
  16-bit PCM WAV first. A typical 3–4 minute track takes a short while to
  encode, then the archive rebuild takes a few seconds.
- Close the game before injecting; the launcher refuses while the engine is
  running.
- Backup and restore are handled by the launcher. If the rebuilt archive fails
  verification, the original is restored automatically.
- The launcher writes the loop/stream fields that ID5 expects in the generated
  ADX header. Older launcher builds wrote a header without them, which made the
  game reject the track and play a `bib, bib, bib` error sound instead of the
  music. Re-inject the BGM with launcher 0.3.7 or newer if you see that.

### What are the three crossed-out icons?

The three icons in the top-right corner are **ALL.Net service indicators**:
shop/network, mobile phone (site), and antenna (cabinet link). The port runs
fully offline with `SERVER_PROFILE = 0`, so the game crosses them out. This is
not an error: local races, ID cards and saves work normally. Online ranking
and ghost data are unavailable by design because no ALL.Net server is emulated.

### If the card is corrupt or the game crashes at boot

The launcher checks the card before every launch. A card with the wrong size,
a blank header, no driver name or no saved car is moved automatically to:

```
<PORT FOLDER>\save-backup\invalid-YYYYMMDD-HHMMSS\
```

The game then starts without a card, so you can create a new one. The fallback
`Play_ID5.bat` runs the same check through `linuxloader\card_guard.ps1`. To wipe
all progress and start clean, click **RESET SAVES**. That moves `sram.bin`,
`eeprom.bin` and all `InidCrd*.crd` into `save-backup\reset-...` and creates a
fresh zeroed `sram.bin`. Backups are never deleted automatically.

Do not copy random `*.crd` files from the internet into the port. A card from
another game version can be rejected and crash the loader. The launcher accepts
only complete Stage 5 cards with the `0x5210` header.

## Controls

| Action | Key(s) |
|--------|--------|
| Insert coin | `C` or `5` |
| Start / confirm / select | `Enter`, `Space` or `1` |
| Steer / menu left-right | `←` / `→`, or `J` / `L` |
| Accelerate / menu up | `↑`, or `I` |
| Brake / menu down | `↓`, or `K` |
| Gear up | `U` |
| Gear down | `D` |
| View change | `V` |
| Music change | `M` |
| Service / back | `Backspace` |
| Insert card | `F7` |
| Test button | `T`, `F1` |
| Exit game | `Esc` |

Keyboard mappings can be edited with **KEYBOARD CONTROLS** in the launcher.
Gamepad bindings in `linuxloader\controls.ini` are kept when a key is rebound.

### Returning from opponent / car selection

`Backspace` is the dedicated **Service / back** key. Use it when the game
offers a back/cancel step, or select the on-screen **BACK** option with the
arrow keys and confirm with `Enter`. The game does not expose a back action on
every screen; if a particular opponent-selection screen has no BACK option,
finish or restart the run instead.

## Test mode

Press `F1` in the launcher (or click **GAME TEST MODE**) to open the English
`GAME TEST MODE` service menu. It contains `CLOSE SETTING`, `INPUT TEST`,
`NETWORK TEST`, etc.

On this dump the Linux Loader can crash (`c0000005`) while opening the test
menu. Use it only for diagnostics; it is not needed for play, saves or the
timer removal.

## Troubleshooting

### "SOURCE DUMP INCOMPLETE"

The selected folder is missing one of `id5.elf`, `data`, `lib`,
`initialD.ini`, or `renderer.ini`. Select the root folder of the dump, not a
subfolder or an archive. Extract archives first. If you use the bundled
`dump` folder, make sure `dump\id5.elf` exists (not just the archive).

### "UNKNOWN HASH"

Your `id5.elf` is not the supported dump version. The launcher asks whether to
register it. Only accept if you trust the file and it is your own dump.

### "NOT ENOUGH FREE SPACE"

The port is a full copy of the source. Free space is required on the target
drive. Choose a folder on a drive with enough room.

### "TIMER PATCH FAILED"

The launcher patches only the supported, unmodified `id5.elf`. Restore that
file from your own dump, then click **BUILD PORT** again. Do not copy an
`id5.elf` from another game version; the launcher will not start it.

### Black strips / graphic artifacts everywhere

On hybrid laptops with both an integrated (Intel) and a dedicated (NVIDIA)
GPU, the Linux Loader may render on the integrated GPU and show long black
strips or other artifacts in every screen. The launcher automatically sets the
Windows **high-performance GPU preference** for its loader on every start. If
you installed the package to a new folder, start the launcher once so the
preference for that folder is registered, then restart the game. You can also
set it manually in **Windows Settings → System → Display → Display settings →
Graphics settings**, adding `linuxloader\runtime\linuxloader.exe` with
**High performance**.

### "UPDATE CHECK FAILED" / "NO UPDATE RELEASE"

The **UPDATE** button needs internet access to GitHub Releases. Check the
connection and try again. "No update release" means the GitHub repository
does not yet have a published release containing
`AS5Launcher-Port-Setup-<version>.exe`.

### Game closes after a race or at the card screen

Keep the built configuration:

- `initialD.ini`: `SEAT_NUMBER = STANDALONE`, `CARD_RW_ENABLE = 1`,
  `SERVER_PROFILE = 0`;
- `linuxloader.ini`: `EMULATE_ID_CARD_READER = true`,
  `id_cardfile_autoload = true`, `FPS_LIMITER_ENABLED = true`,
  `FULLSCREEN = false`.

An incomplete or foreign card is the usual cause of a crash at boot. The
launcher moves invalid cards to `save-backup` automatically; if the problem
continues, click **RESET SAVES** and create a new card. Finish the full
**GAME OVER** eject before closing the game.

### Where are my saves?

In the port folder: `sram.bin`, `eeprom.bin` and `InidCrd*.crd`. Rebuilding
does not overwrite them. Back up the port folder if you want to move the
installation. The launcher's **SAVE / CARD** line shows which card will load.

### The game runs but menus are Japanese

The dump only ships Japanese/Chinese text tables; in-game menu text is baked
into textures. The service/test menus are English. In-game English requires an
English/Export dump.

## Package layout

```
AS5Launcher.exe              PC launcher / port builder
recomplauncher.json          RecompLauncher setup, settings and saves
Play_ID5.bat                 Fallback launcher for an existing port
README_PORT.md               This file
dump\README-DUMP.txt         Empty folder note for your original dump
linuxloader\
  linuxloader.ini            Main loader configuration
  controls.ini               Keyboard/gamepad bindings
  card_guard.ps1             Card check used by Play_ID5.bat
  timer_patch.ps1            Re-applies the unlimited-timer patch
  LICENSE-linuxloader.txt    CC BY-NC-SA 4.0 license text
  runtime\
    linuxloader.exe          Linux Loader 3.0.15 (32-bit)
    ll-deps\                 Cg, OpenGL, OpenAL, OpenSSL, zlib, zink
```

The built port folder contains the copied game and `.as5-port.json`. It is not
part of this package.

## Panduan lengkap (Bahasa Indonesia)

### Yang dibutuhkan

- Windows 10/11 64-bit dan GPU yang mendukung OpenGL/DirectX.
- Dump game asli Initial D Arcade Stage 5 EXP 2.0 milik Anda sendiri.
- Ruang kosong di disk tujuan minimal sebesar dump asli (saat ini sekitar
  4 GB; dump versi lain bisa sampai 6 GB).
- File wajib di folder dump: `id5.elf`, `data`, `lib`, `initialD.ini`,
  `renderer.ini`.

### Langkah build

1. Jalankan `AS5Launcher.exe` (tidak perlu hak administrator).
2. Taruh isi dump di folder **`dump`** yang ada di samping `AS5Launcher.exe`,
   atau klik **BROWSE** di **SOURCE DUMP** dan pilih folder dump di lokasi
   mana pun. Folder itu harus langsung berisi `id5.elf`.
   Launcher juga mendeteksi `dump` / `original` di folder aplikasi,
   `%LOCALAPPDATA%\AS5Launcher`, dan folder kerja saat ini.
3. Tentukan **PORT FOLDER**. Default-nya
   `%LOCALAPPDATA%\AS5Launcher\InitialD5`; Anda boleh memilih drive lain,
   misalnya `D:\InitialD5`.
4. Klik **BUILD PORT**. Launcher akan menyalin seluruh dump, menulis setting
   offline yang stabil, menambal `id5.elf` port agar waktu balapan tanpa
   batas, lalu memeriksa hash file hasil tambalan.
5. Setelah muncul **PORT BUILT / VERIFIED**, klik **START ENGINE**.
6. Build berikutnya tidak perlu menyalin ulang dari awal; file yang sudah
   sama akan dilewati. Tekan **ESC** untuk membatalkan; build bisa dilanjutkan.

Folder sumber hanya dibaca. Jangan menaruh PORT FOLDER di dalam folder
sumber. Save (`sram.bin`, `eeprom.bin`, `InidCrd*.crd`) tersimpan di folder
port dan tidak ditimpa saat rebuild. Kartu `*.crd` dari folder dump asli
tidak ikut disalin pada build baru.

### Kartu ID dan save

1. Jalankan game, masukkan koin (`C` atau `5`) lalu tekan start (`Enter` atau `1`).
2. Buat kartu lisensi baru dan selesaikan layar avatar, nama, serta mobil.
3. Selesaikan minimal satu balapan.
4. Akhiri sesi dengan normal sampai banner **GAME OVER** dan proses eject /
   simpan kartu selesai. Jangan tutup jendela game saat kartu sedang ditulis.

Kartu baru dianggap valid hanya setelah proses simpan itu selesai. Launcher
memeriksa kartu sebelum start dan otomatis memindahkan kartu rusak/separuh
tertulis ke `save-backup\invalid-...`. Tombol **RESET SAVES** memindahkan
`sram.bin`, `eeprom.bin`, dan semua `InidCrd*.crd` ke `save-backup\reset-...`
lalu membuat `sram.bin` baru. Backup tidak dihapus otomatis.

### Upgrade mobil (Full Tune + MAX D-POINTS)

Buka **GARAGE / FULL TUNE** di launcher (atau tekan `F9`) sebelum menjalankan
game. Jendela ini menampilkan kartu yang terdeteksi dan menyediakan dua pilihan:

- **FULL TUNE · MT** — transmisi manual: byte tune `FF FF` + 999.999 D-Points.
- **FULL TUNE · AT** — transmisi otomatis: byte tune `FF 7F` + 999.999 D-Points.

Launcher membackup kartu ke `save-backup\fulltune-...`, menulis tune ke semua
mobil di garage, mengisi 999.999 D-Points, lalu memverifikasi hasilnya.
Jalankan game, buka **GARAGE → TUNING**, dan upgrade mobil sudah terbuka. Isi
ulang D-Points dengan tool yang sama setelah habis. Tutup game dengan normal
agar kartu tersimpan. Tool hanya mengubah kartu yang sudah valid; kartu
setengah jadi tidak disentuh.

### Waktu balapan tanpa batas

Port ini menghapus timer balapan dengan tambalan tiga titik pada `id5.elf`
milik port: penghitung waktu dibekukan, lalu dua label timer disembunyikan.
Balapan tidak pernah habis karena waktu dan tidak ada jam yang mengganggu di
layar. Sejak 0.3.8.1, tambalan yang sama juga menggandakan tabel koefisien
akselerasi mobil sehingga akselerasi dari diam dua kali lebih cepat (kecepatan
maksimal tidak diubah). Tambalan dipasang saat build, diperiksa lagi setiap
**START ENGINE**, dan dipasang ulang bila file dipulihkan dari backup. Dump
sumber tidak pernah diubah.

`RACE_TIME_INFINITE = 1` di `initialD.ini` tetap ditulis untuk build lama,
tetapi dump EXP 2.0 ini mengabaikannya; yang bekerja adalah tambalan biner.
Jika launcher menampilkan **TIMER PATCH FAILED**, build ulang port dari dump
asli. `Play_ID5.bat` juga memasang ulang tambalan yang sama lewat
`linuxloader\timer_patch.ps1`.

### Tiga ikon tercoret

Tiga ikon di pojok kanan atas adalah indikator layanan **ALL.Net**: toko /
jaringan, ponsel (situs), dan antena (tautan kabinet). Port berjalan penuh
offline dengan `SERVER_PROFILE = 0`, jadi game mencoret ikon tersebut. Ini
bukan error: balapan lokal, kartu ID, dan save tetap normal. Data ranking dan
ghost online memang tidak tersedia karena tidak ada server ALL.Net yang
diemulasikan.

### Kontrol default

| Aksi | Tombol |
|------|--------|
| Masukkan koin | `C` atau `5` |
| Start / konfirmasi | `Enter`, `Space`, atau `1` |
| Setir kiri/kanan | `←` / `→`, atau `J` / `L` |
| Gas / rem | `↑` / `↓`, atau `I` / `K` |
| Naik / turun gigi | `U` / `D` |
| Ganti kamera | `V` |
| Service / back | `Backspace` |
| Musik | `M` |
| Masukkan kartu | `F7` |
| Test mode | `T` atau `F1` |
| Keluar game | `Esc` |

Kontrol keyboard bisa diubah lewat **KEYBOARD CONTROLS** di launcher.

**Kembali dari pemilihan lawan/mobil:** `Backspace` adalah tombol khusus
**Service / back**. Gunakan saat game menyediakan langkah back/cancel, atau
pilih opsi **BACK** di layar dengan tombol panah lalu konfirmasi dengan
`Enter`. Tidak semua layar pemilihan lawan punya opsi BACK; jika tidak ada,
selesaikan atau ulangi sesi balapan.

### Musik kustom

Buka **CUSTOM MUSIC** di launcher (atau tekan `F8`) sebelum menjalankan game.

1. Pilih file **ADX** (dipakai langsung) atau **WAV 16-bit PCM** mono/stereo
   (dikonversi otomatis oleh launcher).
2. Pilih nomor **BGM slot** 1–14.
3. Klik **INJECT BGM**. Launcher membangun ulang arsip, menjaga alignment
   semua entry, dan memverifikasi hasilnya. Injeksi pertama mengganti nama
   arsip asli menjadi `inid5.afs.original`.
4. Jalankan game dan pilih BGM tersebut saat pengaturan balapan.
   **RESTORE ORIGINAL** mengembalikan arsip asli kapan saja.

Arsip di folder dump sumber tidak pernah diubah; hanya salinan port yang
diedit. Tutup game sebelum injeksi.

### Memperbarui launcher

Beberapa detik setelah dibuka, launcher memeriksa GitHub Releases secara
diam-diam. Bila ada versi baru, banner **NEW LAUNCHER VERSION** muncul di dalam
jendela launcher (dekat bagian atas) dengan tombol **INSTALL NOW** dan tombol
tutup — tidak membuka jendela popup terpisah. Tombol **UPDATE** juga
menampilkan nomor versi terbaru. Pengecekan tidak menampilkan apa pun saat
sudah up-to-date atau sedang offline. Notifikasi bisa dimatikan dengan
`"update_notify": false` di `launcher_config.json`.

Klik **UPDATE** di grup UTILITIES (atau tekan `F6`) kapan saja untuk
memeriksa langsung. Launcher memeriksa GitHub Releases milik
`muhammadraihansbq-sty/ArcadeStage5-native`. Jika tersedia versi yang lebih
baru, launcher menampilkan versi dan catatan rilis, lalu meminta konfirmasi.
Setelah dikonfirmasi, launcher mengunduh
`AS5Launcher-Port-<versi>-Windows-x64.zip` (atau Setup `.exe` versi lama),
menutup dirinya, menyalin file baru, dan membuka kembali launcher versi baru.
Dump asli, folder port, konfigurasi, dan save tidak dihapus. Tombol ini
membutuhkan koneksi internet.

Saat launcher berjalan di bawah **RecompLauncher** (`RECOMPLAUNCHER=1`),
launcher tidak pernah memeriksa, mengunduh, atau memasang update sendiri:
RecompLauncher yang memperbaruinya. Tombol UPDATE menampilkan keterangan itu.

### Masalah umum

- **SOURCE DUMP INCOMPLETE** — folder yang dipilih bukan root dump. Pilih
  folder yang langsung berisi `id5.elf` dan `data`. Jika memakai folder
  `dump` bawaan, pastikan `dump\id5.elf` ada (bukan hanya file arsipnya).
- **UNKNOWN HASH** — versi `id5.elf` berbeda dari yang didukung. Setujui
  hanya jika Anda yakin file itu milik Anda.
- **TIMER PATCH FAILED** — `id5.elf` bukan dump yang didukung atau sudah
  berubah. Pulihkan file itu dari dump asli, lalu build ulang port. Jangan
  memakai `id5.elf` dari versi game lain.
- **NOT ENOUGH FREE SPACE** — pilih PORT FOLDER di drive dengan ruang kosong
  yang cukup.
- **Game keluar sendiri / crash di layar kartu** — biasanya karena kartu
  belum selesai ditulis atau berasal dari versi lain. Launcher memindahkan
  kartu rusak ke `save-backup`; gunakan **RESET SAVES** jika masih bermasalah,
  lalu buat kartu baru dan selesaikan **GAME OVER** sebelum keluar.
- **Tidak ada suara** — periksa volume Windows dan pastikan folder `ll-deps`
  ikut terpasang bersama `linuxloader.exe`.
- **Antivirus memblokir** — launcher dibuat dengan PyInstaller. Tambahkan
  pengecualian hanya jika Anda mengunduh paket ini dari sumber tepercaya.

### Menghapus

Uninstall lewat **Settings → Apps** hanya menghapus launcher dan runtime.
Folder port (`%LOCALAPPDATA%\AS5Launcher\InitialD5`) dan save di dalamnya
tetap ada; hapus manual jika tidak diperlukan.

## Credits and licence

- **Linux Loader** — https://github.com/lindbergh-loader/linuxloader —
  licensed under **CC BY-NC-SA 4.0** (non-commercial). The license text is
  included at `linuxloader\LICENSE-linuxloader.txt`.
- Initial D Arcade Stage 5 is a trademark of SEGA. This project is a
  fan-made compatibility layer and is not affiliated with SEGA.
- No game data is included or redistributed. Users must supply their own
  legally obtained dump.
