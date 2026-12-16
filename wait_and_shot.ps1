$ErrorActionPreference = 'Continue'
Start-Sleep -Seconds 45
$p = Get-Process linuxloader -ErrorAction SilentlyContinue
if (-not $p) { "PROCESS GONE"; exit }
"RUNNING pid=$($p.Id) responding=$($p.Responding)"
$h = [IntPtr]$p.MainWindowHandle
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W2 {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x,int y,int cx,int cy,uint f);
}
"@
[void][W2]::ShowWindow($h, 9)
[void][W2]::SetWindowPos($h, [IntPtr](-1), 222, 75, 1093, 642, 0x0040)
[void][W2]::SetForegroundWindow($h)
Start-Sleep -Seconds 2
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
$bmp.Save('F:\InitialD5-Port\linuxloader\screen3.png', [System.Drawing.Imaging.ImageFormat]::Png)
"screen saved"
