"""Complete native weapon-effect help category, without building a game."""
import struct
import sys

import eboot
import weapon_effect_labels as labels
import test_disabled_effect_help as base_tests
from test_disabled_effect_help import ROOT


class WeaponEffectHelpTests(base_tests.DisabledEffectHelpTests):
    def test_complete_native_table_has_canonical_translations(self):
        self.assertEqual([ref for _, _, ref in labels.HELP_BINDINGS],
                         list(range(0x858bf8, 0x858c20, 4)))
        labels.check_help_source(self.source)
        loaded = eboot.load_commands(eboot.UI_UTF8_FILE)
        for mid, _, _ in labels.HELP_BINDINGS:
            definition = self.catalog.definition(mid)
            text = self.catalog.text(mid)
            self.assertTrue(text, mid)
            self.assertNotRegex(text, r'[ぁ-んァ-ヶ一-龯]')
            self.assertEqual(loaded[definition['source']], text, mid)

    def test_effect_names_already_cover_the_same_ten_entries(self):
        import audit_message_classes
        import trdata
        trdata.use_glossary(str(ROOT / 'analysis/glossary.json'))
        hooks = eboot.load_ui_hook()
        names = list(audit_message_classes.strings(self.source, 0x711510, 0x7115b0))
        self.assertEqual(len(names), 10)
        for _, jp in names:
            self.assertTrue(hooks[jp])
            self.assertNotRegex(hooks[jp], r'[ぁ-んァ-ヶ一-龯]')

    def test_all_ten_utf8_replacements_are_isolated_and_fit(self):
        data = bytearray(self.source)
        eboot.add_segment(data)
        segs = eboot._segments(data)
        texts = {self.catalog.definition(mid)['source']: self.catalog.text(mid)
                 for mid, _, _ in labels.HELP_BINDINGS}
        result = eboot.command_labels(data, segs, texts,
            eboot._off(segs, eboot.NAME_STR), self.mapping, self.widths, window=False)
        self.assertEqual(result[0] + result[1], 10)
        self.assertEqual(result[2], [])
        labels.check_help(data, self.mapping, self.widths)
        table = eboot.unicode_table(self.source, eboot._segments(self.source))
        allowed = set(range(table+2*0x120, table+2*0x17f))
        header = next(s['hdr'] for s in segs if s['va'] == eboot.EXT_VA)
        allowed.update(range(header, header+56))
        for mid, original_va, ref in labels.HELP_BINDINGS:
            allowed.update(range(ref, ref+4))
            jp = self.catalog.definition(mid)['source']
            off = eboot._off(segs, original_va)
            if struct.unpack_from('>I', data, ref)[0] == original_va:
                end = off + len(jp.encode('utf-8'))
                while self.source[end] == 0:
                    end += 1
                allowed.update(range(off, end))
            else:
                self.assertEqual(eboot._cstr(data, off), jp.encode('utf-8'), mid)
        self.assertTrue(all(a == b or i in allowed
                            for i, (a, b) in enumerate(zip(self.source, data))))

    def test_vita_native_sources_cover_whole_category(self):
        sys.path.insert(0, str(ROOT / 'platforms/vita'))
        from inspect_vwf import load, segment
        import ui_text
        data, info = load()
        regions = [segment(data, info, i)[0] for i in (0, 1)]
        self.assertIn('ui_utf8', ui_text.GROUPS)
        for mid, _, _ in labels.HELP_BINDINGS:
            jp = self.catalog.definition(mid)['source']
            key = b'\0' + jp.encode('utf-8') + b'\0'
            self.assertEqual(sum(region.count(key) for region in regions), 1, mid)
        # Native exact-match eligibility only; not a claim of runtime rendering.
