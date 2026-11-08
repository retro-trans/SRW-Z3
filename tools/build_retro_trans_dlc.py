"""Create a PATCH-ONLY Retro Trans DLC bundle from an already verified local build.

Dry-run by default. Never rebuilds game content, reads licenses, installs files,
or publishes. The private package's license folder is deliberately not visited.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--iso', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--tools-root', type=Path, default=ROOT.parent / 'retro-trans-tools')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(args.tools_root))
    from retro_trans import ps3_dlc as dlc
    from retro_trans.core import encode, decode, engine_context, sha256_file
    from retro_trans.solutions import publish_directory

    def read(path):
        return json.loads(path.read_text(encoding='utf-8'))

    def info(path):
        return {'bytes': path.stat().st_size, 'sha256': sha256_file(path)}

    for path in (args.package, args.snapshot, args.iso, args.out):
        dlc.no_links(path)
    dlc.require(not args.out.exists() and args.out.parent.is_dir(), 'Output must be new, with an existing parent.')
    package = read(args.package / 'dlc_manifest.json')
    game = read(args.snapshot / 'build_manifest.json')
    dlc.require(package['private_local_only'] and package['version'] == game['version'] and
                package['game_manifest_sha256'] == game['derived_from_manifest_sha256'] and
                package['shared_content'] == game['shared_content'], 'DLC and hardware game build do not match.')
    dlc.require(game['ui_regression_checks'] and game['platform'] == 'ps3', 'Unverified game build.')
    # ISO must be the actual hardware packager output associated with this snapshot.
    audit_path = args.snapshot.parent / 'HARDWARE_TEST_AUDIT.json'
    audit = read(audit_path)
    iso_info = info(args.iso)
    # The hardware report pins the full image; no filename/version-only trust.
    expected_iso = audit.get('image', {})
    dlc.require(audit['source_manifest_sha256'] == package['game_manifest_sha256'] and
                audit['shared_content'] == package['shared_content'], 'Hardware audit belongs to another build.')
    dlc.require(iso_info['sha256'] == expected_iso.get('sha256') and
                iso_info['bytes'] == expected_iso.get('bytes'), 'ISO does not match its hardware packaging audit.')
    base = {name: info(args.snapshot / name) for name in ('EBOOT.BIN', 'TPACKPS3.CPK')}
    for name, value in base.items():
        dlc.require(value == {k: game['files'][name][k] for k in ('bytes', 'sha256')}, 'Snapshot asset changed: ' + name)
        native_name = name if name == 'EBOOT.BIN' else 'DATA/TABATA/' + name
        dlc.require(value == {k: audit['files']['/PS3_GAME/USRDIR/' + native_name][k] for k in ('bytes', 'sha256')},
                    'Snapshot and ISO assets differ: ' + name)
    data = {'schema': dlc.SCHEMA, 'game_id': 'srw-z3-jigoku-ps3',
            'name': 'SRW Z3 Jigoku-hen PS3 DLC', 'version': package['version'],
            'disc_id': 'BLJS10256', 'dlc_title_id': 'NPJB00520',
            'base': {'version': game['version'], 'iso': iso_info, 'files': base}, 'packs': []}
    paths = []
    for row in package['packages']:
        name = row['stage'] + '.EDAT'
        source = ROOT / 'work/dlc/jigoku' / row['content_id'] / 'USRDIR/DLC' / name
        target = args.package / 'NPJB00520/USRDIR/DLC' / name
        dlc.no_links(source); dlc.no_links(target)
        source_info, target_info = info(source), info(target)
        dlc.require(source_info['sha256'] == row['source_edat_sha256'] and
                    target_info['sha256'] == row['edat_sha256'], 'DLC package/source changed: ' + name)
        dlc.require(dlc.edat_header(source, row['content_id']) == dlc.edat_header(target, row['content_id']),
                    'DLC content/license header changed.')
        paths.append((source, target))
        data['packs'].append({'file': name, 'content_id': row['content_id'], 'source': source_info,
                              'target': target_info, 'patch': {'name': row['stage'] + '.xdelta',
                                                             'bytes': 1, 'sha256': '0' * 64}})
    dlc.validate(data)
    print('Verified {} packs against base {}. Output: {}'.format(len(paths), game['version'], args.out), flush=True)
    print('Only profile, deltas and validation/checksums; no licenses or complete game files.', flush=True)
    if not args.write:
        print('Dry run complete. No files written.'); return
    with tempfile.TemporaryDirectory(prefix='dlc-release-', dir=str(args.out.parent)) as tmp:
        stage = Path(tmp); ready = stage / 'ready'; ready.mkdir()
        with engine_context() as engine:
            for row, (source, target) in zip(data['packs'], paths):
                delta = stage / row['patch']['name']
                encode(engine, source, target, delta)
                row['patch'].update(info(delta))
                decoded = stage / 'roundtrip.edat'
                decode(engine, source, delta, decoded, row['target']['bytes'])
                dlc.require(info(decoded) == row['target'], 'DLC roundtrip mismatch.')
                decoded.unlink()
                dlc.require(info(source) == row['source'] and info(target) == row['target'], 'Build input changed.')
                print('PASS ' + row['file'] + ' full decode roundtrip', flush=True)
        dlc.validate(data)
        raw = (json.dumps(data, indent=2) + '\n').encode('utf-8')
        (ready / dlc.PROFILE).write_bytes(raw)
        zip_path = ready / ('SRW-Z3-v' + data['version'] + dlc.SUFFIX)
        with zipfile.ZipFile(zip_path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(dlc.PROFILE, raw)
            for row in data['packs']:
                archive.write(stage / row['patch']['name'], row['patch']['name'])
        archive, _ = dlc.open_bundle(zip_path, raw); archive.close()
        proof = {'schema': 1, 'profile_sha256': hashlib.sha256(raw).hexdigest(),
                 'roundtrips': len(paths), 'all_passed': True, 'installed': False,
                 'hardware_gameplay_verified': False, 'public_downloads_verified': False}
        (ready / 'DLC-VALIDATION.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
        lines = [sha256_file(p) + '  ' + p.name for p in sorted(ready.iterdir())]
        (ready / 'DLC-SHA256SUMS.txt').write_text('\n'.join(lines) + '\n', encoding='ascii')
        publish_directory(ready, args.out)
    print('Created private local test bundle. Not published or installed: ' + str(args.out))


if __name__ == '__main__':
    main()
