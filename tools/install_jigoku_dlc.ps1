param(
    [Parameter(Mandatory=$true)][string]$Package,
    [switch]$Write
)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$packageRoot = (Resolve-Path -LiteralPath $Package).Path
$dlcRoot = 'E:\RPCS3\dev_hdd0\game\NPJB00520'
$licenseRoot = 'E:\RPCS3\dev_hdd0\home\00000001\exdata'
if (Get-Process rpcs3 -ErrorAction SilentlyContinue) { throw 'Close RPCS3 before installing DLC.' }

function Assert-PlainPath([string]$Path) {
    $cursor = $Path
    while ($cursor) {
        if ((Test-Path -LiteralPath $cursor) -and
            ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Refusing linked path: $cursor"
        }
        $parent = Split-Path -Parent $cursor
        if ($parent -eq $cursor) { break }
        $cursor = $parent
    }
}
function Save-Hashes {
    $result = @{}
    foreach ($userDir in Get-ChildItem -LiteralPath 'E:\RPCS3\dev_hdd0\home' -Directory) {
        $saves = Join-Path $userDir.FullName 'savedata'
        if (Test-Path -LiteralPath $saves) {
            foreach ($file in Get-ChildItem -LiteralPath $saves -File -Recurse) {
                $result[$file.FullName] = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
            }
        }
    }
    return $result
}
Assert-PlainPath $packageRoot
Assert-PlainPath $dlcRoot
Assert-PlainPath $licenseRoot
$manifest = Get-Content -LiteralPath (Join-Path $packageRoot 'dlc_manifest.json') -Raw | ConvertFrom-Json
$game = Get-Content -LiteralPath (Join-Path $projectRoot 'game\build_manifest.json') -Raw | ConvertFrom-Json
if ($manifest.schema -ne 1 -or !$manifest.private_local_only -or $manifest.packages.Count -ne 29) {
    throw 'Not a complete private Jigoku DLC package.'
}
if ($game.version -ne $manifest.version -or $game.derived_from_manifest_sha256 -ne $manifest.game_manifest_sha256) {
    throw 'Install the exact matching hardware-wrapped game first.'
}
$targets = @()
foreach ($entry in $manifest.files.PSObject.Properties) {
    $relative = $entry.Name
    if ($relative -match '^NPJB00520/(PARAM\.SFO|ICON0\.PNG|PIC0\.PNG|PIC1\.PNG|PS3LOGO\.DAT|SND0\.AT3|USRDIR/DLC/DLC0(3(0[1-9]|1[0-9]|2[0-4]|2[7-9]|3[01]))\.EDAT)$') {
        $root = $dlcRoot
        $suffix = $relative.Substring('NPJB00520/'.Length)
    } elseif ($relative -match '^licenses/JP0700-NPJB00520_00-SRWZ3OF1DLC00(3(0[1-9]|1[0-9]|2[0-4]|2[7-9]|3[01]))\.rap$') {
        $root = $licenseRoot
        $suffix = $relative.Substring('licenses/'.Length)
        if ($entry.Value.bytes -ne 16) { throw 'Invalid license size.' }
    } else { throw "Unexpected package file: $relative" }
    $source = [IO.Path]::GetFullPath((Join-Path $packageRoot $relative))
    $target = [IO.Path]::GetFullPath((Join-Path $root $suffix))
    if (!$source.StartsWith($packageRoot + '\', [StringComparison]::OrdinalIgnoreCase) -or
        !$target.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe target.' }
    Assert-PlainPath $source
    Assert-PlainPath $target
    if ((Get-Item -LiteralPath $source).Length -ne $entry.Value.bytes -or
        (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $entry.Value.sha256) {
        throw "Package verification failed: $relative"
    }
    $before = $null
    if (Test-Path -LiteralPath $target) {
        if (!(Test-Path -LiteralPath $target -PathType Leaf)) { throw "Not a file: $target" }
        $before = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
    }
    $targets += [pscustomobject]@{ relative=$relative; source=$source; target=$target; before=$before; after=$entry.Value.sha256 }
}
if (@($targets | Where-Object { $_.relative.EndsWith('.EDAT') }).Count -ne 29 -or
    @($targets | Where-Object { $_.relative.EndsWith('.rap') }).Count -ne 29) { throw 'DLC/license coverage mismatch.' }
$saveBefore = Save-Hashes
Write-Output "Verified $($manifest.version): 29 DLC packs and 29 matching licenses; $($saveBefore.Count) save files protected."
if (!$Write) { Write-Output 'Dry run complete. No installed files changed.'; exit 0 }
$backup = Join-Path $projectRoot ('work\install_backups\dlc_' + $manifest.version + '_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
Assert-PlainPath $backup
if (Test-Path -LiteralPath $backup) { throw 'Backup already exists.' }
New-Item -ItemType Directory -Path $backup | Out-Null
foreach ($entry in $targets) {
    if ($entry.before) {
        $dest = Join-Path (Join-Path $backup 'before') $entry.relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $dest) -Force | Out-Null
        Copy-Item -LiteralPath $entry.target -Destination $dest
        if ((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash -ne $entry.before) { throw 'Backup mismatch.' }
    }
}
$changed = @()
try {
    if (Get-Process rpcs3 -ErrorAction SilentlyContinue) { throw 'RPCS3 started during preflight.' }
    foreach ($entry in $targets) {
        if ($entry.before) {
            if ((Get-FileHash -LiteralPath $entry.target -Algorithm SHA256).Hash -ne $entry.before) { throw 'Target changed during backup.' }
        } elseif (Test-Path -LiteralPath $entry.target) { throw 'Target appeared during backup.' }
        New-Item -ItemType Directory -Path (Split-Path -Parent $entry.target) -Force | Out-Null
        $changed += $entry
        Copy-Item -LiteralPath $entry.source -Destination $entry.target -Force
        if ((Get-FileHash -LiteralPath $entry.target -Algorithm SHA256).Hash -ne $entry.after) { throw 'Installed hash mismatch.' }
    }
    $saveAfter = Save-Hashes
    if ($saveBefore.Count -ne $saveAfter.Count) { throw 'Save inventory changed.' }
    foreach ($path in $saveBefore.Keys) {
        if ($saveBefore[$path] -ne $saveAfter[$path]) { throw 'Save hash changed.' }
    }
} catch {
    foreach ($entry in $changed) {
        if (Test-Path -LiteralPath $entry.target) {
            $failed = Join-Path (Join-Path $backup 'failed') $entry.relative
            New-Item -ItemType Directory -Path (Split-Path -Parent $failed) -Force | Out-Null
            # Exact file-only targets were confined and link-checked above.
            Move-Item -LiteralPath $entry.target -Destination $failed
        }
        if ($entry.before) {
            Copy-Item -LiteralPath (Join-Path (Join-Path $backup 'before') $entry.relative) -Destination $entry.target
            if ((Get-FileHash -LiteralPath $entry.target -Algorithm SHA256).Hash -ne $entry.before) { throw "Rollback failed; see $backup" }
        }
    }
    throw
}
$receipt = [ordered]@{ version=$manifest.version; package=$packageRoot; installed=(Get-Date -Format o); files=$targets; saves_unchanged=$saveBefore.Count; runtime_tested=$false }
[IO.File]::WriteAllText((Join-Path $backup 'install_receipt.json'), ($receipt | ConvertTo-Json -Depth 6))
Write-Output "Installed and hash-verified all 29 DLC packs and licenses. Saves unchanged. Receipt/backups: $backup"
