$ErrorActionPreference = 'SilentlyContinue'
$out = 'F:\InitialD5-Port\linuxloader\events.txt'
"=== Application Error / WER (last 2h) ===" | Out-File $out -Encoding utf8
Get-WinEvent -FilterHashtable @{LogName='Application'; StartTime=(Get-Date).AddHours(-2)} |
  Where-Object { $_.ProviderName -match 'Application Error|Windows Error Reporting|Application Hang|\.NET' } |
  Select-Object -First 20 TimeCreated, Id, ProviderName, Message |
  Format-List | Out-File $out -Append -Encoding utf8

"=== Any event mentioning linuxloader / id5 (last 2h) ===" | Out-File $out -Append -Encoding utf8
Get-WinEvent -FilterHashtable @{LogName='Application'; StartTime=(Get-Date).AddHours(-2)} |
  Where-Object { $_.Message -match 'linuxloader|id5' } |
  Select-Object -First 20 TimeCreated, Id, ProviderName, Message |
  Format-List | Out-File $out -Append -Encoding utf8

"=== stab.err tail ===" | Out-File $out -Append -Encoding utf8
if (Test-Path 'F:\InitialD5-Port\linuxloader\stab.err') { Get-Content 'F:\InitialD5-Port\linuxloader\stab.err' | Out-File $out -Append -Encoding utf8 }
"done"
