"""Guard the one reviewed native speaker repair without changing legacy IDs."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'platforms/vita'))
from category_port import stage_records
from build_test import patch_script, verify_script
from cpk import CPK
import luarec
import localization
from prepare_translation import match_records


class Stage78IdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = CPK('work/vita/decrypted_PCSG00264/DATA/STAGE/STG0078.cpk')
        cls.raw = archive.read(next(e for e in archive.files if e['id'] == 3))

    def test_exact_native_header_repairs_only_ray(self):
        old = luarec.records(self.raw.decode('cp932'))
        new = stage_records(self.raw, 'stage0078_03')
        differences = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(len(differences), 1)
        a, b = differences[0]
        self.assertEqual(a['pid'], 'pid_SINZI')
        self.assertEqual(b, dict(a, pid='pid_RAYM'))
        self.assertEqual(stage_records(self.raw, 'unrelated'), old)

    def test_changed_native_source_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'source changed'):
            stage_records(self.raw+b'\r\n', 'stage0078_03')

    def test_packer_rechecks_same_native_identity_and_preserves_headers(self):
        records = stage_records(self.raw, 'stage0078_03')
        rows = [dict(row, en='Test') for row in records]
        # Preserve the native control/link structure in this codec fixture.
        from text_codec import CONTROL
        for row in rows:
            row['en'] = 'Test' + ''.join(CONTROL.findall(row['jp']))
            row['en'] += '《Test》' * row['jp'].count('《')
        mapping = {char: 0x8740+index for index, char in enumerate('Test')}
        packed, stats = patch_script(self.raw, rows, mapping,
            layout_check=lambda text, payload: None,
            record_reader=lambda raw: stage_records(raw, 'stage0078_03'))
        verify_script(self.raw, packed, rows, mapping)
        self.assertEqual(len(stats), 369)
        self.assertEqual(next(row['speaker'] for row in stats
                             if (row['event'], row['ordinal']) == ('t_10', 41)), 'pid_RAYM')

    def test_all_shared_identities_match_native(self):
        records = localization.Catalog().dialogue_records('stage0078_03')
        self.assertEqual(len(match_records(records, stage_records(self.raw, 'stage0078_03'))), 369)


if __name__ == '__main__':
    unittest.main()
