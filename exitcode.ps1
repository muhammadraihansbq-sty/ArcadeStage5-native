param(
  [int]$Warmup = 50,
  [string]$Keys = '5,1',
  [int]$KeyDelayMs = 3000,
  [int]$WatchMin = 5
)
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class EC {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
}
"@
function Focus($p) {
  $p.Refresh()
  $h = $p.MainWindowHandle
  if ($h -eq 0) { return $false }
  [void][EC]::ShowWindow($h, 9)
  $fg = [EC]::GetForegroundWindow(); $pf=[uint32]0
  $tfg = [EC]::GetWindowThreadProcessId($fg,[ref]$pf); $tme=[EC]::GetCurrentThreadId()
  [void][EC]::AttachThreadInput($tme,$tfg,$true)
  [void][EC]::BringWindowToTop($h); [void][EC]::SetForegroundWindow($h)
  [void][EC]::AttachThreadInput($tme,$tfg,$false)
  Start-Sleep -Milliseconds 300
  return $true
}
$root='F:\InitialD5-Port'; $rt="$root\linuxloader\runtime"
Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = "$rt\linuxloader.exe"
$psi.Arguments = '"' + "$root\original\id5.elf" + '" -g "' + "$root\original" + '" -c "' + "$root\linuxloader\linuxloader.ini" + '" -o "' + "$root\linuxloader\controls.ini" + '"'
$psi.WorkingDirectory = $rt
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.CreateNoWindow = $true
$log="$root\linuxloader\ec.out.log"; $err="$root\linuxloader\ec.err.log"
$p = New-Object System.Diagnostics.Process
$p.StartInfo = $psi
$p.Start() | Out-Null
$outTask = $p.StandardOutput.ReadToEndAsync()
$errTask = $p.StandardError.ReadToEndAsync()
$t0=Get-Date
"launch $($t0.ToString('HH:mm:ss')) pid=$($p.Id)"
Start-Sleep -Seconds $Warmup
foreach ($k in $Keys.Split(',')) {
  if ($p.HasExited) { "process gone before key $k at +$([int]((Get-Date)-$t0).TotalSeconds)s"; break }
  if (-not (Focus $p)) { "no window at +$([int]((Get-Date)-$t0).TotalSeconds)s"; Start-Sleep 2; continue }
  [System.Windows.Forms.SendKeys]::SendWait($k)
  "key $k at +$([int]((Get-Date)-$t0).TotalSeconds)s"
  Start-Sleep -Milliseconds $KeyDelayMs
}
$deadline = (Get-Date).AddMinutes($WatchMin)
while (-not $p.HasExited -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 3 }
$elapsed = [int]((Get-Date)-$t0).TotalSeconds
if ($p.HasExited) {
  "EXITED at +${elapsed}s code=$($p.ExitCode) (0x$('{0:X8}' -f $p.ExitCode))"
} else {
  "ALIVE at +${elapsed}s"; Get-Process linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
}
$out = $outTask.Result; $errTxt = $errTask.Result
Set-Content -Path $log -Value $out -Encoding UTF8
Set-Content -Path $err  -Value $errTxt -Encoding UTF8
'--- stdout tail ---'; ($out -split "`n") | Select-Object -Last 6
'--- stderr tail ---'; ($errTxt -split "`n") | Select-Object -Last 12
