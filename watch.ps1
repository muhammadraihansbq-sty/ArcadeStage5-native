param([int]$Seconds = 90, [int]$Every = 15)
$ErrorActionPreference = 'Continue'
$root = 'F:\InitialD5-Port'
$start = Get-Date
$i = 0
while (((Get-Date) - $start).TotalSeconds -lt $Seconds) {
  $q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
  $t = [int]((Get-Date) - $start).TotalSeconds
  if (-not $q) { "t=${t}s : EXITED"; break }
  $i++
  $png = "$root\linuxloader\watch_$i.png"
  & powershell -NoProfile -ExecutionPolicy Bypass -File "$root\capture_window.ps1" -Out $png | Out-Null
  $q.Refresh()
  "t=${t}s : alive ws=$([int]($q.WorkingSet64/1MB))MB title=$($q.MainWindowTitle)"
  Start-Sleep -Seconds $Every
}
$q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if ($q) { "STILL ALIVE at end" } else { "ENDED" }
