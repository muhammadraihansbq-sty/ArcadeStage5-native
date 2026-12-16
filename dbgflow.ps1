param([int]$Warmup = 55, [string]$Keys = '5', [int]$KeyDelayMs = 4000, [string]$Name = 'dbg')
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class DB {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
}
"@
function Focus-Game {
  $q = Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $q) { return $false }
  $q.Refresh(); $h = $q.MainWindowHandle
  if ($h -eq 0) { return $false }
  [void][DB]::ShowWindow($h, 9)
  $fg = [DB]::GetForegroundWindow(); $pf = [uint32]0
  $tfg = [DB]::GetWindowThreadProcessId($fg, [ref]$pf)
  $tme = [DB]::GetCurrentThreadId()
  [void][DB]::AttachThreadInput($tme, $tfg, $true)
  [void][DB]::BringWindowToTop($h); [void][DB]::SetForegroundWindow($h)
  [void][DB]::AttachThreadInput($tme, $tfg, $false)
  Start-Sleep -Milliseconds 300
  return $true
}
$root='F:\InitialD5-Port'; $rt="$root\linuxloader\runtime"
Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$log="$root\linuxloader\$Name.out.log"; $err="$root\linuxloader\$Name.err.log"
Remove-Item $log,$err -ErrorAction SilentlyContinue
$bat="$root\run_$Name.bat"
@"
@echo off
cd /d "$rt"
"$rt\linuxloader.exe" "$root\original\id5.elf" -g "$root\original" -c "$root\linuxloader\linuxloader.ini" -o "$root\linuxloader\controls.ini" > "$log" 2> "$err"
echo EXITCODE=%ERRORLEVEL%>> "$log"
"@ | Set-Content -Path $bat -Encoding ASCII
$t0=Get-Date
Start-Process cmd.exe -ArgumentList '/c',$bat -WorkingDirectory $rt -WindowStyle Hidden | Out-Null
"launch $($t0.ToString('HH:mm:ss'))"
Start-Sleep -Seconds $Warmup
foreach ($k in $Keys.Split(',')) {
  if (-not (Focus-Game)) { "no window at +$([int]((Get-Date)-$t0).TotalSeconds)s"; break }
  [System.Windows.Forms.SendKeys]::SendWait($k)
  "key $k at +$([int]((Get-Date)-$t0).TotalSeconds)s"
  Start-Sleep -Milliseconds $KeyDelayMs
}
for ($i=0; $i -lt 30; $i++) {
  Start-Sleep -Seconds 5
  $q=Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $q) { "EXITED at +$([int]((Get-Date)-$t0).TotalSeconds)s"; break }
}
$q=Get-Process linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if ($q) { "ALIVE at +$([int]((Get-Date)-$t0).TotalSeconds)s $($q.MainWindowTitle)" }
'--- err tail 60 ---'
Get-Content $err -Tail 60 -ErrorAction SilentlyContinue
