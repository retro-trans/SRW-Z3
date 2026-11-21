"""Suffix allocation order must preserve every native UTF-8 label referent."""
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import eboot
import trdata


class LabelStorageTests(unittest.TestCase):
    def test_real_noncommand_labels_keep_bytes_with_less_storage(self):
        trdata.use_glossary('analysis/glossary.json')
        original = bytearray(Path('work/EBOOT_dec.elf').read_bytes())
        eboot.add_segment(original)
        segs = eboot._segments(original)
        root = Path('work/output/build_0.9.6_ps3')
        mapping = json.loads((root / 'pairs.json').read_text())
        widths = {int(k): v for k, v in json.loads((root / 'widths.json').read_text()).items()}
        labels = eboot.load_commands(eboot.UI_UTF8_FILE)
        start = eboot._off(segs, eboot.NAME_STR)
        old, new = bytearray(original), bytearray(original)
        # Former production order: the input mapping's insertion order.
        with patch.object(eboot, 'sorted', lambda values, **kw: list(values), create=True):
            before = eboot.command_labels(old, segs, labels, start, mapping, widths, window=False)
        after = eboot.command_labels(new, segs, labels, start, mapping, widths, window=False)
        self.assertEqual(before[:2], after[:2])
        self.assertEqual(sorted(before[2]), sorted(after[2]))
        self.assertEqual(before[4:], after[4:])
        self.assertLess(after[3], before[3])
        self.assertEqual(len(new), len(original))
        self.assertEqual(new[:512], original[:512])
        # Native code/rodata are identical. Only .data string pointers may
        # differ, and every changed pointer must resolve to identical bytes.
        data = segs[1]
        lo, hi = data['off'], data['off'] + data['filesz']
        self.assertEqual(new[:lo], old[:lo])
        changed = 0
        for at in range(lo, hi, 4):
            if old[at:at + 4] == new[at:at + 4]:
                continue
            a, b = (struct.unpack_from('>I', x, at)[0] for x in (old, new))
            self.assertGreaterEqual(a, eboot.NAME_STR)
            self.assertGreaterEqual(b, eboot.NAME_STR)
            self.assertEqual(eboot._cstr(old, eboot._off(segs, a)),
                             eboot._cstr(new, eboot._off(segs, b)))
            changed += 1
        self.assertGreater(changed, 0)
        self.assertEqual(new[hi:start], old[hi:start])
        print(f'UTF-8 storage: {before[3]-start} -> {after[3]-start} bytes; '
              f'{changed} moved referents preserve exact strings')


if __name__ == '__main__':
    unittest.main()
