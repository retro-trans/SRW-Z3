"""Qan[T] naming and context-preserving Zero dialogue regressions."""
import json
from pathlib import Path
import re
import unittest

import check_stage
import localization
import terms

ROOT = Path(__file__).resolve().parents[1]
ZERO_IDS = ('stage0087_04:r_124591cb154fae64', 'stage0091_04:r_d441e6cc908ac01b')


class QantZeroTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = localization.Catalog()
        cls.index = terms.index(cls.catalog.legacy('analysis/glossary.json'))
        cls.rows = {}
        for p in (ROOT / 'localization/locales/en').glob('*.json'):
            cls.rows.update(json.loads(p.read_text(encoding='utf-8'))['messages'])

    def test_short_and_full_names_and_no_quanta(self):
        self.assertEqual(self.catalog.text('glossary:qant_short'), 'Qan[T]')
        self.assertEqual(self.catalog.text('glossary:r_d1acee31a4663b15'), '00 Qan[T]')
        self.assertEqual(self.catalog.text('library.rt_040:r_f5238f8b11c5c514'), '00 Qan[T]')
        self.assertEqual([mid for mid, r in self.rows.items()
                          if re.search(r'\bQuanta\b', r['text'], re.I)], [])
        self.assertIn('Quantum Burst', self.catalog.text('stage0083_04:r_feb0390bba7fe1fb'))

    def test_dialogue_and_voice_names_use_source_matched_tokens(self):
        count = 0
        for mid, row in self.rows.items():
            if not mid.startswith(('stage', 'voice_')):
                continue
            for jp in ('クアンタ', 'ダブルオークアンタ'):
                if '$$'+jp+'$$' not in row['text']:
                    continue
                count += 1
                d = self.catalog.definition(mid)
                self.assertIn(jp, d['source'], mid)
                self.assertIn('$$'+jp+'$$', d['tokens'], mid)
                self.assertIn('Qan[T]', terms.expand(row['text'], self.index))
        self.assertEqual(count, 17)  # Sixteen normalized literals plus one existing full-name token.
        for mid in ('stage0086_04:r_859dfa27bcaafe30', 'stage0091_04:r_32eb462c1b4999cb'):
            self.assertEqual(terms.expand(self.catalog.text(mid), self.index),
                             "Setsuna\n「Qan[T]'s true purpose lies in that」")

    def test_zero_retains_source_meaning_in_both_branches(self):
        for mid in ZERO_IDS:
            self.assertEqual(self.catalog.definition(mid)['source'],
                             'ゼロ\n「それは次元の壁を越えて全ての並行世界に存在している」')
            self.assertEqual(self.catalog.text(mid),
                             '$$ゼロ$$\n「It exists in every parallel world, beyond the walls of dimension.」')
            stage = '87' if mid.startswith('stage0087_') else '91'
            native = (ROOT / ('work/lua'+stage) / ('STG00'+stage+'_00004.lua')).read_bytes().decode('cp932')
            self.assertIn(self.catalog.definition(mid)['source'],
                          native.replace('\r\r\n', '\n').replace('\r\n', '\n'))
        for mid in ('stage0087_04:r_47ddabb7b60131c2', 'stage0091_04:r_fae689f2a1057b61'):
            self.assertIn('$$黒の英知$$', self.catalog.text(mid))

    def test_affected_stage_lines_fit_with_brackets_and_keep_structure(self):
        self.assertTrue(check_stage.widths_ready())
        mapping = json.loads((ROOT / 'work/build_0.9.1_ps3_20261009/pairs.json').read_text())
        count = 0
        for mid, row in self.rows.items():
            if not mid.startswith('stage'):
                continue
            if '$$クアンタ$$' not in row['text'] and mid not in ZERO_IDS:
                continue
            count += 1
            record = {'sha': mid, 'jp': self.catalog.definition(mid)['source']}
            self.assertEqual(check_stage.check([record], {mid: row['text']}, True,
                                              mapping, self.index), [], mid)
        self.assertEqual(count, 14)


if __name__ == '__main__':
    unittest.main()
