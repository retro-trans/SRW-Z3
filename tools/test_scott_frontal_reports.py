"""Source-only regressions for the 2026-10-09 screenshot reports.

The Scott Lab and dialogue edits predate this test. The supplied fourth image
duplicates the third, so check all Char lines in both nearby scene members
without pretending to identify a separate pictured Char quote.
"""
import json
import unittest
from pathlib import Path

import check_stage
import localization
import terms
from intermission_layout import ink


class ScottFrontalReports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=localization.Catalog()
        build=Path('work/build_0.6.25_english_20261003')
        cls.mapping=json.loads((build/'pairs.json').read_text(encoding='utf-8'))
        cls.widths={int(k):v for k,v in json.loads(
            (build/'widths.json').read_text(encoding='utf-8')).items()}
        cls.terms=check_stage.glossary_index()

    def test_scott_lab_card_and_both_biographies(self):
        for mid in ('stage0094_03:r_e370696b8936b08c',
                    'library.pt_360:r_023a5eddd8e03794',
                    'library.pt_360:r_8ff26a922a094461'):
            en=self.catalog.text(mid)
            self.assertIn('Scott Lab',en)
            self.assertNotIn('Scoat',en)

    def test_reported_frontal_quotes_keep_complete_endings(self):
        for mid,ending in (
            ('stage0096_04:r_4ae9c4bd77494c4a',
             'that decided the shape of the world.」'),
            ('stage0096_03:r_d36072babd12aeb4',
             "$$時空修復$$ won't be possible.」")):
            en=self.catalog.text(mid)
            self.assertTrue(en.endswith(ending),mid)
            self.assertEqual(len(en.splitlines()),4,mid)  # speaker + 3 lines
            jp=self.catalog.definition(mid)['source']
            self.assertEqual(check_stage.check(
                [{'sha':mid,'jp':jp}],{mid:en},measure=False,
                mapping=self.mapping,term_idx=self.terms),[])

    def test_frontal_and_neighboring_char_lines_fit(self):
        # Screenshot-calibrated bound from the pending story overflow sweep:
        # 0.82 screen pixels per VWF unit, about 1070 units across the box.
        count=0
        for group in ('stage0096_03','stage0096_04'):
            for mid,row in self.catalog.locale('en',group).items():
                en=row['text']
                if not (en.startswith('$$シャア$$') or mid.endswith(
                        ('r_d36072babd12aeb4','r_4ae9c4bd77494c4a'))):
                    continue
                count+=1
                expanded=terms.expand(en,self.terms)
                self.assertLessEqual(len(expanded.splitlines()),4,mid)
                for line in expanded.splitlines()[1:]:
                    self.assertLessEqual(ink(line,self.mapping,self.widths,32),
                                         1070,(mid,line))
        self.assertEqual(count,79)


if __name__=='__main__':
    unittest.main()
