"""Prepare patch-only Retro Trans downloads from a pinned hardware build.

Dry-run by default. Never publishes; raw game data and temporary decoded files
stay under ignored work/vita. Existing test18 packaging remains unchanged.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'platforms/vita'), str(ROOT.parent/'retro-trans-tools')]
import build_repatch as hardware
from retro_trans import vita_repatch as vita
from retro_trans.vita_downloads import package_content

BASE = ROOT/'work/vita/decrypted_PCSG00264'
XD = ROOT/'work/xdelta3-3.1.0-x86_64.exe'
require = hardware.require


def identity(row):
    return {key: row[key] for key in ('bytes', 'sha256')}


def describe(path):
    size, digest = hardware.hash_file(path)
    return dict(bytes=size, sha256=digest)


def build(version, profile_path, hardware_dir, hardware_audit_sha, pkg, output, write=False):
    require(re.fullmatch(r'0\.\d+\.\d+', version), 'Invalid numeric release version')
    output = hardware.check_output(output)
    profile = hardware.source_profile(profile_path)
    audit_path = profile['source']/'BUILD_AUDIT.json'
    base_path = ROOT/'work/vita/decryption_audit.json'
    physical_path = hardware_dir/'BUILD_AUDIT.json'
    require(hardware.hash_file(audit_path)[1] == profile['audit_sha256'], 'Source audit pin mismatch')
    require(hardware.hash_file(base_path)[1] == hardware.BASE_AUDIT_SHA, 'Base audit pin mismatch')
    require(hardware.hash_file(physical_path)[1] == hardware_audit_sha, 'Hardware audit pin mismatch')
    current = json.loads(audit_path.read_text(encoding='utf-8'))
    original = json.loads(base_path.read_text(encoding='utf-8'))
    physical = json.loads(physical_path.read_text(encoding='utf-8'))
    require(current['build'] == 'vita-english-'+version, 'Source build version differs')
    require(current['title_id'] == original['title_id'] == physical['title_id'] == 'PCSG00264'
            and current['app_version'] == original['app_version'] == physical['app_version'] == '01.00',
            'Wrong game/edition')
    require(physical['source_zip_sha256'] == profile['zip_sha256']
            and physical['source_audit_sha256'] == profile['audit_sha256'], 'Hardware source differs')
    require(describe(profile['source']/profile['zip_name']) ==
            dict(bytes=profile['zip_bytes'], sha256=profile['zip_sha256']), 'Source ZIP pin mismatch')
    require(len(current['files']) == 589, 'Incomplete source inventory')
    selected = hardware.select_files(current['files'], original['files'])
    require(len(selected) == profile['game_files'], 'Unexpected hardware selection')
    require(set(physical['files']) == set(selected) | {'self_auth.bin'}, 'Hardware inventory differs')
    for name in selected:
        require(identity(current['files'][name]) == identity(physical['files'][name]), 'Target mismatch: '+name)
        require(describe(BASE/name) == identity(original['files'][name]), 'Original input differs: '+name)
    hardware.safe_name(physical['zip']['name'])
    archive_path = hardware_dir/physical['zip']['name']
    require(describe(archive_path) == identity(physical['zip']), 'Hardware ZIP identity mismatch')
    entries = {hardware.payload_name(n): r for n, r in physical['files'].items()}
    with zipfile.ZipFile(archive_path) as archive:
        require(set(archive.namelist()) == set(entries) | {'README-INSTALL.md', 'FILES.json'}
                and len(archive.infolist()) == len(entries)+2, 'Hardware ZIP inventory mismatch')
        for name, row in entries.items():
            with archive.open(name) as stream:
                require(hardware.hash_stream(stream) == (row['bytes'], row['sha256']), 'Hardware ZIP readback failed')
        auth = archive.read(hardware.PREFIX+'self_auth.bin')
        executable = hardware.inspect_eboot(archive.read(hardware.PREFIX+'eboot.bin'))
        clean, _ = hardware.sanitize_auth(auth, executable['authid'])
        require(clean == auth, 'Hardware auth is not sanitized')
    package = dict(describe(pkg), content_id=package_content(pkg))
    require(package['bytes'] == 2338423472 and package['sha256'] ==
            '3a13c11c0097ea8faa864c03add89cf7fb6e9c10bce352396ce105df884ac2fd',
            'Original PKG identity mismatch')
    require(XD.is_file(), 'Missing local xdelta3')
    print('Pinned current build, hardware ZIP and original package verified;', len(selected), 'deltas planned.', flush=True)
    if not write:
        print('DRY RUN PASSED. No files written.', flush=True)
        return
    output.mkdir(parents=True)
    files = []
    with zipfile.ZipFile(archive_path) as archive, tempfile.TemporaryDirectory(prefix='verify-', dir=output) as temp:
        temp = Path(temp)
        for index, name in enumerate(sorted(selected), 1):
            target, decoded = temp/'target.bin', temp/'decoded.bin'
            with archive.open(hardware.PREFIX+name) as src, target.open('xb') as dest:
                shutil.copyfileobj(src, dest)
            expected = identity(selected[name])
            require(describe(target) == expected, 'Target readback differs')
            patch_name = 'VITA-PCSG00264-{}-{:03d}.xdelta'.format(version, index)
            delta = output/patch_name
            subprocess.run([str(XD), '-e', '-s', str(BASE/name), str(target), str(delta)], check=True)
            subprocess.run([str(XD), '-d', '-s', str(BASE/name), str(delta), str(decoded)], check=True)
            require(describe(decoded) == expected, 'Complete delta round trip failed')
            require(describe(BASE/name) == identity(original['files'][name]), 'Original input changed')
            files.append(dict(path=name, source=identity(original['files'][name]), target=expected,
                              patch=dict(name=patch_name, **describe(delta))))
            target.unlink(); decoded.unlink()
            print('Verified Vita delta:', index, '/', len(selected), name, flush=True)
    data = vita.validate(dict(schema=vita.SCHEMA, title_id='PCSG00264', app_version='01.00',
        name='SRW Z3 Jigoku-hen - Physical Vita rePatch', build=version, files=files,
        package=package, minimum_app_version='0.5.16',
        auth=dict(hex=auth.hex(), sha256=hashlib.sha256(auth).hexdigest())))
    (output/vita.MANIFEST).write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')
    zip_path = output/('SRW-Z3-v'+version+vita.ZIP_SUFFIX)
    with zipfile.ZipFile(zip_path, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name in [vita.MANIFEST]+[row['patch']['name'] for row in files]:
            archive.write(output/name, name)
    with vita.archive_description(zip_path, data):
        pass
    report = dict(version=version, hardware_audit_sha256=hardware_audit_sha,
                  source_audit_sha256=profile['audit_sha256'], all_delta_roundtrips_verified=True,
                  deltas=len(files), profile=describe(output/vita.MANIFEST), archive=describe(zip_path),
                  runtime_tested=False, publish_only=[vita.MANIFEST, zip_path.name])
    (output/'PATCH_AUDIT.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print('Verified patch-only ZIP:', zip_path, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', required=True)
    parser.add_argument('--source-profile', type=Path, required=True)
    parser.add_argument('--hardware', type=Path, required=True)
    parser.add_argument('--hardware-audit-sha256', required=True)
    parser.add_argument('--pkg', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    build(args.version, args.source_profile, args.hardware, args.hardware_audit_sha256,
          args.pkg, args.output, args.write)
