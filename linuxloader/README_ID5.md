# Initial D5 EXP 2.0 — Windows (via Linux Loader)

Status: **PLAYABLE** — boots, reaches the card/car-select screens, and stays
running. Verified in two consecutive sessions of 236 s and 298 s (coin → start
→ car select → race) with no exit; FPS ~55–60 on an NVIDIA RTX 2050. ID-card
auto-load and save recovery are enabled; a card becomes valid only after the
full GAME OVER / eject sequence.

If you only need the service settings, the game's **test menu is in English**:
`Play_ID5.bat -t`.

## Overview

`id5.elf` is a 32-bit Linux ELF. Running it on Windows requires a full
compatibility layer (libc, pthread, X11, OpenGL, Cg, OpenSSL, libsegaapi).
The open-source **Linux Loader** (`lindbergh-loader/linuxloader`) already
provides all of that for 32-bit Windows and supports **Initial D5 EXP 2.0
(SBTS / DVP-0084)**.

The custom Rust loader in `loader/` is **no longer used** to run the game,
because:
- It was built 64-bit while `id5.elf` is 32-bit.
- `id5.elf` calls libsegaapi through **PLT/GOT** entries, not direct
  `call rel32` instructions, so round-robin code patching can never be correct.

## How to run

1. Close any running game instance.
2. Run `AS5Launcher.exe`; select your original dump and an empty port folder,
   click **BUILD PORT**, then **START ENGINE** once the port is verified.
3. `Play_ID5.bat` can start an already-built port. It checks `InitialD5` next
   to the launcher first, then `%LOCALAPPDATA%\AS5Launcher\InitialD5`.

   Manual equivalent (installer defaults):

   ```bat
   set "PORT=%LOCALAPPDATA%\AS5Launcher\InitialD5"
   set "APP=%LOCALAPPDATA%\AS5 PC Launcher"
   cd /d "%APP%\linuxloader\runtime"
   linuxloader.exe "%PORT%\id5.elf" -g "%PORT%" ^
       -c "%APP%\linuxloader\linuxloader.ini" ^
       -o "%APP%\linuxloader\controls.ini"
   ```

## Launcher (`AS5Launcher.exe`)

`AS5Launcher.exe` is the 64-bit PC-facing shell and the supported entry point.
It:

- builds a separate playable port from the user's own dump (`BUILD PORT`),
  copying the files and verifying the `id5.elf` SHA-256;
- applies `SEAT_NUMBER = STANDALONE`, `CARD_RW_ENABLE = 1` and
  `SERVER_PROFILE = 0` to the port's `initialD.ini`;
- rebuilds without overwriting `sram.bin`, `eeprom.bin` or `InidCrd*.crd`;
- enforces the stable `linuxloader.ini` values when launching;
- starts the 32-bit Linux Loader as a child process;
- opens the English `GAME TEST MODE` directly with `F1` or the rail button.

Shortcuts: `F5` build / verify / launch, `F1` test mode, `Esc` cancel / close.
The **Keyboard Controls** window edits `linuxloader/controls.ini` and keeps the
existing gamepad bindings.

## Critical fixes (do not undo)

### 1. `SEAT_NUMBER = STANDALONE` — fixes the "crash" after ~60 seconds

In `original/initialD.ini`, under `[ Assignments ]`:

```ini
SEAT_NUMBER = STANDALONE
```

With the original `G1` value the game believes it is linked to another
cabinet. When the attract-mode demo race starts it performs an ALL.Net / AMS
check, fails, prints `Libams: AMS_STATUS_NG`, and **exits by itself**
(exit code 0). With `STANDALONE` the game stays running.

This was one of the two causes of the "frequently crashes when opened" report —
it was a clean exit, not a graphics crash.

### 2. `EMULATE_ID_CARD_READER = true` — required for card saves

In `linuxloader/linuxloader.ini`:

```ini
[Emulation]
emulate_id_card_reader = true

[Cards]
id_cardfile_autoload = true
id_cardfolder = ""
```

The emulated reader stores the driver profile in `InidCrd000.crd` inside the
game folder and auto-loads it on the next boot. Without it the game cannot
create or load an ID card.

A card is only usable after a complete run: finish the race, let the
**GAME OVER** sequence and card eject write the file, then close the game.
A blank, half-written or foreign card can make the loader fail with
`0xC0000409` or make the game report `Libams: AMS_STATUS_NG`. The launcher
checks the card before launch and moves invalid files to `save-backup`.

### 3. `CARD_RW_ENABLE = 1` — enables the card flow

In `original/initialD.ini`, under `[ CloseSetting ]`:

```ini
CARD_RW_ENABLE = 1
```

This exposes the licence-card prompt and lets the game read/write the emulated
card. Choose to create a card on the first run. If you do not want a card, the
game still starts without one; progress is only saved after a card has been
created and completed.

