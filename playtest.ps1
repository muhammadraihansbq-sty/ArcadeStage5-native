param(
  [int]$Warmup = 50,
  [string]$Keys = '5,1',
  [switch]$StopAtEnd
)
$ErrorActionPreference = 'Continue'
$root = 'F:\InitialD5-Port'
$rt   = "$root\linuxloader\runtime"
$ini  = "$root\linuxloader\linuxloader.ini"
$log  = "$root\linuxloader\play.out.log"
$err  = "$root\linuxloader\play.err.log"

Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log,$err -ErrorAction SilentlyContinue

$batText = @"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" "$root\original\id5.elf" -g "$root\original" -c "$ini" -o "$root\linuxloader\controls.ini" > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@
Set-Content -Path "$root\run_play.bat" -Value $batText -Encoding ASCII
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', "$root\run_play.bat" -WorkingDirectory $rt -WindowStyle Hidden | Out-Null
"launched $(Get-Date -Format HH:mm:ss), warmup ${Warmup}s"
Start-Sleep -Seconds $Warmup

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class F5 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
}
"@
function Focus-Game {
  $q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $q) { return $false }
  $q.Refresh()
  $h = $q.MainWindowHandle
  if ($h -eq 0) { return $false }
  [void][F5]::ShowWindow($h, 9)
  $fg = [F5]::GetForegroundWindow(); $pf = [uint32]0
  $tfg = [F5]::GetWindowThreadProcessId($fg, [ref]$pf)
  $tme = [F5]::GetCurrentThreadId()
  [void][F5]::AttachThreadInput($tme, $tfg, $true)
  [void][F5]::BringWindowToTop($h)
  [void][F5]::SetForegroundWindow($h)
  [void][F5]::AttachThreadInput($tme, $tfg, $false)
  Start-Sleep -Milliseconds 800
  return $true
}

$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $q) { 'NO PROCESS AFTER WARMUP'; if (Test-Path $err) { Get-Content $err -Tail 8 }; exit }
"title=$($q.MainWindowTitle)"
[void](Focus-Game)
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\capture_window.ps1" -Out "$root\linuxloader\play_1.png" | Out-Null

foreach ($k in $Keys.Split(',')) {
  [void](Focus-Game)
  "key $k"
  [System.Windows.Forms.SendKeys]::SendWait($k)
  Start-Sleep -Seconds 2
}
Start-Sleep -Seconds 4
[void](Focus-Game)
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\capture_window.ps1" -Out "$root\linuxloader\play_2.png" | Out-Null

"waiting 70s more..."
Start-Sleep -Seconds 70
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if ($q) {
  "ALIVE title=$($q.MainWindowTitle) ws=$([int]($q.WorkingSet64/1MB))MB"
  & powershell -NoProfile -ExecutionPolicy Bypass -File "$root\capture_window.ps1" -Out "$root\linuxloader\play_3.png" | Out-Null
} else { 'EXITED' }
if ($StopAtEnd) { Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force; 'stopped' }
