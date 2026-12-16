param([string]$Combo = 't+s', [int]$HoldMs = 600)
$ErrorActionPreference='Continue'
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class HK {
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
}
"@
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $q) { 'NO PROCESS'; exit }
$q.Refresh(); $h = $q.MainWindowHandle
[void][HK]::ShowWindow($h, 9)
$fg = [HK]::GetForegroundWindow(); $pf=[uint32]0
$tfg = [HK]::GetWindowThreadProcessId($fg,[ref]$pf); $tme=[HK]::GetCurrentThreadId()
[void][HK]::AttachThreadInput($tme,$tfg,$true)
[void][HK]::BringWindowToTop($h); [void][HK]::SetForegroundWindow($h)
[void][HK]::AttachThreadInput($tme,$tfg,$false)
Start-Sleep -Milliseconds 500
$map = @{ 't'=0x54; 's'=0x53; 'return'=0x0D; 'space'=0x20; 'back'=0x08; '5'=0x35; '1'=0x31; 'up'=0x26; 'down'=0x28; 'left'=0x25; 'right'=0x27; 'f1'=0x70; 'f7'=0x76; 'v'=0x56; 'a'=0x41; 'z'=0x5A }
$keys = $Combo.Split('+') | ForEach-Object { $_.Trim().ToLower() }
$vks = @()
foreach ($k in $keys) { if ($map.ContainsKey($k)) { $vks += $map[$k] } else { "unknown key $k" } }
"holding $Combo for ${HoldMs}ms"
foreach ($vk in $vks) { [HK]::keybd_event([byte]$vk, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 60 }
Start-Sleep -Milliseconds $HoldMs
foreach ($vk in $vks) { [HK]::keybd_event([byte]$vk, 0, 2, [UIntPtr]::Zero); Start-Sleep -Milliseconds 60 }
Start-Sleep -Seconds 1
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if ($q) { "alive $($q.MainWindowTitle)" } else { 'EXITED' }
