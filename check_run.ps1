$ps = @(Get-Process linuxloader -ErrorAction SilentlyContinue)
if ($ps.Count -eq 0) { 'NO PROCESS' }
foreach ($p in $ps) {
  'RUNNING pid={0} ws={1}MB start={2} title={3}' -f $p.Id, [int]($p.WorkingSet64/1MB), $p.StartTime.ToString('HH:mm:ss'), $p.MainWindowTitle
}
'--- out (size {0}) ---' -f (Get-Item 'F:\InitialD5-Port\linuxloader\run_out.log' -ErrorAction SilentlyContinue).Length
if (Test-Path 'F:\InitialD5-Port\linuxloader\run_out.log') { Get-Content 'F:\InitialD5-Port\linuxloader\run_out.log' -Tail 20 }
'--- err (size {0}) ---' -f (Get-Item 'F:\InitialD5-Port\linuxloader\run_err.log' -ErrorAction SilentlyContinue).Length
if (Test-Path 'F:\InitialD5-Port\linuxloader\run_err.log') { Get-Content 'F:\InitialD5-Port\linuxloader\run_err.log' -Tail 20 }
'--- cmd/bat ---'
Get-CimInstance Win32_Process -Filter "Name='cmd.exe'" | Where-Object { $_.CommandLine -match 'run_capture' } | Select-Object ProcessId, CommandLine | Format-List
