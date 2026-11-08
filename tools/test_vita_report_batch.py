"""Six Vita screenshot regressions; in-memory candidates only, no game build."""
import sys,struct,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'platforms/vita'))
from category_port import Port,encoded,verify_rpw
from inspect_vwf import segment,load
import ui_layout,ui_text,report_layout,battle_names,rpw


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port=Port();a=cls.port.cpk(ui_layout.ARCHIVE)
        cls.raw=a.read(next(e for e in a.files if e['id']==0))
        cls.changed,cls.layout=ui_layout.apply(cls.raw,cls.port)
        cls.candidate,cls.audit=ui_text.prepare(cls.port)
        data,base=segment(cls.candidate,ui_text.parse(cls.candidate),1)
        at=int(cls.audit['table_address'],16)-base;cls.rows={}
        for i in range(struct.unpack_from('<I',data,at)[0]):
            _,k,v=struct.unpack_from('<III',data,at+4+i*12)
            cls.rows[data[at+k:data.index(b'\0',at+k)]]=data[at+v:data.index(b'\0',at+v)]

    def test_split_command_both_selections_center_as_one_colored_label(self):
        import command_layout
        from test_vita_ui_text import UiExecutableTests
        runner=UiExecutableTests();runner.candidate=self.candidate
        native=ui_layout.records(self.raw);midpoints=[]
        labels=command_layout.LABELS[13:17]
        for pair in (report_layout.SPLIT[:2],report_layout.SPLIT[2:]):
            bounds=[]
            for off in pair:
                i=report_layout.SPLIT.index(off);label=labels[i]
                origin=640+struct.unpack_from('<f',self.changed,off+4)[0]*640
                width=sum(self.port.widths[c] for c in label)*28/32
                bounds.append((origin-width/2,origin+width/2))
                self.assertEqual(self.rows[native[off][1].encode('cp932')],encoded(label,self.port.mapping))
                self.assertEqual(self.changed[off+22]&0xf0,self.raw[off+22]&0xf0)
                self.assertEqual(self.changed[off+22]&15,1)
                self.assertEqual(self.changed[off+23:off+32],self.raw[off+23:off+32])
                # Native font setup/centering/glyph path, not a mock center.
                x=origin-width/2;expected=[]
                for c in label:
                    expected.append((1152+(self.port.mapping[c]&255)-64,x));x+=self.port.widths[c]*28/32
                # Native ARM floats round origins to single precision.
                origin=struct.unpack('<f',struct.pack('<f',origin))[0]
                x=origin-width/2;expected=[(cell,x+pos-bounds[-1][0]) for cell,pos in expected]
                runner.draw(native[off][1].encode('cp932'),1,expected,28,origin,
                            centered=True,widget=self.changed[off:off+32])
            self.assertAlmostEqual(bounds[1][0]-bounds[0][1],10,places=4)
            midpoints.append((bounds[0][0]+bounds[1][1])/2)
        for center in midpoints:self.assertAlmostEqual(center,640.5,places=4)
        ys=[self.changed[off+8:off+12] for off in report_layout.SPLIT]
        self.assertTrue(all(y==ys[0] for y in ys))

    def test_settings_voice_uses_shared_compact_row_and_theme_stays_inside_bracket(self):
        import intermission_layout
        source='・音声設定（　：　　）'
        want=encoded(self.port.text(intermission_layout.PARTS[source]),self.port.mapping)
        self.assertEqual(self.rows[source.encode('cp932')],want)
        # Original row starts at192.5; triangle is near native x=377. The
        # compact PS3 wording leaves space for that independently drawn icon.
        prefix=intermission_layout.PARTS[source].split('（')[0]
        self.assertLess(sum(self.port.widths.get(c,32) for c in self.port.text(prefix))*28/32,160)
        for off,jp in report_layout.THEMES.items():
            old=struct.unpack_from('<f',self.raw,off+4)[0]*640
            left=struct.unpack_from('<f',self.changed,off+4)[0]*640
            if off==0xA6234:
                width=sum(self.port.widths[c] for c in self.port.catalog.text('ui_hook:r_13c25fbdfddc8a24'))*28/32
                self.assertLessEqual(left+width,old+len(jp)*28/2+.001)
            else:self.assertAlmostEqual(left,old-len(jp)*28/2,places=4)
            self.assertEqual(self.changed[off+23],0)
            self.assertEqual(self.changed[off+8:off+23],self.raw[off+8:off+23])
        # Play widgets, controls and the choice brackets must not move.
        for off in (0xA6534,0xA6D14,0xA6D34,0xBD894,0xBD954):
            self.assertEqual(self.changed[off:off+32],self.raw[off:off+32])

    def test_weapon_title_both_native_copies_share_safe_center(self):
        label=self.port.catalog.text('ui_hook:r_d249d68bada91ab9')
        self.assertEqual(label,'Weapon Info')
        width=sum(self.port.widths[c] for c in label)*31/32
        for off in report_layout.WEAPON:
            center=640+struct.unpack_from('<f',self.changed,off+4)[0]*640
            self.assertEqual(center,400)
            self.assertEqual(self.changed[off+23],0x40)
            self.assertGreaterEqual(center-width/2,300)
            self.assertLessEqual(center+width/2,500)
        # Prove the new adapter itself edits only its declared fields.
        out=bytearray(self.raw);allowed=set();report_layout.apply(self.raw,out,self.port,allowed)
        exact={i for o in report_layout.CHANGED_RECORDS for i in range(o+4,o+8)}
        exact|={i for o in report_layout.SPLIT for i in list(range(o+8,o+12))+list(range(o+16,o+23))}
        exact|={o+23 for o in report_layout.WEAPON+tuple(report_layout.THEMES)+report_layout.CUSTOM}
        exact|={o+22 for o in report_layout.UNIT_HEADERS}
        for off in report_layout.SORT_ROWS:
            p,jp=ui_layout.records(self.raw)[off]
            p+=len(jp[:-len(report_layout.SORT_LINE)].encode('cp932'))
            exact.update(range(p,p+len(report_layout.SORT_ALIAS)+1))
        self.assertEqual(allowed,exact)
        self.assertTrue(all(a==b or i in exact for i,(a,b) in enumerate(zip(self.raw,out))))

    def test_custom_bonus_sentence_accent_and_effect(self):
        from test_vita_ui_text import UiExecutableTests
        runner=UiExecutableTests();runner.candidate=self.candidate
        native=ui_layout.records(self.raw);starts=[]
        for off,key in zip(report_layout.CUSTOM,('cb_got','cb_got_accent')):
            en=self.port.catalog.text('ui_aiddata:team_order_'+key)
            source=native[off][1].encode('cp932')
            self.assertEqual(self.rows[source],encoded(en,self.port.mapping))
            self.assertFalse(self.changed[off+23]&0x40)
            self.assertEqual(self.raw[off+8:off+23],self.changed[off+8:off+23])
            x=640+struct.unpack_from('<f',self.changed,off+4)[0]*640
            x=struct.unpack('<f',struct.pack('<f',x))[0]
            starts.append(x);expected=[]
            for ch in en:
                expected.append((1152+(self.port.mapping[ch]&255)-64,x))
                x+=self.port.widths[ch]*28/32
            runner.draw(source,1,expected,28,starts[-1],widget=self.changed[off:off+32])
        self.assertEqual(starts[0],starts[1])
        self.assertEqual(self.rows['移動力＋１、ＥＮ回復（小）を得る。'.encode('cp932')],
                         encoded('Move +1, gains EN Regen (S).',self.port.mapping))

    def test_face_hint_full_label_fits_without_moving_controls(self):
        source='：表情'.encode('cp932');en=self.port.catalog.text('ui_hook:r_19631c3492e99773')
        self.assertEqual(en,'：Face')
        self.assertEqual(self.rows[source],encoded(en,self.port.mapping))
        off=0xA5434
        origin=640+struct.unpack_from('<f',self.raw,off+4)[0]*640
        width=lambda text:sum(self.port.widths.get(c,32) for c in text)*21/32
        self.assertGreater(origin+width('：Expression'),1280)
        self.assertLessEqual(origin+width(en),1264)
        for r in report_layout.HINTS:
            self.assertEqual(self.raw[r:r+32],self.changed[r:r+32])

    def test_all_rpw_battle_nicknames_fit_and_full_names_remain_unchanged(self):
        raw,swap,over,_=self.port.gameplay_plan();plan=battle_names.bindings(raw,swap,over)
        patched_over=dict(over);patched_over.update({r['slot']:r['alias'] for r in plan})
        fixed,_=rpw.build_grown(raw,swap,patched_over)
        verify_rpw(raw,fixed,swap,patched_over)
        before,_=rpw.build_grown(raw,swap,over)
        def strings(blob):
            _,_,a,b,_=next(c for c in rpw.chunks(blob) if c[0]=='j-string')
            vals=blob[a:b].split(b'\0');return {k:vals[i] for k,i in rpw.slots(blob).items()}
        old,new=strings(before),strings(fixed);deferred={r['slot']:r for r in plan}
        self.assertEqual(len(plan),73)
        for slot,value in new.items():
            if slot in deferred:
                self.assertLess(len(value),31)
                self.assertEqual(self.rows[value],deferred[slot]['payload'])
            else:self.assertEqual(value,old[slot],slot)
            if slot[0]=='pilot-nw' and slot[2]==0:self.assertLess(len(value),31,slot)
        self.assertTrue(any(r['source']=='ギルガメス兵' for r in plan))

    def test_long_name_survives_caption_copy_dialogue_write_and_snapshot(self):
        from test_vita_ui_text import UiExecutableTests
        from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
        from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC
        original,info=load();text,base=segment(original,info)
        raw,swap,over,_=self.port.gameplay_plan();plan=battle_names.bindings(raw,swap,over)
        sample=next(r for r in plan if r['source']=='ギルガメス兵')
        runner=UiExecutableTests();runner.candidate=self.candidate
        for site in (0x8107AE48,0x8107AFF2,0x8107B0C0):
            u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(base,(len(text)+4095)&~4095);u.mem_write(base,text)
            u.mem_map(0x200000,0x10000)
            def strcpy(cpu,address,size,data):
                if address!=0x8121dc20:return
                a=cpu.reg_read(UC_ARM_REG_R0);b=cpu.reg_read(UC_ARM_REG_R1);n=0
                while True:
                    byte=bytes(cpu.mem_read(b+n,1));cpu.mem_write(a+n,byte);n+=1
                    if byte==b'\0':break
                cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
            u.hook_add(UC_HOOK_CODE,strcpy)
            for payload,broken in ((sample['payload'],True),(sample['alias'],False)):
                u.mem_write(0x202000,b'\xcc'*256);u.mem_write(0x201000,payload+b'\0')
                u.reg_write(UC_ARM_REG_R0,0x202000);u.reg_write(UC_ARM_REG_R1,0x201000)
                u.emu_start(site|1,site+4,count=10)
                self.assertEqual(bytes(u.mem_read(0x202000,len(payload)+1)),payload+b'\0')
                if not broken:self.assertEqual(bytes(u.mem_read(0x20201f,1)),b'\xcc')
                u.mem_write(0x20201f,b'dialogue\0')
                caption=bytes(u.mem_read(0x202000,31))  # native snapshot capacity
                if broken:self.assertNotIn(b'\0',caption)
                else:
                    key=caption.split(b'\0')[0];self.assertEqual(self.rows[key],sample['payload'])
                    expected=[];x=100
                    for n in range(0,len(sample['payload']),2):
                        cell=sample['payload'][n+1]-64
                        expected.append((1152+cell,x));x+=self.port.width_bank[cell]*24/32
                    runner.draw(key,1,expected)

    def test_name_capacity_boundary_and_other_slot_scope(self):
        from unittest import mock
        slots={('pilot-nw',0,0):0,('pilot-nw',0,1):1,
               ('pilot-nw',1,0):2,('pilot-nw',2,0):3}
        swap={0:b'a'*30,1:b'b'*80,2:b'c'*31,3:b'd'*256}
        with mock.patch.object(rpw,'jstrings',return_value=['a','b','c','d']),mock.patch.object(rpw,'slots',return_value=slots):
            rows=battle_names.bindings(b'original',swap,{})
            self.assertEqual([r['slot'] for r in rows],[('pilot-nw',1,0),('pilot-nw',2,0)])
            self.assertTrue(all(len(r['alias'])==8 for r in rows))
            with self.assertRaises(ValueError):battle_names.bindings(b'original',{**swap,3:b'd'*257},{})
            with self.assertRaises(ValueError):battle_names.bindings(b'^BN00001',swap,{})

    def test_unlock_report_and_battle_badges_already_in_pending_port(self):
        import trader_upgrade_text,unlock_reports,maximum_break_art,battle_art
        jp='『タクティカルコンボのゲージＭＡＸを達成』を達成'
        en=trader_upgrade_text.hooks()[jp]
        self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping))
        prefix='Ｄトレーダーにて「'.encode('cp932');suffix='」発売！'.encode('cp932')
        key=prefix+encoded('D-Extractor S',self.port.mapping)+suffix
        expected=unlock_reports.PARTS[0][3]+'D-Extractor S'+unlock_reports.PARTS[1][3]
        self.assertEqual(self.rows[key],encoded(expected,self.port.mapping))
        labels={s for _,_,s,_ in maximum_break_art.ACTION_RECTS}
        self.assertIn('Support Defend',labels);self.assertIn('Assist Attack',labels)
        self.assertIs(battle_art.shared,maximum_break_art)


if __name__=='__main__':unittest.main()
