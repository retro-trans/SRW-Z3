import unittest

import tokenise_dlc_catalog as D


class DlcTokenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index, cls.by_first = D.T.build_index()

    def test_visible_name_becomes_bare_ship_token(self):
        self.assertEqual(D.normalize('マクロス・クォーター', 'Macross Quarter',
                                    self.index, self.by_first), '$$マクロス・クォーター$$')

    def test_kiriko_joke_is_not_chirico(self):
        self.assertEqual(D.normalize('キリ子とキリコ', 'Kiriko and Chirico',
                                    self.index, self.by_first), 'Kiriko and $$キリコ$$')

    def test_robot_zero_is_not_pilot_zero(self):
        self.assertEqual(D.normalize('ゼロ', 'Zero', self.index, self.by_first), 'Zero')

    def test_numeric_robot_name_cannot_capture_percentage(self):
        self.assertIn('ダブルオー', self.index)
        self.assertEqual(D.normalize('ダブルオー', '00 can run at 100%.',
                                    self.index, self.by_first), '00 can run at 100%.')

    def test_unknown_group_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unknown DLC groups'):
            D.plan(['dlc_jigoku0999_03'])

    def test_mount_akagi_is_not_the_pilot(self):
        self.assertEqual(D.normalize('赤城山', 'Mount Akagi',
                                    self.index, self.by_first), '$$赤城山$$')

    def test_generic_titles_do_not_become_characters(self):
        self.assertEqual(D.normalize('先生、ボス', 'Sensei, Boss',
                                    self.index, self.by_first), 'Sensei, Boss')

    def test_contextual_nicknames_require_manual_review(self):
        self.assertEqual(D.normalize('ナイト、仮免、赤い悪魔',
                                    'Knight, Learner, Red Devil',
                                    self.index, self.by_first),
                         'Knight, Learner, Red Devil')

    def test_geminaid_is_not_the_planet_prefix(self):
        self.assertEqual(D.normalize('ジェミナイド', 'Geminaids',
                                    self.index, self.by_first), '$$ジェミナイド$$s')

    def test_dai_gurren_is_not_short_team_gurren(self):
        self.assertEqual(D.normalize('大グレン団', 'Team Dai-Gurren',
                                    self.index, self.by_first), '$$大グレン団$$')

    def test_selected_group_does_not_emit_other_members(self):
        group = 'dlc_jigoku0301_03'
        changes, patch = D.plan([group])
        self.assertTrue(all(mid.startswith(group + ':') for mid in changes))
        for line in patch.splitlines():
            if line.startswith('*** Update File:'):
                self.assertTrue(line.endswith('/' + group + '.json'))

    def test_non_dialogue_groups_are_supported_without_touching_dialogue(self):
        for group in sorted(D.NON_DIALOGUE_GROUPS):
            changes, patch = D.plan([group])
            self.assertTrue(all(mid.startswith(group + ':') for mid in changes))
            for line in patch.splitlines():
                if line.startswith('*** Update File:'):
                    self.assertTrue(line.endswith('/' + group + '.json'))


if __name__ == '__main__':
    unittest.main()
