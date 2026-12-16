$ErrorActionPreference = 'Continue'
Set-Location 'F:\InitialD5-Port\linuxloader\runtime'
$log = 'F:\InitialD5-Port\linuxloader\run.log'
$err = 'F:\InitialD5-Port\linuxloader\run.err'
Remove-Item $log,$err -ErrorAction SilentlyContinue
$args = @('F:\InitialD5-Port\original\id5.elf','-g','F:\InitialD5-Port\original','-c','F:\InitialD5-Port\linuxloader\linuxloader.ini','-o','F:\InitialD5-Port\linuxloader\controls.ini')
$p = Start-Process -FilePath '.\linuxloader.exe' -ArgumentList $args -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -NoNewWindow
Start-Sleep -Seconds 25
$exited = $p.HasExited
if ($exited) { $code = $p.ExitCode } else { $code = 'running' }
if (-not $exited) { try { $p.Kill() } catch {} }
"Exited=$exited ExitCode=$code"
"--- STDOUT (first 200 lines) ---"
if (Test-Path $log) { Get-Content $log -TotalCount 200 }
"--- STDERR (first 200 lines) ---"
if (Test-Path $err) { Get-Content $err -TotalCount 200 }
