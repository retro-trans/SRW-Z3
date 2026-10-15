"""Shared source regressions for the October 13 Aquarion/Minmay reports."""
import hashlib
import json
from pathlib import Path
import re
import unittest

import check_stage
import localization
import terms
from cpk import CPK
import zukan

ROOT = Path(__file__).resolve().parents[1]


class AquarionMinmayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = localization.Catalog()
        cls.index = terms.index(cls.catalog.legacy('analysis/glossary.json'))
        cls.rows = {}
        for path in (ROOT / 'localization/locales/en').glob('*.json'):
            cls.rows.update(json.loads(path.read_text(encoding='utf-8'))['messages'])

    def expanded(self, mid):
        return terms.expand(self.catalog.text(mid), self.index)

    def test_names_and_no_obsolete_spellings(self):
        for mid, expected in (
                ('glossary:r_05c85897e66f2fef', 'Shadow Angel'),
                ('glossary:r_71a8de131958c7c4', 'Toma'),
                ('glossary:pollon', 'Pollon'),
                ('glossary:quarreling_twins', 'Quarreling Twins')):
            self.assertEqual(self.catalog.text(mid), expected)
        obsolete = re.compile(r'\b(?:Polon|Fallen Wings?|Head Wing|squabbling twins)\b', re.I)
        self.assertEqual([mid for mid, row in self.rows.items()
                          if obsolete.search(row['text'])], [])

    def test_pollon_tokens_match_all_twelve_native_mentions(self):
        rows = [(mid, row['text']) for mid, row in self.rows.items()
                if '$$ポロン$$' in row['text']]
        self.assertEqual(len(rows), 12)
        for mid, text in rows:
            definition = self.catalog.definition(mid)
            self.assertIn('ポロン', definition['source'], mid)
            self.assertIn('$$ポロン$$', definition['tokens'], mid)
            self.assertIn('Pollon', self.expanded(mid))
        self.assertEqual(self.expanded('voice_015:r_ca85f87cee5e31f7'),
                         "Not Apollo or Pollon!\\nI'm Amata Sora!")

    def test_race_plural_individual_singular_and_toma_bio(self):
        text = self.expanded('library.kw_000:r_cade0f7500a291f5')
        self.assertIn("'Shadow Angels' is what humans call them", text)
        self.assertIn('the Shadow Angel Apollonius', text)
        self.assertIn('defeated the Shadow Angels with Aquarion', text)
        toma = self.expanded('library.kw_000:r_8af3edbe9ec72dcb')
        self.assertNotRegex(toma, r'\b[Ss]he\b')
        self.assertEqual(toma.count('Toma'), 3)
        archive = CPK(str(ROOT / 'work/lib/MTZKN_KW.CPK'))
        for mid in ('library.kw_000:r_8af3edbe9ec72dcb',
                    'library.kw_000:r_cade0f7500a291f5'):
            d = self.catalog.definition(mid)
            self.assertEqual(d['source_status'], 'available')
            raw = archive.read(next(e for e in archive.files
                                    if e['id'] == d['context']['member']))
            self.assertEqual(d['source'], zukan.parse(raw)[d['context']['field']])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),
                             d['context']['source_sha256'])

    def test_minmay_sarcasm_keeps_both_keyword_links(self):
        for mid in ('stage0085a_03:r_ffe0fca26da5cd38',
                    'stage0089a_03:r_0c18da7b3a37825d'):
            self.assertEqual(self.catalog.text(mid),
                             "$$シェリル$$\n「You're quite the 《$$リン・ミンメイ$$》...」")
            self.assertEqual(self.catalog.definition(mid)['source'],
                             'シェリル\n「とんだ《リン・ミンメイ》ね…」')

    def test_sphere_title_and_single_creator(self):
        self.assertIn('my Quarreling Twins',
                      self.expanded('stage0083_04:r_79c90de32a79212d'))
        self.assertIn('Just like quarreling twins',
                      self.catalog.text('stage0097_04:r_889b93ef12326ef0'))
        for mid in ('stage0085a_03:r_182faded068c15ed',
                    'stage0089a_03:r_291280e5f7eb9d70'):
            self.assertIn('the Shadow Angel, Toma, who created him', self.expanded(mid))

    def test_all_affected_stage_terms_structure_charset_and_width(self):
        self.assertTrue(check_stage.widths_ready(), 'Required PS3 font unavailable')
        mapping = json.loads((ROOT / 'work/build_0.9.1_ps3_20261009/pairs.json').read_text())
        special = {'stage0083_04:r_79c90de32a79212d',
                   'stage0085a_03:r_ffe0fca26da5cd38',
                   'stage0089a_03:r_0c18da7b3a37825d'}
        count = 0
        for mid, row in self.rows.items():
            if not mid.startswith('stage'):
                continue
            text = row['text']
            if mid not in special and not any(t in text for t in
                    ('$$堕天翅$$', '$$頭翅$$', '$$ポロン$$')):
                continue
            count += 1
            record = {'sha': mid, 'jp': self.catalog.definition(mid)['source']}
            self.assertEqual(check_stage.check([record], {mid: text}, True,
                                              mapping, self.index), [], mid)
        self.assertGreaterEqual(count, 56)


if __name__ == '__main__':
    unittest.main()
