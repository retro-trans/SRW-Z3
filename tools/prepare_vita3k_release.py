"""Package a pinned Vita3K build as small component deltas.

Dry-run by default. No upload, license distribution or game installation.
Use the sibling Retro Trans Python environment (with cryptography installed).
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'retro-trans-tools'))
from retro_trans import vita_translation as vita, vita_pfs as pfs

BASE = ROOT / 'work/vita/decrypted_PCSG00264'
SOURCE = ROOT / 'work/vita/english_0.9.2_20261015'
ZIP = SOURCE / 'SRW-Z3-Vita-English-0.9.2-local.zip'
PKG = Path('E:/SRWZ3/iso/SRW Z3.1 Vita.pkg')
XD = ROOT / 'work/xdelta3-3.1.0-x86_64.exe'
VERSION = '0.9.2'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(row):
    return {key: row[key] for key in ('bytes', 'sha256')}


def stream_identity(stream):
    digest, size = hashlib.sha256(), 0
    for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b''):
        digest.update(chunk)
        size += len(chunk)
    return dict(bytes=size, sha256=digest.hexdigest())


def describe(path):
    with path.open('rb') as stream:
        return stream_identity(stream)


def build(output, write=False, source_profile=None):
    # Retain the original reproducible 0.9.2 invocation; newer releases must
    # supply explicit pins, never infer a target from whichever files exist.
    config = dict(version=VERSION, source=str(SOURCE), zip_name=ZIP.name,
                  audit_sha256='5f6dc5b38d6f421aaa5fd28f952ee886b712d0e1e98910cebdbe0b1f99ffeebc',
                  zip_bytes=1872511011,
                  zip_sha256='3924d4ea7f9abd3a05938bde0463e1771dd30b81999b3d388e4eb931caeecf74',
                  components=160)
    if source_profile is not None:
        candidate = json.loads(source_profile.read_text(encoding='utf-8'))
        require(set(candidate) == set(config), 'Incomplete or unknown source profile fields')
        config = candidate
    version = config['version']
    require(isinstance(version, str) and re.fullmatch(r'0\.\d+\.\d+', version), 'Invalid build version')
    for field in ('audit_sha256', 'zip_sha256'):
        require(isinstance(config[field], str) and re.fullmatch(r'[0-9a-f]{64}', config[field]),
                'Invalid source hash pin')
    require(type(config['zip_bytes']) is int and config['zip_bytes'] > 0, 'Invalid ZIP size pin')
    source = Path(config['source']).resolve()
    require(source.is_relative_to((ROOT/'work/vita').resolve()), 'Source must be below work/vita')
    require(isinstance(config['zip_name'], str) and
            re.fullmatch(r'[A-Za-z0-9_.-]+\.zip', config['zip_name']), 'Unsafe source ZIP name')
    require(type(config['components']) is int and 0 < config['components'] <= 589, 'Invalid component count')
    archive_path = source/config['zip_name']
    output = output.resolve()
    require(output.is_relative_to((ROOT/'work/vita').resolve()) and
            output != (ROOT/'work/vita').resolve() and not output.exists(),
            'Choose a NEW output directory below work/vita')
    audit = source/'BUILD_AUDIT.json'
    base_audit = ROOT/'work/vita/decryption_audit.json'
    require(describe(audit)['sha256'] == config['audit_sha256'], 'Target audit changed')
    require(describe(base_audit)['sha256'] == 'c124078bc65a6a5e92d747290b3a5979aab6117b0ad6be3bc112b0be25cb2392', 'Original audit changed')
    require(describe(archive_path) == dict(bytes=config['zip_bytes'], sha256=config['zip_sha256']), 'Target ZIP changed')
    package = describe(PKG)
    require(package == dict(bytes=2338423472, sha256='3a13c11c0097ea8faa864c03add89cf7fb6e9c10bce352396ce105df884ac2fd'), 'Original PKG changed')
    current = json.loads(audit.read_text(encoding='utf-8'))
    original = json.loads(base_audit.read_text(encoding='utf-8'))
    require(current['build'] == 'vita-english-'+version and
            current['title_id'] == original['title_id'] == 'PCSG00264' and
            current['app_version'] == original['app_version'] == '01.00', 'Wrong build or edition')
    targets, sources = current['files'], original['files']
    require(set(targets) == set(sources) and len(sources) == 589, 'Incomplete inventory')
    parsed = pfs.read_pkg(PKG, pfs.constants())
    header = pfs.small_member(PKG, parsed, 'sce_pfs/files.db')
    require(header[:16] == b'SCENGPFS\x05\x00\x00\x00\x01\x00\x00\x00', 'Unsupported PFS format')
    selected = [name for name in sorted(sources) if identity(sources[name]) != identity(targets[name])]
    require(len(selected) == config['components'], 'Unexpected component count')
    with zipfile.ZipFile(archive_path) as archive:
        members = [item.filename for item in archive.infolist() if not item.is_dir()]
        require(len(members) == 589 and set(members) == {'PCSG00264/'+n for n in sources}, 'ZIP inventory mismatch')
        for name in sorted(sources):
            vita.game_path(name)
            require(describe(BASE/name) == identity(sources[name]), 'Original differs: '+name)
            with archive.open('PCSG00264/'+name) as stream:
                require(stream_identity(stream) == identity(targets[name]), 'ZIP target differs: '+name)
    print('Verified all 589 source/target files;', len(selected), 'deltas planned; PFS v5 / PKG key2.', flush=True)
    if not write:
        print('DRY RUN PASSED; no files written.', flush=True)
        return
    output.mkdir(parents=True)
    files = []
    with zipfile.ZipFile(archive_path) as archive, tempfile.TemporaryDirectory(prefix='roundtrip-', dir=output) as temporary:
        temporary = Path(temporary)
        for index, name in enumerate(selected, 1):
            target, decoded = temporary/'target', temporary/'decoded'
            with archive.open('PCSG00264/'+name) as src, target.open('xb') as dst:
                shutil.copyfileobj(src, dst)
            patch = output/('VITA3K-{:03d}.xdelta'.format(index))
            subprocess.run([str(XD), '-e', '-s', str(BASE/name), str(target), str(patch)], check=True)
            subprocess.run([str(XD), '-d', '-s', str(BASE/name), str(patch), str(decoded)], check=True)
            require(describe(decoded) == identity(targets[name]), 'Roundtrip failed: '+name)
            require(describe(BASE/name) == identity(sources[name]), 'Source changed: '+name)
            files.append(dict(path=name, source=identity(sources[name]), target=identity(targets[name]),
                              patch=dict(name=patch.name, **describe(patch))))
            target.unlink()
            decoded.unlink()
            print('Verified delta', index, '/', len(selected), name, flush=True)
    profile = dict(schema=vita.SCHEMA, name='SRW Z3 Jigoku-hen - Vita3K', build=version,
                   title_id='PCSG00264', content_id=parsed['content_id'], target='Vita3K',
                   minimum_app_version='0.5.17', engine='pfs-v5-pkg-key2', package=package,
                   source_files=[dict(path=n, **identity(sources[n])) for n in sorted(sources)],
                   files=files, extras=[])
    raw = (json.dumps(profile, separators=(',', ':'))+'\n').encode('utf-8')
    vita.read_description(raw)
    (output/vita.MANIFEST).write_bytes(raw)
    bundle = output/('SRW-Z3-v'+version+'-Vita-PKG-patches.zip')
    with zipfile.ZipFile(bundle, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name in [vita.MANIFEST]+[r['patch']['name'] for r in files]:
            archive.write(output/name, name)
    with vita.archive_description(bundle) as (checked, _):
        require(checked == profile, 'Archive profile mismatch')
    report = dict(build=version, source_audit=describe(audit), original_audit=describe(base_audit),
                  source_zip=describe(archive_path), verified_source_and_target_files=589,
                  verified_delta_roundtrips=len(files), profile=describe(output/vita.MANIFEST),
                  archive=describe(bundle), gameplay_tested=False,
                  publish_only=[vita.MANIFEST, bundle.name])
    (output/'PATCH_AUDIT.json').write_text(json.dumps(report, indent=2)+'\n')
    print('Verified Vita3K patch-only bundle:', bundle, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--source-profile', type=Path)
    args = parser.parse_args()
    build(args.output, args.write, args.source_profile)
