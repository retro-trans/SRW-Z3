"""Prepare 80-record translation slices from private native DLC sources.

Dry-run by default. This exports text only; it never builds a game. Existing
briefs/answers are preserved. Completed canonical members are skipped.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import luarec

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'work/translation/en/dlc_jigoku'


def plan(ids):
    inventory = json.loads((ROOT / 'work/dlc/jigoku_source/inventory.json').read_text())
    jobs = []
    for item in inventory:
        number = int(item['content_id'][-4:])
        if ids and number not in ids:
            continue
        for member in item['members']:
            if not member['records']:
                continue
            source = ROOT / member['path']
            group = 'dlc_jigoku%04d_%02d' % (number, member['id'])
            if (ROOT / 'localization/locales/en' / (group + '.json')).exists():
                continue
            records = luarec.records(source.read_bytes().decode('cp932'))
            if len(records) != member['records']:
                raise ValueError('Inventory/source mismatch: ' + str(source))
            for start in range(0, len(records), 80):
                stop = min(start + 80, len(records))
                stem = '%s_%03d_%03d' % (group, start, stop)
                jobs.append((source, start, stop, WORK / 'briefs' / (stem + '.md'),
                             WORK / 'answers' / (stem + '.json')))
    return jobs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('ids', nargs='*', type=int)
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args()
    jobs = plan(set(args.ids))
    for source, start, stop, brief, answer in jobs:
        print(source.name, '%d:%d' % (start, stop), '->', brief.name)
        if args.write and not brief.exists():
            brief.parent.mkdir(parents=True, exist_ok=True)
            answer.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([sys.executable, str(ROOT / 'tools/export_stage.py'),
                            str(source), str(ROOT / 'analysis/glossary.json'), str(brief),
                            '--range', '%d:%d' % (start, stop), '--answer', str(answer)],
                           check=True, cwd=str(ROOT), stdout=subprocess.DEVNULL)
    print(('PREPARED' if args.write else 'DRY RUN'), len(jobs), 'slices;',
          sum(stop - start for _, start, stop, _, _ in jobs), 'records')


if __name__ == '__main__':
    main()
