"""Every native condition and the reported Episode 5 line-split draw path.

In-memory native executable only; no build, installation or release output.
"""
import sys
import struct
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'platforms/vita'))
from category_port import Port, encoded
from inspect_vwf import segment
import ui_text, mission_text


class MissionParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port=Port()
        original=ui_text.native_sources
        def capture(port):
            cls.native=original(port)
            return cls.native
        with patch.object(ui_text,'native_sources',side_effect=capture):
            cls.candidate,cls.audit=ui_text.prepare(cls.port)
        data,base=segment(cls.candidate,ui_text.parse(cls.candidate),1)
        start=int(cls.audit['table_address'],16)-base
        cls.rows={}
        for i in range(struct.unpack_from('<I',data,start)[0]):
            _,k,v=struct.unpack_from('<III',data,start+4+12*i)
            cls.rows[data[start+k:data.index(b'\0',start+k)]]=data[start+v:data.index(b'\0',start+v)]
        print('Vita parity:',len(cls.rows),'keys;',cls.audit['ps3_parity']['mission_coverage'],
              '; bare titles:',cls.audit['groups']['native_bare_titles'])

    def test_every_native_mission_variant_is_emitted(self):
        hooks,audit=mission_text.hooks(self.port)
        self.assertTrue(audit['complete'])
        self.assertGreater(audit['native_messages'],250)
        self.assertGreater(audit['keys'],1100)
        for jp,en in hooks.items():
            self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping),jp)
            self.assertNotIn('$$',en)
            for line in en.split('\n'):
                self.assertLessEqual(len(encoded(line,self.port.mapping)),256)
                self.assertLessEqual(sum(self.port.widths.get(c,32) for c in line)*28/32,1070,jp)

    def test_episode5_and_early_default_name_variants(self):
        cases={
            '１．ヒビキの撃墜。':'1. Hibiki is shot down.',
            '１．ヒビキＡの撃墜。':'1. Hibiki is shot down.',
            'マップをクリアする。':'Clear the map.',
            '敵ユニットをマップ端手前のラインを越えさせないで':
                "Let no enemy cross the line before the map's edge.",
            '１．相手のポイントに到達する。':"1. Reach the opposing side's point.",
        }
        from test_vita_ui_text import UiExecutableTests
        runner=UiExecutableTests();runner.candidate=self.candidate
        for jp,en in cases.items():
            self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping))
            expected=[];x=100
            for ch in en:
                expected.append((1152+(self.port.mapping[ch]&255)-64,x))
                x+=self.port.widths[ch]*28/32
            # Execute the real native SJIS drawer used for Lua condition lines.
            runner.draw(jp.encode('cp932'),1,expected,font=28)
        for jp in ('１．ヒビキ改の撃墜。','１．アキラの撃墜。','ヒビキの撃墜。追加'):
            self.assertNotIn(jp.encode('cp932'),self.rows)

    def test_split_and_whole_sr_text_reassemble_identically(self):
        jp='敵ユニットをマップ端手前のラインを越えさせないで\nマップをクリアする。'
        for prefix in mission_text.PREFIXES:
            source=prefix+jp
            lines=[self.rows[line.encode('cp932')] for line in source.split('\n')]
            self.assertEqual(b'\n'.join(lines),self.rows[source.encode('cp932')])

    def test_new_unknown_native_condition_blocks_port(self):
        with patch.object(self.port,'native_mission_sources',{'未翻訳の作戦条件。'.encode('cp932')}):
            with self.assertRaisesRegex(ValueError,'Untranslated native mission'):
                mission_text.hooks(self.port)

    def test_conflicting_shared_line_blocks_port(self):
        original=self.port.text
        def changed(value):
            result=original(value)
            if result.startswith("Let no enemy cross the line"):
                return result.replace('Clear the map.','Wrong continuation.')
            return result
        with patch.object(self.port,'text',side_effect=changed):
            with self.assertRaisesRegex(ValueError,'Conflicting complete mission/line'):
                mission_text.hooks(self.port)

    def test_trade_lore_and_command_aliases(self):
        import trade_list_flavor,command_swap_labels
        for jp,en in trade_list_flavor.hooks().items():
            self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping))
        for jp in ('おうえん','かんのう','「スーパー・リペアキット」'):
            self.assertEqual(self.rows[jp.encode('cp932')],
                             encoded(command_swap_labels.hooks()[jp],self.port.mapping))

    def test_all_composed_required_skill_levels(self):
        import required_skill_levels
        for jp,en in required_skill_levels.hooks().items():
            self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping))
        self.assertEqual(self.audit['ps3_parity']['required_skill_levels'],10)
        self.assertNotIn('ニュータイプＬ１０'.encode('cp932'),self.rows)

    def test_native_bare_titles_and_context_captions(self):
        import runtime_headings
        exe,info,_,_,_=self.native
        titles=runtime_headings.title_hooks(exe,info)
        exceptions=set(self.audit['preserved_title_captions'])
        self.assertEqual(exceptions,{'ガイダンスシナリオ'})
        for jp,en in titles.items():
            if jp not in exceptions:
                self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping))
        for n in range(1,8):
            jp='謎のプレゼント'+chr(0xff10+n)
            self.assertEqual(self.rows[jp.encode('cp932')],encoded('Mystery Gift '+str(n),self.port.mapping))
        for jp,en in (('のせかえ','Change Pilots'),('援攻．\n援防．','AT\nDF'),
                      ('ブランチメンバー','Branch Members'),('機械獣','Mechanical Beasts'),
                      ('使徒','Angels'),('宇宙怪獣','Space Monsters'),('Ｚチップ','Z Chips')):
            self.assertEqual(self.rows[jp.encode('cp932')],encoded(en,self.port.mapping))

    def test_source_matched_ps3_hooks_have_a_native_delivery_path(self):
        # Catch future omissions, not just the screenshot's two sentences.
        # This audit covers exact strings proven in Vita's native sources;
        # it deliberately cannot certify arbitrary PS3 code/art/layout fixes.
        import eboot,rpw
        _,_,regions,native,_=self.native
        raw,swaps,overrides,_=self.port.gameplay_plan()
        strings=rpw.jstrings(raw)
        rewritten={strings[i]:value for i,value in swaps.items()}
        scoped={'防御','海'}  # DEF alias and equal-sized terrain semantic cells
        presentation={'修理','味方部隊／','／敵部隊','援攻．','援防．',
                      '援攻．\n援防．','回復：\n回復：','はい　／　いいえ',
                      'ガイダンスシナリオ',
                      '・音声設定（　：　　）\n・ＳＥ設定\n・ＢＧＭ設定\n\n・戦闘終了後ＢＧＭ'}
        matched=0
        for jp,en in eboot.load_ui_hook().items():
            try:key=jp.encode('cp932');value=encoded(en,self.port.mapping)
            except (UnicodeError,ValueError):continue
            if key not in native and not any(b'\0'+key+b'\0' in r for r in regions):continue
            matched+=1
            if jp in scoped:continue
            if jp in presentation:
                self.assertIn(key,self.rows,jp)
                continue
            self.assertTrue(self.rows.get(key)==value or rewritten.get(jp)==value,
                            'PS3 translation missing from native delivery: '+jp)
        print('PS3 exact-source/native delivery audit:',matched,'keys checked')


if __name__=='__main__':unittest.main()
