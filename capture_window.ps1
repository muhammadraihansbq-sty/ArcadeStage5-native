param(
  [string]$Out = 'F:\InitialD5-Port\linuxloader\win.png'
)
$ErrorActionPreference = 'Continue'
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $q) { 'NO PROCESS'; exit }
$q.Refresh()
$h = $q.MainWindowHandle
"pid=$($q.Id) hwnd=$h title=$($q.MainWindowTitle)"
if ($h -eq 0) { 'NO WINDOW HANDLE'; exit }

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class WCap {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
}
"@
[void][WCap]::ShowWindow($h, 9)
$fg = [WCap]::GetForegroundWindow()
$tfg = [WCap]::GetWindowThreadProcessId($fg, [ref]([uint32]0))
$tme = [WCap]::GetCurrentThreadId()
[void][WCap]::AttachThreadInput($tme, $tfg, $true)
[void][WCap]::BringWindowToTop($h)
[void][WCap]::SetForegroundWindow($h)
[void][WCap]::AttachThreadInput($tme, $tfg, $false)
Start-Sleep -Seconds 1

$r = New-Object WCap+RECT
[void][WCap]::GetWindowRect($h, [ref]$r)
$w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
"rect=$($r.Left),$($r.Top) ${w}x${ht}"
if ($w -le 0 -or $ht -le 0) { 'BAD RECT'; exit }

$bmp = New-Object System.Drawing.Bitmap $w, $ht
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
$ok = [WCap]::PrintWindow($h, $hdc, 2)
$g.ReleaseHdc($hdc)
$g.Dispose()
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
"printwindow=$ok saved=$Out"
