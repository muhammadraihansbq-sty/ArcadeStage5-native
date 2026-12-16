param(
  [string]$Name = 'int',
  [int]$Warmup = 20,
  [string]$Keys = '',
  [int]$KeyDelayMs = 800,
  [int]$AfterKeys = 3
)
$ErrorActionPreference = 'Continue'
$root = 'F:\InitialD5-Port'
$rt   = "$root\linuxloader\runtime"
$ini  = "$root\linuxloader\linuxloader.ini"
$log  = "$root\linuxloader\$Name.out.log"
$err  = "$root\linuxloader\$Name.err.log"
$png  = "$root\linuxloader\$Name.png"

Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log,$err -ErrorAction SilentlyContinue

$bat = "$root\run_$Name.bat"
$batText = @"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" "$root\original\id5.elf" -g "$root\original" -c "$ini" -o "$root\linuxloader\controls.ini" > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@
Set-Content -Path $bat -Value $batText -Encoding ASCII
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $bat -WorkingDirectory $rt -WindowStyle Hidden | Out-Null
"launched, warmup ${Warmup}s"
Start-Sleep -Seconds $Warmup

$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $q) { 'NO PROCESS AFTER WARMUP'; if (Test-Path $err) { Get-Content $err -Tail 10 }; exit }

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class TP4 {
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x,int y,int cx,int cy,uint f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
}
"@
$q.Refresh()
$h = [IntPtr]$q.MainWindowHandle
"pid=$($q.Id) title=$($q.MainWindowTitle)"
[void][TP4]::ShowWindow($h, 9)
[void][TP4]::SetWindowPos($h, [IntPtr](-1), 0,0,0,0, 0x0003)
[void][TP4]::SetForegroundWindow($h)
Start-Sleep -Seconds 2

if ($Keys -ne '') {
  foreach ($k in $Keys.Split(',')) {
    "key: $k"
    [System.Windows.Forms.SendKeys]::SendWait($k)
    Start-Sleep -Milliseconds $KeyDelayMs
  }
}
Start-Sleep -Seconds $AfterKeys

$b = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$bmp.Save($png, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
[void][TP4]::SetWindowPos($h, [IntPtr](-2), 0,0,0,0, 0x0003)
"saved $png ; alive=$([bool](Get-Process -Id $q.Id -ErrorAction SilentlyContinue))"
