"""Reported Vita combat text, exercised against native assets and ARM draw code."""
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'platforms/vita'))
from category_port import Port, encoded
from inspect_vwf import segment
import ui_layout, ui_text, combat_report_fixes as fixes


class CombatReports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port=Port(); a=cls.port.cpk(ui_layout.ARCHIVE)
        cls.raw=a.read(next(e for e in a.files if e['id']==0))
        cls.native=ui_layout.records(cls.raw)
        cls.changed,cls.layout=ui_layout.apply(cls.raw,cls.port)
        cls.candidate,cls.audit=ui_text.prepare(cls.port)
        data,base=segment(cls.candidate,ui_text.parse(cls.candidate),1)
        at=int(cls.audit['table_address'],16)-base; cls.rows={}
        for i in range(struct.unpack_from('<I',data,at)[0]):
            _,k,v=struct.unpack_from('<III',data,at+4+i*12)
            cls.rows[data[at+k:data.index(b'\0',at+k)]]=data[at+v:data.index(b'\0',at+v)]

    def draw(self,key,text,x,font,widget=None):
        from test_vita_ui_text import UiExecutableTests
        runner=UiExecutableTests();runner.candidate=self.candidate
        x=struct.unpack('<f',struct.pack('<f',x))[0]; expected=[]
        for c in text:
            if c in self.port.mapping:
                cell=1152+(self.port.mapping[c]&255)-64
            else:
                self.assertIn(c, '「」')
                lead,trail=c.encode('cp932');cell=(lead-0x81)*192+trail-0x40
            expected.append((cell,x))
            # Native-drawer fixture sets the unmodified Japanese pitch to31;
            # the VWF hook applies only to the Latin bank.
            x+=self.port.widths[c]*font/32 if c in self.port.mapping else 31
        runner.draw(key,1,expected,font,expected[0][1],widget=widget)

    def test_warning_translates_and_colored_word_aligns_in_native_drawer(self):
        full,prefix,accent=fixes.warning(self.port); origins=[]
        for off,alias,text in zip(fixes.WARNING,fixes.ALIASES,(full,accent)):
            p=self.native[off][0]
            self.assertEqual(self.changed[p:p+len(alias)+1],alias.encode()+b'\0')
            self.assertEqual(self.rows[alias.encode()],encoded(text,self.port.mapping))
            self.assertEqual(self.raw[off+22],self.changed[off+22])
            x=640+struct.unpack_from('<f',self.changed,off+4)[0]*640;origins.append(x)
            self.draw(alias.encode(),text,x,28,self.changed[off:off+32])
        self.assertAlmostEqual(origins[1]-origins[0],sum(self.port.widths[c] for c in prefix)*28/32,3)

    def test_all_sub_order_number_slots_preserved(self):
        for off,key in fixes.GAPS.items():
            jp=self.native[off][1]; en=self.port.catalog.text('ui_aiddata:team_order_'+key)
            size=self.raw[off+19]
            center=640+struct.unpack_from('<f',self.raw,off+4)[0]*640
            original_slot=center+(len(jp.split('　')[0])-len(jp)/2)*size
            left=640+struct.unpack_from('<f',self.changed,off+4)[0]*640
            slot=left+sum(self.port.widths.get(c,32) for c in en.split('　')[0])*size/32
            self.assertAlmostEqual(slot,original_slot,3)
            self.assertFalse(self.changed[off+23]&0x40)
            self.assertEqual(self.raw[off+8:off+23],self.changed[off+8:off+23])
            # Adjacent dynamic number records, values, fonts and colors survive.
            self.assertEqual(self.raw[off+24:off+56],self.changed[off+24:off+56])
            self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping))

    def test_retreat_catalog_complete_lines_are_registered(self):
        definitions=self.port.catalog.document('localization/messages/destroy_quotes.json')['messages']
        found=0
        for mid,d in definitions.items():
            jp=d['source']; en=self.port.text(self.port.catalog.text(mid))
            if jp.encode('cp932') not in self.rows:continue
            found+=1
            self.assertEqual(len(jp.splitlines()),len(en.splitlines()),mid)
            for j,e in zip(jp.splitlines(),en.splitlines()):
                if '\n' not in jp:continue
                for v in {j,j.strip('　 ')}:
                    self.assertEqual(self.rows[v.encode('cp932')],encoded(e.strip(),self.port.mapping),mid)
        self.assertEqual(found,len(definitions))

    def test_kamille_separate_line_draws(self):
        mid='destroy_quotes:va_6e5c18'
        jp=self.port.catalog.definition(mid)['source']; en=self.port.catalog.text(mid)
        for j,e in zip(jp.splitlines(),en.splitlines()):
            for source in {j,j.strip('　 ')}:
                self.draw(source.encode('cp932'),e.strip(),100,28)
        self.assertNotIn('撤退'.encode('cp932'),self.rows)

    def test_action_help_is_one_line_and_fits(self):
        for suffix in ('r_b7b5625d7cd4282f','r_36133ad73a73ef98'):
            mid='parts_desc_hook:'+suffix; jp=self.port.catalog.definition(mid)['source']
            en=self.port.catalog.text(mid)
            self.assertNotIn('\n',en); self.assertNotIn('\n',jp)
            self.assertLess(sum(self.port.widths[c] for c in en),1120)
            self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping))
            self.draw(jp.encode('cp932'),en,100,28)

    def test_episode37_condition_keeps_timing_attack_and_token(self):
        mid='mission_conditions_all:r_2037e0397ecc64b6'
        en=self.port.catalog.text(mid)
        self.assertIn('$$プラン１０５６　コダールｉ$$',en)
        self.assertIn('Within 3 turns of the new goal,',en)
        self.assertIn('using Maximum Break.',en)
        # Shared wording must also fit PS3's narrower mission-condition box.
        import json
        from intermission_layout import ink
        root=Path(__file__).resolve().parents[1]/'work/output/build_0.9.6_ps3'
        mapping=json.loads((root/'pairs.json').read_text())
        widths={int(k):v for k,v in json.loads((root/'widths.json').read_text()).items()}
        import mission_conditions
        row=dict(jp=self.port.catalog.definition(mid)['source'],
                 en=self.port.text(en),role='sr')
        for variant in mission_conditions.expand([row]):
            for line in variant['en'].splitlines():
                self.assertLess(ink(line,mapping,widths,28),850)
        self.assertEqual(len(en.splitlines()),3)
        for line in self.port.text(en).splitlines():
            self.assertLess(sum(self.port.widths.get(c,32) for c in line)*28/32,1000)


if __name__=='__main__':unittest.main()
