param(
    [Parameter(Mandatory = $true)][string]$GameDir
)

# Remove the race timer, fix the mode-select auto-advance and double car
# acceleration in a built port (ID5 EXP 2.0). This "variant3" layout RETs the
# 2DLeftBlock HUD tick instead of NOPing every digit draw, so the TIME LEFT
# digits disappear completely. The mode-select branch at VA 0x83C0BA3
# (file 0x378BA3) is NOPed so Enter can be pressed without corrupting the
# following `xor ebx,ebx`. The 16-float acceleration table at 0x997B20 is
# doubled so cars accelerate twice as fast from a standstill.
# Ports produced by the older 62-site (0.3.5) patch are normalised first, so
# upgrading in place is safe. Only a known source/patched id5.elf is touched;
# the original dump is never modified.
$ErrorActionPreference = "Stop"

$Elf = Join-Path $GameDir "id5.elf"
if (-not (Test-Path -LiteralPath $Elf)) {
    exit 0
}

$SourceHash = "5BEF53F3B9FD38E3B27D450866468301626515B17D01C77E3C720A42F33CB6AD"
$PatchedHash = "F5DD6283C37E70FF802DB70D9C909B948174CF19A615BD583DB700E57F6D09E1"

function ConvertFrom-Hex([string]$Hex) {
    $out = New-Object byte[] ($Hex.Length / 2)
    for ($i = 0; $i -lt $out.Length; $i++) {
        $out[$i] = [Convert]::ToByte($Hex.Substring($i * 2, 2), 16)
    }
    return ,$out
}

# Acceleration coefficient table (16 floats at file offset 0x997B20). Doubling
# it doubles the per-tick speed increase in cMoriCar::execMoriCar.
$AccelOrig = ConvertFrom-Hex '77be7f3f77be7f3f20636e3f39d6753f9a99793fa4707d3ff6287c3fa4707d3faaf1623f9318643fa4707d3fa4707d3fa4707d3fa4707d3f1da7843f2406813f'
$AccelPatch = ConvertFrom-Hex '77beff3f77beff3f2063ee3f39d6f53f9a99f93fa470fd3ff628fc3fa470fd3faaf1e23f9318e43fa470fd3fa470fd3fa470fd3fa470fd3f1da7044024060140'
$LegacyOffset = 0x4CB8CE
$LegacyOrig = [byte[]](0x8B,0x44,0x24,0x04,0x8B,0x50,0x4C,0x31,0xC0,0x85,0xD2,0x74,0x08,0x31,0xC0,0x83,0xFA,0x01,0x0F,0x94,0xC0,0xC3)
$LegacyPatch = [byte[]](0xB8,0x01,0x00,0x00,0x00,0xC3)

