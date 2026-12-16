param(
  [string]$Name = 'test',
  [int]$WaitSeconds = 120
)
$ErrorActionPreference = 'Continue'
$root = 'F:\InitialD5-Port'
$rt   = "$root\linuxloader\runtime"
$ini  = "$root\linuxloader\linuxloader.ini"
$log  = "$root\linuxloader\$Name.out.log"
$err  = "$root\linuxloader\$Name.err.log"
$bat  = "$root\run_$Name.bat"

Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log,$err -ErrorAction SilentlyContinue

$batText = @"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" "$root\original\id5.elf" -g "$root\original" -c "$ini" -o "$root\linuxloader\controls.ini" > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@
Set-Content -Path $bat -Value $batText -Encoding ASCII

$t0 = Get-Date
$c = Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $bat -WorkingDirectory $rt -WindowStyle Hidden -PassThru
"launch $Name at $($t0.ToString('HH:mm:ss')) cmd=$($c.Id)"

$lastAlive = 0
for ($i = 1; $i -le $WaitSeconds; $i++) {
  Start-Sleep -Seconds 1
  $q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $q) { break }
  $lastAlive = $i
}
$secs = [int]((Get-Date) - $t0).TotalSeconds
if ($q) { "STILL RUNNING after ${secs}s ws=$([int]($q.WorkingSet64/1MB))MB"; Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force }
else { "EXITED after ${secs}s" }
"--- stdout tail ---"
if (Test-Path $log) { Get-Content $log -Tail 60 }
"--- stderr tail ---"
if (Test-Path $err) { Get-Content $err -Tail 40 }
