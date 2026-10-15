"""Missing weapon help: native identities and isolated in-memory text edit."""
import json
from pathlib import Path
import struct
import sys
import unittest

import eboot
import localization
import weapon_effect_labels as labels

ROOT = Path(__file__).resolve().parents[1]


class DisabledEffectHelpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = localization.Catalog()
        cls.jp = cls.catalog.definition(labels.DISABLED_HELP_ID)['source']
        cls.en = cls.catalog.text(labels.DISABLED_HELP_ID)
        cls.source = (ROOT / 'work/EBOOT_dec.elf').read_bytes()
        build = ROOT / 'work/build_0.9.1_ps3_20261009'
        cls.mapping = json.loads((build / 'pairs.json').read_text())
        cls.widths = {int(k): v for k, v in json.loads((build / 'widths.json').read_text()).items()}

    def test_source_identity_and_shared_loader(self):
        labels.check_help_source(self.source)
        self.assertEqual(eboot.load_commands(eboot.UI_UTF8_FILE)[self.jp], self.en)
        self.assertEqual(len(self.en.splitlines()), 3)
        for phrase in ('target unit\'s pilot', 'attacking', 'Maximum Break',
                       'counterattacking', 'Support Attack', '1 turn',
                       'barrier or similar effect reduces damage to 0'):
            self.assertIn(phrase, self.en)

    def test_utf8_relocation_isolated_from_gameplay_and_original_text(self):
        data = bytearray(self.source)
        eboot.add_segment(data)
        segs = eboot._segments(data)
        result = eboot.command_labels(data, segs, {self.jp: self.en},
            eboot._off(segs, eboot.NAME_STR), self.mapping, self.widths, window=False)
        self.assertEqual(result[:3], (0, 1, []))
        labels.check_help(data, self.mapping, self.widths,
                          ((labels.DISABLED_HELP_ID, labels.DISABLED_HELP_VA,
                            labels.DISABLED_HELP_REF),))
        table = eboot.unicode_table(self.source, eboot._segments(self.source))
        allowed = set(range(labels.DISABLED_HELP_REF, labels.DISABLED_HELP_REF+4))
        allowed.update(range(table+2*0x120, table+2*0x17f))
        header = next(s['hdr'] for s in segs if s['va'] == eboot.EXT_VA)
        allowed.update(range(header, header+56))
        self.assertTrue(all(a == b or i in allowed
                            for i, (a, b) in enumerate(zip(self.source, data))))
        original_off = eboot._off(segs, labels.DISABLED_HELP_VA)
        self.assertEqual(eboot._cstr(data, original_off), self.jp.encode('utf-8'))

    def test_unknown_pointer_is_rejected(self):
        data = bytearray(self.source)
        struct.pack_into('>I', data, labels.DISABLED_HELP_REF, 0)
        with self.assertRaises(AssertionError):
            labels.check_help_source(data)

    def test_vita_has_its_own_native_source_and_shared_group(self):
        sys.path.insert(0, str(ROOT / 'platforms/vita'))
        from inspect_vwf import load, segment
        import ui_text
        data, info = load()
        region, base = segment(data, info, 0)
        key = b'\0' + self.jp.encode('utf-8') + b'\0'
        self.assertEqual(region.count(key), 1)
        self.assertEqual(base + region.index(key) + 1, 0x81284b14)
        self.assertIn('ui_utf8', ui_text.GROUPS)
        # This proves source eligibility, not hook installation or rendering.


if __name__ == '__main__':
    unittest.main()
