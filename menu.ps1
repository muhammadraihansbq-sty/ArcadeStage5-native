param(
  [int]$Warmup = 25,
  [string]$Keys = 't',
  [int]$KeyDelayMs = 1000,
  [int]$AfterKeys = 4,
  [string]$Prefix = 'menu',
  [switch]$TestMode,
  [switch]$KeepRunning
)
$ErrorActionPreference = 'Continue'
$root = 'F:\InitialD5-Port'
$rt   = "$root\linuxloader\runtime"
$ini  = "$root\linuxloader\linuxloader.ini"
$log  = "$root\linuxloader\$Prefix.out.log"
$err  = "$root\linuxloader\$Prefix.err.log"

Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log,$err -ErrorAction SilentlyContinue

$extra = ''
if ($TestMode) { $extra = '-t ' }
$bat = "$root\run_$Prefix.bat"
$batText = @"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" ${extra}"$root\original\id5.elf" -g "$root\original" -c "$ini" -o "$root\linuxloader\controls.ini" > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@
Set-Content -Path $bat -Value $batText -Encoding ASCII
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $bat -WorkingDirectory $rt -WindowStyle Hidden | Out-Null
"launched (test=$TestMode), warmup ${Warmup}s"
Start-Sleep -Seconds $Warmup

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Focuser {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
}
"@
function Focus-Game {
  $q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $q) { return $false }
  $q.Refresh()
  $h = $q.MainWindowHandle
  if ($h -eq 0) { return $false }
  [void][Focuser]::ShowWindow($h, 9)
  $fg = [Focuser]::GetForegroundWindow()
  $pidFg = [uint32]0
  $tfg = [Focuser]::GetWindowThreadProcessId($fg, [ref]$pidFg)
  $tme = [Focuser]::GetCurrentThreadId()
  [void][Focuser]::AttachThreadInput($tme, $tfg, $true)
  [void][Focuser]::BringWindowToTop($h)
  [void][Focuser]::SetForegroundWindow($h)
  [void][Focuser]::AttachThreadInput($tme, $tfg, $false)
  Start-Sleep -Seconds 1
  return $true
}

if (-not (Focus-Game)) { 'NO PROCESS/WINDOW'; exit }
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\capture_window.ps1" -Out "$root\linuxloader\${Prefix}_0.png" | Out-Null

foreach ($k in $Keys.Split(',')) {
  [void](Focus-Game)
  "key: $k"
  [System.Windows.Forms.SendKeys]::SendWait($k)
  Start-Sleep -Milliseconds $KeyDelayMs
}
Start-Sleep -Seconds $AfterKeys

[void](Focus-Game)
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\capture_window.ps1" -Out "$root\linuxloader\${Prefix}_1.png"
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if ($KeepRunning) { "keeping running: $([bool]$q)" } else { if ($q) { Get-Process linuxloader | Stop-Process -Force; 'stopped' } }
