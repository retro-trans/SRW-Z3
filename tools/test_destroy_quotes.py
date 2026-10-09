"""Read-only: shot-down quote hooks load exactly, point at the ELF, explicit line keys."""
from pathlib import Path
import unittest
import eboot
import trdata
import destroy_quotes as b


class DestroyQuoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        trdata.use_glossary('analysis/glossary.json')
        cls.loaded = eboot.load_ui_hook()
        cls.hooks = b.hooks()
        cls.elf = Path('work/EBOOT_dec.elf').read_bytes()

    def test_every_description_is_an_exact_hook(self):
        self.assertEqual(len(self.hooks), 146)
        for jp, en in self.hooks.items():
            self.assertEqual(self.loaded[jp], en)
            self.assertNotIn(jp, eboot.UI_PREFIX)
            self.assertNotIn(jp, eboot.UI_JOINED)

    def test_keys_are_whole_strings_in_the_executable(self):
        # resident keys must be complete NUL-delimited strings, never fragments
        for jp in self.hooks:
            self.assertIn(b'\0' + jp.encode('cp932') + b'\0', self.elf)
            self.assertIn(jp, eboot.UI_ELF_RESIDENT)

    def test_two_line_quotes_have_line_keys(self):
        # the map dialogue window draws one line per call (0.6.25 showed
        # Alto's two-line quote in Japanese); lines are own copies, not resident
        lines = b.line_hooks()
        for jp, en in lines.items():
            self.assertEqual(self.loaded[jp], en)
            self.assertNotIn(jp, eboot.UI_ELF_RESIDENT)
        self.assertEqual(lines['「駄目か…！'], '「No good...!')
        self.assertEqual(lines['　スカル４、離脱する！」'], '　Skull 4, disengaging!」')
        self.assertEqual(lines['スカル４、離脱する！」'], 'Skull 4, disengaging!」')
        for jp, en in self.hooks.items():
            self.assertEqual(jp.count('\n'), en.count('\n'), jp)

    def test_michel_is_translated(self):
        self.assertEqual(self.hooks['「ミスった…！　スカル２、撤退する！」'],
                         '「I messed up...! Skull 2, withdrawing!」')


if __name__ == '__main__':
    unittest.main()
