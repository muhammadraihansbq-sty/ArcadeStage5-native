$ErrorActionPreference = 'Continue'
Set-Location 'F:\InitialD5-Port\linuxloader\runtime'
$log = 'F:\InitialD5-Port\linuxloader\play2.log'
$err = 'F:\InitialD5-Port\linuxloader\play2.err'
Remove-Item $log,$err -ErrorAction SilentlyContinue
$args = @('F:\InitialD5-Port\original\id5.elf','-g','F:\InitialD5-Port\original','-c','F:\InitialD5-Port\linuxloader\linuxloader.ini','-o','F:\InitialD5-Port\linuxloader\controls.ini')
$p = Start-Process -FilePath '.\linuxloader.exe' -ArgumentList $args -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -NoNewWindow
Start-Sleep -Seconds 50
$proc = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
if (-not $proc) { "EXITED code=$($p.ExitCode)" } else { "RUNNING pid=$($p.Id) title=$($proc.MainWindowTitle) responding=$($proc.Responding)" }
"--- log banner ---"
if (Test-Path $log) { Get-Content $log | Select-String -Pattern 'GAME|GAME ID|DVP|GPU VENDOR|RESOLUTION|ERROR|FATAL|Warning' }
"--- stderr ---"
if (Test-Path $err) { Get-Content $err -TotalCount 40 }
# screenshot
try {
  Add-Type -AssemblyName System.Windows.Forms
  Add-Type -AssemblyName System.Drawing
  $bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
  $bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
  $bmp.Save('F:\InitialD5-Port\linuxloader\screen4.png', [System.Drawing.Imaging.ImageFormat]::Png)
  "screen saved $($bounds.Width)x$($bounds.Height)"
} catch { "screenshot failed: $_" }