### 4. Launch `id5.elf` explicitly

`drive.elf` in this dump is broken (it is a 751-byte `xsetroot` script, not an
ELF). Pass `id5.elf` on the command line so the loader never tries to load
`drive.elf`.

### 5. Keep `FULLSCREEN = false`

Fullscreen still brings the AMS/network exit back, even with the card reader
enabled. Windowed mode is the stable configuration.

### 6. Race timer is removed by an ELF patch, not an INI key

`RACE_TIME_INFINITE = 1` in `initialD.ini` has no effect on this EXP 2.0
build. The launcher applies a three-site patch to the **port's** `id5.elf`:

- file offset `0x262665`: `29 fb` → `90 90` freezes the time-left counter;
- file offset `0x89778`: `53` → `c3` hides the first timer label;
- file offset `0x89832`: `56` → `c3` hides the second timer label.

The race no longer ends on time and the on-screen clock is gone. The source
dump stays untouched. `Play_ID5.bat` re-applies the same patch through
`linuxloader/timer_patch.ps1`.

The three crossed-out icons in the top-right corner are ALL.Net service
indicators (shop, mobile site, cabinet link). They are crossed out because the
port runs offline (`SERVER_PROFILE = 0`); local play, cards and saves are
unaffected.

## Folder layout

| Path | Contents |
|------|----------|
| `linuxloader/runtime/linuxloader.exe` | Official loader v3.0.15 (32-bit) |
| `linuxloader/runtime/ll-deps/` | Cg, CgGL, OpenAL, zlib, OpenSSL, libstdc++, zink |
| `linuxloader/linuxloader.ini` | Main configuration |
| `linuxloader/controls.ini` | Keyboard/gamepad bindings |
| `original/id5.elf` | Game executable (SHA-256 `5BEF53F3…36CB6AD`) |
| `original/initialD.ini` | Game settings (language, region, seat, network) |
| `original/initialD.ini.bak` | Backup of the untouched game settings |
| `Play_ID5.bat` | Convenience launcher |

## Configuration

Edit `linuxloader/linuxloader.ini`:

- `WIDTH` / `HEIGHT` — render resolution (`AUTO` keeps the native 1360x768).
- `REGION = EX` — default.
- `EMULATE_DRIVEBOARD = true` — force feedback/drive board emulation.
- `EMULATE_ID_CARD_READER = true` — **required** for ID-card saves (see above).
- `ID_CARDFILE_AUTOLOAD = true` — load the first valid card at boot.
- `ID_CARDFOLDER = ""` — look for cards next to `id5.elf`.
- `FPS_LIMITER_ENABLED = true`, `FPS_TARGET = 60` — frame limiter.
- `FPS_OVERLAY_ENABLED = true` — shows an FPS counter (useful for tuning).
- `DEBUG_MSGS = false` — disable verbose logging.

In `original/initialD.ini`:

- `SEAT_NUMBER = STANDALONE` — **required** (see above).
- `CARD_RW_ENABLE = 1` — **required** for card saves (see above).
- `SERVER_PROFILE = 0` — offline/standalone network profile (tested stable).
- `REGION_SETTING = 0`, `LANGUAGE_SETTING = 0` — keep as-is.
- `CREDIT_FREEPLAY = 1` — free play is enabled.
- `SYNCMODE = 1` — in-game vsync at 60 FPS.

## Language / English text

Two different things are involved:

- **Service / test menus are in English** already. `Play_ID5.bat -TestMode`
  (or `linuxloader.exe ... -t`) opens `GAME TEST MODE`, `CLOSE SETTING`,
  `INPUT TEST`, `NETWORK TEST`, etc. in English.
- **In-game UI textures are Japanese only.** The `data/` tree ships just
  Japanese and Chinese text tables (`utf8_jp_*`, `utf8_cn_*`), no English set,
  and menu text is baked into textures. Verified:

  - `LANGUAGE_SETTING = 1` → immediate access violation (`0xC0000005`).
  - `REGION_SETTING = 1` → the AMS/network exit returns.

English in-game text therefore needs a genuinely English/Export dump. The
launcher, the `.bat` file and all documentation here are in English.

## 64-bit

`id5.elf` is a 32-bit ELF (`ELFCLASS32`, `EM_386`), and the official Windows
loader is a 32-bit application. Neither can be rebuilt as 64-bit: the game
binary would need a full source port.

What *is* 64-bit is the PC shell around the game:

- `AS5Launcher.exe` is built with 64-bit Python (`x86-64`, machine type
  `0x8664`). It verifies the game files, fixes the config automatically, and
  starts the 32-bit `linuxloader.exe` as a child process.
- The 32-bit game process is isolated; the launcher and its UI are native
  64-bit.
- 32-bit is not the cause of stutter or the exit — both were configuration
  issues and are fixed as described above.

## ID card and saves

