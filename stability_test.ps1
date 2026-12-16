$ErrorActionPreference = 'Continue'
Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Set-Location 'F:\InitialD5-Port\linuxloader\runtime'
$log = 'F:\InitialD5-Port\linuxloader\stab.log'
$err = 'F:\InitialD5-Port\linuxloader\stab.err'
Remove-Item $log,$err -ErrorAction SilentlyContinue
$args = @('F:\InitialD5-Port\original\id5.elf','-g','F:\InitialD5-Port\original','-c','F:\InitialD5-Port\linuxloader\linuxloader.ini','-o','F:\InitialD5-Port\linuxloader\controls.ini')
$p = Start-Process -FilePath '.\linuxloader.exe' -ArgumentList $args -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -NoNewWindow
$alive = 0
for ($i=0; $i -lt 12; $i++) {
  Start-Sleep -Seconds 5
  $proc = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
  if ($proc) { $alive = ($i+1)*5; "t=$alive s: RUNNING title=$($proc.MainWindowTitle)" }
  else { "t=$alive s: EXITED code=$($p.ExitCode)"; break }
}
$proc = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
if ($proc) {
  "STABLE for $alive s (pid=$($p.Id))"
  try {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
    $bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
    $bmp.Save('F:\InitialD5-Port\linuxloader\stab.png', [System.Drawing.Imaging.ImageFormat]::Png)
    "screenshot saved"
  } catch { "screenshot failed: $_" }
}
"--- stderr ---"
if (Test-Path $err) { Get-Content $err -TotalCount 20 }
