param(
    [Parameter(Mandatory = $true)][string]$GameDir
)

# Move unfinished or foreign ID5 cards out of the loader's reach.
# The Linux Loader only checks the file size, so a blank 1354-byte file can
# still crash it. This mirrors the launcher's card validation.
$ErrorActionPreference = "Stop"

try {
    $cards = Get-ChildItem -LiteralPath $GameDir -Filter "InidCrd*.crd" -File -ErrorAction SilentlyContinue
} catch {
    exit 0
}

$bad = @()
foreach ($card in $cards) {
    $valid = $false
    try {
        $bytes = [System.IO.File]::ReadAllBytes($card.FullName)
        if (($bytes.Length -eq 1354) -and
            ([BitConverter]::ToUInt16($bytes, 20) -eq 0x5210) -and
            ($bytes[106] -ge 1) -and ($bytes[106] -le 3)) {
            for ($i = 180; $i -lt 192; $i++) {
                if ($bytes[$i] -ne 0) {
                    $valid = $true
                    break
                }
            }
        }
    } catch {
        $valid = $false
    }
    if (-not $valid) {
        $bad += $card
    }
}

if ($bad.Count -eq 0) {
    exit 0
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$dest = Join-Path $GameDir ("save-backup\invalid-" + $stamp)
New-Item -ItemType Directory -Force -Path $dest | Out-Null
foreach ($card in $bad) {
    Move-Item -LiteralPath $card.FullName -Destination (Join-Path $dest $card.Name) -Force
}
Write-Host ("Moved " + $bad.Count + " unfinished ID card(s) to " + $dest)
exit 0
