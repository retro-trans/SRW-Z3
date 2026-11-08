"""Preview source-evidenced DLC glossary normalization, without changing wording.

Print an apply_patch patch only with --patch. Canonical message IDs, native
sources and visible English stay unchanged. Deliberate joke names remain
literal unless both Japanese and English exactly identify a glossary entry.
"""
import argparse
import difflib
import re

import localization
import tokenise_stage as T
import terms

NON_DIALOGUE_GROUPS = {'jigoku_dlc_labels', 'jigoku_dlc_narration'}


def normalize(jp, en, index, by_first):
    parts = en.split('\n')
    for key in T.refs(jp, by_first):
        for i, line in enumerate(parts):
            term = T.pick(key, index, line, i == 0)
            if not term or not term.get('en') or term['en'].lower() in T.ORDINARY:
                continue
            if any(m in jp for m in T.SHARED_SURNAME.get(key, ())):
                continue
            token = terms.token_for(term, index)
            pattern = r"(?<![A-Za-z$])%s(?=(?:s|'s)?(?![A-Za-z]))" % re.escape(term['en'])
            parts[i] = re.sub(pattern, lambda _: token, line)
    result = '\n'.join(parts)
    if terms.expand(result, index) != terms.expand(en, index):
        raise ValueError('Glossary normalization altered visible English')
    return result


def plan(groups=None):
    catalog = localization.Catalog()
    registered = {g for g in catalog.manifest['groups']
                  if re.fullmatch(r'dlc_jigoku\d{4}_\d{2}', g)
                  or g in NON_DIALOGUE_GROUPS}
    selected = set(groups) if groups is not None else registered
    if not selected <= registered:
        raise ValueError('Unknown DLC groups: ' + ', '.join(sorted(selected - registered)))
    index, by_first = T.build_index()
    patches, changes = [], []
    for group in catalog.manifest['groups']:
        if group not in selected:
            continue
        paths = ['localization/messages/' + group + '.json',
                 'localization/locales/en/' + group + '.json']
        documents = [localization.read_json(catalog.root / p) for p in paths]
        definitions, locale = [d['messages'] for d in documents]
        for mid, definition in definitions.items():
            original = locale[mid]['text']
            result = normalize(definition['source'], original, index, by_first)
            if result != original:
                locale[mid]['text'] = result
                changes.append(mid)
            required = localization.TOKEN.findall(result)
            if definition['tokens'] != required:
                definition['tokens'] = required
                if result == original:
                    changes.append(mid + ' (token metadata)')
        for relative, document in zip(paths, documents):
            path = catalog.root / relative
            before = path.read_text(encoding='utf-8')
            after = localization.dump(document)
            if before == after:
                continue
            # Include each stable ID in context. Token arrays are repetitive;
            # a three-line context can otherwise select a neighboring row.
            delta = list(difflib.unified_diff(before.splitlines(), after.splitlines(), n=35))
            # apply_patch uses context-only hunk markers, not line offsets.
            body = ['@@' if line.startswith('@@') else line for line in delta[2:]]
            patches.append('*** Update File: ' + path.as_posix() + '\n' + '\n'.join(body))
    return changes, '*** Begin Patch\n' + '\n'.join(patches) + '\n*** End Patch'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--patch', action='store_true')
    parser.add_argument('--group', action='append',
                        help='Limit patch size to a registered DLC member; repeatable')
    args = parser.parse_args()
    changes, patch = plan(args.group)
    if args.patch:
        print(patch)
    else:
        print('DRY RUN:', len(changes), 'records; visible English unchanged.')
        for mid in changes:
            print(mid)


if __name__ == '__main__':
    main()
