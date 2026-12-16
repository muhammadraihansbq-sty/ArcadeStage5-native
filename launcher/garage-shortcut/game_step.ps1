param(
    [ValidateSet('step','shot','suspend','resume','start')]
    [string]$Action = 'shot',
    [string]$Keys = '',
    [int]$WaitMs = 900,
    [string]$Out = 'F:\InitialD5-Port\temp\step.png',
    [int]$BootWait = 40
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Drawing;
using System.Runtime.InteropServices;
public static class GS {
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("kernel32.dll")] public static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr h);
    [DllImport("ntdll.dll")] public static extern uint NtSuspendProcess(IntPtr h);
    [DllImport("ntdll.dll")] public static extern uint NtResumeProcess(IntPtr h);
    public struct RECT { public int Left, Top, Right, Bottom; }

    public static IntPtr Open(int pid) { return OpenProcess(0x0800, false, pid); }
    public static void Suspend(IntPtr h) { NtSuspendProcess(h); }
    public static void Resume(IntPtr h) { NtResumeProcess(h); }

    public static void Focus(IntPtr hwnd) {
        ShowWindow(hwnd, 9);
        IntPtr fg = GetForegroundWindow();
        uint fgpid; uint fgthread = GetWindowThreadProcessId(fg, out fgpid);
        uint mythread = GetCurrentThreadId();
        AttachThreadInput(mythread, fgthread, true);
        BringWindowToTop(hwnd);
        SetForegroundWindow(hwnd);
        AttachThreadInput(mythread, fgthread, false);
        System.Threading.Thread.Sleep(300);
    }
    public static void Key(byte vk) {
        keybd_event(vk, 0, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(110);
        keybd_event(vk, 0, 2, UIntPtr.Zero);
        System.Threading.Thread.Sleep(80);
    }
    public static void Shot(IntPtr hwnd, string path) {
        Focus(hwnd);
        RECT r;
        GetWindowRect(hwnd, out r);
        int w = r.Right - r.Left, h = r.Bottom - r.Top;
        using (var bmp = new Bitmap(w, h))
        using (var g = Graphics.FromImage(bmp)) {
            g.CopyFromScreen(r.Left, r.Top, 0, 0, new Size(w, h));
            bmp.Save(path, System.Drawing.Imaging.ImageFormat.Png);
        }
    }
}
'@ -ReferencedAssemblies System.Drawing
[void][GS]::SetProcessDPIAware()

$runtime = "F:\InitialD5-Port\linuxloader\runtime"
$game = "C:\Users\admin\AppData\Local\AS5Launcher\InitialD5"
$config = "F:\InitialD5-Port\linuxloader\linuxloader.ini"
$controls = "F:\InitialD5-Port\linuxloader\controls.ini"

if ($Action -eq 'start') {
    Get-Process -Name linuxloader -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Milliseconds 800
    $proc = Start-Process -FilePath (Join-Path $runtime "linuxloader.exe") `
        -ArgumentList @("`"$game\id5.elf`"", "-g", "`"$game`"", "-c", "`"$config`"", "-o", "`"$controls`"") `
        -WorkingDirectory $runtime -WindowStyle Hidden -PassThru
    Start-Sleep -Seconds $BootWait
    Write-Host "started pid=$($proc.Id)"
    exit 0
}

$proc = Get-Process -Name linuxloader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { Write-Host "NO GAME"; exit 1 }
$proc.Refresh()
$hwnd = $proc.MainWindowHandle
if ($hwnd -eq 0) { Write-Host "NO HWND"; exit 1 }
Write-Host "pid=$($proc.Id) hwnd=$hwnd"
$h = [GS]::Open($proc.Id)
if ($h -eq [IntPtr]::Zero) { Write-Host "OPEN PROCESS FAILED"; exit 1 }

switch ($Action) {
    'suspend' { [GS]::Suspend($h); Write-Host "suspended" }
    'resume'  { [GS]::Resume($h); Write-Host "resumed" }
    'shot'    { [GS]::Shot($hwnd, $Out); Write-Host "saved $Out" }
    'step' {
        [GS]::Resume($h)
        Start-Sleep -Milliseconds 250
        [GS]::Focus($hwnd)
        foreach ($k in ($Keys -split ',')) {
            if ([string]::IsNullOrWhiteSpace($k)) { continue }
            $code = [Convert]::ToInt32($k.Trim(), 16)
            [GS]::Key([byte]$code)
            Write-Host ("sent 0x{0:x2}" -f $code)
        }
        if ($WaitMs -gt 0) { Start-Sleep -Milliseconds $WaitMs }
        [GS]::Suspend($h)
        [GS]::Shot($hwnd, $Out)
        Write-Host "saved $Out (suspended)"
    }
}
[void][GS]::CloseHandle($h)
