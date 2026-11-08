"""Derive a PS3 build by changing only an existing title footer. Dry-run first."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil

import build_version
from cpk import CPK
import title_footer as footer

ROOT = Path(__file__).resolve().parents[1]
FONT = Path('E:/RPCS3/dev_flash/data/font/SCE-PS3-RD-B-LATIN.TTF')


def identity(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return dict(bytes=path.stat().st_size, sha256=h.hexdigest())


def replace_footer(base, pristine, old_version, new_version):
    old = footer.apply(pristine, FONT, old_version)
    new = footer.apply(pristine, FONT, new_version)
    offset, _ = footer.texture_span(base)
    assert footer.texture_span(pristine) == footer.texture_span(base)
    x0, y0, x1, y1 = footer.BOX
    out = bytearray(base)
    for y in range(y0, y1):
        p = offset + (y * footer.SIZE[0] + x0) * 4
        end = p + (x1 - x0) * 4
        assert base[p:end] == old[p:end], 'Prior footer does not match declared version'
        out[p:end] = new[p:end]
    assert out != base and len(out) == len(base)
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--version', required=True)
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args()
    base, out = args.base.resolve(), args.output.resolve()
    assert ROOT.joinpath('work').resolve() in out.parents and not out.exists()
    assert out.parent.is_dir()
    manifest = json.loads((base / 'build_manifest.json').read_text())
    assert manifest['platform'] == 'ps3' and manifest['ui_regression_checks']
    assert build_version.next_version(requested_version=args.version) == args.version
    for name, info in manifest['files'].items():
        assert Path(name).name == name and identity(base / name) == info, name
    archive = CPK(str(base / 'EFFPS3.CPK'))
    row = next(r for r in archive.files if r['id'] == footer.MEMBER)
    # Existing translated texture is uncompressed: preserve the entire CPK layout.
    assert row['size'] == row['extract']
    rows = archive.files
    title = archive.read(row)
    del archive
    original = CPK(str(ROOT / 'work/orig/EFFPS3.CPK'))
    pristine = original.read(next(r for r in original.files if r['id'] == footer.MEMBER))
    del original
    changed = replace_footer(title, pristine, manifest['version'], args.version)
    p = row['offset']
    print('Verified frozen %s: %d files. Only title-footer pixels in EFF member 296 change to %s.' %
          (manifest['version'], len(manifest['files']), args.version), flush=True)
    if not args.write:
        print('Dry run: no files or build counter changed.'); return
    out.mkdir()
    for name in manifest['files']:
        shutil.copy2(base / name, out / name)
    with (out / 'EFFPS3.CPK').open('r+b') as stream:
        stream.seek(p)
        stream.write(changed)
    packed = CPK(str(out / 'EFFPS3.CPK'))
    assert packed.files == rows
    assert packed.read(row) == changed
    del packed
    # Compare the complete archive in bounded blocks, including all padding.
    with (base / 'EFFPS3.CPK').open('rb') as a, (out / 'EFFPS3.CPK').open('rb') as b:
        position = 0
        while True:
            block = bytearray(a.read(1024 * 1024))
            if not block:
                assert not b.read(1)
                break
            lo, hi = max(position, p), min(position + len(block), p + len(changed))
            if lo < hi:
                block[lo-position:hi-position] = changed[lo-p:hi-p]
            assert b.read(len(block)) == block, 'Unexpected archive change'
            position += len(block)
    result = copy.deepcopy(manifest)
    result.pop('version')
    result['title_footer_version'] = args.version
    result['version_only_derivative'] = dict(base_version=manifest['version'],
        base_manifest_sha256=identity(base / 'build_manifest.json')['sha256'],
        changed_files=['EFFPS3.CPK'], changed_member=296, changed_rectangle=list(footer.BOX),
        executable_and_all_other_files_identical=True, archive_layout_identical=True,
        gameplay_retested=False)
    result['files'] = {name: identity(out / name) for name in manifest['files']}
    assert [n for n in manifest['files'] if manifest['files'][n] != result['files'][n]] == ['EFFPS3.CPK']
    footer.background(changed).save(out / 'title_footer_background.png')
    build_version.stamp(out, result, expected_version=args.version, requested_version=args.version)
    print('PASS: version-only derivative numbered; original build preserved.', flush=True)


if __name__ == '__main__':
    main()
