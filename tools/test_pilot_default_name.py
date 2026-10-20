"""Pilot Info's native spaced default name must reach the draw-time alias."""
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import digraph
import eboot
import status_name_separator as separator
import trdata
from test_status_name_separator import run_join
from test_ps3_link_identity import CPU


class PilotDefaultNameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        trdata.use_glossary('analysis/glossary.json')
        root = Path('work/build_0.9.2_ps3_20261015')
        cls.mapping = json.loads((root/'pairs.json').read_text(encoding='utf8'))
        cls.old = Path('work/ps3_hardware_0.9.2_20261015/EBOOT-two-load.elf').read_bytes()
        cls.new = bytearray(cls.old)
        segs = eboot._segments(cls.new)
        struct.pack_into('>I', cls.new, eboot._off(segs, eboot.NAME_SITE), eboot.NAME_ORIG)
        names = {t['jp']: t['en'] for t in
                 json.loads(Path('analysis/glossary.json').read_text(encoding='utf8'))['terms']
                 if t['en']}
        with patch.object(eboot, 'HOOK_ALL_SET', set(names)):
            cls.count, skipped, cls.end, *_ = eboot.name_hook(cls.new, segs, names, cls.mapping)
        assert skipped == 0
        cls.limit = eboot._off(segs, eboot.EXT_VA) + eboot.EXT_SIZE

    def joined(self, first='ヒビキ', last='カミシロ'):
        return (run_join(separator.expected(self.mapping), first.encode('cp932'))[:-1]
                + last.encode('cp932'))

    def draw(self, blob, raw):
        cpu = CPU(blob)
        source = 0x2400000
        cpu.put(source, raw+b'\0')
        cpu.r[3], cpu.r[7] = source, len(raw)
        cpu.run(eboot.NAME_SITE, {eboot.NAME_SITE+4})
        self.assertEqual(cpu.string(source), raw)  # saved/custom input stays untouched
        return cpu.string(cpu.r[3])

    def test_shipped_regression_and_fixed_native_draw(self):
        raw = self.joined()
        self.assertEqual(self.draw(self.old, raw), raw)
        self.assertEqual(self.draw(self.new, raw), digraph.encode_mixed(
            trdata._ex('$$ヒビキ・カミシロ$$'), self.mapping))

    def test_custom_names_and_exact_boundaries_pass_through(self):
        for raw in (self.joined('アキラ'), self.joined(last='ヤマダ'),
                    self.joined('アキラ', 'ヤマダ'), self.joined()+b'A',
                    self.joined()[:-2], b'Alex Smith', b''):
            with self.subTest(raw=raw):
                self.assertEqual(self.draw(self.new, raw), raw)

    def test_existing_names_still_translate(self):
        for jp, en in (('ヒビキ', 'Hibiki'), ('カミシロ', 'Kamishiro'),
                       ('ヒビキ・カミシロ', 'Hibiki Kamishiro')):
            self.assertEqual(self.draw(self.new, jp.encode('cp932')),
                             digraph.encode_mixed(en, self.mapping))

    def test_gate_rejects_shipped_gap_and_accepts_fixed_table(self):
        with self.assertRaisesRegex(AssertionError, 'alias missing'):
            separator.check_name_hook(self.old, self.mapping)
        separator.check_name_hook(self.new, self.mapping)
        separator.check(self.new, self.mapping)
        self.assertLess(self.end, self.limit)
        self.assertEqual(self.new[:0x300], self.old[:0x300])


if __name__ == '__main__':
    unittest.main()
