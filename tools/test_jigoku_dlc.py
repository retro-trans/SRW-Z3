"""Source-binding regressions and exhaustive DLC dialogue coverage."""
import copy
import json
import unittest
from unittest.mock import Mock
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_jigoku_dlc as dlc
import localization


class JigokuDlcTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((dlc.ROOT / 'platforms/ps3/dlc_jigoku.json').read_text())
        cls.catalog = localization.Catalog()
        cls.opening = next(b for b in cls.manifest['members']
                           if b['group'] == 'dlc_jigoku0301_03')

    def test_all_registered_members_match_native_sources(self):
        self.assertTrue(dlc.check_stage.widths_ready())
        native, pending = dlc.coverage(self.manifest, self.catalog)
        self.assertEqual(len(native), 53)
        self.assertEqual(sum(b['records'] for b in native.values()), 5633)
        self.assertEqual(pending, [], 'The accepted all-DLC source set must stay complete')
        self.assertEqual(sum(dlc.verify_member(b, self.catalog)
                             for b in self.manifest['members']),
                         sum(b['records'] for g, b in native.items() if g not in pending))

    def test_source_hash_change_is_rejected(self):
        binding = dict(self.opening, source_sha256='0' * 64)
        with self.assertRaisesRegex(ValueError, 'hash changed'):
            dlc.verify_member(binding, self.catalog)

    def test_count_change_is_rejected(self):
        binding = dict(self.opening, records=91)
        with self.assertRaisesRegex(ValueError, 'count mismatch'):
            dlc.verify_member(binding, self.catalog)

    def test_record_identity_change_is_rejected(self):
        binding = self.opening
        rows = copy.deepcopy(self.catalog.dialogue_records(binding['group']))
        rows[0]['pid'] = 'pid_WRONG'
        catalog = Mock()
        catalog.dialogue_records.return_value = rows
        with self.assertRaisesRegex(ValueError, 'binding mismatch'):
            dlc.verify_member(binding, catalog)

    def test_missing_runtime_placeholder_is_rejected(self):
        binding = self.opening
        rows = copy.deepcopy(self.catalog.dialogue_records(binding['group']))
        row = next(r for r in rows if '$l' in r['en'])
        row['en'] = row['en'].replace('$l', 'Hibiki')
        catalog = Mock()
        catalog.dialogue_records.return_value = rows
        with self.assertRaisesRegex(ValueError, 'escapes'):
            dlc.verify_member(binding, catalog, measure=False)

    def test_all_five_gift_scenes_are_consistent(self):
        scenes = [self.catalog.dialogue_records(b['group'])
                  for b in self.manifest['members']
                  if b['group'] in {'dlc_jigoku%04d_03' % n for n in range(327, 332)}]
        self.assertEqual(len(scenes), 5)
        for scene in scenes[1:]:
            self.assertEqual([(r['sha'], r['en']) for r in scenes[0]],
                             [(r['sha'], r['en']) for r in scene])

    def test_dlc_is_not_enrolled_as_disc_sdat(self):
        from platforms.ps3.manifest import STAGES
        paths = {m['trans'] for s in STAGES for m in s['members']}
        for b in self.manifest['members']:
            self.assertNotIn('translation/' + b['group'] + '.json', paths)
        self.assertEqual(self.manifest['delivery_status'], 'source_only')

    def test_music_title_correction_is_shared_with_base_script(self):
        ids = ['stage0022_04:r_b05f6a6e8f3d9b24',
               'stage0054_04:r_24e1a808a1609a1a',
               'stage0072_04:r_6fd81f4abebe60c5']
        self.assertEqual(self.catalog.text('glossary:totsugeki_love_heart'),
                         'Totsugeki Love Heart')
        for mid in ids:
            self.assertIn('$$突撃ラブハート$$', self.catalog.text(mid))
            self.assertNotIn('Assault Love Heart', self.catalog.text(mid))
        for group in {mid.split(':')[0] for mid in ids}:
            rows = self.catalog.dialogue_records(group)
            self.assertEqual(dlc.check_stage.check(
                rows, {row['sha']: row['en'] for row in rows}, measure=True), [])

    def test_coverage_does_not_treat_first_batch_as_complete(self):
        native, pending = dlc.coverage(self.manifest, self.catalog)
        first = {'dlc_jigoku0301_03', 'dlc_jigoku0301_04'} | {
            'dlc_jigoku%04d_03' % n for n in range(327, 332)}
        manifest = dict(self.manifest, members=[b for b in self.manifest['members'] if b['group'] in first])
        catalog = Mock(manifest={'groups': list(first)})
        _, missing = dlc.coverage(manifest, catalog)
        self.assertEqual(len(missing), 46)
        self.assertEqual(sum(native[g]['records'] for g in missing), 5427)

    def test_suzune_teacher_address_is_not_mazinger_sensei(self):
        for group in ('dlc_jigoku0301_03', 'dlc_jigoku0301_04',
                      'dlc_jigoku0303_03', 'dlc_jigoku0305_03', 'dlc_jigoku0305_04'):
            for row in self.catalog.dialogue_records(group):
                self.assertNotIn('$$先生$$', row['en'])
        self.assertIn('Sensei', self.catalog.text('dlc_jigoku0301_03:r_1d6bc48b7f246730'))

    def test_bobby_addresses_jeffrey_not_mazinger_boss(self):
        self.assertEqual(self.catalog.text('stage0023_04:r_2113dcbabdfc758a'),
                         '$$ボビー$$\n「OK, boss!」')

    def test_tanaka_polite_address_does_not_add_commander_rank(self):
        for suffix in ('r_1c0f94acd5a8a143', 'r_44f4742c3dcce39a'):
            text = self.catalog.text('dlc_jigoku0303_04:' + suffix)
            self.assertIn('Mr. $$田中$$', text)
            self.assertNotIn('Commander', text)
            self.assertNotIn('$$田中司令$$', text)


if __name__ == '__main__':
    unittest.main()
