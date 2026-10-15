"""Targeted screenshot dialogue regressions; no game build or installation."""
import json
from pathlib import Path
import unittest

import check_stage
import localization
import luarec
import trdata

ROOT = Path(__file__).resolve().parents[1]


class ScreenshotDialogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = localization.Catalog()
        trdata.use_glossary(str(ROOT / 'analysis/glossary.json'))

    def test_shinji_boast_joke_has_no_unexplained_japanese_pronoun(self):
        text = self.catalog.text('stage0078_03:r_de3cc1f733dcb073')
        self.assertIn("That tough-guy talk doesn't suit you one bit!", text)
        self.assertNotIn('Ore', text)
        for mid in ('stage0078_03:r_df349052cd9cdd0c',
                    'stage0078_03:r_a7ce9f908380694c'):
            self.assertIn('my true power', self.catalog.text(mid))

    def test_rei_call_is_answered_by_ray(self):
        call = 'stage0078_03:r_312a78dfbb065f65'
        reply = 'stage0078_03:r_9f17991d2b19374c'
        self.assertIn('$$レイ#333$$', self.catalog.text(call))
        self.assertEqual(trdata._ex(self.catalog.text(reply)),
                         'Ray\n「Did you call, Shinji?」')
        definition = self.catalog.definition(reply)
        self.assertEqual(definition['source'], 'レイ\n「呼んだか、シンジ？」')
        self.assertEqual(definition['context']['pid'], 'pid_RAYM')
        self.assertIn('$$レイ#168$$', definition['tokens'])
        native = (ROOT / 'work/lua78/STG0078_00003.lua').read_bytes().decode('cp932')
        self.assertRegex(native, r'\{WPos_B,\s*0,\s*FDMode_Normal,\s*pid_RAYM,\s*'
                         r'\[\[レイ\s*「呼んだか、シンジ？」\]\]')

    def test_changed_rows_match_native_sources_and_fit(self):
        self.assertTrue(check_stage.widths_ready(), 'Required PS3 font unavailable')
        native = (ROOT / 'work/lua78/STG0078_00003.lua').read_bytes().decode('cp932')
        records = luarec.records(native.replace('\r\r\n', '\n').replace('\r\n', '\n'))
        mapping = json.loads((ROOT / 'work/build_0.9.1_ps3_20261009/pairs.json').read_text())
        for mid in ('stage0078_03:r_de3cc1f733dcb073',
                    'stage0078_03:r_9f17991d2b19374c'):
            source = self.catalog.definition(mid)['source']
            matches = [r for r in records if r['jp'] == source]
            self.assertEqual(len(matches), 1, mid)
            answers = {matches[0]['sha']: self.catalog.text(mid)}
            self.assertEqual(check_stage.check(matches, answers, True, mapping), [], mid)

    def test_watta_passive_greeting_joke_is_retained_in_both_branches(self):
        for mid in ('stage0083_03:r_6a74519e1fc29c4b',
                    'stage0083_03:r_f527e012803f7f1c'):
            self.assertEqual(self.catalog.definition(mid)['source'],
                             'ワッ太\n「よろしくされちゃう！」')
            self.assertEqual(self.catalog.text(mid), '$$ワッ太$$\n「Nice to meet me too!」')


if __name__ == '__main__':
    unittest.main()
