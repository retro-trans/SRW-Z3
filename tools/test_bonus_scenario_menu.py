"""Read-only fixtures; exercise menu edits in memory, not a game build."""
import json
import struct
import unittest
from pathlib import Path
from unittest.mock import patch

import bonus_scenario_menu as B
import digraph as dg
import eboot
from cpk import CPK
from intermission_layout import ink


class BonusMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path('work/build_0.9.4_ps3_dlc_20261106_r3')
        cls.mapping = json.loads((root/'pairs.json').read_text())
        cls.widths = {int(k):v for k,v in json.loads((root/'widths.json').read_text()).items()}
        cls.original = Path('work/EBOOT_dec.elf').read_bytes()

    def test_native_summary_transport_and_unchanged_reward_rows(self):
        b = bytearray(self.original)
        cur,_ = eboot.add_segment(b)
        # Start with the normal extension string area, as the full patch does.
        cur = eboot._off(eboot._segments(b),eboot.NAME_STR)
        new,end = B.patch_elf(b,self.mapping,cur)
        self.assertGreater(end,cur)
        allowed = set(range(cur,end)) | set(range(B.FORMAT_POINTER,B.FORMAT_POINTER+4))
        keys = B.hooks()
        self.assertEqual(len(keys),25)
        for mid,off,native,lines in B.summaries():
            marker = '\n'.join(key for key,_ in lines).encode('cp932')+b'\0'
            self.assertEqual(new[off:off+len(marker)],marker)
            allowed.update(range(off,off+len(marker)))
            # Native constructor: summary + LF + reward. Its 256-byte buffer
            # never receives the larger English. Translation matches the
            # complete synopsis prefix, leaving the reward bytes unchanged.
            for reward in ('補助ＩＳＣ','ーーーーー','補助ＩＳＣ／リペアキット'):
                composed = marker[:-1]+b'\n'+reward.encode('cp932')+b'\0'
                self.assertLess(len(composed),256)
                parts = composed[:-1].decode('cp932').split('\n')
                self.assertEqual(parts[-1],reward)
                self.assertEqual(keys['\n'.join(parts[:2])+'\n'],
                                 '\n'.join(en for _,en in lines)+'\n')
            for _,en in lines:self.assertLessEqual(ink(en,self.mapping,self.widths,28),975,mid)
            for p in native['pointers']:
                self.assertEqual(new[p:p+4],b[p:p+4])
        self.assertTrue(all(a==z or i in allowed for i,(a,z) in enumerate(zip(b,new))))
        damaged = bytearray(b);damaged[0x6e2f30] ^= 1
        with self.assertRaises(AssertionError):B.patch_elf(damaged,self.mapping,cur)

    def test_scoped_widgets_and_badge_alignment(self):
        k=CPK('work/orig/AIDDATAPACK.CPK');b=k.read(k.files[0])
        new=B.apply_ui(b,self.mapping,self.widths,b)
        B.check_ui(new,self.mapping,self.widths)
        for _,d,_ in B.rows():
            c=d['context']
            if 'widget' not in c:continue
            r=int(c['widget'],16)
            self.assertEqual(new[r+12:r+32],b[r+12:r+32])
            if 'badge_center' not in c:self.assertEqual(new[r+4:r+12],b[r+4:r+12])
        damaged=bytearray(b);damaged[0xa1534] ^= 1
        with self.assertRaises((AssertionError,ValueError,IndexError)):
            B.apply_ui(b,self.mapping,self.widths,damaged)

    def test_title_centering_executes_emitted_ppc(self):
        from test_president_report_layout import execute,style,expected_width
        titles=B.titles()
        self.assertEqual(len(titles),31)
        for _,jp,en in titles:
            self.assertLess(ink(en,self.mapping,self.widths,28),620)
            for size in (25,28,32):
                s=style(size,size)
                dest,x=execute(self.mapping,self.widths,jp.encode('cp932'),s)
                self.assertEqual(dest,eboot.NAME_SITE)
                width=expected_width(dg.encode_mixed(en,self.mapping),self.widths,s)
                self.assertAlmostEqual(x+width/2,640,places=4)
        # Similar but unregistered text must retain native behavior.
        import president_report_layout as P
        dest,x=execute(self.mapping,self.widths,'教師とパートナー！'.encode('cp932'),style(28,28))
        self.assertEqual((dest,x),(P.SITE+4,640))

    def test_all_intro_rows_have_screen_space_margins(self):
        import jigoku_dlc_runtime as R
        R.check_source()
        for mid,_,_,en in R.narration_rows():
            self.assertLessEqual(225+ink(en,self.mapping,self.widths,32),1280-205,mid)


class BonusComposedDrawTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path('work/output/build_0.9.6_ps3')
        import trdata
        trdata.use_glossary('analysis/glossary.json')
        cls.shipped = (root/'EBOOT.BIN').read_bytes()
        cls.mapping = json.loads((root/'pairs.json').read_text())
        cls.widths = {int(k):v for k,v in json.loads((root/'widths.json').read_text()).items()}
        cls.labels = B.hooks()
        prefixes = set(cls.labels)
        cls.labels.update({jp:en for _,jp,en in B.titles()})
        cls.fixed = bytearray(cls.shipped)
        segs = eboot._segments(cls.fixed)
        struct.pack_into('>I',cls.fixed,eboot._off(segs,eboot.NAME_SITE),eboot.NAME_ORIG)
        # Only replace the table/stub in memory. No game build or install.
        with patch.object(eboot,'load_ui_hook',return_value=cls.labels), \
             patch.object(eboot,'UI_PREFIX',prefixes):
            count, skipped, *_ = eboot.name_hook(cls.fixed,segs,{},cls.mapping)
        assert skipped == 0 and count == len(cls.labels)

    def draw(self, elf, raw):
        from test_ps3_link_identity import CPU
        c = CPU(elf); pointer = 0x2100000
        c.put(pointer,raw+b'\0'); c.put(eboot.HOOK_JSTATE,bytes(12))
        c.r[3]=pointer; c.r[7]=1
        saved = c.r[:], c.f[:], c.lr
        c.run(eboot.NAME_SITE,{eboot.NAME_SITE+4})
        self.assertEqual(c.read(pointer,len(raw)+1),raw+b'\0')
        for i in [1,2,4,5,6,7,8,9,10]+list(range(14,32)):
            self.assertEqual(c.r[i],saved[0][i],i)
        self.assertEqual(c.f,saved[1]);self.assertEqual(c.lr,saved[2])
        return c.string(c.r[3])

    def test_shipped_bug_and_all_native_composed_summaries(self):
        # Native 0x13d1f8 copies summary into a 256-byte buffer and appends
        # LF + reward; splitting it in Python hid the released lookup bug.
        marker = 'Ｍ１８０\nＭ１８１\n'.encode('cp932')
        reward = dg.encode_mixed('Sacred Armor',self.mapping)
        self.assertEqual(self.draw(self.shipped,marker+reward),marker+reward)
        for mid,_,_,lines in B.summaries():
            keys = '\n'.join(k for k,_ in lines).encode('cp932')
            english = '\n'.join(en for _,en in lines)
            encoded = dg.encode_mixed(english,self.mapping,newline=b'\n')
            for reward in [b'',dg.encode_mixed('Sacred Armor',self.mapping),
                           'ーーーーー'.encode('cp932'),
                           dg.encode_mixed('Auxiliary ISC / Repair Kit',self.mapping)]:
                native = keys+b'\n'+reward
                self.assertLess(len(native)+1,256)
                self.assertLess(len(encoded)+len(reward)+2,4096)
                self.assertEqual(self.draw(self.fixed,native),encoded+b'\n'+reward,mid)

    def test_all_titles_and_unrelated_strings(self):
        for _,jp,en in B.titles():
            self.assertEqual(self.draw(self.fixed,jp.encode('cp932')),
                             dg.encode_mixed(en,self.mapping))
        for unknown in ['Ｍ１８０X\nＭ１８１\nreward','Ｍ１８０\nＭ１８１X',
                        'Ｍ１９０\nＭ１９１\nreward','Ｍ１８０','Ｍ１８１',
                        'Ｍ１８０\nＭ１８１','謎のプレゼント！','Custom']:
            raw=unknown.encode('cp932')
            self.assertEqual(self.draw(self.fixed,raw),raw)
        loaded=eboot.load_ui_hook()
        for jp,en in self.labels.items():self.assertEqual(loaded[jp],en)
        B.check_elf(self.fixed,self.mapping,self.widths)
        with self.assertRaises((AssertionError,KeyError)):
            B.check_elf(self.shipped,self.mapping,self.widths)


if __name__=='__main__':unittest.main()
