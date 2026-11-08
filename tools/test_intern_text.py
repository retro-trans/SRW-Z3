"""Bounded byte-addressed immutable text storage."""
import unittest
from unittest.mock import patch
import eboot


class InternTextTests(unittest.TestCase):
    def test_exact_suffix_and_unaligned_successor(self):
        blob = bytearray(128)
        segs = [dict(off=0, va=0x1000, filesz=128, memsz=128)]
        with patch.object(eboot, 'NAME_STR', 0x1000):
            first, cursor = eboot.intern_text(blob, segs, b'Alpha\nBeta\0', 0, 128)
            tail, unchanged = eboot.intern_text(blob, segs, b'Beta\0', cursor, 128)
            other, end = eboot.intern_text(blob, segs, b'Gamma\0', cursor, 128)
        self.assertEqual((first, tail, other), (0x1000, 0x1006, 0x100b))
        self.assertEqual((cursor, unchanged, end), (11, 11, 17))
        self.assertEqual(blob[:end], b'Alpha\nBeta\0Gamma\0')

    def test_no_overflow_or_occupied_storage(self):
        blob = bytearray(32)
        segs = [dict(off=0, va=0x1000, filesz=32, memsz=32)]
        with patch.object(eboot, 'NAME_STR', 0x1000):
            with self.assertRaises(ValueError):
                eboot.intern_text(blob, segs, b'long\0', 30, 32)
            blob[1] = 1
            with self.assertRaises(AssertionError):
                eboot.intern_text(blob, segs, b'new\0', 0, 32)
        self.assertEqual(len(blob), 32)


if __name__ == '__main__':
    unittest.main()
