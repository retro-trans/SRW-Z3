"""Source-only DLC intro/date catalog preparation and validation.

No binary writes or global draw-hook installation: identical short native
fragments may require different English in different scenes. Row boundaries
and source offsets are retained. Runtime delivery requires a scoped adapter.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import localization
import terms
from cpk import CPK
from intermission_layout import ink

ROOT = Path(__file__).resolve().parents[1]
GROUP = 'jigoku_dlc_narration'
INVENTORY = ROOT / 'work/dlc/jigoku_nondialogue_inventory.json'
DRAFT = ROOT / 'work/translation/en/dlc_jigoku/answers/narration.json'


def sources():
    rows = [r for r in json.loads(INVENTORY.read_text(encoding='utf-8'))['rows']
            if r['category'] in ('date', 'intro_narration')]
    if len(rows) != 109:
        raise ValueError('Expected 109 native intro/date rows')
    grouped = defaultdict(list)
    checked = {}
    for row in rows:
        relative = row['source'].replace('\\', '/')
        path = localization.safe_path(ROOT, relative)
        stage = path.parent.name
        if stage not in checked:
            cpk = CPK(str(path.parent.with_suffix('.cpk')))
            raw = cpk.read(next(f for f in cpk.files if f['id'] == 7))
            if raw != path.read_bytes():
                raise ValueError('Extracted narration differs from native CPK: ' + stage)
            checked[stage] = raw
        raw = checked[stage]
        if hashlib.sha256(raw).hexdigest() != row['source_sha256']:
            raise ValueError('Narration source hash changed: ' + stage)
        offset = row['context']['offset']
        key = row['jp'].encode('cp932') + b'\0'
        if raw[offset:offset + len(key)] != key:
            raise ValueError('Narration source offset mismatch: ' + stage)
        grouped[stage].append(dict(row, source=relative))
    if set(grouped) != {'DLC%04d' % n for n in range(301, 325)}:
        raise ValueError('Expected all 24 DLC scenario intros')
    return grouped


def prepare(answers):
    grouped = sources()
    if set(answers) != set(grouped):
        raise ValueError('Draft stage coverage mismatch')
    index = terms.index(localization.read_json(ROOT / 'analysis/glossary.json'))
    metrics = ROOT / 'work/build_0.6.21_english_20260925_r2'
    mapping = localization.read_json(metrics / 'pairs.json')
    widths = {int(k): v for k, v in localization.read_json(metrics / 'widths.json').items()}
    definitions, locale, problems = {}, {}, []
    for stage, rows in grouped.items():
        if len(rows) != len(answers[stage]):
            raise ValueError('Narration row count mismatch: ' + stage)
        for row, text in zip(rows, answers[stage]):
            offset = row['context']['offset']
            mid = '%s:%s_%x' % (GROUP, stage.lower(), offset)
            if not text or '\n' in text or '\r' in text:
                raise ValueError('Empty/multiline narration: ' + mid)
            try:
                expanded = terms.expand(text, index, mid)
                missing = set(expanded) - set(mapping)
                if missing:
                    problems.append((mid, 'charset', sorted(missing)))
                measured = ink(expanded, mapping, widths, 32)
                # Native narration starts at x=225 on a 1280px screen.
                # Keep at least 205px at right, not just a nominal1000px cap.
                if measured > 850:
                    problems.append((mid, 'width', round(measured, 1), expanded))
            except SystemExit as error:
                problems.append((mid, 'glossary', str(error)))
            definitions[mid] = dict(source=row['jp'], kind='ui',
                source_status='available', tokens=localization.TOKEN.findall(text),
                links=0, link_closes=0, context=dict(stage=stage, member=7,
                    offset=offset, category=row['category'], source=row['source'],
                    source_sha256=row['source_sha256'], delivery_status='source_only'))
            locale[mid] = dict(text=text, status='translated')
    return definitions, locale, problems


def canonical_answers(catalog):
    grouped = sources()
    answers = {}
    for stage, rows in grouped.items():
        answers[stage] = [catalog.text('%s:%s_%x' %
            (GROUP, stage.lower(), row['context']['offset'])) for row in rows]
    definitions, _, problems = prepare(answers)
    stored = catalog.document('localization/messages/' + GROUP + '.json')['messages']
    if definitions != stored:
        raise ValueError('Canonical narration source/context binding changed')
    return answers, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--draft', type=Path, help='Check a draft instead of the canonical catalog')
    ap.add_argument('--patch', action='store_true', help='Print additive catalog patch, never write')
    args = ap.parse_args()
    catalog = localization.Catalog()
    if args.draft or GROUP not in catalog.manifest['groups']:
        definitions, locale, problems = prepare(localization.read_json(args.draft or DRAFT))
    else:
        answers, problems = canonical_answers(catalog)
        definitions, locale, _ = prepare(answers)
    if problems:
        print(json.dumps(problems, ensure_ascii=False, indent=2))
        raise SystemExit(1)
    if args.patch:
        paths = {
            'localization/messages/%s.json' % GROUP: dict(schema=1, messages=definitions),
            'localization/locales/en/%s.json' % GROUP: dict(schema=1, language='en', messages=locale),
        }
        if any((ROOT / path).exists() for path in paths):
            raise SystemExit('Already registered; edit canonical entries by ID')
        print('*** Begin Patch')
        for path, content in paths.items():
            print('*** Add File: ' + (ROOT / path).as_posix())
            print('\n'.join('+' + line for line in localization.dump(content).splitlines()))
        print('*** End Patch')
    else:
        print('PASS: 109 source-bound rows / 24 pages; glossary, charset and 850px screen-space fit.')
        print('Source-only. No runtime hook, repacking or delivery claim.')


if __name__ == '__main__':
    main()
