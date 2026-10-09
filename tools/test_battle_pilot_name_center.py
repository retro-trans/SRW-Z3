"""Battle-preview pilot names centre by rendered width (emulated stub)."""
import json
from pathlib import Path
import struct
import unittest

from check_search_layout import execute
from cpk import CPK
import digraph
import eboot
import pilot_name_layout as layout
import search_layout

ROOT = Path('work/build_0.6.24_english_20260930')


class BattlePilotNameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = json.loads((ROOT/'pairs.json').read_text())
        elf = (ROOT/'EBOOT.BIN').read_bytes()
        segs = eboot._segments(elf)
        at = eboot._off(segs, eboot.TABLE_VA)
        cls.widths = elf[at:at+eboot.ATLAS_CELLS]
        k = CPK('work/orig/AIDDATAPACK.CPK'); cls.ui = k.read(k.files[0])
        cls.code = search_layout.stub()

    def test_stub_still_fits_its_cave(self):
        self.assertLessEqual(len(self.code), 0x400)

    def test_long_name_is_centred_by_rendered_width(self):
        layout.check_ui(self.ui)
        raw = digraph.encode_mixed('Firebug Trooper', self.mapping)
        width = sum(self.widths[digraph.cell_index(int.from_bytes(raw[i:i+2], 'big'))]
                    for i in range(0, len(raw), 2))*25/32
        for row in layout.BATTLE:
            data = self.ui[row:row+32]
            pc, x = execute(self.code, self.widths, raw, row, 200.0, (25, 25, 24),
                            mode=0, record_data=data)
            self.assertEqual(pc, 0x140f4, hex(row))       # measured left-edge draw
            self.assertAlmostEqual(x + width/2, 200.0)

    def test_neighbouring_weapon_template_keeps_native_path(self):
        weapon = 0x9d994                                   # reference 0x4d16, just past the run
        self.assertEqual(struct.unpack_from('>I', self.ui, weapon)[0], 0x4d16)
        raw = digraph.encode_mixed('Firebug Trooper', self.mapping)
        self.assertEqual(execute(self.code, self.widths, raw, weapon, 200.0, (25, 25, 24),
                                 mode=0, record_data=self.ui[weapon:weapon+32]),
                         (0x14954, 200.0))


if __name__ == '__main__':
    unittest.main()
