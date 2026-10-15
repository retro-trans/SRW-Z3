"""In-memory coverage for the Oct 9 ending screenshots; no game build."""
import json
from pathlib import Path
import struct
import unittest

import check_stage
import build_project
import eboot
import ending_cast
import ending_teaser
import ending_cards
from cpk import CPK
import localization
import terms
import trdata
from intermission_layout import ink


class EndingReports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        trdata.use_glossary('analysis/glossary.json')
        build = Path('work/build_0.6.25_english_20261003')
        cls.mapping = json.loads((build/'pairs.json').read_text())
        cls.widths = {int(k): v for k, v in json.loads((build/'widths.json').read_text()).items()}

    def test_all_four_reported_dialogue_rows(self):
        cat = localization.Catalog()
        idx = check_stage.glossary_index()
        ids = ('stage0098a_03:r_a12e3e130d896ff7',
               'stage0098a_03:r_b6f7b219eb4bd64b',
               'stage0098a_03:r_199a6e6247ffb58b',
               'stage0099_04:r_6c3c0ada303bce08')
        for mid in ids:
            en = cat.text(mid)
            self.assertTrue(en.endswith('」'), mid)
            self.assertEqual(check_stage.check(
                [{'sha': mid, 'jp': cat.definition(mid)['source']}], {mid: en},
                measure=False, mapping=self.mapping, term_idx=idx), [])
            for line in terms.expand(en, idx).splitlines()[1:]:
                self.assertLessEqual(ink(line, self.mapping, self.widths, 32), 1070, (mid, line))

    def test_complete_cast_names_and_source_guard(self):
        rows = ending_cast.rows()
        self.assertEqual(len(rows), 646)
        by_row = {(off - 20) // ending_cast.STRIDE: jp for off, jp in rows}
        hooks = ending_cast.hooks()
        self.assertEqual(len(hooks), 617)
        self.assertEqual(set(hooks), {jp for _, jp in rows})
        self.assertEqual(hooks[by_row[4]], 'Watta Takeo / Satomi Majima')
        self.assertEqual(hooks[by_row[7]], 'Touhachirou Kinoshita / Tokio Shoji')
        self.assertEqual(hooks[by_row[12]], 'Gura King Jr. / Mitsuki Saiga')
        self.assertEqual(hooks[by_row[265]], 'Taketora / Shuichi Takemasa')
        self.assertEqual(hooks[by_row[799]], 'Makoto Asanuma')
        self.assertEqual(hooks[by_row[193]],
                         'Gurren Lagann Movie: The Lights in the Sky Are Stars')
        self.assertNotIn(1, by_row)  # Blank native scroll rows are not hooked.
        with self.assertRaises(AssertionError):
            ending_cast.rows(b'not the original credits')
        loaded = eboot.load_ui_hook()
        for jp, en in hooks.items():
            self.assertEqual(loaded[jp], en)
            self.assertNotIn(jp, eboot.UI_PREFIX | eboot.UI_JOINED | eboot.UI_KEY_VWF)

    def test_staff_catalog_and_provisional_audit(self):
        cat = localization.Catalog()
        doc = cat.document('localization/locales/en/ending_staff.json')['messages']
        self.assertEqual(len(doc), 397)
        audit = json.loads(Path('localization/reviews/ending_staff_romanizations.json')
                           .read_text(encoding='utf-8'))['provisional']
        self.assertEqual(len(audit), 101)
        for mid, row in doc.items():
            self.assertEqual(row['status'], 'translated', mid)
            self.assertEqual(row['text'], cat.text(mid))
            self.assertTrue(row['text'].isascii(), mid)
            self.assertNotIn('\n', row['text'], mid)
        for mid, spelling in audit.items():
            self.assertEqual(cat.text(mid), spelling, mid)

    def test_credit_keys_preserve_duplicate_cp932_encodings(self):
        keys = ending_cast.source_keys()
        affected = [(off - 20) // ending_cast.STRIDE
                    for off, jp in ending_cast.rows()
                    if keys[jp] != jp.encode('cp932')]
        self.assertEqual(affected, [106, 264])
        by_row = {(off - 20) // ending_cast.STRIDE: jp
                  for off, jp in ending_cast.rows()}
        self.assertIn(bytes.fromhex('fbfc'), keys[by_row[106]])
        self.assertIn(bytes.fromhex('faba'), keys[by_row[264]])
        self.assertEqual(ending_cast.hooks()[by_row[106]], 'Noriko Takaya / Noriko Hidaka')
        self.assertEqual(ending_cast.hooks()[by_row[264]], 'Kanji Suzumori / Yoshinori Sonobe')

    def test_relocated_cast_hook_table(self):
        original = Path('work/EBOOT_dec.elf').read_bytes()
        glossary = json.loads(Path('analysis/glossary.json').read_text(encoding='utf-8'))
        names = {row['jp']: row['en'] for row in glossary['terms'] if row['en']}
        all_names = dict(names)
        for path in sorted(Path('translation/library').glob('*.json')):
            all_names.update(trdata.names(str(path)))
        old_hook_set = eboot.HOOK_ALL_SET
        self.addCleanup(setattr, eboot, 'HOOK_ALL_SET', old_hook_set)
        eboot.HOOK_ALL_SET = set(all_names)
        weapons = json.loads(Path('translation/weapons.json').read_text(encoding='utf-8'))
        names = dict(weapons, **names)
        names = dict(build_project.load_labels(), **names)
        names.update(trdata.assemble('translation/library', 'kw',
                     trdata.ambiguous_terms('analysis/glossary.json'))[1])
        blob, report = eboot.patch(original, names, self.mapping, widths=self.widths)
        segs = eboot._segments(blob)
        count, skipped, *_ = report['hook']
        self.assertEqual(skipped, 0)
        self.assertLessEqual(report['battle_name_transport_end'],
                             eboot._off(segs, eboot.EXT_VA) + eboot.EXT_SIZE)
        self.assertGreater(eboot.verify(original, blob, names, self.mapping,
                                       report['vwf']), 0)
        entries = {}
        pos = eboot._off(segs, eboot.NAME_TBL)
        for _ in range(count):
            key, value = struct.unpack_from('>II', blob, pos)
            entries[bytes(eboot._cstr(blob, eboot._off(segs, key)))] = (
                value & 0xc0000000,
                bytes(eboot._cstr(blob, eboot._off(segs, value & 0x3fffffff))))
            pos += 8
        ending_cast.check_hooks(entries, self.mapping, self.widths)
        ending_cast.check_production(original,blob,self.mapping,self.widths)

    def test_teaser_source_quads_and_edit_isolation(self):
        cpk = CPK('work/orig/EFFPS3.CPK')
        original = cpk.read(next(f for f in cpk.files if f['id'] == ending_teaser.MEMBER))
        font = 'E:/RPCS3/dev_flash/data/font/SCE-PS3-RD-B-LATIN.TTF'
        built = ending_teaser.apply(original, font)
        ending_teaser.verify(original, built, font)
        self.assertNotEqual(original, built)
        with self.assertRaises(AssertionError):
            ending_teaser.apply(built, font)

    def test_remaining_teaser_cards_and_wrong_source_rejection(self):
        cpk = CPK('work/orig/EFFPS3.CPK')
        font = 'E:/RPCS3/dev_flash/data/font/SCE-PS3-RD-B-LATIN.TTF'
        self.assertEqual(set(ending_cards.SOURCES), {325,327,328})
        self.assertEqual(sum(map(len,ending_cards.BLOCKS.values())),14)
        for ident in ending_cards.SOURCES:
            with self.subTest(member=ident):
                original=cpk.read(next(f for f in cpk.files if f['id']==ident))
                built=ending_cards.apply(original,font,ident)
                ending_cards.verify(original,built,font,ident)
                with self.assertRaises(AssertionError):
                    ending_cards.apply(built,font,ident)


if __name__ == '__main__':
    unittest.main()
