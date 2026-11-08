"""Source-only DLC mission/team text, with every native Lua occurrence pinned.

This is a catalog/checker, not a draw-hook adapter. Mission roles, numbered
variants, custom protagonist names and small squad-label layout must still
be tested by the eventual delivery adapter. No game bytes are written.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import re

import localization
import terms
from cpk import CPK
from jigoku_dlc_narration import ROOT, INVENTORY

GROUP = 'jigoku_dlc_labels'
DRAFT = ROOT / 'work/translation/en/dlc_jigoku/answers/non_dialogue_labels.json'
COUNTS = {'operation_condition': (99, 40), 'team_label': (736, 155)}
QUOTED = re.compile(r'^([\"\'])((?:\\.|(?!\1).)*)\1', re.S)


def sources():
    inventory = localization.read_json(INVENTORY)
    grouped = {category: defaultdict(list) for category in COUNTS}
    cache = {}
    for row in inventory['rows']:
        category = row['category']
        if category not in grouped:
            continue
        relative = row['source'].replace('\\', '/')
        path = localization.safe_path(ROOT, relative)
        if relative not in cache:
            cpk = CPK(str(path.parent.with_suffix('.cpk')))
            raw = cpk.read(next(f for f in cpk.files if f['id'] == 1))
            if raw != path.read_bytes():
                raise ValueError('Extracted labels differ from native CPK: ' + relative)
            cache[relative] = raw
        raw = cache[relative]
        if hashlib.sha256(raw).hexdigest() != row['source_sha256']:
            raise ValueError('Label source hash changed: ' + relative)
        offset = row['context']['quote_byte_offset']
        quoted = QUOTED.match(raw[offset:].decode('cp932'))
        if not quoted:
            raise ValueError('Label quote offset changed')
        displayed = re.sub(r'\\(.)', lambda m: '\n' if m[1] == 'n' else m[1], quoted[2])
        if displayed != row['jp']:
            raise ValueError('Label source text changed: ' + relative)
        grouped[category][row['jp']].append(row)
    for category, (occurrences, unique) in COUNTS.items():
        if (sum(map(len, grouped[category].values())), len(grouped[category])) != (occurrences, unique):
            raise ValueError('Incomplete native label inventory: ' + category)
    return grouped


def message_id(category, jp):
    return GROUP + ':' + hashlib.sha256((category + '\0' + jp).encode('utf-8')).hexdigest()[:20]


def prepare(answers):
    grouped = sources()
    if set(answers) != set(grouped):
        raise ValueError('Label category mismatch')
    index = terms.index(localization.read_json(ROOT / 'analysis/glossary.json'))
    mapping = localization.read_json(ROOT / 'work/build_0.6.21_english_20260925_r2/pairs.json')
    definitions, locale = {}, {}
    for category, strings in grouped.items():
        if set(answers[category]) != set(strings):
            raise ValueError('Missing or extra label translations: ' + category)
        for jp, occurrences in strings.items():
            text = answers[category][jp]
            mid = message_id(category, jp)
            if not text or text.count('\n') != jp.count('\n') or '\r' in text:
                raise ValueError('Label row boundaries changed: ' + mid)
            expanded = terms.expand(text, index, mid)
            if set(expanded.replace('\n', '')) - set(mapping):
                raise ValueError('Unmapped label glyph: ' + mid)
            roles = sorted({r['role'] for o in occurrences for r in o['context'].get('roles', [])})
            stages = sorted({o['source'].replace('\\', '/').split('/')[-2] for o in occurrences})
            definitions[mid] = dict(source=jp, kind='ui', source_status='available',
                tokens=localization.TOKEN.findall(text), links=0, link_closes=0,
                context=dict(category=category, occurrences=len(occurrences), stages=stages,
                             roles=roles, delivery_status='source_only'))
            locale[mid] = dict(text=text, status='translated')
    return definitions, locale


def check_catalog(catalog):
    grouped = sources()
    answers = {category: {jp: catalog.text(message_id(category, jp)) for jp in strings}
               for category, strings in grouped.items()}
    definitions, locale = prepare(answers)
    if definitions != catalog.document('localization/messages/' + GROUP + '.json')['messages']:
        raise ValueError('Canonical label context changed')
    return definitions, locale


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--draft', help='Check this answer JSON rather than canonical entries')
    ap.add_argument('--patch', action='store_true', help='Print an additive catalog patch, never write')
    args = ap.parse_args()
    catalog = localization.Catalog()
    if args.draft or GROUP not in catalog.manifest['groups']:
        definitions, locale = prepare(localization.read_json(args.draft or DRAFT))
    else:
        definitions, locale = check_catalog(catalog)
    if args.patch:
        paths = {
            'localization/messages/' + GROUP + '.json': dict(schema=1, messages=definitions),
            'localization/locales/en/' + GROUP + '.json': dict(schema=1, language='en', messages=locale),
        }
        if any((ROOT / p).exists() for p in paths):
            raise SystemExit('Already registered; edit existing message IDs')
        print('*** Begin Patch')
        for relative, document in paths.items():
            print('*** Add File: ' + (ROOT / relative).as_posix())
            print('\n'.join('+' + line for line in localization.dump(document).splitlines()))
        print('*** End Patch')
    else:
        print('PASS: 195 labels, 835 native occurrences; source, glossary, glyphs and row counts.')
        print('Source-only. Numbered/custom-name handling, display fit and delivery NOT verified.')


if __name__ == '__main__':
    main()
