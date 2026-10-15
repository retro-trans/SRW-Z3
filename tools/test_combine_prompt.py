"""Combination screenshot coverage without building or installing a game."""
import json
from pathlib import Path
import struct
import sys
import unittest

import combine_prompt
import eboot
import localization

ROOT = Path(__file__).resolve().parents[1]


class CombinePromptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = localization.Catalog()
        cls.source = (ROOT / 'work/EBOOT_dec.elf').read_bytes()
        build = ROOT / 'work/build_0.9.1_ps3_20261009'
        cls.mapping = json.loads((build / 'pairs.json').read_text())
        cls.widths = {int(k): v for k, v in json.loads((build / 'widths.json').read_text()).items()}
        cls.labels = {cls.catalog.definition(mid)['source']: cls.catalog.text(mid)
                      for mid, _, _ in combine_prompt.BINDINGS}

    def test_source_identity_and_shared_translation(self):
        combine_prompt.check_source(self.source)
        loaded = eboot.load_commands(eboot.UI_UTF8_FILE)
        for jp, en in self.labels.items():
            self.assertEqual(loaded[jp], en)
        self.assertEqual(list(self.labels.values()), [
            'Once you combine,',
            'you cannot return to your current form on this map.',
            'Do you want to combine?'])

    def test_relocation_preserves_gameplay_and_native_strings(self):
        data = bytearray(self.source)
        eboot.add_segment(data)
        segs = eboot._segments(data)
        result = eboot.command_labels(data, segs, self.labels,
            eboot._off(segs, eboot.NAME_STR), self.mapping, self.widths, window=False)
        self.assertEqual(result[:3], (0, 3, []))
        combine_prompt.check(data, self.mapping, self.widths)
        table = eboot.unicode_table(self.source, eboot._segments(self.source))
        allowed = set(range(table + 2*0x120, table + 2*0x17f))
        header = next(s['hdr'] for s in segs if s['va'] == eboot.EXT_VA)
        allowed.update(range(header, header+56))
        for mid, va, ref in combine_prompt.BINDINGS:
            allowed.update(range(ref, ref+4))
            self.assertEqual(eboot._cstr(data, eboot._off(segs, va)),
                             self.catalog.definition(mid)['source'].encode('utf-8'))
        self.assertTrue(all(a == b or i in allowed
                            for i, (a, b) in enumerate(zip(self.source, data))))

    def test_unknown_pointer_is_rejected(self):
        for _, _, ref in combine_prompt.BINDINGS:
            data = bytearray(self.source)
            struct.pack_into('>I', data, ref, 0)
            with self.assertRaises(AssertionError):
                combine_prompt.check_source(data)

    def test_vita_native_source_eligibility(self):
        sys.path.insert(0, str(ROOT / 'platforms/vita'))
        from inspect_vwf import load, segment
        import ui_text
        data, info = load()
        region, base = segment(data, info, 0)
        self.assertIn('ui_utf8', ui_text.GROUPS)
        for jp, va in zip(self.labels, (0x81259aac, 0x81259a44, 0x81259ac8)):
            key = b'\0' + jp.encode('utf-8') + b'\0'
            self.assertEqual(region.count(key), 1)
            self.assertEqual(base + region.index(key) + 1, va)
        # Native exact match is eligibility, not installed-hook/runtime proof.


if __name__ == '__main__':
    unittest.main()
