param([int]$Wait = 55, [string]$Out = 'F:\InitialD5-Port\linuxloader\testmenu.png', [switch]$TestMode, [string]$Extra = '')
$root = 'F:\InitialD5-Port'; $rt = "$root\linuxloader\runtime"
Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$log = "$root\linuxloader\tm.out.log"; $err = "$root\linuxloader\tm.err.log"
Remove-Item $log,$err -ErrorAction SilentlyContinue
$flag = if ($TestMode) { '-t' } else { '' }
$bat = "$root\run_tm.bat"
@"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" "$root\original\id5.elf" $flag -g "$root\original" -c "$root\linuxloader\linuxloader.ini" -o "$root\linuxloader\controls.ini" $Extra > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@ | Set-Content -Path $bat -Encoding ASCII
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $bat -WorkingDirectory $rt -WindowStyle Hidden | Out-Null
"launched test=$TestMode at $(Get-Date -Format HH:mm:ss), waiting ${Wait}s"
Start-Sleep -Seconds $Wait
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $q) { 'NO PROCESS'; Get-Content $err -Tail 8; Get-Content $log -Tail 3; exit }
"title=$($q.MainWindowTitle)"
& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\capture_window.ps1" -Out $Out | Out-Null
"saved $Out"
