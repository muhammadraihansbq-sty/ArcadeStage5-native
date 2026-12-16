$ErrorActionPreference = 'Continue'
Set-Location 'F:\InitialD5-Port\linuxloader\runtime'
$log = 'F:\InitialD5-Port\linuxloader\play.log'
$err = 'F:\InitialD5-Port\linuxloader\play.err'
Remove-Item $log,$err -ErrorAction SilentlyContinue
$args = @('F:\InitialD5-Port\original\id5.elf','-g','F:\InitialD5-Port\original','-c','F:\InitialD5-Port\linuxloader\linuxloader.ini','-o','F:\InitialD5-Port\linuxloader\controls.ini')
$p = Start-Process -FilePath '.\linuxloader.exe' -ArgumentList $args -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -NoNewWindow
Start-Sleep -Seconds 35
if ($p.HasExited) { "EXITED code=$($p.ExitCode)" } else { "RUNNING pid=$($p.Id)" }
try {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
    $bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
    $bmp.Save('F:\InitialD5-Port\linuxloader\screen.png', [System.Drawing.Imaging.ImageFormat]::Png)
    "screen saved $($bounds.Width)x$($bounds.Height)"
} catch {
    "screenshot failed: $_"
}
