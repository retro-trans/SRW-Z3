"""Read-only native intro binding, boundaries, glossary and fit tests."""
import copy
import unittest
from unittest.mock import Mock

import jigoku_dlc_narration as N
import localization


class DlcNarrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = localization.Catalog()
        cls.answers, cls.problems = N.canonical_answers(cls.catalog)

    def test_all_24_pages_and_109_rows_pass(self):
        self.assertEqual(len(self.answers), 24)
        self.assertEqual(sum(map(len, self.answers.values())), 109)
        self.assertEqual(self.problems, [])

    def test_missing_stage_rejected(self):
        answers = dict(self.answers)
        del answers['DLC0301']
        with self.assertRaisesRegex(ValueError, 'coverage'):
            N.prepare(answers)

    def test_merged_rows_rejected(self):
        answers = copy.deepcopy(self.answers)
        answers['DLC0303'].pop(2)
        with self.assertRaisesRegex(ValueError, 'row count'):
            N.prepare(answers)

    def test_newline_rejected(self):
        answers = copy.deepcopy(self.answers)
        answers['DLC0301'][1] += '\nextra line'
        with self.assertRaisesRegex(ValueError, 'multiline'):
            N.prepare(answers)

    def test_unknown_glossary_and_oversize_rejected(self):
        answers = copy.deepcopy(self.answers)
        answers['DLC0301'][1] = '$$nonexistent-term$$'
        answers['DLC0301'][2] = 'W' * 100
        _, _, problems = N.prepare(answers)
        self.assertEqual({p[1] for p in problems}, {'glossary', 'width'})

    def test_changed_offset_binding_rejected(self):
        catalog = Mock(wraps=self.catalog)
        doc = copy.deepcopy(self.catalog.document('localization/messages/' + N.GROUP + '.json'))
        next(iter(doc['messages'].values()))['context']['offset'] += 1
        catalog.document.return_value = doc
        with self.assertRaisesRegex(ValueError, 'binding changed'):
            N.canonical_answers(catalog)


if __name__ == '__main__':
    unittest.main()
