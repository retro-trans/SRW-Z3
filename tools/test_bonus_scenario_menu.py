"""Read-only fixtures; exercise menu edits in memory, not a game build."""
import json
import struct
import unittest
from pathlib import Path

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
        self.assertEqual(len(keys),50)
        for mid,off,native,lines in B.summaries():
            marker = '\n'.join(key for key,_ in lines).encode('cp932')+b'\0'
            self.assertEqual(new[off:off+len(marker)],marker)
            allowed.update(range(off,off+len(marker)))
            # Native constructor: summary + LF + reward. Its 256-byte buffer
            # never receives the larger English. Splitting retains exactly
            # two summary draws followed by the unchanged third reward draw.
            for reward in ('補助ＩＳＣ','ーーーーー','補助ＩＳＣ／リペアキット'):
                composed = marker[:-1]+b'\n'+reward.encode('cp932')+b'\0'
                self.assertLess(len(composed),256)
                parts = composed[:-1].decode('cp932').split('\n')
                self.assertEqual(parts[-1],reward)
                self.assertEqual([keys[k] for k in parts[:2]], [en for _,en in lines])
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
        self.assertEqual(len(titles),24)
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


if __name__=='__main__':unittest.main()
