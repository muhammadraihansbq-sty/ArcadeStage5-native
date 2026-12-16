param(
  [int]$Warmup = 50,
  [int]$CardWait = 10,
  [string]$Keys = 's,s,s,t',
  [int]$DelayMs = 900
)
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class MN {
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
  $q.Refresh(); $h = $q.MainWindowHandle
  if ($h -eq 0) { return $false }
  [void][MN]::ShowWindow($h, 9)
  $fg = [MN]::GetForegroundWindow(); $pf = [uint32]0
  $tfg = [MN]::GetWindowThreadProcessId($fg, [ref]$pf)
  $tme = [MN]::GetCurrentThreadId()
  [void][MN]::AttachThreadInput($tme, $tfg, $true)
  [void][MN]::BringWindowToTop($h); [void][MN]::SetForegroundWindow($h)
  [void][MN]::AttachThreadInput($tme, $tfg, $false)
  Start-Sleep -Milliseconds 400
  return $true
}
function Shot($name) {
  [void](Focus-Game)
  & powershell -NoProfile -ExecutionPolicy Bypass -File F:\InitialD5-Port\capture_window.ps1 -Out "F:\InitialD5-Port\linuxloader\$name.png" | Out-Null
}

$root = 'F:\InitialD5-Port'; $rt = "$root\linuxloader\runtime"
Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$log = "$root\linuxloader\mnav.out.log"; $err = "$root\linuxloader\mnav.err.log"
Remove-Item $log,$err -ErrorAction SilentlyContinue
$bat = "$root\run_mnav.bat"
@"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" "$root\original\id5.elf" -t -g "$root\original" -c "$root\linuxloader\linuxloader.ini" -o "$root\linuxloader\controls.ini" > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@ | Set-Content -Path $bat -Encoding ASCII
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $bat -WorkingDirectory $rt -WindowStyle Hidden | Out-Null
"launch $(Get-Date -Format HH:mm:ss), warmup ${Warmup}s"
Start-Sleep -Seconds $Warmup
if (-not (Focus-Game)) { 'NO PROCESS AFTER WARMUP'; Get-Content $err -Tail 6; exit }
"insert card (F7)"
[System.Windows.Forms.SendKeys]::SendWait('{F7}')
Start-Sleep -Seconds $CardWait
Shot 'mnav_0'
$i = 0
foreach ($k in $Keys.Split(',')) {
  $i++
  if (-not (Focus-Game)) { "EXITED before key $k"; break }
  [System.Windows.Forms.SendKeys]::SendWait($k)
  "key '$k' sent"
  Start-Sleep -Milliseconds $DelayMs
  Shot "mnav_$i"
  $q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $q) { "EXITED after key $k"; break }
  "  alive $($q.MainWindowTitle)"
}
