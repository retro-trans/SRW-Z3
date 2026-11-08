import unittest
from pathlib import Path
import localization
import trdata
import eboot
import jigoku_dlc_runtime as runtime
from cpk import CPK


class DlcRuntimeTests(unittest.TestCase):
    def test_every_mission_line_fits_numbered_variants(self):
        import json
        from intermission_layout import ink
        root = Path('work/build_0.9.3_ps3_20261020')
        mapping = json.loads((root / 'pairs.json').read_text())
        widths = {int(k):v for k,v in json.loads((root / 'widths.json').read_text()).items()}
        cat = localization.Catalog()
        for d in cat.document('localization/messages/jigoku_dlc_labels.json')['messages'].values():
            if d['context']['category'] != 'operation_condition':
                continue
            for prefix in ('', '１．', '２．', '３．'):
                for line in runtime.hooks()[prefix + d['source']].split('\n'):
                    self.assertLess(ink(line, mapping, widths, 28), 850, line)

    def test_prose_aliases_do_not_drop_native_name_fields(self):
        excluded = runtime.prose_only_keys()
        self.assertGreater(len(excluded), 100)
        self.assertNotIn('テスタロッサ', excluded)
        self.assertNotIn('碇', excluded)
        self.assertIn('新多元世紀', excluded)

    def test_source_bound_narration_only_changes_marker_spans(self):
        runtime.check_source()
        rows = runtime.narration_rows()
        for stage in sorted({d['context']['stage'] for _, d, _, _ in rows}):
            k = CPK('work/dlc/jigoku_source/' + stage + '.cpk')
            raw = k.read(next(f for f in k.files if f['id'] == 7))
            new = runtime.patch_narration(stage, raw)
            self.assertEqual(len(raw), len(new))
            allowed = set()
            for _, d, key, _ in rows:
                if d['context']['stage'] != stage:
                    continue
                off = d['context']['offset']; marker = key.encode('cp932') + b'\0'
                self.assertEqual(new[off:off+len(marker)], marker)
                allowed.update(range(off,off+len(marker)))
            self.assertTrue(all(a == b or i in allowed for i,(a,b) in enumerate(zip(raw,new))))
            with self.assertRaises(ValueError):
                runtime.patch_narration(stage, raw[:-1] + bytes([raw[-1] ^ 1]))

    def test_hooks_do_not_claim_native_narration_fragments(self):
        hooks = runtime.hooks()
        for _, d, key, en in runtime.narration_rows():
            self.assertEqual(hooks[key], en)
            if len(d['source']) <= 8:
                self.assertNotIn(d['source'], hooks)

    def test_existing_ui_keys_do_not_conflict(self):
        trdata.use_glossary('analysis/glossary.json')
        hooks = eboot.load_ui_hook()
        for key, en in runtime.hooks().items():
            self.assertEqual(hooks[key], en)

    def test_numbered_and_split_mission_lines(self):
        hooks = runtime.hooks(); c = localization.Catalog()
        for d in c.document('localization/messages/jigoku_dlc_labels.json')['messages'].values():
            if d['context']['category'] != 'operation_condition':
                continue
            for prefix in ('', '１．', '２．', '３．'):
                jp = prefix+d['source']
                self.assertEqual('\n'.join(hooks[s.strip('　 ')] for s in jp.split('\n')), hooks[jp])


if __name__ == '__main__':
    unittest.main()