The emulated card reader writes `InidCrd000.crd` (1354 bytes) in the game
folder. `sram.bin` and `eeprom.bin` hold machine settings. All three live in
the port folder, not in this package.

A valid Stage 5 card has:

- exactly 1354 bytes;
- the `0x5210` marker at offset 20;
- a driver name at offset 180;
- a garage/car count of 1–3.

The launcher checks those fields before every launch. An incomplete card is
moved to `save-backup\invalid-<timestamp>\`, so the game can boot again. The
**RESET SAVES** button backs up and removes `sram.bin`, `eeprom.bin` and all
`InidCrd*.crd` files, then creates a fresh zeroed `sram.bin`.

The **GARAGE / FULL TUNE** tool (or `F9`) backs up a valid card to
`save-backup\fulltune-<timestamp>\`, unlocks every upgrade for all cars and
sets 999,999 D-Points. Choose **MT** (`FF FF`) or **AT** (`FF 7F`) in the tool.
It refuses to edit an unfinished card and never runs while the game is active.

Finish the full **GAME OVER** score/save banner and wait for the card-eject
sequence before closing the game. Closing early leaves a half-written card.

## Controls

Driving controls are configured in `linuxloader/controls.ini`. The defaults
are PC-friendly: the same keys work in menus and in the race.

| Action | Key(s) | Notes |
|--------|--------|-------|
| Insert coin | `C`, `5` | |
| Start / confirm / select | `Enter`, `Space`, `1` | works in every menu |
| Steer / menu left-right | `←` / `→` | car list, course list, options |
| Accelerate | `↑` | |
| Brake | `↓` | |
| Gear up / down | `U` / `D` | |
| View change | `V` | |
| Service / back | `Backspace` | menu back where supported |
| Menu back (hold) | `B` | hold to tap brake/back repeatedly, screen by screen |
| Insert card | `F7` | |
| Test button | `T`, `F1` | confirm / open test mode |
| Exit game | `Esc` | |

### Navigating the in-game menus

- **Car / course select:** `←` `→` to move, `Enter` / `Space` / `1` to confirm.
- **Back:** `Backspace` is the Service/back key. Use the on-screen **BACK**
  option where the game provides one. To jump straight back (e.g. from car or
  opponent select to the garage menu), **hold `B`** (`P1_MenuBack`): the loader
  repeatedly taps the brake/back input until you release the key. Release as
  soon as you reach the screen you want.
- **After a coin:** press `Enter` / `1` **within ~2–3 seconds**. That skips the
  licence-card advertisement and goes straight to car select.
- If the licence advertisement (`免許証で…`) is already on screen, wait for the
  "do you have a licence card?" screen (`持っている` / `持っていない`) or press
  START quickly; do not keep pressing START on the advertisement itself.
- **GAME TEST MODE** (English): use `S` to move the cursor and `T` to select.
  `CLOSE SETTING` contains the cabinet/game options. Start it with:

  ```bat
  Play_ID5.bat -t
  ```

Gamepads work too; `controls.ini` already maps common Xbox/PlayStation
buttons (A/Start for confirm, D-pad for steering).

## Performance notes

- Windows GPU preference is set to **High performance** (NVIDIA) for
  `linuxloader.exe` via the registry (`GpuPreference=2`).
- `BOOST_RENDER_RES = false` keeps the original internal resolution and is
  better for frame rate.
- Keep `FPS_LIMITER_ENABLED = true` with `FPS_TARGET = 60.0`. Disabling the
  limiter re-triggers the AMS exit within about a minute.
- The first time a new scene appears (car select → race) the driver compiles
  shaders, which can cause a short dip; the NVIDIA shader cache makes later
  runs smoother.

## AS5Launcher integration

`AS5Launcher.exe` is the supported entry point. It runs the 32-bit
`linuxloader.exe` with `-g/-c/-o` and builds a playable port from the user's
own game dump:

1. select the original dump (`id5.elf` + `data`);
2. `BUILD PORT` copies it to the port folder, applies the save-enabled
   `initialD.ini` values (`CARD_RW_ENABLE = 1`) and patches the port's
   `id5.elf` to remove the race timer;
3. `START ENGINE` launches the built copy, re-checks the timer patch, and
   enforces `FULLSCREEN = false`, `EMULATE_ID_CARD_READER = true`,
   `ID_CARDFILE_AUTOLOAD = true` and the FPS limiter;
4. before launch it validates `InidCrd*.crd` and quarantines incomplete cards.

The source dump is never modified. Rebuilds keep `sram.bin`, `eeprom.bin` and
`InidCrd*.crd` saves from the port; source cards are never copied. See
`README_PORT.md` next to the launcher for the end-user instructions and the
portable package layout.

## License

Linux Loader is licensed under **CC BY-NC-SA 4.0** (non-commercial).
See https://github.com/lindbergh-loader/linuxloader
