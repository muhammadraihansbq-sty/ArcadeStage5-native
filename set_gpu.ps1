$ErrorActionPreference = 'Continue'
$k = 'HKCU:\Software\Microsoft\DirectX\UserGpuPreferences'
New-Item -Path $k -Force | Out-Null
Set-ItemProperty -Path $k -Name 'F:\InitialD5-Port\linuxloader\runtime\linuxloader.exe' -Value 'GpuPreference=2;'
$v = Get-ItemProperty -Path $k -Name 'F:\InitialD5-Port\linuxloader\runtime\linuxloader.exe'
"GpuPreference set: " + $v.'F:\InitialD5-Port\linuxloader\runtime\linuxloader.exe'
