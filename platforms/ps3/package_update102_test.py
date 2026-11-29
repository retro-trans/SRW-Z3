"""Package the locally tested 0.9.9 candidate; dry-run first, no publishing."""
import argparse
import json
from pathlib import Path
import shutil
import zipfile

import build_dual_0614 as b

ROOT=b.ROOT
OUT=ROOT/'work/output/ps3-0.9.9-update102-test1'
PATCH='SRW-Z3-PS3-English-0.9.9-update1.02-test1-from-original.xdelta'
NAME='SRW-Z3-PS3-English-0.9.9-update1.02-test1.zip'

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--write',action='store_true');args=ap.parse_args()
    audit=json.loads((OUT/'BUILD_AUDIT.json').read_text())
    assert audit['rpcs3_tested'] and audit['xdelta_roundtrip_verified']
    assert b.c.digest(OUT/PATCH)==audit['patch']['sha256']
    assert b.c.digest(OUT/audit['image']['name'])==audit['image']['sha256']
    target=OUT/'bundle';archive=OUT/NAME
    assert not target.exists() and not archive.exists()
    print('Verified local package plan: one original-ISO patch, Windows decoder, guarded apply script, README and hashes.')
    print('Version 0.9.9 / application 1.02. Clean-install RPCS3 test only; physical PS3 untested.')
    if not args.write:print('DRY RUN: no writes');return
    target.mkdir()
    shutil.copy2(OUT/PATCH,target/PATCH);shutil.copy2(b.XDELTA,target/'xdelta3.exe')
    metadata=dict(version='0.9.9',application_version='01.02',variant='test1',source_sha256=b.ORIGINAL_SHA,
                  source_bytes=4431872000,target_sha256=audit['image']['sha256'],target_bytes=audit['image']['bytes'],
                  target_name=audit['image']['name'],patch_name=PATCH,patch_sha256=audit['patch']['sha256'],
                  rpcs3_result=audit['rpcs3_result'],hardware_tested=False)
    (target/'patch.json').write_text(json.dumps(metadata,indent=2)+'\n')
    (target/'Apply-Patch.ps1').write_text('''param([Parameter(Mandatory=$true)][string]$SourceISO, [string]$OutputDirectory = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
$meta = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'patch.json') -Raw | ConvertFrom-Json
$sourceFile = Get-Item -LiteralPath $SourceISO
if ($sourceFile.Length -ne $meta.source_bytes) { throw 'Wrong original ISO size. Use the pristine Japanese disc.' }
if ((Get-FileHash -LiteralPath $sourceFile.FullName -Algorithm SHA256).Hash -ne $meta.source_sha256) { throw 'Original ISO SHA-256 mismatch.' }
$patchFile = Join-Path $PSScriptRoot $meta.patch_name
if ((Get-FileHash -LiteralPath $patchFile -Algorithm SHA256).Hash -ne $meta.patch_sha256) { throw 'Patch SHA-256 mismatch.' }
$destination = (Get-Item -LiteralPath $OutputDirectory).FullName
$targetFile = Join-Path $destination $meta.target_name
if (Test-Path -LiteralPath $targetFile) { throw 'Output ISO already exists; choose another output directory.' }
& (Join-Path $PSScriptRoot 'xdelta3.exe') -d -s $sourceFile.FullName $patchFile $targetFile
if ($LASTEXITCODE -ne 0) { throw 'Patch decoding failed. Any partial output is not a usable ISO.' }
if ((Get-FileHash -LiteralPath $targetFile -Algorithm SHA256).Hash -ne $meta.target_sha256) { throw 'Output SHA-256 mismatch; do not use this ISO.' }
Write-Output ('Verified English 0.9.9 + application 1.02 ISO: ' + $targetFile)
''',encoding='utf-8')
    (target/'README.txt').write_text(f'''SRW Z3 Jigoku-hen PS3 — English 0.9.9 / application 1.02 — local test1

This single xdelta transforms the pristine Japanese BLJS10256 ISO into an
English disc incorporating official application 1.02. No separate 1.02 PKG
installation is required for the intended clean-install setup.

Input: pristine original Japanese ISO, 4,431,872,000 bytes.
SHA-256: {b.ORIGINAL_SHA}

Extract this ZIP. Apply the included xdelta with Retro Trans / an xdelta3
patcher, or run in PowerShell:
  .\\Apply-Patch.ps1 -SourceISO 'E:\\path\\original.iso'
The optional -OutputDirectory must name an existing directory.
The script verifies the original, patch and resulting ISO and refuses overwrite.

Output: {audit['image']['name']}
Bytes: {audit['image']['bytes']}
SHA-256: {audit['image']['sha256']}

Scope: clean installation without existing game/update data. Existing-user
migration is not validated. Do not install a separate official update over this
test; that can override translated files. Preserve existing saves/trophies.

RPCS3 result: {audit['rpcs3_result']}
All 554 files verified in both ISO directory trees; full xdelta round trip
matches the built ISO. Physical PS3/CFW compatibility and the reported hardware
trophy-install hang remain unverified. This is a local test, not a public release.

Changes: official 1.02 executable/gameplay/stage data, relocated English hooks,
ported menus/library/voice resources, reviewed update-specific dialogue/library
corrections, and version 0.9.9 title footer. English base is frozen 0.9.7;
unrelated pending workspace translations are not included.
''',encoding='utf-8')
    sums=''.join(b.c.digest(p)+'  '+p.name+'\n' for p in sorted(target.iterdir()))
    (target/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(target.iterdir()):z.write(p,p.name)
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    print('VERIFIED BUNDLE',archive,b.c.digest(archive))

if __name__=='__main__':main()
