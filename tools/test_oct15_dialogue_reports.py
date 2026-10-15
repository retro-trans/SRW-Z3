"""Focused source, spelling and layout guards for the October 15 reports."""
import json
from pathlib import Path
import re
import unittest

import check_stage
import localization
import terms

ROOT = Path(__file__).resolve().parents[1]
ADVENT = 'stage0094_03:r_b05f6a6e8f3d9b24'
LUNA = 'stage0094_03:r_b025267f22788233'
RECCOA = 'stage0096_04:r_1608d4c4d3f78b24'
ENSIGN = 'stage0055_04:r_3ad10e705167a3fa'
SHIRO = 'stage0096_03:r_47ddabb7b60131c2'
TARGETS = (ADVENT, LUNA, RECCOA, ENSIGN, SHIRO)


class October15Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = localization.Catalog()
        cls.index = terms.index(cls.catalog.legacy('analysis/glossary.json'))

    def test_advent_group_and_luna_article(self):
        self.assertIn('彼等', self.catalog.definition(ADVENT)['source'])
        self.assertEqual(self.catalog.text(ADVENT),
                         '$$スメラギ$$\n「Any word from $$アドヴェント$$?\n'
                         '　He and his companions seem to be\n'
                         '　moving on their own initiative, too...」')
        self.assertIn('to drop Fifth Luna on Earth.', self.catalog.text(LUNA))
        self.assertIn('The Fifth Luna garrison', self.catalog.text(
            'stage0055_04:r_38762a09460d8b6b'))

    def test_reccoa_tokens_and_no_obsolete_spelling(self):
        self.assertEqual(self.catalog.text('glossary:reccoa'), 'Reccoa')
        self.assertEqual(self.catalog.text('glossary:reccoa_londe'), 'Reccoa Londe')
        for mid, jp in ((RECCOA, 'レコア・ロンド'), (ENSIGN, 'レコア')):
            self.assertIn(jp, self.catalog.definition(mid)['source'])
            self.assertIn('$$'+jp+'$$', self.catalog.text(mid))
            self.assertIn('$$'+jp+'$$', self.catalog.definition(mid)['tokens'])
            self.assertIn('Reccoa', terms.expand(self.catalog.text(mid), self.index))
        for path in (ROOT / 'localization/locales/en').glob('*.json'):
            for mid, row in json.loads(path.read_text(encoding='utf-8'))['messages'].items():
                self.assertIsNone(re.search(r'\bRecoa\b', row['text'] or '', re.I), mid)

    def test_big_bro_and_native_sources(self):
        self.assertEqual(self.catalog.text(SHIRO), '$$シロー$$\n「Big Bro!!」')
        self.assertEqual(self.catalog.definition(SHIRO)['source'], 'シロー\n「アニキーッ！！」')
        for mid in TARGETS:
            group = mid.split(':')[0]
            stage, part = group[len('stage'):].split('_')
            path = ROOT / ('work/lua'+str(int(stage))) / ('STG'+stage+'_'+part.zfill(5)+'.lua')
            native = path.read_bytes().decode('cp932').replace('\r\r\n', '\n').replace('\r\n', '\n')
            self.assertIn(self.catalog.definition(mid)['source'], native, mid)

    def test_all_five_lines_fit_and_preserve_structure(self):
        self.assertTrue(check_stage.widths_ready())
        mapping = json.loads((ROOT / 'work/build_0.9.1_ps3_20261009/pairs.json').read_text())
        for mid in TARGETS:
            record = {'sha': mid, 'jp': self.catalog.definition(mid)['source']}
            self.assertEqual(check_stage.check([record], {mid: self.catalog.text(mid)},
                                              True, mapping, self.index), [], mid)


if __name__ == '__main__':
    unittest.main()
