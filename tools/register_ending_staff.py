"""Register missing staff-roll messages from guarded local source; dry-run first.

Never replaces existing definitions, IDs or authored translations. Source text
stays in the ignored messages directory. This is extraction, not translation.
"""
import argparse
import json
from pathlib import Path

import ending_cast
import localization


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    definitions, missing, seen = {}, {}, set()
    for off, jp in ending_cast.rows():
        n = (off - 20) // ending_cast.STRIDE
        if ending_cast.cast_text(n, jp) is not None or jp in seen:
            continue
        seen.add(jp)
        mid = 'ending_staff:r_%04d' % n
        definitions[mid] = dict(source=jp, kind='credit', source_status='available',
            context=dict(platform='ps3', archive='AIDDATAPACK', member=16, row=n),
            tokens=[], links=0, link_closes=0)
        missing[mid] = dict(text=None, status='missing')
    for relative, doc in (
        ('localization/messages/ending_staff.json', dict(schema=1, messages=definitions)),
        ('localization/locales/en/ending_staff.json', dict(schema=1, language='en', messages=missing))):
        path = Path(relative)
        old = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'messages': {}}
        if 'messages/ending_staff' in relative:
            for mid, row in old['messages'].items():
                assert doc['messages'].get(mid) == row, 'Existing source contract changed: ' + mid
        doc['messages'].update(old['messages'])
        print(relative, len(doc['messages']), 'rows; existing rows preserved')
        if args.write:
            with path.open('w', encoding='utf-8', newline='\n') as stream:
                stream.write(localization.dump(doc))


if __name__ == '__main__':
    main()
