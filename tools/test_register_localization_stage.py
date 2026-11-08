"""Adding DLC/stage groups must preserve unrelated local template formatting."""
import json
import unittest

from register_localization_stage import append_legacy_documents


class AppendLegacyTests(unittest.TestCase):
    def test_preserves_compact_rows_and_line_endings(self):
        for eol in (b'\n', b'\r\n'):
            raw = b'{\n  "schema": 1,\n  "documents": {\n    "old": {"format":"json","template":{"x":1}}\n  }\n}\n'.replace(b'\n', eol)
            added = {'new': {'format': 'json', 'template': {'x': 2}}}
            result = append_legacy_documents(raw, added)
            suffix = eol + b'  }' + eol + b'}' + eol
            self.assertTrue(result.startswith(raw[:-len(suffix)] + b',' + eol))
            self.assertEqual(json.loads(result)['documents']['old'],
                             json.loads(raw)['documents']['old'])
            self.assertEqual(json.loads(result)['documents']['new'], added['new'])

    def test_duplicate_is_rejected(self):
        raw = b'{\n  "schema": 1,\n  "documents": {\n    "old": {}\n  }\n}\n'
        with self.assertRaisesRegex(ValueError, 'already exist'):
            append_legacy_documents(raw, {'old': {}})

    def test_unknown_layout_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'closing layout'):
            append_legacy_documents(b'{"schema":1,"documents":{"old":{}}}', {'new': {}})


if __name__ == '__main__':
    unittest.main()
