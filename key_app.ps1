param([string]$Keys = '{F5}', [string]$Title = 'PC LAUNCHER')
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class AK {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
}
"@
$q = Get-Process | Where-Object { $_.MainWindowTitle -like "*$Title*" } | Select-Object -First 1
if (-not $q) { 'NO PROCESS'; exit 1 }
$q.Refresh(); $h = $q.MainWindowHandle
if ($h -eq 0) { 'NO WINDOW'; exit 1 }
[void][AK]::ShowWindow($h, 9)
$fg = [AK]::GetForegroundWindow(); $pf = [uint32]0
$tfg = [AK]::GetWindowThreadProcessId($fg, [ref]$pf); $tme = [AK]::GetCurrentThreadId()
[void][AK]::AttachThreadInput($tme, $tfg, $true)
[void][AK]::BringWindowToTop($h); [void][AK]::SetForegroundWindow($h)
[void][AK]::AttachThreadInput($tme, $tfg, $false)
Start-Sleep -Milliseconds 450
[System.Windows.Forms.SendKeys]::SendWait($Keys)
'key sent: ' + $Keys
