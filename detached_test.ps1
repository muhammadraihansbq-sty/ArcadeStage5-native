$ErrorActionPreference = 'Continue'
$root = 'F:\InitialD5-Port'
$rt   = "$root\linuxloader\runtime"
$out  = "$root\linuxloader\detached_test.txt"

Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $out -ErrorAction SilentlyContinue

$args = @(
  "$root\original\id5.elf",
  '-g', "$root\original",
  '-c', "$root\linuxloader\linuxloader.ini",
  '-o', "$root\linuxloader\controls.ini"
)

# Default Start-Process for a console app = new console window, fully detached from this shell.
$p = Start-Process -FilePath "$rt\linuxloader.exe" -ArgumentList $args -WorkingDirectory $rt -PassThru
"started pid=$($p.Id) at $(Get-Date -Format HH:mm:ss)" | Tee-Object -FilePath $out

$samples = @()
for ($i = 1; $i -le 18; $i++) {
  Start-Sleep -Seconds 10
  $q = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
  if (-not $q) {
    "t=$($i*10)s : EXITED code=$($p.ExitCode)" | Tee-Object -FilePath $out -Append
    break
  }
  $mi = $q.WorkingSet64 / 1MB
  $pv = $q.PrivateMemorySize64 / 1MB
  $th = $q.Threads.Count
  $cpu = [math]::Round($q.CPU, 1)
  $line = "t=$($i*10)s : RUNNING ws={0:N0}MB private={1:N0}MB threads={2} cpu={3}s" -f $mi, $pv, $th, $cpu
  $line | Tee-Object -FilePath $out -Append

  if ($i -eq 9) {
    # screenshot at ~90s
    try {
      Add-Type -AssemblyName System.Windows.Forms
      Add-Type -AssemblyName System.Drawing
      Add-Type @"
using System;
using System.Runtime.InteropServices;
public class TP2 {
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x,int y,int cx,int cy,uint f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
}
"@
      $q.Refresh()
      $h = [IntPtr]$q.MainWindowHandle
      if ($h -ne [IntPtr]::Zero) {
        [void][TP2]::ShowWindow($h, 9)
        [void][TP2]::SetWindowPos($h, [IntPtr](-1), 0,0,0,0, 0x0003)
        [void][TP2]::SetForegroundWindow($h)
        Start-Sleep -Seconds 3
        $b = [System.Windows.Forms.SystemInformation]::VirtualScreen
        $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
        $bmp.Save("$root\linuxloader\live.png", [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
        [void][TP2]::SetWindowPos($h, [IntPtr](-2), 0,0,0,0, 0x0003)
        "  -> screenshot live.png" | Out-File $out -Append
      }
    } catch { "  -> screenshot failed: $_" | Out-File $out -Append }
  }
}

$alive = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
if ($alive) { "RESULT: SURVIVED 180s (pid=$($p.Id))" | Tee-Object -FilePath $out -Append }
else { "RESULT: DIED within 180s" | Tee-Object -FilePath $out -Append }
