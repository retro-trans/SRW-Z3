"""User-reported Vita 0.9.5 menu regressions; memory-only candidates."""
import sys,struct,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'platforms/vita'))
import test_vita_report_batch as previous
from category_port import encoded
from inspect_vwf import load
import ui_layout,ui_text,parity_widgets,roster_library_fixes,report_layout


class FollowupTests(unittest.TestCase):
    setUpClass=classmethod(previous.ReportTests.setUpClass.__func__)

    def test_all_training_and_trader_aliases(self):
        for row in parity_widgets.bindings(self.raw,self.port):
            key=row['alias'].encode()
            self.assertEqual(self.rows[key],encoded(row['text'],self.port.mapping))
            p=row['pointer']
            self.assertEqual(self.changed[p:p+len(key)+1],key+b'\0')
        native=ui_layout.records(self.raw)
        for off in set(parity_widgets.BLANKS)|set(roster_library_fixes.BLANKS):
            self.assertEqual(self.changed[native[off][0]],0)

    def test_reported_whole_and_split_messages(self):
        cases={
            '部隊名称を変更します。':"Change your squad's name.",
            '乗せ換えパイロットがいません。':'No pilots are available to switch.',
            'ゲームオーバー後の再プレイのため、ＳＲポイントは獲得できません。':
                'SR Points cannot be earned when retrying after a Game Over.',
            '・ソート・サブ情報の記憶':'・Remember Sort / Info',
            '防御':'DEF',
            'インターミッションの『Ｄトレーダー』が解禁になりました。':
                'D-Trader is now available at Intermission.',
            'ＡＧからのボーナス':'Bonus from AG',
            '「Ｚチップ　１０００Ｚ」を入手しました':'Received 1,000 Z Chips.',
        }
        exe,info=load()
        for jp,en in cases.items():
            key=ui_text.converted_key(jp,exe,info) if jp in list(cases)[:2] else jp.encode('cp932')
            with self.subTest(source=jp):
                self.assertEqual(self.rows.get(key),encoded(en,self.port.mapping))

    def test_team_move_gap_preserves_numeric_and_frame_fields(self):
        for off in report_layout.TEAM_MOVE:
            before=struct.unpack_from('<f',self.raw,off+4)[0]*640
            after=struct.unpack_from('<f',self.changed,off+4)[0]*640
            self.assertAlmostEqual(before-after,24,places=4)
            self.assertEqual(self.raw[off+8:off+32],self.changed[off+8:off+32])
            # Previously about 50px were reserved; Move needs 60.375px at23.
            self.assertLess(sum(self.port.widths[c] for c in 'Move')*23/32,50+24-8)

    def test_purchase_with_original_or_translated_name(self):
        prefix='「'.encode('cp932');suffix='」を購入します。'.encode('cp932')
        for name in ('ブースター'.encode('cp932'),encoded('Booster',self.port.mapping)):
            self.assertEqual(self.rows[prefix+name+suffix],encoded('「Booster」 to buy',self.port.mapping))
        self.assertNotIn(suffix,self.rows)

    def test_settings_last_line_uses_scoped_alias(self):
        native=ui_layout.records(self.raw)
        for off in report_layout.SORT_ROWS:
            p=native[off][0]
            text=self.changed[p:self.changed.index(b'\0',p)].decode('cp932')
            self.assertTrue(text.endswith('\n'+report_layout.SORT_ALIAS))
        self.assertEqual(self.rows[report_layout.SORT_ALIAS.encode()],
                         encoded('・Remember Sort / Info',self.port.mapping))

    def test_long_unit_header_retains_full_name_and_fits(self):
        from test_vita_ui_text import UiExecutableTests
        runner=UiExecutableTests();runner.candidate=self.candidate
        name='Macross Quarter, Fortress Ship Type'
        value=encoded(name,self.port.mapping)
        width=sum(self.port.widths[c] for c in name)*23/32
        self.assertLess(width,464)
        for off in report_layout.UNIT_HEADERS:
            self.assertEqual(self.changed[off+22]&15,4)
            center=640+struct.unpack_from('<f',self.changed,off+4)[0]*640
            self.assertAlmostEqual(center,1024,places=4)
            center=struct.unpack('<f',struct.pack('<f',center))[0]
            self.assertGreater(center-width/2,784+8)
            self.assertLess(center+width/2,1280-8)
            x=center-width/2;expected=[]
            for ch in name:
                expected.append((1152+(self.port.mapping[ch]&255)-64,x))
                x+=self.port.widths[ch]*23/32
            runner.draw(value,1,expected,23,center,centered=True,
                        widget=self.changed[off:off+32])


if __name__=='__main__':unittest.main()
