"""Opt-in real-data integration test; produces only a new local test workspace.

Run --check first, then --write. No emulator/install/license files are visited.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--tools-root', type=Path, default=ROOT.parent / 'retro-trans-tools')
    args = parser.parse_args()
    sys.path.insert(0, str(args.tools_root))
    from retro_trans import ps3_dlc as dlc
    from retro_trans.core import sha256_file, PatchError
    for path in (args.bundle, args.base, args.out):
        dlc.no_links(path)
    dlc.require(not args.out.exists() and args.out.parent.is_dir(), 'New output directory required.')
    archive, data = dlc.open_bundle(args.bundle); archive.close()
    dlc.base_files(args.base, data)
    inputs = []
    for row in data['packs']:
        source = ROOT / 'work/dlc/jigoku' / row['content_id'] / 'USRDIR/DLC' / row['file']
        dlc.require(dlc.matches(source, row['source']), 'Original differs: ' + row['file'])
        inputs.append((source, row))
    print('Checked base and {} original DLC files. Test workspace: {}'.format(len(inputs), args.out), flush=True)
    if not args.write:
        print('Dry run only.'); return
    args.out.mkdir()
    source_folder = args.out / 'original-input'; source_folder.mkdir()
    for source, row in inputs:
        shutil.copyfile(source, source_folder / row['file'])
    full = args.out / 'all-packs'
    dlc.apply(source_folder, args.base, full, bundle=args.bundle,
              progress=lambda text, fraction: print(text, flush=True) if text.startswith('Verified ') else None)
    for source, row in inputs:
        dlc.require(dlc.matches(full / row['file'], row['target']), 'Output mismatch.')
        dlc.require(dlc.matches(source, row['source']), 'Original changed.')
    subset = args.out / 'subset-input'; subset.mkdir()
    shutil.copyfile(inputs[0][0], subset / inputs[0][1]['file'])
    subset_out = args.out / 'one-pack'
    dlc.apply(subset, args.base, subset_out, bundle=args.bundle)
    dlc.require(len(list(subset_out.glob('*.EDAT'))) == 1, 'Subset unexpectedly added DLC.')
    # Use an existing translated output as input: no downgrade or double-patching.
    dlc.apply(subset_out, args.base, args.out / 'already-current', bundle=args.bundle)
    wrong = args.out / 'wrong.iso'; wrong.write_bytes(b'incorrect base')
    try:
        dlc.apply(subset, wrong, args.out / 'must-not-exist', bundle=args.bundle)
    except PatchError:
        dlc.require(not (args.out / 'must-not-exist').exists(), 'Failure left output.')
    else:
        raise AssertionError('Wrong base was accepted')
    proof = {'schema': 1, 'profile_version': data['version'], 'bundle_sha256': sha256_file(args.bundle),
             'packs_verified': len(inputs), 'subset_verified': True, 'current_input_verified': True,
             'wrong_base_rejected': True, 'originals_unchanged': True, 'installed': False,
             'license_files_accessed': False, 'hardware_gameplay_verified': False}
    (args.out / 'INTEGRATION-RESULT.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
    print('PASS: all packs, subset, already-current input, and wrong-base rejection. No installation.', flush=True)


if __name__ == '__main__':
    main()
