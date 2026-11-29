"""Prepare authorized 0.9.9 prerelease assets; dry-run by default. No network writes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'work/output/ps3-0.9.9-update102-test1'
OUT = ROOT / 'work/output/release-0.9.9'

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    audit = json.loads((SOURCE / 'BUILD_AUDIT.json').read_text())
    assert audit['rpcs3_tested'] and audit['xdelta_roundtrip_verified']
    assert digest(SOURCE / audit['patch']['name']) == audit['patch']['sha256']
    assert digest(SOURCE / audit['package']['name']) == audit['package']['sha256']
    assert not OUT.exists()
    print('Plan: publish existing test1 payload as 0.9.9 prerelease; rebuild ZIP documentation only.')
    print('Assets: standalone xdelta, installer ZIP, BUILD-MANIFEST.json, VALIDATION.json, SHA256SUMS.txt.')
    print('No ISO, official PKG, raw executable, or runtime log will be uploaded.')
    if not args.write:
        print('DRY RUN: no writes')
        return
    OUT.mkdir()
    patch = audit['patch']
    shutil.copy2(SOURCE / patch['name'], OUT / patch['name'])
    archive = OUT / 'SRW-Z3-v0.9.9-PS3-update1.02-test1.zip'
    with zipfile.ZipFile(SOURCE / audit['package']['name']) as src, zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as dst:
        assert src.testzip() is None
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == 'README.txt':
                data = data.decode('utf-8').replace('local test1', 'prerelease test1').replace('This is a local test, not a public release.', 'This test1 candidate is published as the 0.9.9 prerelease.').encode('utf-8')
            if info.filename != 'SHA256SUMS.txt':
                dst.writestr(info.filename, data)
        sums = ''.join(hashlib.sha256(dst.read(n)).hexdigest() + '  ' + n + '\n' for n in sorted(dst.namelist()))
        dst.writestr('SHA256SUMS.txt', sums)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert hashlib.sha256(z.read(patch['name'])).hexdigest() == patch['sha256']
    validation = dict(schema=1, version='0.9.9', application_version='01.02', variant='test1', prerelease=True,
                      rpcs3_result=audit['rpcs3_result'], hardware_tested=False, xdelta_roundtrip_verified=True,
                      files_verified_each_tree=554, install_assumption='clean-no-installed-update',
                      tester_report='Existing translation works without separately installed official 1.02; combined build not confirmed on physical PS3.')
    (OUT / 'VALIDATION.json').write_text(json.dumps(validation, indent=2) + '\n')
    manifest = dict(game_id='srw-z3-jigoku-ps3', game_name='Super Robot Taisen Z3: Jigoku-hen (PS3)',
                    platform='PS3', version='0.9.9', application_version='01.02', schema_version=1, prerelease=True,
                    patches=[dict(patch=patch['name'], edition='jp-bljs10256', language='en', source_version='original',
                                  source_format='iso', target_format='iso', source_sha256=audit['source_sha256'],
                                  source_bytes=4431872000, target_sha256=audit['image']['sha256'], target_bytes=audit['image']['bytes'],
                                  patch_sha256=patch['sha256'], patch_bytes=patch['bytes'])],
                    package_ids=[dict(platform='PS3', kind='title-id', id='BLJS10256')])
    (OUT / 'BUILD-MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('PREPARED', archive.name, digest(archive))

if __name__ == '__main__':
    main()
