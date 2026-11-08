"""Validate source-only Jigoku DLC translations; never build or install.

The separate binding list deliberately does not enroll EDAT DLC in the
disc SDAT pipeline. Payload repacking, licensing, UI coverage and live
hardware/emulator testing remain separate, unimplemented delivery gates.
"""
import argparse
import hashlib
import json
from pathlib import Path

import check_stage
import localization
import luarec
from cpk import CPK
from extract_stage import is_lua

ROOT = Path(__file__).resolve().parents[1]


def native_members(root=ROOT):
    """Inventory every supplied DLC, not only whichever translations exist."""
    folder = root / 'work/dlc/jigoku_source'
    expected = {'DLC%04d' % n for n in list(range(301, 325)) + list(range(327, 332))}
    paths = sorted(folder.glob('DLC*.cpk'))
    if {p.stem for p in paths} != expected:
        raise ValueError('Supplied DLC CPK inventory is missing or unexpected')
    result = {}
    for path in paths:
        cpk = CPK(str(path))
        for entry in cpk.files:
            raw = cpk.read(entry)
            if not is_lua(raw):
                continue
            records = luarec.records(raw.decode('cp932'))
            if not records:
                continue
            source = folder / path.stem / ('%s_%05d.lua' % (path.stem, entry['id']))
            if source.read_bytes() != raw:
                raise ValueError('Extracted source differs from native DLC CPK: ' + str(source))
            group = 'dlc_jigoku%s_%02d' % (path.stem[3:], entry['id'])
            result[group] = dict(source=source.relative_to(root).as_posix(),
                                 source_sha256=hashlib.sha256(raw).hexdigest(),
                                 group=group, records=len(records))
    return result


def coverage(manifest, catalog, root=ROOT):
    native = native_members(root)
    groups = [b['group'] for b in manifest['members']]
    if len(groups) != len(set(groups)):
        raise ValueError('Duplicate DLC member binding')
    for binding in manifest['members']:
        if native.get(binding['group']) != binding:
            raise ValueError('Binding not pinned to native DLC inventory: ' + binding['group'])
    registered = {g for g in catalog.manifest['groups'] if g.startswith('dlc_jigoku')}
    if registered != set(groups):
        raise ValueError('Canonical DLC groups differ from source bindings')
    pending = sorted(set(native) - set(groups))
    return native, pending


def verify_member(binding, catalog, root=ROOT, measure=True):
    path = localization.safe_path(root, binding['source'])
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != binding['source_sha256']:
        raise ValueError('DLC source hash changed: ' + binding['source'])
    native = luarec.records(raw.decode('cp932'))
    translated = catalog.dialogue_records(binding['group'])
    if len(native) != binding['records'] or len(native) != len(translated):
        raise ValueError('DLC record count mismatch: ' + binding['group'])
    identities = ('event', 'n', 'pid', 'sha')
    for original, row in zip(native, translated):
        if (any(original[key] != row[key] for key in identities)
                or original['jp'].replace('\r\n', '\n') != row['jp']):
            raise ValueError('DLC source/record binding mismatch: ' + binding['group'])
    answers = {}
    for row in translated:
        if row['sha'] in answers and answers[row['sha']] != row['en']:
            raise ValueError('Conflicting duplicate DLC record: ' + row['sha'])
        answers[row['sha']] = row['en']
    problems = check_stage.check(native, answers, measure=measure)
    if problems:
        raise ValueError(str(problems))
    return len(native)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--require-complete', action='store_true',
                    help='Fail if any supplied DLC dialogue/caption member is pending; not a UI/delivery gate')
    args = ap.parse_args()
    manifest = json.loads((ROOT / 'platforms/ps3/dlc_jigoku.json').read_text(encoding='utf-8'))
    if manifest['schema'] != 1 or manifest['delivery_status'] != 'source_only':
        raise ValueError('Unsupported DLC binding schema/status')
    if not check_stage.widths_ready():
        raise SystemExit('Required dialogue font metrics unavailable; no fit claim possible')
    catalog = localization.Catalog()
    native, pending = coverage(manifest, catalog)
    total = 0
    for binding in manifest['members']:
        count = verify_member(binding, catalog)
        total += count
        print('PASS', binding['group'], count, 'source-bound text records')
    print('PASS: %d members / %d records. Source-only; no game package produced.'
          % (len(manifest['members']), total))
    print('Dialogue/caption coverage: %d/%d members, %d/%d records; %d members pending.'
          % (len(manifest['members']), len(native), total,
             sum(b['records'] for b in native.values()), len(pending)))
    if pending:
        print('PENDING:', ', '.join(pending))
        if args.require_complete:
            raise SystemExit('Incomplete DLC dialogue/captions. Non-dialogue UI is also a separate gate.')


if __name__ == '__main__':
    main()
