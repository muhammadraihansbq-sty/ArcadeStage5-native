param(
  [string]$Name = 'tm',
  [int]$WaitBeforeShot = 25,
  [string]$Keys = '',
  [int]$ShotDelay = 3
)
$ErrorActionPreference = 'Continue'
$root = 'F:\InitialD5-Port'
$rt   = "$root\linuxloader\runtime"
$ini  = "$root\linuxloader\linuxloader.ini"
$log  = "$root\linuxloader\$Name.out.log"
$err  = "$root\linuxloader\$Name.err.log"
$bat  = "$root\run_$Name.bat"
$png  = "$root\linuxloader\$Name.png"

Start-Sleep -Milliseconds 300
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $q) {
  Remove-Item $log,$err -ErrorAction SilentlyContinue
  $batText = @"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" "$root\original\id5.elf" -t -g "$root\original" -c "$ini" -o "$root\linuxloader\controls.ini" > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@
  Set-Content -Path $bat -Value $batText -Encoding ASCII
  Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $bat -WorkingDirectory $rt -WindowStyle Hidden | Out-Null
  "launched test mode, waiting $WaitBeforeShot s"
  Start-Sleep -Seconds $WaitBeforeShot
}

$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $q) { 'NO PROCESS'; if (Test-Path $err) { '--- err tail ---'; Get-Content $err -Tail 20 }; exit }

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class TP3 {
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x,int y,int cx,int cy,uint f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
}
"@
$q.Refresh()
$h = [IntPtr]$q.MainWindowHandle
"pid=$($q.Id) hwnd=$h title=$($q.MainWindowTitle)"
[void][TP3]::ShowWindow($h, 9)
[void][TP3]::SetWindowPos($h, [IntPtr](-1), 0,0,0,0, 0x0003)
[void][TP3]::SetForegroundWindow($h)
Start-Sleep -Seconds 2

if ($Keys -ne '') {
  "sending keys: $Keys"
  foreach ($k in $Keys.Split(',')) {
    [System.Windows.Forms.SendKeys]::SendWait($k)
    Start-Sleep -Milliseconds 700
  }
  Start-Sleep -Seconds $ShotDelay
}

$b = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$bmp.Save($png, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
"saved $png"
