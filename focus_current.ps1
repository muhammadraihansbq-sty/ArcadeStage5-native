$ErrorActionPreference = 'Continue'
$p = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { "NO PROCESS"; exit }
$h = [IntPtr]$p.MainWindowHandle
"pid=$($p.Id) hwnd=$h title=$($p.MainWindowTitle)"
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class TP {
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x,int y,int cx,int cy,uint f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
}
"@
[void][TP]::ShowWindow($h, 9)
[void][TP]::SetWindowPos($h, [IntPtr](-1), 0,0,0,0, 0x0003)  # HWND_TOPMOST, NOSIZE|NOMOVE
[void][TP]::SetForegroundWindow($h)
Start-Sleep -Seconds 3
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
$bmp.Save('F:\InitialD5-Port\linuxloader\screen6.png', [System.Drawing.Imaging.ImageFormat]::Png)
[void][TP]::SetWindowPos($h, [IntPtr](-2), 0,0,0,0, 0x0003)  # HWND_NOTOPMOST
"screen saved"
