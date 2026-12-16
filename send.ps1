param(
  [string]$Keys = '1',
  [int]$DelayMs = 1200,
  [string]$Out = 'F:\InitialD5-Port\linuxloader\step.png',
  [int]$SettleSec = 2
)
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class KF {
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
  [void][KF]::ShowWindow($h, 9)
  $fg = [KF]::GetForegroundWindow(); $pf = [uint32]0
  $tfg = [KF]::GetWindowThreadProcessId($fg, [ref]$pf)
  $tme = [KF]::GetCurrentThreadId()
  [void][KF]::AttachThreadInput($tme, $tfg, $true)
  [void][KF]::BringWindowToTop($h)
  [void][KF]::SetForegroundWindow($h)
  [void][KF]::AttachThreadInput($tme, $tfg, $false)
  Start-Sleep -Milliseconds 500
  return $true
}
if (-not (Focus-Game)) { 'NO GAME WINDOW'; exit 1 }
foreach ($k in $Keys.Split(',')) {
  if ($k.Trim() -eq '') { continue }
  "key $k"
  [void](Focus-Game)
  [System.Windows.Forms.SendKeys]::SendWait($k)
  Start-Sleep -Milliseconds $DelayMs
}
Start-Sleep -Seconds $SettleSec
[void](Focus-Game)
& powershell -NoProfile -ExecutionPolicy Bypass -File F:\InitialD5-Port\capture_window.ps1 -Out $Out | Out-Null
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if ($q) { "alive title=$($q.MainWindowTitle)" } else { 'EXITED' }
"saved $Out"
