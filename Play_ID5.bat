@echo off
REM ============================================================
REM  Initial D5 EXP 2.0 - PC (Windows) launcher
REM  Runs the game through Linux Loader (linuxloader) v3.0.15
REM ============================================================
REM Close any running game instance first.

set "ROOT=%~dp0"
set "RUNTIME=%ROOT%linuxloader\runtime"
set "GAMEDIR=%ROOT%InitialD5"
set "ISPORT=1"
if not exist "%GAMEDIR%\id5.elf" set "GAMEDIR=%LOCALAPPDATA%\AS5Launcher\InitialD5"
if not exist "%GAMEDIR%\id5.elf" set "GAMEDIR=%ROOT%original"
if /I "%GAMEDIR%"=="%ROOT%original" set "ISPORT=0"
set "CONFIG=%ROOT%linuxloader\linuxloader.ini"
set "CONTROLS=%ROOT%linuxloader\controls.ini"

if not exist "%GAMEDIR%\id5.elf" (
  echo.
  echo No built port found.
  echo Run AS5Launcher.exe and use BUILD PORT first.
  echo.
  pause
  exit /b 1
)

REM A half-written ID card can crash the loader even though it only checks
REM the file size. Move invalid cards to save-backup before boot.
if "%ISPORT%"=="1" if exist "%ROOT%linuxloader\card_guard.ps1" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%linuxloader\card_guard.ps1" -GameDir "%GAMEDIR%"
)

REM This EXP 2.0 build ignores RACE_TIME_INFINITE in initialD.ini; the
REM unlimited timer is a small id5.elf binary patch. Re-apply it if the port
REM was built by an older launcher or the ELF was restored from a backup.
if "%ISPORT%"=="1" if exist "%ROOT%linuxloader\timer_patch.ps1" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%linuxloader\timer_patch.ps1" -GameDir "%GAMEDIR%"
)

cd /d "%RUNTIME%"

REM Important: pass id5.elf explicitly so the loader does not try to load
REM drive.elf (a broken placeholder file in this dump).
REM Extra arguments are passed through, e.g.  Play_ID5.bat -t  for the
REM English GAME TEST MODE menu.
"%RUNTIME%\linuxloader.exe" "%GAMEDIR%\id5.elf" -g "%GAMEDIR%" -c "%CONFIG%" -o "%CONTROLS%" %*

if errorlevel 1 (
  echo.
  echo Loader exited with error code %errorlevel%.
  pause
)
