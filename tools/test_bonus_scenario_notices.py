"""Read-only native fixtures and in-memory tests; no game build or install."""
import json
import struct
import unittest
from pathlib import Path

import bonus_scenario_notices as N
import digraph as dg
import eboot


class BonusNoticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import trdata
        trdata.use_glossary('analysis/glossary.json')
        root = Path('work/build_0.9.4_ps3_dlc_20261106_r3')
        cls.original = Path('work/EBOOT_dec.elf').read_bytes()
        cls.mapping = json.loads((root/'pairs.json').read_text())
        cls.widths = {int(k): v for k,v in json.loads((root/'widths.json').read_text()).items()}

    def test_source_family_and_negative_guards(self):
        self.assertEqual(N.source_inventory(self.original), 12)
        # Every Bonus Scenario prose occurrence in either native encoding
        # belongs to this inventory, including the repeated rules reference.
        covered = [(int(d['context']['offset'],16), int(d['context']['slot_end'],16))
                   for _,d,_ in N.rows()]
        hits = 0
        for encoding in ('cp932','utf8'):
            needle = 'ボーナスシナリオ'.encode(encoding); at = 0
            while True:
                at = self.original.find(needle, at)
                if at < 0: break
                self.assertTrue(any(lo <= at < hi for lo,hi in covered), hex(at))
                at += len(needle); hits += 1
        self.assertEqual(hits, 5)
        # Adjacent purchase/download/rights/unlock/start/reward prompt family.
        actual = [s.decode('utf8') for s in self.original[0x6e4700:0x6e4938].split(b'\0') if s]
        expected = [d['source'] for _,d,_ in N.rows()
                    if 0x6e4700 <= int(d['context']['offset'],16) < 0x6e4938]
        self.assertEqual(actual, expected)
        for off in (0x6e5788,0x6e4848,0x7c848c,0x859284,0x13015c,
                    0x16ba78,0x32c200,0x328fb4):
            b = bytearray(self.original); b[off] ^= 1
            with self.assertRaises(AssertionError): N.source_inventory(b)

    def test_system_text_is_ascii_and_changes_only_scoped_slots(self):
        b = bytearray(self.original); cursor,_ = eboot.add_segment(b)
        new,end = N.patch(b,cursor)
        # The long CP932 variant is relocated without truncating its text.
        self.assertEqual(end-cursor,66)
        self.assertEqual(struct.unpack_from('>I',new,0x7c8b50)[0],eboot._va(eboot._segments(new),cursor))
        allowed = set(range(cursor,end))
        for mid,d,en in N.rows():
            c=d['context']; off=int(c['offset'],16); stop=int(c['slot_end'],16)
            if c['role']=='report':
                self.assertEqual(new[off:stop],b[off:stop]); continue
            for p in c['pointers']:
                ref=int(p,16); allowed.update(range(ref,ref+4))
                target=eboot._off(eboot._segments(new),struct.unpack_from('>I',new,ref)[0])
                raw=bytes(eboot._cstr(new,target))
                self.assertEqual(raw,en.encode('ascii'),mid)
                self.assertEqual(raw.decode('cp932').encode('utf8'),raw)
            if len(en.encode('ascii'))+1 <= stop-off:
                allowed.update(range(off,stop))
            else:
                self.assertEqual(new[off:stop],b[off:stop])
            self.assertEqual(d['source'].count('\n'),en.count('\n'))
        self.assertEqual(len(new),len(b))
        self.assertTrue(all(a==z or i in allowed for i,(a,z) in enumerate(zip(b,new))))
        fmt=dict((mid,en) for mid,_,en in N.rows())[N.GROUP+':6e4848']
        for episode in (-32768,1,9,56,32767):
            result=fmt % episode
            self.assertIn('Episode %d' % episode,result)
            self.assertLess(len(result.encode('utf8'))+1,512)

    def test_report_translation_and_emitted_centering(self):
        from test_president_report_layout import execute,style,expected_width
        from intermission_layout import ink
        import president_report_layout as P
        self.assertEqual(len(N.hooks()),4)
        for jp,en in N.hooks().items():
            self.assertEqual(eboot.load_ui_hook()[jp],en)
            self.assertLessEqual(ink(en,self.mapping,self.widths,28),1000)
            for size in (25,28,32):
                s=style(size,size)
                dest,x=execute(self.mapping,self.widths,jp.encode('cp932'),s)
                self.assertEqual(dest,eboot.NAME_SITE)
                width=expected_width(dg.encode_mixed(en,self.mapping),self.widths,s)
                self.assertAlmostEqual(x+width/2,640,places=4)
        unknown='ボーナスシナリオに登場する機体やパイロットは！'
        self.assertEqual(execute(self.mapping,self.widths,unknown.encode('cp932'),style(28,28)),
                         (P.SITE+4,640))
        self.assertLessEqual(P.DATA+len(P.regions(self.mapping)[-1][1]),P.END)


if __name__=='__main__': unittest.main()