# Final layout: variant3 timer sites + mode-select NOP.
$Sites = @(
    @{ Offset = 0x262665; Orig = [byte[]](0x29,0xFB); Patch = [byte[]](0x90,0x90) },
    @{ Offset = 0x89778; Orig = [byte[]](0x53); Patch = [byte[]](0xC3) },
    @{ Offset = 0x89832; Orig = [byte[]](0x56); Patch = [byte[]](0xC3) },
    @{ Offset = 0x89DC1; Orig = [byte[]](0xE8,0x0A,0x89,0xFD,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x89DFB; Orig = [byte[]](0xE8,0x0A,0x88,0xFD,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x358E2; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x35826; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x38228; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x36BE8; Orig = [byte[]](0x53); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7CD76; Orig = [byte[]](0x8B); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7CDF6; Orig = [byte[]](0x53); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7FDA2; Orig = [byte[]](0x53); Patch = [byte[]](0xC3) },
    @{ Offset = 0x80102; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x803EA; Orig = [byte[]](0x83); Patch = [byte[]](0xC3) },
    @{ Offset = 0x80416; Orig = [byte[]](0x83); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7F9D8; Orig = [byte[]](0x83); Patch = [byte[]](0xC3) },
    @{ Offset = 0x80220; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7FDFE; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7F9B4; Orig = [byte[]](0x83); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7FC78; Orig = [byte[]](0x53); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7FC3A; Orig = [byte[]](0x53); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7FB38; Orig = [byte[]](0x53); Patch = [byte[]](0xC3) },
    @{ Offset = 0x8033A; Orig = [byte[]](0x53); Patch = [byte[]](0xC3) },
    @{ Offset = 0x652F4; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x6598E; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x65396; Orig = [byte[]](0x83); Patch = [byte[]](0xC3) },
    @{ Offset = 0x6616A; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x38396; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x89384; Orig = [byte[]](0xE8,0xCF,0x8D,0xFD,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x8940E; Orig = [byte[]](0xE8,0x45,0x8D,0xFD,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x89127; Orig = [byte[]](0xE8,0x2C,0x90,0xFD,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x35566; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x35316; Orig = [byte[]](0x55); Patch = [byte[]](0xC3) },
    @{ Offset = 0x7C7C9; Orig = [byte[]](0xE8,0x02,0x5F,0xFE,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D05BE; Orig = [byte[]](0xE8,0x0D,0x21,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D05FC; Orig = [byte[]](0xE8,0xCF,0x20,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D064F; Orig = [byte[]](0xE8,0x7C,0x20,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D06A1; Orig = [byte[]](0xE8,0x2A,0x20,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D076E; Orig = [byte[]](0xE8,0x5D,0x1F,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D07B0; Orig = [byte[]](0xE8,0x1B,0x1F,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D0807; Orig = [byte[]](0xE8,0xC4,0x1E,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D0861; Orig = [byte[]](0xE8,0x6A,0x1E,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D0FBD; Orig = [byte[]](0xE8,0x0E,0x17,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D100D; Orig = [byte[]](0xE8,0xBE,0x16,0xC9,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D6696; Orig = [byte[]](0xE8,0x35,0xC0,0xC8,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D69EC; Orig = [byte[]](0xE8,0xDF,0xBC,0xC8,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D6A3F; Orig = [byte[]](0xE8,0x8C,0xBC,0xC8,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3D6A99; Orig = [byte[]](0xE8,0x32,0xBC,0xC8,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x4087F0; Orig = [byte[]](0xE8,0xDB,0x9E,0xC5,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x408A09; Orig = [byte[]](0xE8,0xC2,0x9C,0xC5,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x408D74; Orig = [byte[]](0xE8,0x57,0x99,0xC5,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x408DC7; Orig = [byte[]](0xE8,0x04,0x99,0xC5,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x408E21; Orig = [byte[]](0xE8,0xAA,0x98,0xC5,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x408FB4; Orig = [byte[]](0xE8,0x17,0x97,0xC5,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x40900B; Orig = [byte[]](0xE8,0xC0,0x96,0xC5,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x409062; Orig = [byte[]](0xE8,0x69,0x96,0xC5,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x997B20; Orig = $AccelOrig; Patch = $AccelPatch },
    @{ Offset = 0x378BA3; Orig = [byte[]](0x7D,0x7F); Patch = [byte[]](0x90,0x90) }
)

# Old 62-site layout only; restored to original bytes during normalisation.
$LegacySites = @(
    @{ Offset = 0x89463; Orig = [byte[]](0xE8,0x68,0x92,0xFD,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x894A1; Orig = [byte[]](0xE8,0x64,0x91,0xFD,0xFF); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x384C4; Orig = [byte[]](0xE8,0x07,0xA2,0x02,0x00); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x385EC; Orig = [byte[]](0xE8,0xDF,0xA0,0x02,0x00); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x386FD; Orig = [byte[]](0xE8,0xCE,0x9F,0x02,0x00); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x3889A; Orig = [byte[]](0xE8,0x31,0x9E,0x02,0x00); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x388FD; Orig = [byte[]](0xE8,0xCE,0x9D,0x02,0x00); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x38954; Orig = [byte[]](0xE8,0x77,0x9D,0x02,0x00); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x389B9; Orig = [byte[]](0xE8,0x12,0x9D,0x02,0x00); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) },
    @{ Offset = 0x389E1; Orig = [byte[]](0xE8,0xEA,0x9C,0x02,0x00); Patch = [byte[]](0x90,0x90,0x90,0x90,0x90) }
)

function Get-Sha256Hex([byte[]]$Data) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        return (-join ($sha.ComputeHash($Data) | ForEach-Object { $_.ToString("x2") })).ToUpper()
    } finally {
        $sha.Dispose()
    }
}

function Test-Bytes([byte[]]$Data, [int]$Offset, [byte[]]$Expected) {
    if ($Offset -lt 0 -or ($Offset + $Expected.Length) -gt $Data.Length) {
        return $false
    }
    for ($i = 0; $i -lt $Expected.Length; $i++) {
        if ($Data[$Offset + $i] -ne $Expected[$i]) {
            return $false
        }
    }
    return $true
}

$bytes = [System.IO.File]::ReadAllBytes($Elf)
$hash = Get-Sha256Hex $bytes
if ($hash -eq $PatchedHash) {
    exit 0
}

$legacy = Test-Bytes $bytes $LegacyOffset $LegacyPatch

# Older launchers patched one byte too late (0x378BA4) and corrupted the
# instruction stream. Restore that exact shape before normalising other sites.
$badOffset = 0x378BA4
if ((Test-Bytes $bytes $badOffset ([byte[]](0x90,0x90))) -and
    $bytes[$badOffset - 1] -eq 0x7D -and $bytes[$badOffset + 2] -eq 0xDB) {
    [Array]::Copy(([byte[]](0x7F,0x31)), 0, $bytes, $badOffset, 2)
}

# Normalise every known site back to the source image: each site must be
# either its original bytes or one of the accepted patched variants.
$normalised = $true
$AllSites = $Sites + $LegacySites
foreach ($site in $AllSites) {
    $offset = [int]$site.Offset
    if (Test-Bytes $bytes $offset $site.Patch) {
        [Array]::Copy($site.Orig, 0, $bytes, $offset, $site.Orig.Length)
    } elseif (-not (Test-Bytes $bytes $offset $site.Orig)) {
        $normalised = $false
        break
    }
}
if ($legacy) {
    [Array]::Copy($LegacyOrig, 0, $bytes, $LegacyOffset, $LegacyOrig.Length)
}
if (-not $normalised -or (Get-Sha256Hex $bytes) -ne $SourceHash) {
    Write-Host "Warning: id5.elf is not the supported dump; patch skipped."
    exit 0
}

foreach ($site in $Sites) {
    $offset = [int]$site.Offset
    if (Test-Bytes $bytes $offset $site.Patch) {
        continue
    }
    if (-not (Test-Bytes $bytes $offset $site.Orig)) {
        Write-Host ("Warning: unexpected bytes at 0x{0:X}; patch skipped." -f $offset)
        exit 0
    }
    [Array]::Copy($site.Patch, 0, $bytes, $offset, $site.Patch.Length)
}

if ((Get-Sha256Hex $bytes) -ne $PatchedHash) {
    Write-Host "Warning: patched id5.elf did not match the expected hash; skipped."
    exit 0
}

$tmp = $Elf + ".tmp"
try {
    [System.IO.File]::WriteAllBytes($tmp, $bytes)
    Move-Item -LiteralPath $tmp -Destination $Elf -Force
} catch {
    if (Test-Path -LiteralPath $tmp) {
        Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
    }
    Write-Host ("Warning: could not patch id5.elf: " + $_.Exception.Message)
    exit 0
}
Write-Host "Race timer removed, mode-select fixed, acceleration boosted (2x)."
exit 0
