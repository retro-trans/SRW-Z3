"""Build local from-original test18 deltas for both Vita targets; dry-run default."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'platforms/vita'))
import build_repatch as hardware
from apply_vita_release import matches, safe, sha

BASE = ROOT/'work/vita/decrypted_PCSG00264'
PROFILE = ROOT/'platforms/vita/profiles/repatch-test18.json'
HARDWARE = ROOT/'work/vita/english_repatch_test18_20261009'
HARDWARE_AUDIT_SHA = 'b219a2d4ff973cfbacd6eaf8eff5a176da062ba025dd2cd39796a0959b3e6f49'
XD = ROOT/'work/xdelta3-3.1.0-x86_64.exe'
require = hardware.require


def identity(row):
    return {k: row[k] for k in ('bytes', 'sha256')}


def bundle(path, roots):
    entries = {}
    for prefix, root in roots:
        for source in sorted(root.rglob('*')):
            if not source.is_file() or '__pycache__' in source.parts:
                continue
            name = prefix + source.relative_to(root).as_posix()
            hardware.safe_name(name)
            require(name not in entries, 'Duplicate package entry')
            entries[name] = (source, identity(dict(bytes=source.stat().st_size, sha256=sha(source))))
    with zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, (source, _) in entries.items():
            archive.write(source, name)
    with zipfile.ZipFile(path) as archive:
        require(len(archive.infolist()) == len(entries), 'Wrong package inventory')
        for name, (_, row) in entries.items():
            with archive.open(name) as stream:
                size, digest = hardware.hash_stream(stream)
            require((size, digest) == (row['bytes'], row['sha256']), 'Package read-back failed')
    return dict(name=path.name, bytes=path.stat().st_size, sha256=sha(path), entries=len(entries))


def build(output, write=False):
    output = hardware.check_output(output)
    profile = hardware.source_profile(PROFILE)
    audit_path = profile['source']/'BUILD_AUDIT.json'
    base_path = ROOT/'work/vita/decryption_audit.json'
    require(sha(audit_path) == profile['audit_sha256'], 'Source audit pin mismatch')
    require(sha(base_path) == hardware.BASE_AUDIT_SHA, 'Base audit pin mismatch')
    require(sha(HARDWARE/'BUILD_AUDIT.json') == HARDWARE_AUDIT_SHA, 'Hardware audit pin mismatch')
    current = json.loads(audit_path.read_text(encoding='utf-8'))
    original = json.loads(base_path.read_text(encoding='utf-8'))
    physical = json.loads((HARDWARE/'BUILD_AUDIT.json').read_text(encoding='utf-8'))
    require(current['title_id'] == original['title_id'] == physical['title_id'] == 'PCSG00264'
            and current['app_version'] == original['app_version'] == physical['app_version'] == '01.00',
            'Wrong game/edition')
    require(physical['source_zip_sha256'] == profile['zip_sha256'], 'Hardware source differs')
    source_zip = profile['source']/profile['zip_name']
    require(matches(source_zip, dict(bytes=profile['zip_bytes'], sha256=profile['zip_sha256'])),
            'Source ZIP pin mismatch')
    require(set(current['files']) == set(original['files']) and len(current['files']) == 589,
            'Incomplete source inventory')
    for name, row in original['files'].items():
        hardware.safe_name(name)
        require(matches(safe(BASE, name), row), 'Wrong original file: '+name)
    selected = hardware.select_files(current['files'], original['files'])
    require(len(selected) == profile['game_files'] == 153, 'Unexpected hardware selection')
    require(set(physical['files']) == set(selected) | {'self_auth.bin'}, 'Hardware inventory differs')
    for name in selected:
        require(identity(current['files'][name]) == identity(physical['files'][name]),
                'Hardware target mismatch: '+name)
    records = {}
    for name, target in current['files'].items():
        records[name] = dict(source=identity(original['files'][name]), target=identity(target))
    changed = [n for n, r in records.items() if r['source'] != r['target']]
    require(len(changed) == 158, 'Unexpected Vita3K delta count')
    require(XD.is_file(), 'Missing local xdelta3')
    with zipfile.ZipFile(source_zip) as source:
        require(len(source.infolist()) == 589 and
                set(source.namelist()) == {'PCSG00264/'+n for n in records}, 'Source ZIP inventory mismatch')
        executable = hardware.inspect_eboot(source.read('PCSG00264/eboot.bin'))
    print('Verified original input and pinned targets: 158 Vita3K / 153 hardware deltas.', flush=True)
    print('Auth, raw game files, licenses and saves are excluded from patch downloads.', flush=True)
    if not write:
        print('DRY RUN PASSED: no output written.', flush=True)
        return
    output.mkdir(parents=True)
    emulator, console = output/'Vita3K', output/'PhysicalVita'
    emulator.mkdir(); console.mkdir()
    with zipfile.ZipFile(source_zip) as source, tempfile.TemporaryDirectory(prefix='delta-verify-', dir=output) as temp:
        temp = Path(temp)
        for index, name in enumerate(changed, 1):
            old, new, check = safe(BASE, name), temp/'target.bin', temp/'decoded.bin'
            with source.open('PCSG00264/'+name) as stream, new.open('xb') as dest:
                shutil.copyfileobj(stream, dest)
            require(matches(new, records[name]['target']), 'Target read mismatch')
            delta_name = 'patches/'+name+'.xdelta'
            delta = safe(emulator, delta_name); delta.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([str(XD), '-e', '-s', str(old), str(new), str(delta)], check=True)
            subprocess.run([str(XD), '-d', '-s', str(old), str(delta), str(check)], check=True)
            require(matches(check, records[name]['target']), 'Delta round-trip mismatch')
            records[name]['patch'] = dict(name=delta_name, bytes=delta.stat().st_size, sha256=sha(delta))
            if name in selected:
                dest = safe(console, delta_name); dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(delta, dest)
                require(matches(dest, records[name]['patch']), 'Hardware delta copy mismatch')
            new.unlink(); check.unlink()
            print('Verified delta:', index, '/', len(changed), name, flush=True)
    for name, record in records.items():
        require(matches(safe(BASE, name), record['source']), 'Original input changed')
    common = dict(schema=1, title_id='PCSG00264', app_version='01.00',
                  source_label='Original PFS-decrypted PCSG00264 v01.00',
                  target_label='English test18 (2026-10-09)', target_version='test18',
                  shared_content=current['shared_content'], runtime_tested=False)
    manifests = [
        (emulator, dict(common, files=records, output_zip_name='SRW-Z3-Vita3K-test18-install.zip')),
        (console, dict(common, kind='vita-hardware-repatch-deltas',
                       expected_file_count=153, files={n: records[n] for n in selected},
                       program_authority_id=executable['authid'], physical_vita_tested=False,
                       self_auth_included=False,
                       output_zip_name='SRW-Z3-Vita-rePatch-test18-hardware-test.zip'))]
    for root, manifest in manifests:
        (root/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
        shutil.copyfile(ROOT/'platforms/vita/DELTAS_TEST18.md', root/'README.md')
        shutil.copyfile(ROOT/'tools/apply_vita_release.py', root/'apply_vita_release.py')
    shutil.copyfile(ROOT/'tools/apply_vita_hardware.py', console/'apply_vita_hardware.py')
    shutil.copyfile(ROOT/'platforms/vita/repatch_auth.py', console/'repatch_auth.py')
    results = [bundle(output/'SRW-Z3-Vita3K-test18-from-original.zip', [('', emulator)]),
               bundle(output/'SRW-Z3-Vita-Hardware-test18-from-original.zip', [('', console)]),
               bundle(output/'SRW-Z3-Vita-test18-Both-xdelta.zip', [('Vita3K/', emulator), ('PhysicalVita/', console)])]
    report = dict(schema=1, target='test18', shared_content=current['shared_content'],
                  source_zip_sha256=profile['zip_sha256'], vita3k_deltas=158, hardware_deltas=153,
                  all_delta_roundtrips_verified=True, no_auth_or_raw_game_files=True, outputs=results)
    (output/'PATCH_AUDIT.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    (output/'SHA256SUMS.txt').write_text(''.join(r['sha256']+'  '+r['name']+'\n' for r in results), encoding='ascii')
    shutil.copyfile(ROOT/'platforms/vita/DELTAS_TEST18.md', output/'README.md')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    build(args.output, args.write)
