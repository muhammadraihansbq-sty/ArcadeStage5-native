$root = 'F:\InitialD5-Port\linuxloader'
Get-Item "$root\int1.out.log","$root\int1.err.log","$root\db_true.out.log","$root\dbg.out.log" -ErrorAction SilentlyContinue |
  Select-Object Name, Length, CreationTime, LastWriteTime | Format-Table -AutoSize
'--- int1 out tail ---'
if (Test-Path "$root\int1.out.log") { Get-Content "$root\int1.out.log" -Tail 12 }
'--- int1 err tail ---'
if (Test-Path "$root\int1.err.log") { Get-Content "$root\int1.err.log" -Tail 25 }
