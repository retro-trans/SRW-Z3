"""Prepare reviewed local Retro Trans rePatch metadata/deltas, never publish.

Uses verified test18 outputs only. Sanitized auth is read from the existing
local rePatch ZIP, never from a raw dump, and is not committed to either repo.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT.parent / 'retro-trans-tools'
sys.path.insert(0, str(TOOLS))
from retro_trans import vita_repatch as vita

PACKAGE = ROOT/'work/vita/test18_xdelta_20261009/PhysicalVita'
HARDWARE = ROOT/'work/vita/english_repatch_test18_20261009'
AUDIT_SHA = 'b219a2d4ff973cfbacd6eaf8eff5a176da062ba025dd2cd39796a0959b3e6f49'


def prepare(output, write=False):
    output = Path(output).resolve()
    vita.require((ROOT/'work/vita').resolve() in output.parents and not output.exists(),
                 'Choose a NEW local work/vita output directory.')
    audit_path = HARDWARE/'BUILD_AUDIT.json'
    vita.require(vita.sha256_file(audit_path) == AUDIT_SHA, 'Hardware audit pin mismatch.')
    audit = json.loads(audit_path.read_text(encoding='utf-8'))
    manifest = json.loads((PACKAGE/'manifest.json').read_text(encoding='utf-8'))
    archive = HARDWARE/'SRW-Z3-Vita-rePatch-test18-hardware-test.zip'
    vita.require(vita.sha256_file(archive) == '2827ae3c1e8173d2046892763d2d40847d16bcdc354a1279f5b1029a61f60afa',
                 'Hardware ZIP pin mismatch.')
    with zipfile.ZipFile(archive) as z:
        auth = z.read('rePatch/PCSG00264/self_auth.bin')
    vita.require(hashlib.sha256(auth).hexdigest() == audit['files']['self_auth.bin']['sha256'],
                 'Sanitized auth hash mismatch.')
    files, sources = [], []
    original_path = ROOT/'work/vita/decryption_audit.json'
    vita.require(vita.sha256_file(original_path) == 'c124078bc65a6a5e92d747290b3a5979aab6117b0ad6be3bc112b0be25cb2392',
                 'Original audit pin mismatch.')
    original = json.loads(original_path.read_text(encoding='utf-8'))
    for index, (path, row) in enumerate(sorted(manifest['files'].items())):
        vita.relative_name(path)
        vita.require(row['source'] == {k: original['files'][path][k] for k in ('bytes', 'sha256')},
                     'Source metadata differs from original audit.')
        vita.require(row['target'] == {k: audit['files'][path][k] for k in ('bytes', 'sha256')},
                     'Target metadata differs from hardware audit.')
        source = PACKAGE/row['patch']['name']
        vita.verify(source, row['patch'])
        name = 'VITA-PCSG00264-test18-{:03d}.xdelta'.format(index)
        files.append(dict(path=path, source=row['source'], target=row['target'],
                          patch=dict(name=name, bytes=row['patch']['bytes'], sha256=row['patch']['sha256'])))
        sources.append(source)
    vita.require(len(files) == 153, 'Incomplete physical Vita delta set.')
    data = vita.validate(dict(schema=vita.SCHEMA, title_id='PCSG00264', app_version='01.00',
        name='SRW Z3 Jigoku-hen - Physical Vita rePatch', build='test18-20261009', files=files,
        auth=dict(hex=auth.hex(), sha256=hashlib.sha256(auth).hexdigest())))
    print('153 deltas verified; sanitized auth contains no shared-secret/license fields.')
    if not write:
        print('DRY RUN PASSED. No files written.'); return
    output.mkdir(parents=True)
    for row, source in zip(files, sources):
        shutil.copyfile(source, output/row['patch']['name'])
        vita.verify(output/row['patch']['name'], row['patch'])
    (output/vita.MANIFEST).write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')
    vita.local_description(output/vita.MANIFEST)
    print('Local profile prepared:', output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    prepare(args.output, args.write)
