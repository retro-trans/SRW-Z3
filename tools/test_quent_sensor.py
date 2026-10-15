"""Part-name glossary expansion through both native data paths; no game writes."""
from pathlib import Path
import sys
import unittest
from unittest import mock

import build_project
from cpk import CPK
import digraph
import rpw
import trdata

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'platforms/vita'))
from category_port import Port,encoded,verify_rpw


def slot_strings(raw):
    _,_,start,end,_=next(c for c in rpw.chunks(raw) if c[0]=='j-string')
    strings=raw[start:end].split(b'\0')
    return {slot:strings[i] for slot,i in rpw.slots(raw).items()}


class QuentSensorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        trdata.use_glossary(str(ROOT/'analysis/glossary.json'))

    def test_ps3_labels_expand_shared_tokens_before_encoder(self):
        labels=build_project.load_labels()
        self.assertEqual(labels['クエント製センサー'],'Quent Sensor')
        self.assertFalse(any('$$' in value for value in labels.values()))
        raw_catalog=trdata._load(str(ROOT/'translation/parts.json'))
        self.assertEqual(raw_catalog['クエント製センサー'],'$$クエント$$ Sensor')
        with mock.patch.object(trdata,'_IDX',None):
            with self.assertRaisesRegex(SystemExit,'no glossary loaded'):
                build_project.load_labels()

    def test_ps3_both_part_name_slots_translate_without_description_edits(self):
        k=CPK(str(ROOT/'work/lib/RPW_DATA.CPK'));raw=k.read(k.files[0])
        names=build_project.load_labels()
        planned=rpw.plan_all(rpw.jstrings(raw),names)
        i=rpw.slots(raw)[('boost-p',7,1)]
        self.assertEqual(planned[i],'Quent Sensor')
        # Use a disposable valid CP932 cell map, not the installed font.
        mapping={c:0x8740+n for n,c in enumerate(sorted(set('Quent Sensor')))}
        text=digraph.encode_mixed(planned[i],mapping,newline=b'\n')
        changed,_=rpw.build_grown(raw,{i:text})
        before,after=slot_strings(raw),slot_strings(changed)
        for col in (1,2):
            self.assertEqual(after[('boost-p',7,col)],text)
        for slot in before:
            if slot[0]=='boost-p' and 3<=slot[2]<=8:
                self.assertEqual(after[slot],before[slot])

    def test_vita_current_native_plan_preserves_quent_translation(self):
        port=Port();raw,swaps,overrides,_=port.gameplay_plan()
        i=rpw.slots(raw)[('boost-p',7,1)]
        want=encoded('Quent Sensor',port.mapping)
        self.assertEqual(swaps[i],want)
        changed,_=rpw.build_grown(raw,swaps,overrides)
        self.assertGreater(verify_rpw(raw,changed,swaps,overrides),0)
        before,after=slot_strings(raw),slot_strings(changed)
        for col in (1,2):
            self.assertEqual(after[('boost-p',7,col)],want)
        for slot in before:
            if slot[0]=='boost-p' and 3<=slot[2]<=8:
                self.assertEqual(after[slot],before[slot])


if __name__=='__main__':
    unittest.main()
