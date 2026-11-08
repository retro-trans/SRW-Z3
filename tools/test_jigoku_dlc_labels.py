"""Native DLC label coverage and role/boundary regressions."""
import copy
import unittest
from unittest.mock import Mock

import jigoku_dlc_labels as L
import localization


class DlcLabelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = localization.Catalog()
        cls.definitions, cls.locale = L.check_catalog(cls.catalog)
        cls.answers = {category: {jp: cls.catalog.text(L.message_id(category, jp))
                      for jp in strings} for category, strings in L.sources().items()}

    def test_all_195_labels_and_835_native_occurrences(self):
        self.assertEqual(len(self.definitions), 195)
        self.assertEqual(sum(d['context']['occurrences'] for d in self.definitions.values()), 835)
        self.assertTrue(all(d['context']['delivery_status'] == 'source_only'
                            for d in self.definitions.values()))

    def test_practice_opponents_are_victory_targets(self):
        for jp in ['グレンラガンの撃墜。', 'ガンバスターの撃墜。',
                   'Ｍ９　ガーンズバック（マオ）の撃墜。', '真ゲッター１の撃墜。']:
            mid = L.message_id('operation_condition', jp)
            self.assertEqual(self.definitions[mid]['context']['roles'], ['victory'])
            self.assertTrue(self.locale[mid]['text'].startswith('Shoot down '))

    def test_missing_label_rejected(self):
        answers = copy.deepcopy(self.answers)
        answers['team_label'].pop('？？？')
        with self.assertRaisesRegex(ValueError, 'Missing or extra'):
            L.prepare(answers)

    def test_changed_line_boundary_rejected(self):
        answers = copy.deepcopy(self.answers)
        jp = next(k for k in answers['operation_condition'] if '\n' in k)
        answers['operation_condition'][jp] = answers['operation_condition'][jp].replace('\n', ' ')
        with self.assertRaisesRegex(ValueError, 'row boundaries'):
            L.prepare(answers)

    def test_unknown_glossary_rejected(self):
        answers = copy.deepcopy(self.answers)
        answers['team_label']['？？？'] = '$$nonexistent-term$$'
        with self.assertRaises(SystemExit):
            L.prepare(answers)

    def test_changed_role_rejected(self):
        catalog = Mock(wraps=self.catalog)
        doc = copy.deepcopy(self.catalog.document('localization/messages/' + L.GROUP + '.json'))
        doc['messages'][L.message_id('operation_condition', 'グレンラガンの撃墜。')]['context']['roles'] = ['defeat']
        catalog.document.return_value = doc
        with self.assertRaisesRegex(ValueError, 'context changed'):
            L.check_catalog(catalog)


if __name__ == '__main__':
    unittest.main()
