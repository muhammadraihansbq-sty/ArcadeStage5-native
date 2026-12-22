# Build the distributable launcher: PyInstaller EXE, the portable ZIP
# RecompLauncher installs, and the Inno Setup installer kept for manual
# installs (only the portable ZIP goes to the RecompLauncher release).
$ErrorActionPreference = "Stop"

$LauncherDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Split-Path -Parent $LauncherDir
$Version = "0.3.8.3"
$PortableName = "AS5Launcher-Port-$Version-Windows-x64"
$ReleaseDir = Join-Path $Root "release"
$PortableDir = Join-Path $ReleaseDir $PortableName
$PortableZip = Join-Path $ReleaseDir "$PortableName.zip"
$Iscc = "C:\Program Files\Inno Setup 7\ISCC.exe"

if (-not (Test-Path $Iscc)) {
    throw "Inno Setup 7 not found at $Iscc"
}

Push-Location $LauncherDir
try {
    Write-Host "== PyInstaller =="
    python -m PyInstaller --noconfirm --clean AS5Launcher.spec
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

    Write-Host "== Portable package =="
    if (Test-Path $ReleaseDir) { Remove-Item $ReleaseDir -Recurse -Force }
    New-Item -ItemType Directory -Path $PortableDir | Out-Null
    New-Item -ItemType Directory -Path (Join-Path $PortableDir "linuxloader") | Out-Null
    New-Item -ItemType Directory -Path (Join-Path $PortableDir "dump") | Out-Null

    Copy-Item (Join-Path $LauncherDir "dist\AS5Launcher.exe") $PortableDir
    Copy-Item (Join-Path $Root "recomplauncher.json") $PortableDir
    Copy-Item (Join-Path $LauncherDir "README_PORT.md") $PortableDir
    Copy-Item (Join-Path $LauncherDir "dump-README.txt") `
        (Join-Path $PortableDir "dump\README-DUMP.txt")
    Copy-Item (Join-Path $Root "Play_ID5.bat") $PortableDir
    Copy-Item (Join-Path $Root "linuxloader\linuxloader.ini") (Join-Path $PortableDir "linuxloader")
    Copy-Item (Join-Path $Root "linuxloader\controls.ini") (Join-Path $PortableDir "linuxloader")
    Copy-Item (Join-Path $Root "linuxloader\card_guard.ps1") (Join-Path $PortableDir "linuxloader")
    Copy-Item (Join-Path $Root "linuxloader\timer_patch.ps1") (Join-Path $PortableDir "linuxloader")
    Copy-Item (Join-Path $Root "linuxloader\README_ID5.md") (Join-Path $PortableDir "linuxloader")
    Copy-Item (Join-Path $Root "linuxloader\LICENSE-linuxloader.txt") (Join-Path $PortableDir "linuxloader")
    Copy-Item (Join-Path $Root "linuxloader\runtime") (Join-Path $PortableDir "linuxloader") -Recurse

    # Python's zipfile writes standard forward-slash entries (Compress-Archive
    # on Windows writes backslashes, which some extractors treat as literals).
    python -c "import shutil, sys; shutil.make_archive(sys.argv[1], 'zip', sys.argv[2], sys.argv[3])" `
        ($PortableZip -replace '\.zip$', '') $ReleaseDir $PortableName
    if ($LASTEXITCODE -ne 0) { throw "ZIP creation failed" }

    Write-Host "== Inno Setup installer =="
    & $Iscc (Join-Path $LauncherDir "setup.iss")
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

    $Installer = Join-Path $LauncherDir "installer\AS5Launcher-Port-Setup-$Version.exe"
    Copy-Item $Installer $ReleaseDir

    Write-Host "== Checksums =="
    # Only the portable ZIP is published to RecompLauncher releases; the
    # installer stays in release/ for manual installs.
    $files = @($PortableZip)
    $lines = foreach ($file in $files) {
        $hash = (Get-FileHash $file -Algorithm SHA256).Hash.ToLower()
        "{0}  {1}" -f $hash, (Split-Path -Leaf $file)
    }
    $lines | Set-Content (Join-Path $ReleaseDir "SHA256SUMS.txt") -Encoding ascii

    Write-Host ""
    Get-ChildItem $ReleaseDir | Select-Object Name, @{Name = "MB"; Expression = { "{0:N1}" -f ($_.Length / 1MB) } } | Format-Table -AutoSize
    Write-Host "Release ready: $ReleaseDir"
}
finally {
    Pop-Location
}
