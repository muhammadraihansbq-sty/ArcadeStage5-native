$ErrorActionPreference = 'Continue'
$p = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { "NO PROCESS"; exit }
$h = [IntPtr]$p.MainWindowHandle
"pid=$($p.Id) hwnd=$h title=$($p.MainWindowTitle) responding=$($p.Responding)"
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class FW {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x,int y,int cx,int cy,uint f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  public struct RECT { public int Left,Top,Right,Bottom; }
}
"@
$r = New-Object FW+RECT
[void][FW]::GetWindowRect($h, [ref]$r)
"rect=($($r.Left),$($r.Top))-($($r.Right),$($r.Bottom))"
[void][FW]::ShowWindow($h, 5)
[void][FW]::BringWindowToTop($h)
[void][FW]::SetForegroundWindow($h)
Start-Sleep -Seconds 3
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
$bmp.Save('F:\InitialD5-Port\linuxloader\screen5.png', [System.Drawing.Imaging.ImageFormat]::Png)
"screen saved"
