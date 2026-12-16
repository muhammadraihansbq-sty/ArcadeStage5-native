$ErrorActionPreference = 'Continue'
$root = 'F:\InitialD5-Port'
$rt   = "$root\linuxloader\runtime"
$log  = "$root\linuxloader\run_out.log"
$err  = "$root\linuxloader\run_err.log"

Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log,$err -ErrorAction SilentlyContinue

# cmd owns the redirection handles, so they stay valid even after this PowerShell exits.
$cmdline = '"' + "$rt\linuxloader.exe" + '" "' + "$root\original\id5.elf" + '" -g "' + "$root\original" + '" -c "' + "$root\linuxloader\linuxloader.ini" + '" -o "' + "$root\linuxloader\controls.ini" + '" > "' + $log + '" 2> "' + $err + '"'
$c = Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $cmdline -WorkingDirectory $rt -WindowStyle Hidden -PassThru
"cmd pid=$($c.Id) started $(Get-Date -Format HH:mm:ss)"

for ($i = 1; $i -le 24; $i++) {
  Start-Sleep -Seconds 5
  $q = Get-Process linuxloader -ErrorAction SilentlyContinue
  if (-not $q) { "linuxloader GONE at t=$($i*5)s"; break }
  if ($i % 4 -eq 0) { "t=$($i*5)s ws=$([math]::Round($q.WorkingSet64/1MB))MB" }
}

"--- last 40 lines of stdout ---"
if (Test-Path $log) { Get-Content $log -Tail 40 }
"--- last 40 lines of stderr ---"
if (Test-Path $err) { Get-Content $err -Tail 40 }
"--- sizes ---"
Get-Item $log,$err -ErrorAction SilentlyContinue | Select-Object Name,Length | Format-Table -AutoSize
