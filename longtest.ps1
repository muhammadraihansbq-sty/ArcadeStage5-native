param(
  [int]$Warmup = 45,
  [string]$Keys = '5,1',
  [int]$WatchSec = 240,
  [string]$Name = 'long'
)
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class LK {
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
  [void][LK]::ShowWindow($h, 9)
  $fg = [LK]::GetForegroundWindow(); $pf = [uint32]0
  $tfg = [LK]::GetWindowThreadProcessId($fg, [ref]$pf)
  $tme = [LK]::GetCurrentThreadId()
  [void][LK]::AttachThreadInput($tme, $tfg, $true)
  [void][LK]::BringWindowToTop($h); [void][LK]::SetForegroundWindow($h)
  [void][LK]::AttachThreadInput($tme, $tfg, $false)
  Start-Sleep -Milliseconds 400
  return $true
}

$root = 'F:\InitialD5-Port'
$rt = "$root\linuxloader\runtime"
$log = "$root\linuxloader\$Name.out.log"
$err = "$root\linuxloader\$Name.err.log"
Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log,$err -ErrorAction SilentlyContinue
$bat = "$root\run_$Name.bat"
@"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" "$root\original\id5.elf" -g "$root\original" -c "$root\linuxloader\linuxloader.ini" -o "$root\linuxloader\controls.ini" > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@ | Set-Content -Path $bat -Encoding ASCII
$t0 = Get-Date
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $bat -WorkingDirectory $rt -WindowStyle Hidden | Out-Null
"launch $($t0.ToString('HH:mm:ss')) warmup ${Warmup}s keys '${Keys}'"
Start-Sleep -Seconds $Warmup

if ($Keys -ne '') {
  foreach ($k in $Keys.Split(',')) {
    if ($k.Trim() -eq '') { continue }
    [void](Focus-Game)
    [System.Windows.Forms.SendKeys]::SendWait($k)
    "  key $k at +$([int]((Get-Date)-$t0).TotalSeconds)s"
    Start-Sleep -Milliseconds 1500
  }
}

$elapsed = 0
while ($elapsed -lt $WatchSec) {
  Start-Sleep -Seconds 10
  $elapsed = [int]((Get-Date) - $t0).TotalSeconds
  $q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $q) { "EXITED at +${elapsed}s"; break }
  "  +${elapsed}s $($q.MainWindowTitle) ws=$([int]($q.WorkingSet64/1MB))MB"
}
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if ($q) {
  [void](Focus-Game)
  & powershell -NoProfile -ExecutionPolicy Bypass -File "$root\capture_window.ps1" -Out "$root\linuxloader\$Name.png" | Out-Null
  "ALIVE at +$([int]((Get-Date)-$t0).TotalSeconds)s ; screenshot $Name.png"
} else {
  '--- err tail ---'
  Get-Content $err -Tail 10 -ErrorAction SilentlyContinue
  Get-Content $log -Tail 3 -ErrorAction SilentlyContinue
}
