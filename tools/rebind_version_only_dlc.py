"""Carry verified DLC bytes into a footer-only PS3 derivative; dry-run first."""
import argparse
import json
from pathlib import Path
import shutil
from build_version_only import identity


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base', type=Path, required=True)
    ap.add_argument('--build', type=Path, required=True)
    ap.add_argument('--package', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args()
    assert not args.output.exists() and args.output.parent.is_dir()
    old = json.loads((args.base / 'build_manifest.json').read_text())
    new = json.loads((args.build / 'build_manifest.json').read_text())
    source = args.package / 'dlc_manifest.json'
    data = json.loads(source.read_text())
    oldhash = identity(args.base / 'build_manifest.json')['sha256']
    assert data['private_local_only'] and data['version'] == old['version']
    assert data['game_manifest_sha256'] == oldhash
    assert new['version_only_derivative']['base_manifest_sha256'] == oldhash
    assert data['shared_content'] == old['shared_content'] == new['shared_content']
    assert set(old['files']) == set(new['files'])
    assert [n for n in old['files'] if old['files'][n] != new['files'][n]] == ['EFFPS3.CPK']
    for name, record in new['files'].items():
        assert identity(args.build / name) == record, name
    files = []
    for row in data['packages']:
        path = Path('NPJB00520/USRDIR/DLC') / (row['stage'] + '.EDAT')
        assert identity(args.package / path)['sha256'] == row['edat_sha256']
        files.append(path)
    assert len(files) == 29
    print('Checked 29 unchanged DLC payloads and footer-only base; new binding: ' + new['version'], flush=True)
    if not args.write:
        print('Dry run: no files written.'); return
    args.output.mkdir()
    for path in files:
        dest = args.output / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.package / path, dest)
        assert identity(dest) == identity(args.package / path)
    data.update(version=new['version'], game_manifest_sha256=identity(args.build / 'build_manifest.json')['sha256'],
        unchanged_dlc_from=dict(version=old['version'], manifest_sha256=identity(source)['sha256']))
    (args.output / 'dlc_manifest.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    print('DLC carried forward byte-identically; no license files copied.', flush=True)


if __name__ == '__main__':
    main()
